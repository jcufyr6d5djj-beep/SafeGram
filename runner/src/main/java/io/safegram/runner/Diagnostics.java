// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.runner;

/** Exercise both bundled checks on fixed examples without reading any client data. */
final class Diagnostics {
    interface Check { int run(String name, int signedIn, int http); }

    private Diagnostics() {}

    static int run(Check python, Check dex) {
        return (passes(python) ? Protocol.PYTHON_OK : 0) | (passes(dex) ? Protocol.DEX_OK : 0);
    }

    private static boolean passes(Check check) {
        try {
            return check.run(null, Protocol.ABSENT, Protocol.ABSENT) == 0
                    && check.run("Example", 1, 200) == 0
                    && check.run("", 0, 503) == (Protocol.NO_NAME | Protocol.SIGNED_OUT | Protocol.SITE_UNAVAILABLE);
        } catch (RuntimeException | LinkageError unavailable) {
            return false;
        }
    }
}
