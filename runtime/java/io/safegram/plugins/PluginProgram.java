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
    public static final int PYTHON = 1, DEX = 2, EXTERA = 3;
    static final int MAX_OUTPUT = 2048;
    public final int engine;
    public final boolean client;
    public final String name, fingerprint;
    private final byte[] bytes;
    private final Object revision;
    private final boolean developerAtReview;
    private boolean used;

    private PluginProgram(int engine, String name, byte[] bytes, boolean developer, Object revision) {
        this.engine = engine;
        this.name = name;
        this.bytes = bytes;
        this.developerAtReview = developer;
        this.client = developer && engine != EXTERA;
        this.revision = revision;
        this.fingerprint = digest(bytes);
    }

    static int engine(String name) {
        if (name == null) return 0;
        String lower = name.trim().toLowerCase(Locale.ROOT);
        if (lower.endsWith(".plugin")) return EXTERA;
        if (lower.endsWith(".py")) return PYTHON;
        if (lower.endsWith(".dex")) return DEX;
        return 0;
    }

    static boolean valid(int engine, byte[] data) {
        if (data == null || data.length == 0 || data.length > SafePluginReview.MAX_BYTES) return false;
        if (engine == DEX) return SafeDexEnvelope.accepts(data);
        if (engine != PYTHON && engine != EXTERA) return false;
        try {
            String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(data)).toString();
            if (text.startsWith("\uFEFF")) text = text.substring(1);
            if (text.trim().isEmpty() || text.startsWith("safegram-")) return false;
            for (int i = 0; i < text.length(); i++) {
                char c = text.charAt(i);
                if (c < ' ' && c != '\n' && c != '\t' && c != '\r' && c != '\f') return false;
            }
            return engine != EXTERA || isExteraSource(text);
        } catch (CharacterCodingException invalid) {
            return false;
        }
    }

    // This is a routing hint, not a security scanner. The isolated interpreter
    // validates the complete syntax tree against a small supported grammar.
    private static boolean isExteraSource(String text) {
        return text.contains("base_plugin") || text.contains("BasePlugin")
                || text.contains("ui.settings") || text.contains("hook_utils");
    }

    static PluginProgram prepare(String name, byte[] data, boolean client, Object revision) {
        int engine = engine(name);
        if (engine == 0 || revision == null || name.length() > 255 || name.matches("(?s).*[\\p{Cc}\\p{Cf}\\p{Zl}\\p{Zp}/\\\\].*")
                || !valid(engine, data)) return null;
        if (engine == PYTHON && isExteraSource(new String(data, StandardCharsets.UTF_8))) engine = EXTERA;
        if (!valid(engine, data)) return null;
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

    public boolean permitsReview(long review) {
        if (review == SafePluginReview.UNAVAILABLE || review == SafePluginReview.BLOCK_EXECUTION
                || SafePluginReview.blockedCapabilities(review) != 0) return false;
        if (engine == EXTERA) return !client && review == SafePluginReview.PYTHON_UNSUPPORTED;
        if (client && review == SafePluginReview.SENSITIVE_REFERENCE) return false;
        return engine == PYTHON
                ? review == SafePluginReview.PYTHON_UNSUPPORTED || review == SafePluginReview.UNRECOGNIZED
                    || (!client && review == SafePluginReview.SENSITIVE_REFERENCE)
                : review == SafePluginReview.DEX_UNSUPPORTED || (!client && review == SafePluginReview.SENSITIVE_REFERENCE);
    }

    boolean current(boolean enabled, Object now) {
        return revision == now && developerAtReview == enabled;
    }

    synchronized byte[] take(boolean enabled, Object now) {
        if (used) return null;
        used = true;
        return current(enabled, now) ? bytes.clone() : null;
    }
}
