# -*- coding: utf-8 -*-
"""녹화본 편집: (1) Studio 가 다른 창에 가려진 장면은 빼고(개인 화면 보호), (2) 화면에 아무 변화가 없는 기다림(Claude 가 생각하는 시간)은
빨리 감기(오른쪽 위에 '빨리 감기 ×N' 표시)로 줄인다. 기능·흐름이 재생되는 구간은 원래 속도. 내용은 자르거나 바꾸지 않는다.
사용: python -X utf8 tests/edit_video.py <녹화.mp4> <녹화_t0.txt> <events.jsonl> <출력.mp4> [배속=8]"""
import sys, json, subprocess, tempfile, pathlib, glob
import imageio_ffmpeg
from PIL import Image

FF = imageio_ffmpeg.get_ffmpeg_exe()
src, t0f, evf, dst = sys.argv[1:5]
SPEED = float(sys.argv[5]) if len(sys.argv) > 5 else 8.0
FPS = 15
t0 = float(open(t0f).read())

# 1) 프레임마다 가려졌는지
tmp = pathlib.Path(tempfile.mkdtemp(prefix="edit_"))
subprocess.run([FF, "-loglevel", "error", "-i", src, "-vf", "scale=192:108", str(tmp / "%06d.png")], check=True)
fs = sorted(glob.glob(str(tmp / "*.png")))
N = len(fs)


def covered(p):
    im = Image.open(p).convert("RGB")
    px = [im.getpixel((x, 2)) for x in range(0, 192, 8)]
    return sum(sum(c) for c in px) / len(px) / 3 > 45 or sum(abs(c[0] - c[2]) for c in px) / len(px) > 25


bad = [covered(p) for p in fs]
cut = bad[:]
for i, b in enumerate(bad):
    if b:
        for k in range(max(0, i - FPS // 2), min(N, i + FPS // 2 + 1)):
            cut[k] = True

# 2) 화면이 일하는 구간(실제 이벤트 시각 기준)
act = [False] * N


def mark(a, b):
    for k in range(max(0, int(a * FPS)), min(N, int(b * FPS) + 1)):
        act[k] = True


evs = [json.loads(l) for l in open(evf, encoding="utf-8") if l.strip()]
present = {}
for e in evs:
    t = e["ts"] - t0
    ty = e["type"]
    if ty in ("FOCUS", "WAITING"):
        continue
    if ty == "PRESENT":
        present[e["id"]] = t
        mark(t - 0.5, t + 3)
    elif ty in ("CREATE_FILE", "WRITE_CODE", "MODIFY_CODE", "RUN_COMMAND") and e["data"].get("present") in present:
        mark(present[e["data"]["present"]], t + 2)
    elif ty in ("TRACE_END", "PAGE_LOAD"):
        mark(t - 1, t + 14)
    elif ty in ("EXPLAIN", "CONTEXT", "QUESTION", "ARCH"):
        mark(t - 0.5, t + 5)
    elif ty in ("APP_URL", "VALIDATE", "COMMAND_OUTPUT", "ERROR", "POKE"):
        mark(t - 0.5, t + 3)
mark(0, 4)
mark(N / FPS - 6, N / FPS)

# 3) 구간 만들기: 가려짐 → 버림, 기다림(3초 이상) → 빨리 감기, 나머지 원래 속도
segs, i = [], 0
while i < N:
    if cut[i]:
        i += 1
        continue
    j = i
    kind = act[i]
    while j < N and not cut[j] and act[j] == kind:
        j += 1
    sp = 1.0 if kind or (j - i) < 3 * FPS else SPEED
    if (j - i) >= FPS // 2:
        segs.append((i / FPS, j / FPS, sp))
    i = j
total_in = sum(b - a for a, b, _ in segs)
total_out = sum((b - a) / s for a, b, s in segs)
print(f"녹화 {N / FPS:.0f}초 · 가려진 프레임 {sum(bad)} · 남긴 구간 {len(segs)}개 · 원래 {total_in:.0f}초 → 편집 {total_out:.0f}초 ({total_out / 60:.1f}분)")

FONT = "C\\:/Windows/Fonts/malgunbd.ttf"
parts = []
for k, (a, b, s) in enumerate(segs):
    f = f"[0:v]trim={a:.3f}:{b:.3f},setpts=(PTS-STARTPTS)/{s}"
    if s > 1:
        f += (f",drawtext=fontfile='{FONT}':text='빨리 감기 ×{int(s)}':x=w-tw-40:y=78:fontsize=30:fontcolor=white:"
              "box=1:boxcolor=0x2563d6@0.85:boxborderw=12")
    parts.append(f + f"[v{k}]")
fc = ";".join(parts) + ";" + "".join(f"[v{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=1[v]"
script = tmp / "fc.txt"
script.write_text(fc, encoding="utf-8")
subprocess.run([FF, "-loglevel", "error", "-y", "-i", src, "-filter_complex_script", str(script), "-map", "[v]", "-r", "30",
                "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", dst], check=True)
# 4) 결과 재검사: 가려진 프레임이 남았는지
chk = pathlib.Path(tempfile.mkdtemp(prefix="editchk_"))
subprocess.run([FF, "-loglevel", "error", "-i", dst, "-vf", "fps=5,scale=192:108", str(chk / "%06d.png")], check=True)
left = sum(covered(p) for p in sorted(glob.glob(str(chk / "*.png"))))
print("결과", dst, "· 남은 가려진 프레임(초당 5장 검사)", left)
