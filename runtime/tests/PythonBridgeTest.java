// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import java.nio.charset.StandardCharsets;

public final class PythonBridgeTest {
    public static void main(String[] args) {
        if (args.length > 1) {
            String script = "from base_plugin import BasePlugin\nclass Demo(BasePlugin):\n    def on_plugin_load(self):\n        self.log('compat OK')";
            String result = IsolatedPython.run(args[0], script.getBytes(StandardCharsets.UTF_8), true);
            if (result == null || !result.contains("compat OK")) throw new AssertionError("Compatibility JNI result: " + result);
            System.out.println("Extera isolated JNI interpreter passed.");
            return;
        }
        String script = "import json\nassert client is None\nprint(json.loads('[17]')[0], 'Привет 🍊')";
        String result = IsolatedPython.run(args[0], script.getBytes(StandardCharsets.UTF_8), false);
        if (!"17 Привет 🍊\n".equals(result)) throw new AssertionError("JNI result: " + result);
        System.out.println("Isolated Python JNI and ZIP import passed.");
    }
}
