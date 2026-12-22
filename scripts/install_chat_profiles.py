# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply the fd9a0e1 host changes. Stop on mismatched source."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/'TMessagesProj/src'
main=root/'main/java'
tg=main/'org/telegram'
ex=main/'com/exteragram/messenger'
def edit(path,*changes):
    s=path.read_text()
    for old,new in changes:
        if s.count(old)!=1: raise ValueError(f'{path}: expected once {old!r}, got {s.count(old)}')
        s=s.replace(old,new)
    path.write_text(s)

# Optional command shortcuts. No interpreter, chat access or implicit grants.
plugins=root/'lite/java/com/exteragram/messenger/plugins/ui/PluginsActivity.kt'
start='override fun fillItems(items: ArrayList<UItem>, adapter: UniversalAdapter) {'
click='override fun onClick(item: UItem, view: View, position: Int, x: Float, y: Float) {'
edit(plugins,(start,start+'''
        parentActivity?.let { host ->
            val on = host.getSharedPreferences("sg_local_shortcuts", 0).getBoolean("enabled", false)
            items.add(uButton(790612, "Команды черновика", R.drawable.msg_edit,
                value = if (on) "Включены" else "Выключены", searchable = false))
            if (on) items.add(UItem.asShadow("Наберите .help и выберите ⋮ → Инструменты черновика. Работают только разрешённые действия набора. Кнопка отправки отправляет текст как обычно."))
        }'''),(click,click+'''
        if (item.id == 790612) {
            val host = parentActivity ?: return
            if (SafePluginReviewOrigin.capture(this)?.isCurrent() != true) return
            val prefs = host.getSharedPreferences("sg_local_shortcuts", 0)
            prefs.edit().putBoolean("enabled", !prefs.getBoolean("enabled", false)).apply()
            listView.adapter?.update(false)
            return
        }'''))
menu='private void openSafeGramDraftTools() {'
sig='io.safegram.plugins.SafeAbilityGrants.PackSnapshot pack) {'
edit(tg/'ui/ChatActivity.java',
(menu,'''private boolean draftShortcutsEnabled() {
        Activity host = getParentActivity();
        return host != null && host.getSharedPreferences("sg_local_shortcuts", 0).getBoolean("enabled", false);
    }

    '''+menu),
('return safeGramDraftContextAvailable() && (isSafeGramDraftTrimAvailable()', 'return safeGramDraftContextAvailable() && (draftShortcutsEnabled() || isSafeGramDraftTrimAvailable()'),
('final var menuComposer = chatActivityEnterView;',r'''final var menuComposer = chatActivityEnterView;
        if (draftShortcutsEnabled()) {
            String line = menuComposer.getFieldText().toString();
            if (line.startsWith(".")) {
                int split = line.indexOf(' ');
                String key = line.substring(1, split < 0 ? line.length() : split);
                var selected = io.safegram.plugins.SafeDraftTools.fromKey(key);
                if (selected != null && split > 1 && split+1 < line.length()
                        && draftPack.draftGranted(activity, selected)) {
                    previewSafeGramDraftCommand(selected, draftPack, split+1);
                    return;
                }
                StringBuilder info = new StringBuilder();
                for (var tool : io.safegram.plugins.SafeDraftTools.Action.values()) {
                    if (draftPack.draftGranted(activity, tool))
                        info.append(".").append(tool.key).append(" — ").append(tool.labelRu).append("\n");
                }
                if (info.length() == 0) info.append("Импортируйте набор инструментов черновика и разрешите нужные действия.");
                else info.insert(0, "После команды поставьте пробел и введите текст.\n\n");
                showDialog(new AlertDialog.Builder(activity, themeDelegate)
                    .setTitle(key.equals("help") ? "Команды черновика" : "Проверьте команду и разрешения")
                    .setMessage(info.toString()).setPositiveButton("ОК", null).create());
                return;
            }
            if (draftPack.enabled == 0 && !hookTrim) {
                showDialog(new AlertDialog.Builder(activity, themeDelegate).setTitle("Команды черновика")
                    .setMessage("Импортируйте набор инструментов и разрешите действия. Список команд открывается через .help.")
                    .setPositiveButton("ОК", null).create());
                return;
            }
        }'''),
(sig,sig+'''
        previewSafeGramDraftCommand(action, pack, 0);
    }

    private void previewSafeGramDraftCommand(io.safegram.plugins.SafeDraftTools.Action action,
            io.safegram.plugins.SafeAbilityGrants.PackSnapshot pack, int offset) {'''),
('io.safegram.plugins.SafeDraftTools.preview(action, source, ru)', 'io.safegram.plugins.SafeDraftTools.preview(action, source.substring(offset), ru)'),
('if (!confirmation.take(safeGramDraftRevision, field.getText(), source)','if ((offset > 0 && !draftShortcutsEnabled()) || !confirmation.take(safeGramDraftRevision, field.getText(), source)'))
# Preferences for the host, independent of plugin data.
config=ex/'ExteraConfig.kt'
anchor='var downloadSpeedBoost by IntegerPref(0)'
edit(config,(anchor,anchor+'''
var sgMegaMedia by IntegerPref(1)
var sgMegaChat by IntegerPref(1)
var sgGlassStyle by IntegerPref(1)
var sgGlassEdge by IntegerPref(1)
fun sgMediaLevel(): Int = if (safeGramUploadMode == 2) sgMegaMedia.coerceIn(0,2) else 0
fun sgChatLevel(): Int = if (safeGramUploadMode == 2) sgMegaChat.coerceIn(0,2) else 0
fun sgEnterDuration(normal: Long): Long = when (sgChatLevel()) {
    2 -> minOf(normal, 120L)
    1 -> minOf(normal, 180L)
    else -> normal
}
'''))
options=[
 ('SG_MEDIA','sgMegaMedia','MEGA · стикеры и GIF',['Обычно','Быстро','Максимум']),
 ('SG_CHAT','sgMegaChat','MEGA · сообщения',['Обычно','Быстрая анимация','Быстро и без задержки уведомлений']),
 ('SG_GLASS','sgGlassStyle','Стекло поля ввода',['Мягкое','Обычное','Выраженное']),
 ('SG_EDGE','sgGlassEdge','Обводка поля ввода',['Без обводки','Тонкая','Контрастная'])]
