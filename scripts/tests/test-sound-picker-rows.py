#!/usr/bin/env python3
"""Run the production sound picker loop using an in-memory cursor, no MediaStore or user files."""
from pathlib import Path
import sys,tempfile,subprocess
s=(Path(sys.argv[1])/'TMessagesProj/src/main/java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java').read_text()
a=s.index('while (cursor != null && cursor.moveToNext())',s.index('public void loadRecentFiles()'))
n=0
for end in range(s.index('{',a),len(s)):
 n+=(s[end]=='{')-(s[end]=='}')
 if n==0:break
loop=s[a:end+1]
code='''import java.io.*;import java.util.*;
class VerifySounds {
static class Cursor {Object[][] rows;int i=-1;Cursor(Object[][]r){rows=r;}boolean moveToNext(){return ++i<rows.length;}
 String getString(int c){return (String) rows[i][c];}long getLong(int c){return (long)rows[i][c];}}
static class AndroidUtilities {static String formatFileSize(long l){return ""+l;}}
static class RingtoneDataStore {static HashSet<String> ringtoneSupportedMimeType=new HashSet<>(List.of("audio/mpeg","audio/m4a","audio/ogg","audio/mpeg3"));}
static class FileLoader {static String getFileExtension(File f){return f.getName().substring(f.getName().lastIndexOf('.')+1);}}
static class MimeTypeMap {static MimeTypeMap getSingleton(){return new MimeTypeMap();}String getMimeTypeFromExtension(String ext){return ext.equals("mp3")?"audio/mpeg":null;}}
static class UserConfig {static int selectedAccount=0;}
static class MessagesController {long ringtoneDurationMax=1,ringtoneSizeMax=50;static MessagesController getInstance(int a){return new MessagesController();}}
static class TextUtils {static boolean isEmpty(String s){return s==null||s.isEmpty();}}
static class ListItem {String title,ext,thumb,subtitle;File file;} static class Adapter{List<ListItem> recentItems=new ArrayList<>();}
Adapter listAdapter=new Adapter();void load(Cursor cursor){LOOP}
static Object[] row(String p,long d,long size,String type){return new Object[]{0,p,d,size,type};}
public static void main(String[] args){
 VerifySounds v=new VerifySounds();v.load(null);v.load(new Cursor(new Object[][]{row(null,1,1,"audio/mpeg"),row("",1,1,"audio/mpeg"),
 row("relative.ogg",1,1,"audio/mpeg"),row("/synthetic/first.mp3",500,5,"audio/mpeg"),row(null,1,1,"audio/mpeg"),
 row("/synthetic/toolong.mp3",1001,5,"audio/mpeg"),row("/synthetic/toobig.mp3",1,100,"audio/mpeg"),row("/synthetic/no.txt",1,1,"text/plain"),
 row("/synthetic/generic.mp3",1,3,"application/octet-stream"),row("/synthetic/last.mp3",1,42,"audio/mpeg")}));
 List<ListItem> r=v.listAdapter.recentItems;if(r.size()!=3||!r.get(0).title.equals("first.mp3")||!r.get(1).title.equals("generic.mp3")||!r.get(2).title.equals("last.mp3")||!r.get(2).subtitle.equals("42"))throw new AssertionError();
}}
'''.replace('LOOP',loop)
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'VerifySounds.java';p.write_text(code);subprocess.run(['java',str(p)],check=True)
print('PASS: null cursor, pathless/relative rows do not hide later choices, duration/size caps and accepted/unsupported/generic MIME, no real files read.')
