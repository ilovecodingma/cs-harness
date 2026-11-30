# -*- coding: utf-8 -*-
"""교육 시연 샘플 녹화: 빈 workspace 에서 실제 Claude 가 서비스를 처음부터 개발하는 모습을 실제 Studio 창과 함께 녹화한다.
- 기존 workspace 는 잠시 .harness/stash_workspace 로 옮겼다가 끝나면 되돌린다(만든 결과는 .harness/runs/<이름>/workspace 에 남김).
- 소재 폴더(영상 등)는 workspace 에 미리 넣어 둔다(코드는 없음).
- 녹화 시작 시각을 남겨 편집(tests/edit_video.py)이 이벤트 시각과 맞출 수 있게 한다.
사용: python -X utf8 tests/record_sample.py <출력폴더> <기록이름> <소재폴더> <지시문 파일> [저자 질문]"""
import json, os, sys, time, shutil, subprocess, pathlib, tempfile, threading, urllib.request
import imageio_ffmpeg

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"
STASH = ROOT / ".harness" / "stash_workspace"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="cs_rec_"))
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
NAME, ASSETS = sys.argv[2], pathlib.Path(sys.argv[3])
PROMPT = pathlib.Path(sys.argv[4]).read_text(encoding="utf-8")
PROMPT = " ".join(l.strip() for l in PROMPT.splitlines() if l.strip())   # Windows cmd 는 인자 안 줄바꿈에서 끊는다 → 한 줄로
QUESTION = sys.argv[5] if len(sys.argv) > 5 else ""
ENV = {k: v for k, v in os.environ.items() if k not in ("CS_STUDIO_PORT", "CS_AUTO_ACK")}
ENV.update(CS_HARNESS_RUN=str(RUN), PYTHONIOENCODING="utf-8", CS_STUDIO_PIN="1", CS_STEP_MODE="1")
LIMIT = 2700


def http(base, path, body=None):
    r = urllib.request.Request(base + path, data=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"),
                               headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=5).read().decode("utf-8"))


def stash():
    if STASH.exists():
        sys.exit(f"이전 보관본이 남아 있습니다(먼저 확인): {STASH}")
    STASH.mkdir(parents=True)
    for p in WS.iterdir():
        if p.name != ".gitkeep":
            shutil.move(str(p), STASH / p.name)
    for p in ASSETS.iterdir():
        (shutil.copytree if p.is_dir() else shutil.copy)(p, WS / p.name)


def unstash(dst):
    (dst / "workspace").mkdir(parents=True, exist_ok=True)
    for p in list(WS.iterdir()):
        if p.name != ".gitkeep":
            shutil.move(str(p), dst / "workspace" / p.name)
    for p in STASH.iterdir():
        shutil.move(str(p), WS / p.name)
    STASH.rmdir()


def asker(base, stop):
    """저자 질문(실제 사람 질문)을 두 번째 목적이 시작된 뒤 한 번 보낸다 → 과외 모드."""
    while not stop.is_set():
        try:
            c = http(base, "/context")
            if c.get("goal") and c["goal"]["id"] != "G1" and len(c.get("history", [])) >= 1:
                time.sleep(20)
                http(base, "/ask", {"text": QUESTION})
                print("저자 질문 보냄:", QUESTION)
                return
        except Exception:
            pass
        stop.wait(3)


def main():
    stash()
    app = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "studio" / "app.py"), "--x", "1922", "--y", "0", "--w", "1916", "--h", "1040"],
                           env=ENV, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rec, stop = None, threading.Event()
    dst = ROOT / ".harness" / "runs" / NAME
    try:
        for _ in range(100):
            if (RUN / "port.txt").exists():
                break
            time.sleep(0.2)
        base = "http://127.0.0.1:" + (RUN / "port.txt").read_text().strip()
        for _ in range(60):
            if http(base, "/state").get("viewers", 0) > 0:
                break
            time.sleep(0.5)
        http(base, "/step", {"step": "01", "title": "첫 기능"})
        video = OUT / f"{NAME}.mp4"
        rec = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "gdigrab", "-framerate", "15", "-offset_x", "1920", "-offset_y", "0",
                                "-video_size", "1920x1080", "-draw_mouse", "0", "-i", "desktop", "-c:v", "libx264", "-preset", "ultrafast",
                                "-crf", "20", "-pix_fmt", "yuv420p", str(video)],
                               stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=open(OUT / f"{NAME}_ffmpeg.log", "w"))
        (OUT / f"{NAME}_t0.txt").write_text(str(time.time() + 0.4))
        time.sleep(3)
        if QUESTION:
            threading.Thread(target=asker, args=(base, stop), daemon=True).start()
        cmd = ["claude", "-p", PROMPT, "--permission-mode", "acceptEdits", "--allowedTools", "Write", "Edit", "Bash(python:*)", "--max-turns", "150"]
        t0 = time.time()
        proc = subprocess.Popen(cmd, cwd=ROOT, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", shell=(os.name == "nt"))
        while proc.poll() is None and time.time() - t0 < LIMIT:
            time.sleep(2)
        if proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
            print("시간 초과로 중단")
        out = proc.stdout.read()
        dev = time.time() - t0
        time.sleep(15)
        rec.stdin.write(b"q"); rec.stdin.flush(); rec.wait(60); rec = None
        evs = http(base, "/events")
        kinds = {}
        for e in evs:
            kinds[e["type"]] = kinds.get(e["type"], 0) + 1
        print("=== Claude ===\n" + out.strip()[-3000:])
        print("\n=== 이벤트 ===", kinds)
        print("\n=== 문맥 ===", json.dumps(http(base, "/context"), ensure_ascii=False)[:4000])
        print(f"\n개발 {dev:.0f}초 · 영상 {video}")
    finally:
        stop.set()
        if rec:
            try:
                rec.stdin.write(b"q"); rec.stdin.flush(); rec.wait(30)
            except Exception:
                rec.kill()
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "run.py"), "stop"], env=ENV, cwd=ROOT, capture_output=True)
        app.terminate()
        time.sleep(1)
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(RUN, dst)
        unstash(dst)
        print("기록", dst)


if __name__ == "__main__":
    main()
