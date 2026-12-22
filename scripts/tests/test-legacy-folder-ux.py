#!/usr/bin/env python3
"""Production Java folder-selection/Recents logic with a synthetic directory tree, plus resource/label checks."""
from pathlib import Path
import re,sys,tempfile,subprocess
from xml.etree import ElementTree as E
root=Path(sys.argv[1])/'TMessagesProj/src/main'
s=(root/'java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java').read_text()
def method(s,t):
 a=s.index(t);depth=0
 for i in range(s.index('{',a),len(s)):
  depth+=(s[i]=='{')-(s[i]=='}')
  if depth==0:return s[a:i+1]
 raise ValueError(t)
a11y='safegram_older_files_action'
names={k for k in re.findall(r'R\.string\.(safegram_older_files\w*)',s)}
for variant in ('values','values-ru'):
 res={n.attrib['name']:''.join(n.itertext()) for n in E.parse(root/'res'/variant/'safegram_brand_storage.xml').getroot()}
 assert names<=res.keys() and '%1$s' in res[a11y] and '%1$d' in res['safegram_older_files_media_volume']
 assert len({res[k] for k in names})==len(names)
assert s.count('setContentDescription(item.accessibilityLabel)')==2
assert 'sharedDocumentCell.setContentDescription(null);' in s
assert 'addReadableLegacyFolderShortcut(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS),' in s
assert 'addReadableLegacyFolderShortcut(appFiles,' in s
src='''import java.io.*;import java.nio.file.*;import java.util.*;
class VerifyPicker {
static class SafeGramStorage {static final String FOLDER="SafeGram",LEGACY_FOLDER="exteraGram";static boolean isKnownFolder(String s){return FOLDER.equals(s)||LEGACY_FOLDER.equals(s);}}
static class SafeGramStrings {static String text(int i){return "title";}static String format(int i,String place){return "choose file "+place;}}
static class R {static class string {static final int safegram_older_files=1,safegram_older_files_action=2;}static class drawable {static final int files_folder=3;}}
static class FileLoader {static int MEDIA_DIR_STORIES=1;static File checkDirectory(int i){return null;}}
static class AndroidUtilities {static String formatFileSize(long len){return ""+len;}}
static class ListItem {String title,subtitle,ext,thumb,accessibilityLabel; File file;int icon;}
static class A {List<ListItem> items=new ArrayList<>(),recentItems=new ArrayList<>();}
A listAdapter=new A();
RECENTS
SHORTCUT
static void check(boolean b){if(!b)throw new AssertionError();}
public static void main(String[] args)throws Exception{
 Path root=Path.of(args[0]);Path old=Files.createDirectory(root.resolve("exteraGram")); Path saved=old.resolve("old.jpg");Files.writeString(saved,"untouched");
 Path current=Files.createDirectory(root.resolve("SafeGram")); Files.writeString(current.resolve("new.txt"),"new");Files.writeString(root.resolve("normal.txt"),"normal");
 VerifyPicker v=new VerifyPicker();v.checkDirectory(root.toFile(),true);
 Set<String> names=new HashSet<>();for(ListItem i:v.listAdapter.recentItems)names.add(i.title);
 check(names.equals(Set.of("new.txt","normal.txt")));
 v.addReadableLegacyFolderShortcut(root.toFile(),"downloads");v.addReadableLegacyFolderShortcut(root.toFile(),"again");
 check(v.listAdapter.items.size()==1&&v.listAdapter.items.get(0).file.equals(old.toFile()));
 check(v.listAdapter.items.get(0).accessibilityLabel.contains("downloads"));check(v.listAdapter.items.get(0).subtitle.equals("downloads"));
 Path second=Files.createDirectory(root.resolve("unrelated"));v.addReadableLegacyFolderShortcut(second.toFile(),"none");check(v.listAdapter.items.size()==1);
 Files.createSymbolicLink(second.resolve("exteraGram"),old);v.addReadableLegacyFolderShortcut(second.toFile(),"alias");check(v.listAdapter.items.size()==1);
 Files.createSymbolicLink(second.resolve("SafeGram"),old);v.checkDirectory(second.toFile(),true);
 check(v.listAdapter.recentItems.stream().noneMatch(i->i.title.equals("old.jpg")));check(Files.readString(saved).equals("untouched"));
}}
'''.replace('RECENTS',method(s,'private void checkDirectory(File rootDir, boolean includeAppFolders)')).replace('SHORTCUT',method(s,'private void addReadableLegacyFolderShortcut(').replace('io.safegram.SafeGramStrings','SafeGramStrings'))
with tempfile.TemporaryDirectory() as tmp:
 java=Path(tmp)/'VerifyPicker.java';java.write_text(src);d=Path(tmp)/'files';d.mkdir();subprocess.run(['java',str(java),str(d)],check=True)
print('PASS: actual folder and Recents methods on synthetic storage, no file changes, duplicate/redirected/missing directories, RU/EN and recycled row description contracts.')
