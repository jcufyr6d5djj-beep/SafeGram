#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the production profile caption and tab rules with inert controls, without Android."""
import sys
import tempfile
from pathlib import Path
import subprocess

def method(source, signature):
    i=source.index(signature)
    return source[i:source.index('\n    }',i)+6]

def main():
    src=Path(sys.argv[1]).read_text(encoding='utf8')
    ui=Path(sys.argv[2]).read_text(encoding='utf8')
    slot=method(src,'    private static int ownStoryActionSlot(')
    caption=method(src,'    private void checkStoriesButtonText(')
    tag=method(ui, '    public static boolean isStoryAlbumPageType(')
    const='\n'.join(line.strip() for line in ui.splitlines() if any(('int '+key+' =') in line for key in (
        'TAB_STORIES','TAB_ARCHIVED_STORIES','TAB_STORIES_ALBUM_PREFIX','TAB_STORIES_ALBUM_MASK')))
    assert src.count('ownStoryActionSlot(getSelectedTab())')==2
    cls="""
public class StoryActionCheck {
    static class SharedMediaLayout {
        %s
        %s
        int tab; int getClosestTab(){return tab;}
    }
    static class Control {
        int changes;CharSequence caption,spoken;
        void setText(CharSequence value,boolean animated){caption=value;changes++;}
        void setContentDescription(CharSequence value){spoken=value;}
    }
    static class MessagesController {
        static final MessagesController one=new MessagesController();
        boolean enabled=true;
        static MessagesController getInstance(int account){return one;}
        boolean storiesEnabled(){return enabled;}
    }
    static class R {static class string{static final int StoriesAddPost=1, StoriesAlbumBottomButtonAddStories=2;}}
    String getString(int i){return i==1?"публикация":"добавить в альбом";}
    String formatPluralString(String name,int count){return name+"("+count+")";}
    boolean storyButtonTextReady,lastStoriesIsInAlbum,lastStoriesEnabled;
    int lastStoriesSelectedCount,currentAccount;
    final SharedMediaLayout sharedMediaLayout=new SharedMediaLayout();
    final CharSequence bottomButtonPostText="[camera] публикация",bottomButtonPostTextAlbum="[+] добавить в альбом";
    final Control[] bottomButton={new Control()},storyActionButtons={new Control()};
    %s
    %s
    int assertions;
    void eq(Object a,Object b){assertions++;if(!a.equals(b))throw new AssertionError("case "+assertions);}
    void run(){
        final int posts=SharedMediaLayout.TAB_STORIES,archive=SharedMediaLayout.TAB_ARCHIVED_STORIES;
        final int album=SharedMediaLayout.TAB_STORIES_ALBUM_PREFIX | 2;
        eq(ownStoryActionSlot(posts),0); eq(ownStoryActionSlot(archive),1);
        eq(ownStoryActionSlot(album),0); eq(ownStoryActionSlot(-1),-1);
        sharedMediaLayout.tab=posts;
        checkStoriesButtonText(0,false);eq(storyActionButtons[0].spoken,"публикация");eq(bottomButton[0].caption,bottomButtonPostText);
        checkStoriesButtonText(0,true);eq(bottomButton[0].changes,1);
        checkStoriesButtonText(2,true);eq(storyActionButtons[0].spoken,"ArchiveStories(2)");
        sharedMediaLayout.tab=album;checkStoriesButtonText(2,true);
        eq(storyActionButtons[0].spoken,"HideStoriesFromAlbum(2)");
        checkStoriesButtonText(0,false);eq(storyActionButtons[0].spoken,"добавить в альбом");eq(bottomButton[0].caption,bottomButtonPostTextAlbum);
        sharedMediaLayout.tab=posts;checkStoriesButtonText(0,false);
        MessagesController.one.enabled=false;checkStoriesButtonText(0,false);eq(storyActionButtons[0].spoken,"ArchiveStories(0)");
        MessagesController.one.enabled=true;checkStoriesButtonText(0,false);eq(storyActionButtons[0].spoken,"публикация");
        System.out.println("Story action checks passed: "+assertions);
    }
    public static void main(String[] args){new StoryActionCheck().run();}
}"""%(const,tag,slot,caption)
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'StoryActionCheck.java'
        f.write_text(cls,encoding='utf8')
        subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',tmp,str(f)],check=True)
        subprocess.run(['java','-cp',tmp,'StoryActionCheck'],check=True)
if __name__=='__main__':
    main()
