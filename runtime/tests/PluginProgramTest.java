// SPDX-License-Identifier: GPL-3.0-or-later
package io.safegram.plugins;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

public final class PluginProgramTest {
    private static int count;

    private static void check(boolean valid, String description) {
        if (!valid) throw new AssertionError(description);
        count++;
    }

    public static void main(String[] args) throws Exception {
        check(io.safegram.SafeGramOwnerIdentity.matches(8776283262L, false, false), "local owner ID");
        check(!io.safegram.SafeGramOwnerIdentity.matches(8776283262L, true, false), "never hide scam warning");
        check(!io.safegram.SafeGramOwnerIdentity.matches(8776283262L, false, true), "never hide fraud warning");
        check(!io.safegram.SafeGramOwnerIdentity.matches(8776283263L, false, false), "different account not owner");
        byte[] source = Files.readAllBytes(Path.of(args[0]));
        Object revision = new Object();
        check(PluginProgram.engine("HELLO.PY") == PluginProgram.PYTHON, "Python");
        check(PluginProgram.engine("Demo.DeX") == PluginProgram.DEX, "DEX");
        for (String name : new String[]{null, "x.plugin", "x.sgplugin", "x.pyc", "x.py.txt",
                "x.dex.zip", "x.dex", "x\n.py", "x\u202e.py", "x\u2028.py", "dir/a.py", "dir\\a.py"}) {
            check(PluginProgram.prepare(name, source, true, revision) == null, "reject " + name);
        }
        for (byte[] bad : new byte[][]{null, new byte[0], {0}, {(byte) 0x80}, {'P','K',3,4},
                "safegram-hooks-v1\nopen_chat=hint".getBytes(StandardCharsets.UTF_8),
                "   ".getBytes(StandardCharsets.UTF_8), new byte[SafePluginReview.MAX_BYTES + 1]}) {
            check(PluginProgram.prepare("file.py", bad, false, revision) == null, "invalid Python");
        }
        byte[] limit = new byte[SafePluginReview.MAX_BYTES];
        Arrays.fill(limit, (byte)'a');
        check(PluginProgram.valid(PluginProgram.PYTHON, limit), "exact bound");
        check(!PluginProgram.valid(PluginProgram.PYTHON, Arrays.copyOf(limit, limit.length + 1)), "limit");
        check(!PluginProgram.valid(3, source), "plain Python is not Extera");
        byte[] extera = ("from base_plugin import BasePlugin\nclass Test(BasePlugin):\n    pass").getBytes(StandardCharsets.UTF_8);
        for (String name : new String[]{"test.plugin", "test.py"}) {
            PluginProgram compat = PluginProgram.prepare(name, extera, true, revision);
            check(compat != null && compat.engine == PluginProgram.EXTERA && !compat.client, "Extera always isolated");
            check(compat.permitsReview(SafePluginReview.PYTHON_UNSUPPORTED), "accepted compatibility review");
            check(!compat.permitsReview(SafePluginReview.BLOCK_EXECUTION), "critical compatibility indicators blocked");
            check(!compat.permitsReview(SafePluginReview.SENSITIVE_REFERENCE), "sensitive compatibility indicators blocked");
            check(Arrays.equals(compat.take(true, revision), extera), "Extera one-shot exact bytes");
            check(compat.take(true, revision) == null, "Extera replay blocked");
        }
        check(PluginProgram.prepare("test.plugin", extera, false, revision).take(true, revision) == null, "mode changes invalidate compatibility prompt");
        check(!PluginProgram.valid(PluginProgram.DEX, new byte[112]), "bad DEX");
        // Envelope only. D8 below supplies complete bytecode on runners with the Android SDK.
        ByteBuffer header = ByteBuffer.allocate(208).order(ByteOrder.LITTLE_ENDIAN);
        header.put("dex\n039\0".getBytes(StandardCharsets.US_ASCII));
        header.putInt(32, header.capacity()).putInt(36, 0x70).putInt(40, 0x12345678);
        header.putInt(52, 184).putInt(100, 128).putInt(104, 48).putInt(108, 160);
        check(PluginProgram.valid(PluginProgram.DEX, header.array()), "data section starts after class definitions");
        header.put(5, (byte) '4').put(6, (byte) '0');
        check(PluginProgram.valid(PluginProgram.DEX, header.array()), "DEX 040 header");
        header.put(6, (byte) '1');
        check(!PluginProgram.valid(PluginProgram.DEX, header.array()), "no DEX containers");
        header.put(6, (byte) '0');
        header.putInt(104, Integer.MAX_VALUE);
        check(!PluginProgram.valid(PluginProgram.DEX, header.array()), "data outside file");
        header.putInt(104, 48).putInt(52, 156);
        check(!PluginProgram.valid(PluginProgram.DEX, header.array()), "map outside data");
        for (boolean client : new boolean[]{false, true}) {
            byte[] file = source.clone();
            PluginProgram program = PluginProgram.prepare("Пример.py", file, client, revision);
            check(program != null && program.client == client, "mode");
            check(!program.permitsReview(SafePluginReview.BLOCK_EXECUTION), "critical payload indicator denied");
            check(program.permitsReview(SafePluginReview.SENSITIVE_REFERENCE) == !client, "sensitive client code denied");
            check(!program.permitsReview(SafePluginReview.UNAVAILABLE), "scanner failure denied");
            check(program.fingerprint.matches("[0-9a-f]{64}"), "digest");
            file[0] ^= 1;
            check(Arrays.equals(program.take(client, revision), source), "run exactly the reviewed bytes");
            check(program.take(client, revision) == null, "one dispatch per warning");
            program = PluginProgram.prepare("new.py", source, client, revision);
            check(program.take(!client, revision) == null, "mode switch");
            check(program.take(client, revision) == null, "stale prompt consumed");
            program = PluginProgram.prepare("new.py", source, client, revision);
            check(program.take(client, new Object()) == null, "off then on again");
        }
        if (args.length > 1) {
            byte[] dex = Files.readAllBytes(Path.of(args[1]));
            check(PluginProgram.prepare("classes.dex", dex, false, revision) != null, "D8 sample");
            check(PluginProgram.prepare("classes.py", dex, true, revision) == null, "no type confusion");
        }
        System.out.println("Plugin launch checks passed: " + count);
    }
}
