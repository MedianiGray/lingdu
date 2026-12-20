# -*- coding: utf-8 -*-
"""把「整块朗读」的 wav 清单转成站点自带语音包（块模式）。

用法：python tools/build_voice_blocks.py tools/voice_basesw.json docs/audio/basesw

输出 index.json：
  { schema:"tkc.voice/1", mode:"blocks", set, name, voice, built,
    count(块数), questions(题目数), seconds, blocks:[{group,from,to,file,sec,bytes}] }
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
    with urllib.request.urlopen(req, timeout=180) as r, open(dst, "wb") as f:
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
    blocks, total, nq = [], 0, 0
    for b in meta["blocks"]:
        g = int(b["group"])
        wav = os.path.join(raw_dir, "%02d.wav" % g)
        mp3 = os.path.join(out_dir, "b%02d.mp3" % g)
        fetch(b["url"], wav)
        to_mp3(wav, mp3)
        sec = seconds(mp3)
        size = os.path.getsize(mp3)
        total += size
        nq += int(b["to"]) - int(b["from"]) + 1
        blocks.append({"group": g, "from": int(b["from"]), "to": int(b["to"]),
                       "file": "b%02d.mp3" % g, "sec": sec, "bytes": size})
        print("  b%02d  %3d-%-3d  %5.1fs  %6.0f KB" % (g, b["from"], b["to"], sec, size / 1024))
    index = {
        "schema": "tkc.voice/1",
        "mode": "blocks",
        "set": meta["set"],
        "name": meta["name"],
        "voice": meta.get("voice", ""),
        "built": meta.get("built", ""),
        "count": len(blocks),
        "questions": nq,
        "seconds": round(sum(i["sec"] for i in blocks), 1),
        "blocks": blocks,
    }
    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print("pack: %d 块 / %d 题 / %.1f 分钟 / %.1f MB" %
          (len(blocks), nq, index["seconds"] / 60, total / 1048576))


if __name__ == "__main__":
    main()
