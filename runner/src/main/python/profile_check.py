# SPDX-License-Identifier: GPL-3.0-or-later
"""Return only the issue flags defined by Protocol.java."""


def check(username, signed_in, http):
    issues = 0
    if username == "":
        issues |= 1
    if signed_in == 0:
        issues |= 2
    if http != -1 and not 200 <= http < 400:
        issues |= 4
    return issues
