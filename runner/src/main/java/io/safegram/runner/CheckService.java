// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.runner;

import android.app.Service;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.Message;
import android.os.Messenger;
import android.os.Process;
import android.os.RemoteException;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

/** Bundled checks only. The client registers this service privately in its own APK. */
public final class CheckService extends Service {
    private final HandlerThread worker = new HandlerThread("SafeGram checks");
    private Messenger endpoint;

    @Override public void onCreate() {
        super.onCreate();
        worker.start();
        endpoint = new Messenger(new Handler(worker.getLooper(), this::handle));
    }

    @Override public IBinder onBind(Intent intent) { return endpoint.getBinder(); }

    @Override public void onDestroy() {
        worker.quit();
        super.onDestroy();
    }

    private boolean handle(Message request) {
        if (request.replyTo == null || request.sendingUid <= 0 || request.obj != null
                || getPackageManager().checkSignatures(request.sendingUid, Process.myUid())
                    != PackageManager.SIGNATURE_MATCH) return true;
        int result = Protocol.FAILED;
        try {
            Bundle data = request.peekData();
            String username = null;
            if (data != null) {
                if (data.size() != 1 || (username = data.getString(Protocol.USERNAME)) == null) return true;
            }
            int signedIn = request.arg1;
            int http = request.arg2;
            if (!Protocol.validInput(request.what, username, signedIn, http)) return true;
            if (request.what == Protocol.DIAGNOSTICS) {
                result = Diagnostics.run(this::python, ProfileCheck::check);
            } else {
                int issues = request.what == Protocol.PYTHON
                        ? python(username, signedIn, http) : ProfileCheck.check(username, signedIn, http);
                if (Protocol.validResult(issues, username, signedIn, http)) result = issues;
            }
        } catch (RuntimeException | LinkageError ignored) {
            // Do not log arguments, tracebacks or Python exceptions.
        }
        try { request.replyTo.send(Message.obtain(null, Protocol.RESULT, result, 0)); }
        catch (RemoteException | RuntimeException ignored) {}
        return true;
    }

    private int python(String username, int signedIn, int http) {
        synchronized (Python.class) {
            if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
            return Python.getInstance().getModule("profile_check")
                    .callAttr("check", username, signedIn, http).toInt();
        }
    }
}
