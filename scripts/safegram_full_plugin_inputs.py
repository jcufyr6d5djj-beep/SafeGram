#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Проверяет снимок Full после bootstrap; не компилирует, не синхронизирует и не меняет файлы."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

SUBPATH = Path("java/com/exteragram/messenger/plugins")
REQUIRED = {"PluginsController.kt", "ui/PluginsActivity.kt"}
FILE_LIMIT = 2 * 1024 * 1024
TREE_LIMIT = 16 * 1024 * 1024
ENTRY_LIMIT = 1024


class InputError(Exception):
    pass


def must(test, reason):
    if not test:
        raise InputError(reason)


def identity(path, budget):
    mode = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    with os.fdopen(os.open(path, mode), "rb") as stream:
        info = os.fstat(stream.fileno())
        must(stat.S_ISREG(info.st_mode) and info.st_size <= min(FILE_LIMIT, budget),
             "Объект не является допустимым обычным исходным файлом.")
        data = stream.read(min(FILE_LIMIT, budget) + 1)
        must(len(data) == info.st_size, "Размер исходного файла изменился.")
        return len(data), hashlib.sha256(data).digest()


def tree(base):
    files, size, count = {}, 0, 0
    pending = [base]
    while pending:
        folder = pending.pop()
        must(stat.S_ISDIR(folder.lstat().st_mode), "Ожидался настоящий каталог исходников.")
        with os.scandir(folder) as iterator:
            for entry in iterator:
                count += 1
                must(count <= ENTRY_LIMIT, "Дерево исходников превышает лимит.")
                path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path)
                else:
                    must(entry.is_file(follow_symlinks=False), "Ссылка или специальный файл в дереве плагинов.")
                    length, digest = identity(path, TREE_LIMIT - size)
                    size += length
                    files[path.relative_to(base).as_posix()] = digest
    must(REQUIRED <= files.keys(), "В дереве отсутствует контроллер или экран плагинов.")
    return files


def verify(src):
    # These exact source roots are selected by this project's Full flavor after bootstrap.
    left = tree(src / "lite" / SUBPATH)
    right = tree(src / "full" / SUBPATH)
    changes = sorted(n for n in left.keys() | right.keys() if left.get(n) != right.get(n))
    if changes:
        # Only print conventional repository-relative paths, never untrusted terminal escapes.
        examples = [n for n in changes if re.fullmatch(r"[a-zA-Z0-9_./-]{1,180}", n)][:5]
        note = (": " + ", ".join(examples)) if examples else ""
        raise InputError(f"Full не совпадает с источником Lite ({len(changes)} файлов){note}. "
                         "Подготовьте чистую реконструкцию утверждённого коммита; APK не проверен.")
    return len(left)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="папка реконструированного Android-проекта")
    args = parser.parse_args()
    try:
        count = verify(args.checkout / "TMessagesProj/src")
    except (InputError, OSError) as error:
        print(str(error) if isinstance(error, InputError) else "Не удалось прочитать дерево исходников.",
              file=sys.stderr)
        return 1
    print(f"Full и Lite: {count} одинаковых файлов плагинов. Это сверка входов, не компиляция и не аудит кода.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
