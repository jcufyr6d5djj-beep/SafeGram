// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import android.app.Application;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Binder;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Process;
import android.os.RemoteException;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import dalvik.system.InMemoryDexClassLoader;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicBoolean;

/** Private, single-use workers. The manifest, never a field in the file, selects the UID. */
public class PluginWorker extends Service {
    public static final class Client extends PluginWorker {}
    public static final String CLIENT_SUFFIX = ":safegram_client_plugin";
    private final AtomicBoolean started = new AtomicBoolean();
    private final Handler main = new Handler(Looper.getMainLooper());
    private boolean client;
    private boolean dedicated;

    @Override public IBinder onBind(Intent intent) {
        if (Build.VERSION.SDK_INT < 28) return null;
        client = this instanceof Client;
        dedicated = client
                ? !Process.isIsolated() && Process.myUid() == getApplicationInfo().uid
                    && (getPackageName() + CLIENT_SUFFIX).equals(Application.getProcessName())
                : Process.isIsolated() && Process.myUid() != getApplicationInfo().uid;
        if (!dedicated) return null;
        return new IPluginWorker.Stub() {
            @Override public void run(int engine, byte[] data, IPluginOutput callback) {
                if (Binder.getCallingUid() != getApplicationInfo().uid || callback == null
                        || !started.compareAndSet(false, true)) return;
                main.postDelayed(PluginWorker.this::exit, 15000);
                new Thread(() -> execute(engine, data, callback), "SafeGram plugin").start();
            }
        };
    }

    private void execute(int engine, byte[] data, IPluginOutput callback) {
        String result = null;
        try {
            if (PluginProgram.valid(engine, data) && !(client && engine == PluginProgram.EXTERA)) {
                result = engine == PluginProgram.DEX ? dex(data) : python(data, engine == PluginProgram.EXTERA);
            }
            if (result != null && result.length() > PluginProgram.MAX_OUTPUT) {
                result = result.substring(0, PluginProgram.MAX_OUTPUT);
            }
        } catch (Exception | LinkageError ignored) {
            // No exception, stack trace, app path or plugin-controlled log crosses the boundary.
            result = null;
        }
        try { callback.complete(result); } catch (RemoteException | RuntimeException ignored) {}
        // Let the reply reach the main process before the service disconnects.
        main.postDelayed(this::exit, 1000);
    }

    private String python(byte[] data, boolean extera) {
        if (!client) return IsolatedPython.run(getApplicationInfo().sourceDir, data, extera);
        if (extera) return null;
        Python.start(new AndroidPlatform(this));
        return Python.getInstance().getModule("safegram_entry")
                .callAttr("run", new String(data, StandardCharsets.UTF_8), getApplicationContext()).toString();
    }

    private String dex(byte[] data) throws ReflectiveOperationException {
        ClassLoader parent = client ? getClassLoader() : ClassLoader.getSystemClassLoader().getParent();
        InMemoryDexClassLoader loader = new InMemoryDexClassLoader(ByteBuffer.wrap(data), parent);
        Class<?> entry = Class.forName("safegram.plugin.Entry", false, loader);
        if (entry.getClassLoader() != loader) return null;
        Method run;
        try {
            run = entry.getMethod("run", Context.class);
        } catch (NoSuchMethodException missing) {
            try {
                run = entry.getMethod("run");
            } catch (NoSuchMethodException previousFormat) {
                Method propose = entry.getMethod("proposeStyle");
                if (!Modifier.isStatic(propose.getModifiers()) || propose.getReturnType() != int.class) return null;
                int style = (Integer) propose.invoke(null);
                return SafeVisualPolicy.isApprovedStyle(style) ? Integer.toString(style) : null;
            }
        }
        if (!Modifier.isStatic(run.getModifiers()) || run.getReturnType() != String.class) return null;
        return (String) (run.getParameterCount() == 0 ? run.invoke(null)
                : run.invoke(null, client ? getApplicationContext() : (Context) null));
    }

    private void exit() {
        if (dedicated) Process.killProcess(Process.myPid());
    }

    @Override public boolean onUnbind(Intent intent) {
        exit();
        return false;
    }
}
