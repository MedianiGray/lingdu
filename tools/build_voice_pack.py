# -*- coding: utf-8 -*-
"""把 text_to_audio 生成的 wav 清单转成站点自带语音包。

用法：
  python tools/build_voice_pack.py tools/voice_swfinal.json docs/audio/swfinal

做三件事：
  1. 逐条下载 wav（已存在且体积正常则跳过下载）
  2. ffmpeg 转 mp3（24kHz 单声道 48kbps），写 nn.mp3
  3. 用 ffprobe 量时长，写 index.json（题号 -> 文件 + 秒数）
"""
import json
import os
import shutil
import subprocess
import sys
import urllib.request

FFMPEG = shutil.which("ffmpeg") or r"I:\ProgramFiles\ffmpeg\bin\ffmpeg.exe"
FFPROBE = shutil.which("ffprobe") or r"I:\ProgramFiles\ffmpeg\bin\ffprobe.exe"


def fetch(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 8000:
        return os.path.getsize(dst)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as f:
        f.write(r.read())
    return os.path.getsize(dst)


def to_mp3(src, dst):
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", src,
           "-ac", "1", "-ar", "24000", "-b:a", "48k", dst]
    subprocess.run(cmd, check=True)


def seconds(path):
    cmd = [FFPROBE, "-v", "error", "-show_entries", "format=duration",
           "-of", "default=nw=1:nk=1", path]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
    try:
        return round(float(out), 2)
    except ValueError:
        return 0.0


def main():
    src_json, out_dir = sys.argv[1], sys.argv[2]
    meta = json.load(open(src_json, encoding="utf-8"))
    raw_dir = os.path.join(out_dir, "_wav")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    items = []
    total = 0
    for it in meta["items"]:
        no = int(it["no"])
        wav = os.path.join(raw_dir, "%02d.wav" % no)
        mp3 = os.path.join(out_dir, "%02d.mp3" % no)
        fetch(it["url"], wav)
        to_mp3(wav, mp3)
        sec = seconds(mp3)
        size = os.path.getsize(mp3)
        total += size
        items.append({"no": no, "file": "%02d.mp3" % no, "sec": sec, "bytes": size})
        print("  %02d  %5.1fs  %6.0f KB" % (no, sec, size / 1024))
    index = {
        "schema": "tkc.voice/1",
        "set": meta["set"],
        "name": meta["name"],
        "voice": meta.get("voice", ""),
        "built": meta.get("built", ""),
        "count": len(items),
        "seconds": round(sum(i["sec"] for i in items), 1),
        "items": items,
    }
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print("pack: %d 条 / %.1f 分钟 / %.1f MB" % (len(items), index["seconds"] / 60, total / 1048576))


if __name__ == "__main__":
    main()
