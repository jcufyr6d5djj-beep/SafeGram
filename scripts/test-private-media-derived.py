#!/usr/bin/env python3
"""Isolated JVM test using three production method bodies; synthetic files, no Android/SDK."""
from pathlib import Path
import subprocess, tempfile, sys
root=Path(sys.argv[1])/'TMessagesProj/src/main/java/org/telegram/messenger'
img=(root/'ImageLoader.java').read_text()
gallery=(root/'SaveToGallerySettingsHelper.java').read_text()
dialog=(root/'DialogObject.java').read_text()
def method(text, start):
    a=text.index(start)
    level=0
    for i in range(text.index('{',a),len(text)):
        level += (text[i]=='{') - (text[i]=='}')
        if not level:
            return text[a:i+1]
    raise AssertionError(start)
assert img.count('qualityThumbnailFile(FileLoader.getInternalCacheDir(),')==2
assert 'new File(FileLoader.getDirectory(FileLoader.MEDIA_DIR_CACHE), "q_"' not in img
assert 'new File(FileLoader.getDirectory(FileLoader.MEDIA_DIR_CACHE), key + ".jpg")' not in img
source='''import java.io.*;
import java.nio.file.*;
class VerifyMedia {
    static class FilePathDatabase {static class FileMeta {long dialogId; FileMeta(long id) {dialogId=id;} }}
    static class MessageObject {boolean secret; long id; MessageObject(boolean s,long i){secret=s;id=i;}
                                    boolean isSecret(){return secret;} long getDialogId(){return id;} }
    static class SharedConfig {static final int SAVE_TO_GALLERY_FLAG_PEER=1, SAVE_TO_GALLERY_FLAG_CHANNELS=2,SAVE_TO_GALLERY_FLAG_GROUP=3;}
    static class SharedSettings {boolean enabled; int called; boolean needSave(Object m, Object o,int a){called++;return enabled;}}
    static final SharedSettings user=new SharedSettings(),channels=new SharedSettings(),groups=new SharedSettings();
    static class DialogObject { DIALOG_METHOD }
    GALLERY_METHOD
    QUALITY_METHOD
    static void check(boolean result){if(!result)throw new AssertionError();}
    public static void main(String[] args) throws Exception {
        Path p=Path.of(args[0]);
        File ext=Files.createDirectory(p.resolve("external-cache")).toFile();
        File internal=Files.createDirectory(p.resolve("app-cache")).toFile();
        File legacy=new File(ext,"q_4_88.jpg");
        Files.writeString(legacy.toPath(),"untrusted legacy");
        File preview=qualityThumbnailFile(internal,4,88L);
        check(preview != null && preview.getParentFile().equals(internal));
        check(!preview.exists());
        Files.writeString(preview.toPath(),"synthetic regenerated");
        check(Files.readString(legacy.toPath()).equals("untrusted legacy"));
        check(qualityThumbnailFile(null,4,88L)==null);
        check(!qualityThumbnailFile(internal,0,Long.MIN_VALUE).equals(preview));
        user.enabled=true;
        long encrypted=0x4000000000000000L | 5L;
        FilePathDatabase.FileMeta ordinary=new FilePathDatabase.FileMeta(25);
        check(!needSave(1,new FilePathDatabase.FileMeta(encrypted),null,0));
        check(!needSave(1,ordinary,new MessageObject(true,25),0));
        check(!needSave(1,ordinary,new MessageObject(false,encrypted),0));
        check(!needSave(1,null,null,0));
        check(user.called==0);
        check(needSave(1,ordinary,new MessageObject(false,25),0));
        check(user.called==1);
        user.enabled=false;
        check(!needSave(1,ordinary,null,0));
        check(!needSave(99,ordinary,null,0));
    }
}'''.replace('DIALOG_METHOD',method(dialog,'public static boolean isEncryptedDialog(long dialogId)')).replace('GALLERY_METHOD',method(gallery,'public static boolean needSave(int flag,')).replace('QUALITY_METHOD',method(img,'static File qualityThumbnailFile(File internalCache,'))
with tempfile.TemporaryDirectory() as temp:
    java=Path(temp)/'VerifyMedia.java'
    java.write_text(source)
    subprocess.run(['java',str(java),temp],check=True)
print('PASS: generated previews route internally; legacy bytes untouched; encrypted-dialog automatic gallery denied; ordinary opt-in retained. Isolated JVM, not Android.')
