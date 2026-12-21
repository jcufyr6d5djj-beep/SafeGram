// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.runner;

/** The same file is compiled into both APKs. Never accept a command, URL or path. */
public final class Protocol {
    public static final String PACKAGE = "io.safegram.runner";
    public static final String SERVICE = PACKAGE + ".CheckService";
    public static final String PERMISSION = PACKAGE + ".permission.CHECK";
    public static final String USERNAME = "public_username";
    public static final int PYTHON = 1, DEX = 2, RESULT = 3, DIAGNOSTICS = 4;
    public static final int PYTHON_OK = 1, DEX_OK = 2;
    public static final int ABSENT = -1, FAILED = -1;
    public static final int NO_NAME = 1, SIGNED_OUT = 2, SITE_UNAVAILABLE = 4;

    private Protocol() {}

    // null and ABSENT mean the information was withheld. An empty string means no username.
    public static boolean validInput(int engine, String username, int signedIn, int http) {
        if (engine == DIAGNOSTICS) return username == null && signedIn == ABSENT && http == ABSENT;
        return (engine == PYTHON || engine == DEX)
                && (username == null || username.matches("[a-zA-Z0-9_]{0,64}"))
                && (signedIn == ABSENT || signedIn == 0 || signedIn == 1)
                && (http == ABSENT || http == 0 || (http >= 100 && http <= 599));
    }

    public static boolean validResult(int result, String username, int signedIn, int http) {
        int allowed = (username == null ? 0 : NO_NAME)
                | (signedIn == ABSENT ? 0 : SIGNED_OUT)
                | (http == ABSENT ? 0 : SITE_UNAVAILABLE);
        return (result & ~allowed) == 0;
    }

    public static boolean validDiagnostics(int result) {
        return (result & ~(PYTHON_OK | DEX_OK)) == 0;
    }
}
