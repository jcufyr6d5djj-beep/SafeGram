// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import io.safegram.plugins.IPluginOutput;

oneway interface IPluginWorker {
    void run(int engine, in byte[] program, IPluginOutput callback);
}
