# SafeGram plugin capabilities

The stable channel is pinned to the publisher-provided Telegram channel ID 5694189200 and the handle @SafeGramPlugin. Direct delivery and a valid data-only schema are both required for the verification badge. This is a source/format badge, not a claim that an executable is malware-free. The channel has no privileged permissions.

## Shipping interface

| Action | Allowed values |
| --- | --- |
| Change outline | Glare / solid |
| Change header blur | Fade / progressive |
| Change message menu appearance | Glass / flat |
| Align title | Center / start |
| Change section corners | Rounded / compact |
| Message bubble tails (v3) | Show / hide |
| Edited marker (v3) | Icon / text |
| Reply colors (v3) | On / off |
| Decorative reply emoji (v3) | On / off |
| Reply background (v3) | On / off |

The app presents exactly these changes before applying. It stores only a small validated settings value, not an installed script. Two app-owned hooks display a hint when the plugin settings or appearance screen is built. They receive only the active preset value and a fixed view enum; they do not invoke scripts or hand plugins raw UI objects. Future actions need independent permission and review; there is no promise of 2,000 actions or exteraGram compatibility. Separately, the [screen-hint preset](../README-PLUGINS.md) can enable six host-owned hints. The user confirms the preset, can toggle each enabled event, and can remove the preset. The app dispatches no subscriber callbacks and passes no message or profile data.

## Review and download are separate

A file can be kept as a download without being installed. For a Telegram attachment, the original chat's **Save to Downloads** action is available only where Telegram allows it. A file picked from Android Files remains in its original location.

Static review reports detected indicators, not proven intent or a list of real permissions requested by opaque code. An inconclusive review never unlocks Python or DEX execution. There are no grants for Telegram sessions, automatic deletion or arbitrary server access.

## Executable-code trial, not a release feature

The optional `-PsafegramDexTrial=true` debug trial (Android 10+) accepts one raw DEX with a bounded envelope in a fresh, non-exported isolated Android service. Its only entry point is `public static int safegram.plugin.Entry.proposeStyle()`. The app hands over only the prepared DEX bytes, no context objects, chat data, file descriptors or credentials. An optional valid-style number returned by the process is displayed as a trial result and is never applied. No legacy method interception, recurring/background execution, APK installation, or persistence of executable code. This trial is debug-only, off by default, and not enabled in the distributed Preview. It has not been tested on a physical Android device. Do not enable it for a real Telegram profile before isolation, lifecycle and display tests on the target Android versions.

Python is not yet supported. Returning the inherited Python/JVM bridge would give old plugins the client's authority. The goal for Python is a separately packaged runner, a restricted typed message protocol, fresh isolated processes, strict CPU/time/memory limits, explicit consent, and no client-side Telegram API object. A scanner is not an alternative to isolation.

The inventory reports recognizable raw DEX, ZIP/APK, ELF and Java class signatures, as well as unapproved or unreadable files, without running or unpacking files. It cannot rule out hidden or encrypted code or determine whether any previous installation was compromised.
