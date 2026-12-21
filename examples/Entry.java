// SPDX-License-Identifier: GPL-3.0-or-later
package safegram.plugin;

import android.content.Context;

public final class Entry {
    public static String run(Context client) {
        return "DEX · " + (client == null ? "изолированный процесс" : client.getPackageName());
    }
}
