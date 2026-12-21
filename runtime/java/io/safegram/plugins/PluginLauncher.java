// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.os.Binder;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Process;
import android.os.RemoteException;
import io.safegram.SafeGramStrings;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.ui.ActionBar.BaseFragment;

import static io.safegram.SafeGramStrings.text;

/** One file, one warning, one dispatch. All lifecycle transitions happen on the UI thread. */
public final class PluginLauncher implements ServiceConnection {
    private static PluginLauncher active;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Runnable timeout = () -> finish(null);
    private final BaseFragment fragment;
    private final Activity activity;
    private final PluginProgram program;
    private final int slot;
    private final long account;
    private final ComponentName component;
    private AlertDialog progress;
    private boolean bound;
    private boolean sent;

    private PluginLauncher(BaseFragment fragment, Activity activity, PluginProgram program) {
        this.fragment = fragment;
        this.activity = activity;
        this.program = program;
        slot = fragment.getCurrentAccount();
        account = UserConfig.getInstance(slot).getClientUserId();
        component = new ComponentName(activity, program.client ? PluginWorker.Client.class : PluginWorker.class);
    }

    public static void confirm(BaseFragment fragment, PluginProgram program, long review, Runnable save) {
        confirm(fragment, program, review, save, false);
    }

    public static void confirm(BaseFragment fragment, PluginProgram program, long review, Runnable save, boolean fromPinnedChannel) {
        Activity activity = fragment.getParentActivity();
        if (activity == null || Build.VERSION.SDK_INT < 28 || active != null) return;
        if (!canLaunch(program, review)) return;
        PluginLauncher run = new PluginLauncher(fragment, activity, program);
        if (!run.current()) return;
        String warning = text(program.engine == PluginProgram.EXTERA ? R.string.SafeGramExteraWarning
                : program.client ? R.string.SafeGramRunClientWarning : R.string.SafeGramRunIsolatedWarning);
        if (review == SafePluginReview.BLOCK_EXECUTION || review == SafePluginReview.SENSITIVE_REFERENCE) {
            warning += "\n\n" + text(R.string.SafeGramRunSensitive);
        }
        String details = SafeGramStrings.format(R.string.SafeGramRunFile, program.name, program.fingerprint);
        final boolean extera = program.engine == PluginProgram.EXTERA;
        final boolean officialOrigin = extera && fromPinnedChannel;
        if (officialOrigin) warning = text(R.string.SafeGramChannelBadge) + "\n\n" + warning;
        AlertDialog.Builder builder = new AlertDialog.Builder(activity)
                .setTitle(extera ? text(R.string.SafeGramExteraReviewTitle) : program.engine == PluginProgram.PYTHON ? "Python" : "DEX")
                .setMessage(warning + "\n\n" + details)
                .setNegativeButton(LocaleController.getString(R.string.Cancel), null)
                .setPositiveButton(text(extera ? R.string.SafeGramExteraPreview : program.client ? R.string.SafeGramRunClient : R.string.SafeGramRunOnce),
                        (dialog, which) -> run.start());
        if (officialOrigin) {
            builder.setView(io.safegram.SafeGramBadgeView.create(activity, text(R.string.SafeGramChannelBadge)));
        }
        if (save != null) {
            builder.setNeutralButton(text(R.string.SafeGramPluginSaveOnly), (dialog, which) -> {
                if (run.current()) save.run();
            });
        }
        AlertDialog prompt = builder.create();
        if (fragment.showDialog(prompt) != null) {
            prompt.getButton(AlertDialog.BUTTON_POSITIVE).setFilterTouchesWhenObscured(true);
        }
    }

    public static boolean canLaunch(PluginProgram program, long review) {
        return program != null && program.permitsReview(review);
    }

    private boolean current() {
        return !fragment.isPaused() && !fragment.isFinished && fragment.getParentActivity() == activity
                && !activity.isFinishing() && !activity.isDestroyed() && fragment.getCurrentAccount() == slot
                && UserConfig.selectedAccount == slot && UserConfig.getInstance(slot).getClientUserId() == account
                && program.current(SafeAbilityGrants.developerMode(activity), SafeAbilityGrants.accessRevision());
    }

    private void start() {
        if (active != null || !current()) return;
        active = this;
        progress = new AlertDialog.Builder(activity).setTitle(text(R.string.SafeGramRunWorking))
                .setMessage(program.name)
                .setNegativeButton(LocaleController.getString(R.string.Cancel), (dialog, which) -> close()).create();
        if (fragment.showDialog(progress, dialog -> close()) == null) { close(); return; }
        Intent intent = new Intent().setComponent(component);
        try {
            if (!program.client && Build.VERSION.SDK_INT >= 29) {
                bound = activity.bindIsolatedService(intent, Context.BIND_AUTO_CREATE,
                        "plugin" + UUID.randomUUID().toString().replace("-", ""), activity.getMainExecutor(), this);
            } else {
                bound = activity.bindService(intent, this, Context.BIND_AUTO_CREATE);
            }
            if (bound) ui.postDelayed(timeout, 18000);
            else finish(null);
        } catch (RuntimeException unavailable) {
            finish(null);
        }
    }

    @Override public void onServiceConnected(ComponentName name, IBinder binder) {
        if (active != this || sent) return;
        if (!current() || !progress.isShowing() || !component.equals(name)) { close(); return; }
        byte[] bytes = program.take(SafeAbilityGrants.developerMode(activity), SafeAbilityGrants.accessRevision());
        if (bytes == null) { close(); return; }
        sent = true;
        try {
            IPluginWorker.Stub.asInterface(binder).run(program.engine, bytes, new IPluginOutput.Stub() {
                private final AtomicBoolean replied = new AtomicBoolean();
                @Override public void complete(String output) {
                    int uid = Binder.getCallingUid();
                    boolean expected = program.client ? uid == Process.myUid() : uid > 0 && uid != Process.myUid()
                            && (Build.VERSION.SDK_INT < 34 || Process.isIsolatedUid(uid));
                    if (!expected || !replied.compareAndSet(false, true)) return;
                    ui.post(() -> finish(output != null && output.length() <= PluginProgram.MAX_OUTPUT ? output : null));
                }
            });
        } catch (RemoteException | RuntimeException unavailable) {
            finish(null);
        }
    }

    @Override public void onServiceDisconnected(ComponentName name) { finish(null); }
    @Override public void onBindingDied(ComponentName name) { finish(null); }
    @Override public void onNullBinding(ComponentName name) { finish(null); }

    private void finish(String output) {
        if (active != this) return;
        boolean visible = current() && progress.isShowing();
        close();
        if (!visible) return;
        String message = output == null ? text(R.string.SafeGramRunFailed)
                : output.isEmpty() ? text(R.string.SafeGramRunEmpty) : output;
        fragment.showDialog(new AlertDialog.Builder(activity)
                .setTitle(text(R.string.SafeGramRunOutput)).setMessage(message)
                .setPositiveButton(LocaleController.getString(R.string.OK), null).create());
    }

    public static void cancel(BaseFragment owner) {
        if (active != null && active.fragment == owner) active.close();
    }

    private void close() {
        if (active != this) return;
        active = null;
        ui.removeCallbacks(timeout);
        if (bound) {
            try { activity.unbindService(this); } catch (IllegalArgumentException ignored) {}
        }
        progress.dismiss();
    }
}
