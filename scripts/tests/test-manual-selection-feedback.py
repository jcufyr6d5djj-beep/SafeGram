#!/usr/bin/env python3
"""Run production metadata classifier on synthetic files; verify its localization and click wiring."""
from pathlib import Path
import sys,tempfile,subprocess,xml.etree.ElementTree as ET
base=Path(sys.argv[1])/'TMessagesProj/src/main'
s=(base/'java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java').read_text()
a=s.index('private static final long FILE_NO_LONGER_AVAILABLE');b=s.index('    private boolean onItemClick(View view, Object object)',a)
click=s[b:s.index('} else if (object instanceof MessageObject)',b)]
assert click.count('manualSelectionLength(item.file)')==1 and 'item.file.length()' not in click
assert click.index('selectedFiles.containsKey(path)')<click.index('manualSelectionLength(item.file)')
assert click.index('selectedLength < 0')<click.index('selectedFiles.put(path, item)')
assert click.index('selectedLength == 0')<click.index('selectedFiles.put(path, item)')
assert 'selectedLength > FileLoader.DEFAULT_MAX_FILE_SIZE_PREMIUM' in click
for k in ('safegram_selection_unavailable','safegram_selection_empty'):
 assert 'R.string.'+k in click
 labels=[]
 for name in ['values','values-ru']:
    n=ET.parse(base/'res'/name/'safegram_brand_storage.xml').find(f'.//string[@name="{k}"]');assert n is not None and n.text
    labels.append(n.text)
 assert labels[0]!=labels[1]
code='''import java.io.*;import java.nio.file.*;
class ManualSelectionCheck{
METHOD
static void check(boolean x){if(!x)throw new AssertionError();}
public static void main(String[] args)throws Exception {
 Path temp=Path.of(args[0]);
 File gone=temp.resolve("missing").toFile(),empty=temp.resolve("empty").toFile(),data=temp.resolve("data").toFile();
 Files.createFile(empty.toPath());Files.writeString(data.toPath(),"abc");
 check(manualSelectionLength(data)==3);check(manualSelectionLength(empty)==0);
 check(manualSelectionLength(gone)==FILE_NO_LONGER_AVAILABLE);check(manualSelectionLength(temp.toFile())==FILE_NO_LONGER_AVAILABLE);
 check(manualSelectionLength(null)==FILE_NO_LONGER_AVAILABLE);
 File race=new File("stub"){public boolean isFile(){return true;}public boolean canRead(){throw new SecurityException();}};
 check(manualSelectionLength(race)==FILE_NOT_READABLE);
 File blocked=new File("stub"){public boolean isFile(){return true;}public boolean canRead(){return false;}};
 check(manualSelectionLength(blocked)==FILE_NOT_READABLE);
 check(Files.readString(data.toPath()).equals("abc")&&empty.length()==0);
}}
'''.replace('METHOD',s[a:b])
with tempfile.TemporaryDirectory() as tmp:
 f=Path(tmp)/'ManualSelectionCheck.java';f.write_text(code);subprocess.run(['java',str(f),tmp],check=True)
print('PASS: positive/empty/missing/directory/null/denied/security-exception, unmodified synthetic contents, RU/EN and click wiring. No APK or device test.')
