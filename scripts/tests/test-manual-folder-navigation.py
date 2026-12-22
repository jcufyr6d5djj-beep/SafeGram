#!/usr/bin/env python3
import subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
root=Path(sys.argv[1])/'TMessagesProj/src/main'
s=(root/'java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java').read_text()
def method(t):
 a=s.index(t); depth=0
 for i in range(s.index('{',a),len(s)):
  depth+=(s[i]=='{')-(s[i]=='}')
  if depth==0:return s[a:i+1]
 raise ValueError(t)
m=method('private boolean listFiles(File dir, boolean reportFailure)')
assert m.index('if (files == null)')<m.index('return false;')<m.index('hasFiles = false;')<m.index('listAdapter.items.clear()')
assert 'if (reportFailure)' in m and 'safegram_picker_folder_unavailable' in m
assert s.count('restoreFolder(he);')==2 and '!listFiles(currentDir, false)' in s
for lang in ['values','values-ru']:
 n=ET.parse(root/'res'/lang/'safegram_brand_storage.xml').find('.//string[@name="safegram_picker_folder_unavailable"]');assert n is not None and n.text
java='''import java.io.*;import java.nio.file.*;import java.util.*;
class FolderNav {
 static class R{static class string{static int SelectFile=1;}}
 static class LocaleController {static String getString(int id){return "roots";}}
 static class H{List<Integer> history=new ArrayList<>();} H listAdapter=new H();
 static class Bar{String label;void setTitle(String s){label=s;}}class A{Bar actionBar=new Bar();Object current=FolderNav.this;Object getCurrentAttachLayout(){return current;}}A parentAlert=new A();
 static class HistoryEntry{File dir;String title;HistoryEntry(File d,String t){dir=d;title=t;}}
 int roots,errors;File active;
 void listRoots(){active=null;roots++;}
 boolean listFiles(File d,boolean report){if(readPickerEntries(d)==null){if(report)errors++;return false;}active=d;return true;}
 ENTRIES
 ROOTS
 RESTORE
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]);File empty=Files.createDirectory(root.resolve("empty")).toFile();
  FolderNav ui=new FolderNav();
  check(readPickerEntries(empty).length==0 && readPickerEntries(root.resolve("missing").toFile())==null);
  File denied=new File("denied"){public File[] listFiles(){throw new SecurityException("private path");}};
  check(readPickerEntries(denied)==null);
  ui.listAdapter.history.add(1);ui.restoreFolder(new HistoryEntry(empty,"empty"));
  check(ui.active.equals(empty)&&ui.parentAlert.actionBar.label.equals("empty")&&ui.listAdapter.history.size()==1);
  ui.restoreFolder(new HistoryEntry(denied,"gone"));
  check(ui.active==null&&ui.listAdapter.history.isEmpty()&&ui.roots==1&&ui.errors==0&&ui.parentAlert.actionBar.label.equals("roots"));
  ui.restoreFolder(new HistoryEntry(null,"documents"));check(ui.parentAlert.actionBar.label.equals("documents"));
  ui.parentAlert.current=null;ui.parentAlert.actionBar.label="other layout";ui.returnToFileRoots();
  check(ui.parentAlert.actionBar.label.equals("other layout"));
 }}'''.replace('ENTRIES',method('private static File[] readPickerEntries(')).replace('ROOTS',method('private void returnToFileRoots()')).replace('RESTORE',method('private void restoreFolder('))
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'FolderNav.java';p.write_text(java);subprocess.run(['java',str(p),tmp],check=True)
print('PASS: synthetic empty/missing/denied folders, history fallback and labels, both Back handlers and quiet media refresh; no device test.')
