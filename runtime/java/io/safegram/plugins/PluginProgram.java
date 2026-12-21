// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Locale;

/** Immutable snapshot of the exact bytes and the access level shown before a run. */
public final class PluginProgram {
    public static final int PYTHON = 1, DEX = 2;
    static final int MAX_OUTPUT = 2048;
    public final int engine;
    public final boolean client;
    public final String name, fingerprint;
    private final byte[] bytes;
    private final Object revision;
    private boolean used;

    private PluginProgram(int engine, String name, byte[] bytes, boolean client, Object revision) {
        this.engine = engine;
        this.name = name;
        this.bytes = bytes;
        this.client = client;
        this.revision = revision;
        this.fingerprint = digest(bytes);
    }

    static int engine(String name) {
        if (name == null) return 0;
        String lower = name.trim().toLowerCase(Locale.ROOT);
        if (lower.endsWith(".py")) return PYTHON;
        if (lower.endsWith(".dex")) return DEX;
        return 0;
    }

    static boolean valid(int engine, byte[] data) {
        if (data == null || data.length == 0 || data.length > SafePluginReview.MAX_BYTES) return false;
        if (engine == DEX) return SafeDexEnvelope.accepts(data);
        if (engine != PYTHON) return false;
        try {
            String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(data)).toString();
            if (text.startsWith("\uFEFF")) text = text.substring(1);
            if (text.trim().isEmpty() || text.startsWith("safegram-")) return false;
            for (int i = 0; i < text.length(); i++) {
                char c = text.charAt(i);
                if (c < ' ' && c != '\n' && c != '\t' && c != '\r' && c != '\f') return false;
            }
            return true;
        } catch (CharacterCodingException invalid) {
            return false;
        }
    }

    static PluginProgram prepare(String name, byte[] data, boolean client, Object revision) {
        int engine = engine(name);
        if (engine == 0 || revision == null || name.length() > 255 || name.matches("(?s).*[\\p{Cc}\\p{Cf}\\p{Zl}\\p{Zp}/\\\\].*")
                || !valid(engine, data)) return null;
        return new PluginProgram(engine, name.trim(), data.clone(), client, revision);
    }

    private static String digest(byte[] bytes) {
        try {
            byte[] sha = MessageDigest.getInstance("SHA-256").digest(bytes);
            StringBuilder hex = new StringBuilder(64);
            for (byte b : sha) hex.append(Integer.toHexString(0x100 | (b & 255)), 1, 3);
            return hex.toString();
        } catch (NoSuchAlgorithmException unavailable) {
            throw new IllegalStateException(unavailable);
        }
    }

    boolean current(boolean enabled, Object now) {
        return revision == now && client == enabled;
    }

    synchronized byte[] take(boolean enabled, Object now) {
        if (used) return null;
        used = true;
        return current(enabled, now) ? bytes.clone() : null;
    }
}
