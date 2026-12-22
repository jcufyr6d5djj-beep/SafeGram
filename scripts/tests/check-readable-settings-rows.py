#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local synthetic label/contrast policy tests, with supplied contrast responses instead of Android."""
import sys
import tempfile
from pathlib import Path
import subprocess

def main():
    raw=Path(sys.argv[1]).read_text(encoding='utf8')
    src=raw[raw.index('    public static class SettingCell extends'):raw.index('    public static class SuggestionCell')]
    for invariant in ('item.subtext = subtitle;', 'setContentDescription(rowLabel(titleView.getText(), subtitleView.getText(), value))',
                      'ViewCompat.setScreenReaderFocusable(this, true)', 'super.onMeasure(widthMeasureSpec, heightMeasureSpec)',
                      'setMinimumHeight(dp(hasSubtitle ? 60 : mini ? 48 : 50))'):
        assert invariant in src
    assert src.count('TypedValue.COMPLEX_UNIT_SP')==3
    def method(token):
        first=src.index(token)
        return src[first:src.index('\n        }',first)+10]
    impl=method('        private static String rowLabel(')+method('        private static int readableColor(').replace('androidx.core.graphics.ColorUtils','ColourFixture')
    java="""
public class ReadableRowsCheck {
    static class TextUtils {static boolean isEmpty(CharSequence v){return v==null||v.length()==0;}}
    static class Color {
        static final int WHITE=0xffffffff,BLACK=0xff000000;
        static int alpha(int c){return c>>>24;}
    }
    static class ColourFixture {
        static double requested,preferred,white;
        static double calculateContrast(int fg,int bg){
            if(fg==11)return requested;
            if(fg==22)return preferred;
            if(fg==Color.WHITE)return white;
            throw new AssertionError("unknown color");
        }
    }
    %s
    static int count;
    static void eq(Object a,Object b){count++;if(!a.equals(b))throw new AssertionError("row "+count);}
    public static void main(String[] args){
        eq(rowLabel("Язык",null,"Русский"),"Язык, Русский");
        eq(rowLabel("Экран","Размер текста",""),"Экран, Размер текста");
        eq(rowLabel(null,"Описание","Значение"),"Описание, Значение");
        eq(rowLabel("Главная",null,null),"Главная");
        eq(rowLabel(null,null,null),"");
        ColourFixture.requested=4.5;eq(readableColor(11,Color.BLACK,22),11);
        ColourFixture.requested=1;ColourFixture.preferred=7;eq(readableColor(11,Color.WHITE,22),22);
        ColourFixture.preferred=2;ColourFixture.white=1;eq(readableColor(11,Color.WHITE,22),Color.BLACK);
        ColourFixture.white=8;eq(readableColor(11,Color.BLACK,22),Color.WHITE);
        eq(readableColor(11,0x00112233,22),11);
        System.out.println("Settings row policy checks: "+count);
    }
}"""%impl
    with tempfile.TemporaryDirectory() as temp:
        f=Path(temp)/'ReadableRowsCheck.java'
        f.write_text(java,encoding='utf8')
        subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',temp,str(f)],check=True)
        subprocess.run(['java','-cp',temp,'ReadableRowsCheck'],check=True)
if __name__=='__main__':
    main()
