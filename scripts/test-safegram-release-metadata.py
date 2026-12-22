# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

import safegram_release_metadata as m


def fixtures():
    common = dict(schema="safegram-release-metadata-v1", source_ref="refs/tags/lab/v1.2",
                  source_commit="1a" * 20, package_id="example.invalid", certificate_sha256="ab" * 32,
                  format="signed-apk", request_id="1000:1")
    return (dict(common, expected_reviewer_id="1001"),
            dict(common, requester_id="1002", reviewer_id="1001", decision="approved"))


def enc(data):
    return json.dumps(data).encode("utf-8")


class MetadataTest(unittest.TestCase):
    def test_example(self):
        m.verify(*map(enc, fixtures()))

    def test_common_bindings(self):
        p, r = fixtures()
        for field, value in dict(source_ref="refs/heads/other", source_commit="b" * 40,
                                 package_id="example.alternate", certificate_sha256="cc" * 32,
                                 request_id="1000:2").items():
            with self.subTest(field=field), self.assertRaises(m.Rejected):
                m.verify(enc(p), enc(dict(r, **{field: value})))

    def test_format_and_identity(self):
        p, r = fixtures()
        for field, values in {
            "source_ref": ["HEAD", "refs/pull/1", "refs/tags/x.lock", "refs/heads/x..y",
                           "refs/tags/a//b", "refs/tags/x*", "refs/heads/.foo", "refs/heads/trailing/"],
            "source_commit": ["0123", "a" * 39, "A" * 40, "0" * 40],
            "package_id": ["example", "ex amp.foo", "example.1x"],
            "certificate_sha256": ["0" * 64, "A" * 64, "aa:bb"],
            "format": ["unsigned-apk", "cms", "apk.zip"],
            "schema": ["safegram-release-metadata-v2"],
            "request_id": ["1000", "1000:01", "1000:0", "1000:١"],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(m.Rejected):
                    m.verify(enc(dict(p, **{field: value})), enc(dict(r, **{field: value})))

    def test_independent_reviewer(self):
        p, r = fixtures()
        for overrides in (dict(requester_id="1001"), dict(reviewer_id="1003"), dict(requester_id="01001"),
                          dict(reviewer_id="0"), dict(decision="waiting"), dict(reviewer_id=1001)):
            with self.subTest(change=overrides), self.assertRaises(m.Rejected):
                m.verify(enc(p), enc(dict(r, **overrides)))
        with self.assertRaises(m.Rejected):
            m.verify(enc(dict(p, expected_reviewer_id="1004")), enc(r))

    def test_no_unknown_missing_or_structured_fields(self):
        p, r = fixtures()
        for candidate in (dict(r, extra="anything"), {k: v for k, v in r.items() if k != "decision"},
                          dict(r, decision=None), dict(r, decision=False),
                          dict(r, decision=[]), dict(r, reviewer_id={"github": "1001"})):
            with self.subTest(fields=list(candidate)), self.assertRaises(m.Rejected):
                m.verify(enc(p), enc(candidate))

    def test_malformed_inputs(self):
        p, r = fixtures()
        good = enc(r)
        for raw in (b"", b"\xff", b"\xef\xbb\xbf" + good, good + b"{}", b"["*1500 + b"]"*1500,
                    good.replace(b'"approved"', b'NaN'), good.replace(b'"approved"', b'Infinity'),
                    good.replace(b'"approved"', b'"approved", "decision": "approved"'),
                    good + b" " * (m.LIMIT - len(good) + 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(m.Rejected):
                m.verify(enc(p), raw)

    def test_bounded_regular_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            data = base / "metadata.json"
            data.write_bytes(b"x" * m.LIMIT)
            self.assertEqual(m.read_regular(data), b"x" * m.LIMIT)
            link = base / "link"
            link.symlink_to(data)
            fifo = base / "fifo"
            os.mkfifo(fifo)
            for path in (base, link, fifo, base / "missing"):
                with self.subTest(path=path.name), self.assertRaises(m.Rejected):
                    m.read_regular(path)
            for bad in (b"", b"x" * (m.LIMIT + 1)):
                data.write_bytes(bad)
                with self.assertRaises(m.Rejected):
                    m.read_regular(data)

    def test_cli_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            p, r = fixtures()
            policy, record = base / "policy", base / "record"
            policy.write_bytes(enc(p))
            args = ["--policy", str(policy), "--record", str(record)]
            for value, code in (("approved", 0), ("private-input-never-log", 1)):
                record.write_bytes(enc(dict(r, decision=value)))
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
                    self.assertEqual(m.main(args), code)
                self.assertNotIn(value, buffer.getvalue())
                if code == 0:
                    self.assertIn("не подтверждение", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
