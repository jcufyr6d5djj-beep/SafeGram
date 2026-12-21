// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.runner;

/** Compiled by D8 into the companion APK. No dynamic class loading. */
final class ProfileCheck {
    private ProfileCheck() {}

    static int check(String username, int signedIn, int http) {
        int issues = 0;
        if ("".equals(username)) issues |= Protocol.NO_NAME;
        if (signedIn == 0) issues |= Protocol.SIGNED_OUT;
        if (http != Protocol.ABSENT && (http < 200 || http >= 400)) issues |= Protocol.SITE_UNAVAILABLE;
        return issues;
    }
}
