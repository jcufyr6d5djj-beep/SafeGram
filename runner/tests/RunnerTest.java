// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.runner;

/** Emit synthetic test vectors for the Python parity check. No Android dependency. */
public final class RunnerTest {
    private static void require(boolean value) {
        if (!value) throw new AssertionError();
    }

    public static void main(String[] args) {
        require(Protocol.validInput(Protocol.DIAGNOSTICS, null, -1, -1));
        require(!Protocol.validInput(Protocol.DIAGNOSTICS, "example", -1, -1));
        require(!Protocol.validInput(Protocol.DIAGNOSTICS, null, 0, -1));
        require(!Protocol.validInput(Protocol.DIAGNOSTICS, null, -1, 200));
        require(!Protocol.validDiagnostics(-1) && !Protocol.validDiagnostics(4));
        require(Protocol.validDiagnostics(3));
        require(Diagnostics.run(ProfileCheck::check, ProfileCheck::check) == 3);
        require(Diagnostics.run((n, s, h) -> { throw new LinkageError(); }, ProfileCheck::check) == Protocol.DEX_OK);
        require(Diagnostics.run(ProfileCheck::check, (n, s, h) -> 0) == Protocol.PYTHON_OK);
        require(!Protocol.validInput(77, null, -1, -1));
        require(!Protocol.validInput(Protocol.DEX, "bad\nname", 0, 200));
        require(!Protocol.validInput(Protocol.PYTHON, "x".repeat(65), 1, 200));
        require(!Protocol.validInput(Protocol.DEX, null, 2, 200));
        for (int invalid : new int[]{-2, 1, 99, 600}) {
            require(!Protocol.validInput(Protocol.PYTHON, null, 1, invalid));
        }
        require(!Protocol.validResult(Protocol.FAILED, "", 0, 0));
        require(!Protocol.validResult(8, "", 0, 0));
        require(!Protocol.validResult(Protocol.NO_NAME, null, 0, 0));
        require(!Protocol.validResult(Protocol.SIGNED_OUT, "", -1, 0));
        require(!Protocol.validResult(Protocol.SITE_UNAVAILABLE, "", 0, -1));
        for (String name : new String[]{null, "", "Test_01"}) {
            for (int login : new int[]{-1, 0, 1}) {
                for (int http : new int[]{-1, 0, 100, 199, 200, 204, 301, 399, 400, 500, 599}) {
                    require(Protocol.validInput(Protocol.DEX, name, login, http));
                    require(Protocol.validInput(Protocol.PYTHON, name, login, http));
                    int result = ProfileCheck.check(name, login, http);
                    require(Protocol.validResult(result, name, login, http));
                    System.out.println(name + "," + login + "," + http + "," + result);
                }
            }
        }
    }
}
