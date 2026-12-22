# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import wave

import safegram_normal_media as m


class ContractTest(unittest.TestCase):
    @staticmethod
    def clip_info():
        return {"streams": [
            {"codec_type": "video", "codec_name": "h264", "width": m.WIDTH, "height": m.HEIGHT},
            {"codec_type": "audio", "codec_name": "aac", "channels": 1, "sample_rate": "48000"}],
            "format": {"duration": "2.0"}}

    def test_expected_layout(self):
        m.stream_contract(self.clip_info(), "clip.mp4")

    def test_wrong_layout_does_not_pass(self):
        for field, new in (("width", 64), ("height", 96), ("codec_name", "hevc")):
            info = self.clip_info()
            info["streams"][0][field] = new
            with self.subTest(field=field), self.assertRaises(m.CheckFailed):
                m.stream_contract(info, "clip.mp4")
        for new in ("12", "0", "nan"):
            info = self.clip_info()
            info["format"]["duration"] = new
            with self.subTest(duration=new), self.assertRaises(m.CheckFailed):
                m.stream_contract(info, "clip.mp4")
        info = self.clip_info()
        info["streams"].append(info["streams"][1])
        with self.assertRaises(m.CheckFailed):
            m.stream_contract(info, "clip.mp4")

    def test_audio_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.wav"
            m.audio_source(path)
            with wave.open(str(path), "rb") as wav:
                self.assertEqual(wav.getnframes(), m.RATE * m.DURATION)
                pcm = wav.readframes(wav.getnframes())
            m.check_audio(pcm)
            mid = m.RATE * 2
            for altered in (pcm[:mid], bytes(len(pcm)), pcm[mid:] + pcm[:mid]):
                with self.assertRaises(m.CheckFailed):
                    m.check_audio(altered)

    def test_frame_markers(self):
        self.assertEqual(len(m.video_frame(0)), m.WIDTH * m.HEIGHT * 3 // 2)
        self.assertLess(m.video_frame(2)[0], m.video_frame(12)[0])
        self.assertNotEqual(m.video_frame(1), m.video_frame(3))

    def test_generated_files_host_decode_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            keep = Path(tmp) / "ordinary-media"
            result = m.process(keep)
            self.assertEqual(result["scope"], "host-fixtures-only")
            self.assertEqual(set(result["sha256"]), set(m.FILENAMES))
            self.assertEqual(json.loads((keep / "fixture-report.json").read_text()), result)
            for name, digest in result["sha256"].items():
                self.assertEqual(hashlib.sha256((keep / name).read_bytes()).hexdigest(), digest)
            with self.assertRaises(FileExistsError):
                m.process(keep)
            self.assertEqual(json.loads((keep / "fixture-report.json").read_text()), result)


if __name__ == "__main__":
    unittest.main()