rows=''
handlers=''
for id,prop,label,values in options:
    choices='arrayOf('+', '.join('"'+v+'"' for v in values)+')'
    rows+=f'        items.add(uButton(GeneralItem.{id}, "{label}", value = {choices}[{prop}.coerceIn(0, 2)]))\n'
    handlers+=f'            GeneralItem.{id} -> showListDialog(item, {choices}, "{label}", {prop}.coerceIn(0, 2)) {{ {prop} = it }}\n'
    if id=='SG_CHAT': rows+='        items.add(UItem.asShadow("Профили MEGA действуют при выбранном режиме отправки MEGA. Ускорение загрузки может повысить расход батареи."))\n        items.add(UItem.asHeader("Вид чата"))\n'
rows+='        items.add(UItem.asShadow("Изменения оформления применятся при новом открытии чата."))\n'
anchor='        items.add(UItem.asShadow(getString(R.string.SpeedBoostInfo)))'
case='            GeneralItem.UPLOAD_SPEED_BOOST ->'
edit(ex/'preferences/GeneralPreferencesActivity.kt',('        DISABLE_NOTIFICATION_DELAY;', '        DISABLE_NOTIFICATION_DELAY,\n'+',\n'.join('        '+k[0] for k in options)+';'),(anchor,anchor+'\n'+rows),(case,handlers+case))
conf='com.exteragram.messenger.ExteraConfig.'
edit(tg/'ui/ChatActivity.java',('inputIsland.setIntensity(0.65f);','inputIsland.setIntensity(('+conf+'getSgGlassStyle() <= 0 ? 0.35f : '+conf+'getSgGlassStyle() >= 2 ? 0.9f : 0.65f));'),
('inputIsland.setStrokeWidth(AndroidUtilities.dpf2(1.25f), AndroidUtilities.dpf2(0.65f));','''final int sgEdge = '''+conf+'''getSgGlassEdge();
        inputIsland.setStrokeWidth(AndroidUtilities.dpf2(sgEdge == 0 ? 0f : sgEdge == 2 ? 2f : 1.25f),
                AndroidUtilities.dpf2(sgEdge == 0 ? 0f : sgEdge == 2 ? 1.2f : 0.65f));'''))
edit(tg/'messenger/FileLoaderPriorityQueue.java',('workerQueue.postRunnable(checkOperationsRunnable, 20);','''int level = type == TYPE_SMALL ? '''+conf+'''sgMediaLevel() : 0;
            workerQueue.postRunnable(checkOperationsRunnable, level == 2 ? 4 : level == 1 ? 10 : 20);'''))
edit(tg/'messenger/FileLoadOperation.java',('currentMaxDownloadRequests = maxDownloadRequestsAnimation;', '''int level = ExteraConfig.sgMediaLevel();
                currentMaxDownloadRequests = level == 0 ? maxDownloadRequestsAnimation : (level == 2 ? 8 : 6);'''),('                updateDownloadByteBudget();\n            }\n        }\n        final boolean alreadyStarted', '''                if (!bigChunk && !isPreloadVideoOperation && key == null && !encryptFile) {
                    int level = ExteraConfig.sgMediaLevel();
                    if (level != 0) currentMaxDownloadRequests = Math.max(currentMaxDownloadRequests, level == 2 ? 10 : 6);
                }
                updateDownloadByteBudget();
            }
        }
        final boolean alreadyStarted'''))
edit(tg/'messenger/NotificationsController.java',('if (ExteraConfig.getDisableNotificationDelay()) {','if (ExteraConfig.getDisableNotificationDelay() || (!onlineReason && ExteraConfig.sgChatLevel() == 2)) {'))
for path in ['ui/TextMessageEnterTransition.java','ui/recyclerview/ChatListItemAnimator.java']:
    p=tg/path
    duration='ChatListItemAnimator.DEFAULT_DURATION' if 'Transition' in path else 'DEFAULT_DURATION'
    s=p.read_text()
    assert '.setDuration('+duration+')' in s
    p.write_text(s.replace('.setDuration('+duration+')','.setDuration('+conf+'sgEnterDuration('+duration+'))').replace('return DEFAULT_DURATION;', 'return '+conf+'sgEnterDuration(DEFAULT_DURATION);'))
