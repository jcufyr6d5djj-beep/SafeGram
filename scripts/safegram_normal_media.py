#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Создать обычные синтетические медиа в новой папке; проверить их только на хосте, без Android."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

RATE, WIDTH, HEIGHT, FPS = 48000, 96, 64, 10
DURATION = 2
FILENAMES = ("tone.wav", "voice.ogg", "clip.mp4")


class CheckFailed(Exception):
    pass


def require(result, message):
    if not result:
        raise CheckFailed(message)


def audio_source(path):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for frequency in (440, 660):
            frames = bytearray()
            for n in range(RATE):
                frames += struct.pack("<h", round(8192 * math.sin(2 * math.pi * frequency * n / RATE)))
            wav.writeframes(frames)


def video_frame(index):
    # Контрастный квадрат перемещается вправо; вторая секунда заметно светлее первой.
    base = 48 if index < FPS else 180
    bright = 225
    y = bytearray([base]) * (WIDTH * HEIGHT)
    left = (index * 4) % (WIDTH - 16)
    for row in range(24, 40):
        y[row * WIDTH + left:row * WIDTH + left + 16] = bytes([bright]) * 16
    return bytes(y) + bytes([128]) * (WIDTH * HEIGHT // 2)


def run(args, directory):
    try:
        result = subprocess.run(args, cwd=directory, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CheckFailed("Не удалось завершить локальный запуск FFmpeg/ffprobe.") from exc
    require(result.returncode == 0, "Локальный инструмент не выполнил операцию; проверьте доступность кодеков.")
    return result.stdout


def tools():
    found = [shutil.which(x) for x in ("ffmpeg", "ffprobe")]
    require(all(found), "Нужны локальные ffmpeg и ffprobe, с libx264, AAC, WAV и libopus.")
    return tuple(found)


def generate(directory, ffmpeg):
    audio_source(directory / "tone.wav")
    source = directory / "source.yuv"
    try:
        with source.open("xb") as out:
            for i in range(FPS * DURATION):
                out.write(video_frame(i))
        ff = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-n"]
        run(ff + ["-f", "wav", "-i", "tone.wav", "-map", "0:a:0", "-map_metadata", "-1",
                  "-c:a", "libopus", "-b:a", "24k", "-ac", "1", "-f", "ogg", "voice.ogg"], directory)
        run(ff + ["-f", "rawvideo", "-pixel_format", "yuv420p", "-video_size", f"{WIDTH}x{HEIGHT}",
                  "-framerate", str(FPS), "-i", "source.yuv", "-f", "wav", "-i", "tone.wav",
                  "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1", "-c:v", "libx264",
                  "-g", str(FPS), "-pix_fmt", "yuv420p", "-c:a", "aac", "-ac", "1",
                  "-movflags", "+faststart", "-shortest", "-f", "mp4", "clip.mp4"], directory)
    finally:
        source.unlink(missing_ok=True)


def metadata(directory, name, ffprobe):
    return json.loads(run([ffprobe, "-v", "error", "-protocol_whitelist", "file",
                           "-show_entries", "stream=codec_type,codec_name,width,height,channels,sample_rate:"
                           "format=duration", "-of", "json", name], directory))


def stream_contract(info, name):
    streams = info["streams"]
    expected_audio = {"tone.wav": "pcm_s16le", "voice.ogg": "opus", "clip.mp4": "aac"}[name]
    expected_count = 2 if name == "clip.mp4" else 1
    require(len(streams) == expected_count, "Неверное количество потоков.")
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    require(len(audio) == 1 and audio[0].get("codec_name") == expected_audio and
            audio[0].get("channels") == 1 and audio[0].get("sample_rate") == str(RATE),
            "Неверный формат аудио.")
    if name == "clip.mp4":
        videos = [s for s in streams if s.get("codec_type") == "video"]
        require(len(videos) == 1 and videos[0].get("codec_name") == "h264" and
                (videos[0].get("width"), videos[0].get("height")) == (WIDTH, HEIGHT),
                "Неверный формат видео.")
    require(1.9 <= float(info["format"]["duration"]) <= 2.1, "Неверная длительность.")


def check_audio(pcm):
    require(len(pcm) % 2 == 0 and RATE * 2 * 1.9 <= len(pcm) <= RATE * 2 * 2.1,
            "Декодировано неверное число аудиосэмплов.")
    for seconds, hz in ((0.25, 440), (1.25, 660)):
        start = round(seconds * RATE) * 2
        # 250 мс между перепадами: выдерживает обычную задержку кодека и малые отклонения.
        block = [s[0] for s in struct.iter_unpack("<h", pcm[start:start + RATE // 4 * 2])]
        rising = sum(a < 0 <= b for a, b in zip(block, block[1:]))
        rms = math.sqrt(sum(v*v for v in block) / len(block))
        require(abs(rising * 4 - hz) <= 16 and 2500 <= rms <= 11000,
                "Не подтверждены ожидаемые частота и громкость.")


def check_clip_frames(directory, ffmpeg):
    for seek, low, high in (("0.3", 20, 75), ("1.3", 150, 215)):
        luma = run([ffmpeg, "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-ss", seek,
                    "-i", "clip.mp4", "-map", "0:v:0", "-frames:v", "1", "-pix_fmt", "gray",
                    "-f", "rawvideo", "-threads", "1", "pipe:1"], directory)
        require(len(luma) == WIDTH * HEIGHT and low <= sum(luma) / len(luma) <= high,
                "Кадр после перемотки не соответствует контрольному фрагменту.")


def process(keep=None):
    ffmpeg, ffprobe = tools()
    with tempfile.TemporaryDirectory(prefix="safegram-normal-") as temp:
        folder = Path(temp)
        generate(folder, ffmpeg)
        for name in FILENAMES:
            stream_contract(metadata(folder, name, ffprobe), name)
            pcm = run([ffmpeg, "-nostdin", "-v", "error", "-protocol_whitelist", "file",
                       "-i", name, "-map", "0:a:0", "-f", "s16le", "-acodec", "pcm_s16le",
                       "-ac", "1", "-ar", str(RATE), "pipe:1"], folder)
            check_audio(pcm)
        check_clip_frames(folder, ffmpeg)
        result = {"scope": "host-fixtures-only", "ffmpeg": run([ffmpeg, "-version"], folder)
                  .splitlines()[0].decode("utf-8"), "sha256": {
                      name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in FILENAMES}}
        if keep is not None:
            # Только новая папка, без перезаписи пользовательских файлов.
            keep.mkdir()
            for name in FILENAMES:
                shutil.copyfile(folder / name, keep / name)
            (keep / "fixture-report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="новая папка для трёх образцов и их отчёта")
    args = parser.parse_args()
    try:
        result = process(args.keep)
    except (CheckFailed, OSError, ValueError, KeyError) as error:
        print(f"Ошибка проверки: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
