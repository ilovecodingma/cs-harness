# -*- coding: utf-8 -*-
"""수업 녹화 편집: marks.json 의 「Claude 구현 중」 구간만 빨리 감기(오른쪽 위 표시), 나머지는 원래 속도. 내용은 자르지 않는다.
사용: python -X utf8 tests/edit_auto.py <녹화.mp4> <marks.json> <출력.mp4> [배속=10]"""
import sys, json, subprocess, tempfile, pathlib
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
src, mk, dst = sys.argv[1:4]
SPEED = float(sys.argv[4]) if len(sys.argv) > 4 else 10.0
_h, _m, _s = subprocess.run([FF, "-i", src], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr.split("Duration: ")[1].split(",")[0].split(":")
dur = int(_h) * 3600 + int(_m) * 60 + float(_s)
# 개인 화면 보호: 녹화 전 구간이 수업 화면(흰 상단 막대 · 연회색 배경)인지 1초마다 검사, 아니면 편집·업로드 중단
import glob
from PIL import Image
chk = pathlib.Path(tempfile.mkdtemp(prefix="recchk_"))
subprocess.run([FF, "-loglevel", "error", "-i", src, "-vf", "fps=1", str(chk / "%05d.png")], check=True)
badf = []
for f in sorted(glob.glob(str(chk / "*.png"))):
    im = Image.open(f).convert("RGB")
    w, h = im.size
    top, bot = im.getpixel((w // 2, 6)), im.getpixel((w // 2, h - 6))
    near = lambda c, ref, tol: all(abs(c[i] - ref[i]) <= tol for i in range(3))
    normal = near(top, (255, 255, 255), 14) and near(bot, (238, 241, 246), 14)
    roadmap = near(top, (171, 172, 176), 14) and 380 <= sum(bot) <= 520 and bot[2] > bot[0]      # 로드맵 열림(반투명 덮개)
    if not (normal or roadmap):
        badf.append(pathlib.Path(f).stem)
if badf:
    sys.exit(f"수업 화면이 아닌 프레임 {len(badf)}개(초): {badf[:10]} — 편집 중단")
fast = sorted((max(0, a), min(dur, b)) for a, b in json.loads(pathlib.Path(mk).read_text(encoding="utf-8"))["build"] if b - a > 4)
segs, cur = [], 0.0
for a, b in fast:
    if a > cur:
        segs.append((cur, a, 1.0))
    segs.append((a, b, SPEED))
    cur = b
if cur < dur:
    segs.append((cur, dur, 1.0))
FONT = "C\\:/Windows/Fonts/malgunbd.ttf"
parts = []
for k, (a, b, s) in enumerate(segs):
    f = f"[0:v]trim={a:.3f}:{b:.3f},setpts=(PTS-STARTPTS)/{s}"
    if s > 1:
        f += (f",drawtext=fontfile='{FONT}':text='빨리 감기 ×{int(s)} · Claude 작업 중':x=w-tw-40:y=86:fontsize=28:fontcolor=white:"
              "box=1:boxcolor=0x4f6bff@0.9:boxborderw=12")
    parts.append(f + f"[v{k}]")
fc = ";".join(parts) + ";" + "".join(f"[v{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=1[v]"
tmp = pathlib.Path(tempfile.mkdtemp(prefix="edit_")) / "fc.txt"
tmp.write_text(fc, encoding="utf-8")
subprocess.run([FF, "-loglevel", "error", "-y", "-i", src, "-filter_complex_script", str(tmp), "-map", "[v]", "-r", "30",
                "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst], check=True)
out = sum((b - a) / s for a, b, s in segs)
print(f"원래 {dur:.0f}초 → 편집 {out:.0f}초 ({out / 60:.1f}분), 빨리 감기 {len(fast)}구간")
