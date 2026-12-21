// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import java.nio.charset.StandardCharsets;

final class IsolatedPython {
    private IsolatedPython() {}

    static String run(String apk, byte[] data, boolean extera) {
        System.loadLibrary("safegram_python");
        byte[] output = execute(apk, data, extera);
        return output == null ? null : new String(output, StandardCharsets.UTF_8);
    }

    private static native byte[] execute(String apk, byte[] data, boolean extera);
}
