#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Desktop Linux smoke test with a JDK and a shared CPython installation.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python=${PYTHON:-python3}
lib=$("$python" -c 'import sysconfig; print(sysconfig.get_config_var("INSTSONAME") or sysconfig.get_config_var("LDLIBRARY"))')
libdir=$("$python" -c 'import sys; print(sys.base_prefix + "/lib")')
"$python" - "$out/app.apk" "$root" <<'PY'
import pathlib
import sys
import sysconfig
import zipfile

stdlib = pathlib.Path(sysconfig.get_path("stdlib"))
with zipfile.ZipFile(sys.argv[1], "w", compression=zipfile.ZIP_STORED) as apk:
    for mask in ("*.py", "encodings/*.py", "json/*.py", "collections/*.py", "re/*.py"):
        for p in stdlib.glob(mask):
            apk.write(p, "assets/safegram_python/" + str(p.relative_to(stdlib)))
    apk.write(pathlib.Path(sys.argv[2]) / "python/safegram_entry.py", "assets/safegram_python/safegram_entry.py")
PY
g++ -std=c++17 -fPIC -shared -Wall -Wextra -Werror -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux" \
    -DSAFEGRAM_PYTHON_LIB="\"$lib\"" "$root/jni/safegram_python.cpp" -ldl -o "$out/libsafegram_python.so"
javac -d "$out" "$root/java/io/safegram/plugins/IsolatedPython.java" "$root/tests/PythonBridgeTest.java"
LD_LIBRARY_PATH="$libdir:${LD_LIBRARY_PATH:-}" java -cp "$out" -Djava.library.path="$out" io.safegram.plugins.PythonBridgeTest "$out/app.apk"
LD_LIBRARY_PATH="$libdir:${LD_LIBRARY_PATH:-}" java -cp "$out" -Djava.library.path="$out" io.safegram.plugins.PythonBridgeTest "$out/app.apk" extera
