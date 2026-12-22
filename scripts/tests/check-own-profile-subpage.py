#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile the production profile routing block against inert lifecycle controls (no app or network)."""
from pathlib import Path
import argparse
import shutil
import subprocess
import tempfile

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='reconstructed LinkManager.java')
    args=parser.parse_args()
    text=args.source.read_text(encoding='utf-8')
    start=text.index('        if ("my-profile".equalsIgnoreCase(first))',text.index('private boolean handleSettings('))
    end=text.index('        if ("notifications".equalsIgnoreCase(first))',start)
    block=text[start:end]
    stub="""
import java.util.HashMap;
public class ProfileRouteCheck {
    static class Bundle extends HashMap<String, Object> {
        void putLong(String k, long v){put(k, v);}
        void putBoolean(String k, boolean v){put(k, v);}
    }
    static class Config {
        boolean active=true; long id=21;
        long getClientUserId(){return id;}
        boolean isClientActivated(){return active;}
    }
    static class Base {
        int account=-1;
        void setCurrentAccount(int value){account=value;}
    }
    static class UserInfoActivity extends Base {}
    static class SharedMediaLayout {
        static final int TAB_STORIES=2;
        int tab=-1, changes;
        void scrollToPage(int value){tab=value; changes++;}
    }
    static class ProfileActivity extends Base {
        Bundle args; Runnable visible; boolean removed; int scrolls;
        SharedMediaLayout sharedMediaLayout=new SharedMediaLayout();
        ProfileActivity(Bundle args){this.args=args;}
        void whenFullyVisible(Runnable r){visible=r;}
        void appear(){Runnable r=visible; visible=null; if(r!=null)r.run();}
        Object getParentActivity(){return this;}
        boolean isRemovingFromStack(){return removed;}
        void scrollToSharedMedia(){scrolls++;}
    }
    int currentAccount=4; Config cfg=new Config(); Base screen;
    Config getUserConfig(){return cfg;}
    void presentFragment(Base f){screen=f;}
    boolean route(String second){String first="my-profile";
"""+block+"""
        return false;
    }
    int assertions;
    void check(boolean result){assertions++;if(!result)throw new AssertionError("Assertion "+assertions);}
    ProfileActivity open(String page){
        screen=null;check(route(page));check(screen instanceof ProfileActivity);
        ProfileActivity p=(ProfileActivity)screen;
        check(p.account==currentAccount && Boolean.TRUE.equals(p.args.get("my_profile")));
        check(Long.valueOf(cfg.id).equals(p.args.get("user_id")));
        return p;
    }
    void run(){
        ProfileActivity posts=open("posts");
        check(!posts.args.containsKey("open_gifts") && posts.sharedMediaLayout.changes==0);
        posts.appear();posts.appear();
        check(posts.sharedMediaLayout.tab==SharedMediaLayout.TAB_STORIES && posts.scrolls==1);
        ProfileActivity lost=open("posts");
        cfg.id=22;lost.appear();check(lost.scrolls==0);
        ProfileActivity closing=open("posts");closing.removed=true;closing.appear();check(closing.scrolls==0);
        ProfileActivity gifts=open("gifts");
        check(Boolean.TRUE.equals(gifts.args.get("open_gifts")) && gifts.visible==null);
        ProfileActivity home=open(null);check(!home.args.containsKey("open_gifts") && home.visible==null);
        check(route("edit") && screen instanceof UserInfoActivity && screen.account==currentAccount);
        cfg.active=false;screen=null;check(route("posts") && screen==null);
        cfg.active=true;cfg.id=0;check(route("edit") && screen==null);
        System.out.println("Own-profile routing checks passed: "+assertions);
    }
    public static void main(String[] args){new ProfileRouteCheck().run();}
}
"""
    java=shutil.which('java')
    if not java:
        raise SystemExit('JDK 17+ required.')
    with tempfile.TemporaryDirectory() as temp:
        target=Path(temp)/'ProfileRouteCheck.java'
        target.write_text(stub,encoding='utf-8')
        subprocess.run([java,'-m','jdk.compiler/com.sun.tools.javac.Main','-d',temp,str(target)],check=True)
        subprocess.run([java,'-cp',temp,'ProfileRouteCheck'],check=True)

if __name__=='__main__':
    main()
