#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Сверка двух локальных JSON: не запускает сборку и не проверяет APK или доступ к GitHub."""
import argparse
import json
import os
import re
import stat
import sys

LIMIT = 4096
COMMON = {"schema", "source_ref", "source_commit", "package_id", "certificate_sha256",
          "format", "request_id"}
POLICY = COMMON | {"expected_reviewer_id"}
RECORD = COMMON | {"reviewer_id", "requester_id", "decision"}
MATCH_ONLY = ("Метаданные совпали. Это не подтверждение одобрения или подписи APK. "
              "Независимо проверьте одобрение релиза, пакет и подпись самого APK.")


class Rejected(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Rejected(message)


def reject_number(_):
    raise Rejected("Допустимы только текстовые поля.")


def unique_fields(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "Поле JSON встречается дважды.")
        out[key] = value
    return out


def document(raw, fields):
    require(0 < len(raw) <= LIMIT, "Размер JSON вне лимита.")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                         parse_constant=reject_number, parse_int=reject_number,
                         parse_float=reject_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise Rejected("Некорректный JSON в UTF-8.") from None
    require(type(obj) is dict and set(obj) == fields, "Состав полей не соответствует схеме.")
    require(all(type(v) is str and v.isascii() and 0 < len(v) <= 255 for v in obj.values()),
            "Ожидаются ограниченные по длине текстовые значения ASCII.")
    return obj


def read_regular(path):
    # Linux CLI: no symlinks at the final component; nonblocking open rejects FIFOs without waiting.
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        fd = os.open(path, flags)
        try:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= LIMIT,
                    "Нужен непустой обычный файл в пределах лимита.")
            with os.fdopen(fd, "rb", closefd=False) as src:
                raw = src.read(LIMIT + 1)
            require(len(raw) == info.st_size, "Файл менялся во время чтения.")
            return raw
        finally:
            os.close(fd)
    except OSError:
        raise Rejected("Не удалось прочитать локальный файл метаданных.") from None


def token(pattern, value):
    return re.fullmatch(pattern, value, re.ASCII) is not None


def check_common(data):
    require(data["schema"] == "safegram-release-metadata-v1", "Неизвестная версия схемы.")
    require(data["format"] == "signed-apk", "Требуется обычный подписанный APK, не контейнер.")
    ref = data["source_ref"]
    require(token(r"refs/(?:heads|tags)/[a-zA-Z0-9_/-][a-zA-Z0-9._/-]*", ref) and
            all(part and not part.startswith(".") and not part.endswith((".", ".lock"))
                for part in ref.split("/")[2:]) and ".." not in ref,
            "Ожидается полное буквальное имя ветки или метки.")
    require(token(r"[0-9a-f]{40}", data["source_commit"]) and
            data["source_commit"] != "0" * 40, "Требуется полный неизменяемый идентификатор коммита.")
    require(token(r"[A-Za-z][0-9A-Za-z_]*(?:\.[A-Za-z][0-9A-Za-z_]*)+", data["package_id"]),
            "Некорректное имя пакета Android.")
    require(token(r"[0-9a-f]{64}", data["certificate_sha256"]) and
            data["certificate_sha256"] != "0" * 64, "Нужен SHA-256 открытого сертификата (нижний регистр).")
    require(token(r"[1-9][0-9]{0,19}:[1-9][0-9]{0,8}", data["request_id"]),
            "Нужен идентификатор запуска и попытки в формате run:attempt.")


def identity(value):
    return token(r"[1-9][0-9]{0,19}", value)


def verify(policy_raw, record_raw):
    policy = document(policy_raw, POLICY)
    record = document(record_raw, RECORD)
    for obj in (policy, record):
        check_common(obj)
    require(all(policy[k] == record[k] for k in COMMON), "Запись и утверждённая политика расходятся.")
    require(all(identity(v) for v in (policy["expected_reviewer_id"], record["reviewer_id"],
                                      record["requester_id"])), "Нужны числовые ID участников.")
    require(record["decision"] == "approved" and
            record["reviewer_id"] == policy["expected_reviewer_id"] and
            record["reviewer_id"] != record["requester_id"],
            "Нужно отдельное одобрение указанного рецензента, отличного от инициатора.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True, help="внешняя проверенная политика владельца")
    parser.add_argument("--record", required=True, help="протокол рассмотрения запроса на выпуск")
    args = parser.parse_args(argv)
    try:
        verify(read_regular(args.policy), read_regular(args.record))
    except Rejected as error:
        print(f"Отказ: {error}", file=sys.stderr)
        return 1
    print(MATCH_ONLY)
    return 0


if __name__ == "__main__":
    sys.exit(main())
