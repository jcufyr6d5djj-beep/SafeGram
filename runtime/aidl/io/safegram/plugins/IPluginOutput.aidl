// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

oneway interface IPluginOutput {
    void complete(String output);
}
