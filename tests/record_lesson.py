# -*- coding: utf-8 -*-
"""수업 모드 녹화: 하네스가 수업 계획(docs/lessons/<이름>.json)을 장면 순서대로 진행하고, 학습자(사람)가 직접 고르고 눌러 본다.
앱은 단계별로 미리 준비된 버전(소재 폴더의 stages/)을 쓰고, Claude 는 학생 질문에 답하는 선생님으로만 함께 돈다.
사용: python -X utf8 tests/record_lesson.py <출력폴더> <기록이름> <소재폴더> [수업이름=01_workout] [--no-record]"""
import json, os, sys, time, shutil, subprocess, pathlib, tempfile, urllib.request
import imageio_ffmpeg

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"
STASH = ROOT / ".harness" / "stash_workspace"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="cs_lesson_"))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
NOREC = "--no-record" in sys.argv
OUT = pathlib.Path(args[0]); OUT.mkdir(parents=True, exist_ok=True)
NAME, ASSETS = args[1], pathlib.Path(args[2])
LESSON = args[3] if len(args) > 3 else "01_workout"
ENV = {k: v for k, v in os.environ.items() if k not in ("CS_STUDIO_PORT", "CS_AUTO_ACK")}
ENV.update(CS_HARNESS_RUN=str(RUN), PYTHONIOENCODING="utf-8", CS_STUDIO_PIN="1", CS_LESSON=LESSON, CS_OPEN_BROWSER="0")
LIMIT = 2400
TUTOR = ("너는 CS Studio 수업에서 학생 질문에 답하는 선생님이다. 수업 진행은 하네스가 한다. 너는 질문에만 답한다. "
         "반복: `python harness/ctx.py listen` 을 실행한다. 「질문 없음」이면 다시 listen. 「수업 끝」이면 바로 끝낸다. "
         "질문이 오면 docs/lessons/" + LESSON + ".json 의 지금 장면과 workspace/stages 의 실제 파일을 확인하고, "
         "`python harness/say.py \"답\"` 으로 두 문장 이내로 답한다. 업계 표준 용어(이벤트, 이벤트 리스너, 상태, DOM, 렌더링, timeupdate, localStorage 등)를 쓰고, "
         "코드·함수 이름은 묻지 않는 한 말하지 않는다. 답한 뒤 다시 listen. 다른 파일은 고치지 마.")


def http(base, path, body=None):
    r = urllib.request.Request(base + path, data=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"),
                               headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=5).read().decode("utf-8"))


def main():
    if STASH.exists():
        sys.exit(f"이전 보관본이 남아 있습니다(먼저 확인): {STASH}")
    STASH.mkdir(parents=True)
    for p in WS.iterdir():
        if p.name != ".gitkeep":
            shutil.move(str(p), STASH / p.name)
    for p in ASSETS.iterdir():
        (shutil.copytree if p.is_dir() else shutil.copy)(p, WS / p.name)
    app = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "studio" / "app.py"), "--x", "1922", "--y", "0", "--w", "1916", "--h", "1040"],
                           env=ENV, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rec = tutor = None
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
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "run.py"), "web", "workspace"], env=ENV, cwd=ROOT, capture_output=True)
        if not NOREC:
            rec = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "gdigrab", "-framerate", "15", "-offset_x", "1920", "-offset_y", "0",
                                    "-video_size", "1920x1080", "-draw_mouse", "1", "-i", "desktop", "-c:v", "libx264", "-preset", "ultrafast",
                                    "-crf", "20", "-pix_fmt", "yuv420p", str(OUT / f"{NAME}.mp4")],
                                   stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=open(OUT / f"{NAME}_ffmpeg.log", "w"))
            (OUT / f"{NAME}_t0.txt").write_text(str(time.time() + 0.4))
        tutor = subprocess.Popen(["claude", "-p", TUTOR, "--permission-mode", "acceptEdits", "--allowedTools", "Read", "Bash(python:*)", "--max-turns", "200"],
                                 cwd=ROOT, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", shell=(os.name == "nt"))
        t0 = time.time()
        while time.time() - t0 < LIMIT:
            try:
                done = http(base, "/lesson/state").get("done")
            except Exception:
                print("Studio 가 꺼져 끝냄")
                break
            if done:
                time.sleep(12)
                break
            if app.poll() is not None:
                print("Studio 창이 닫혀 끝냄")
                break
            time.sleep(2)
        print(f"수업 {time.time() - t0:.0f}초")
    finally:
        if rec:
            try:
                rec.stdin.write(b"q"); rec.stdin.flush(); rec.wait(60)
            except Exception:
                rec.kill()
        if tutor and tutor.poll() is None:
            subprocess.run(["taskkill", "/PID", str(tutor.pid), "/T", "/F"], capture_output=True)
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "run.py"), "stop"], env=ENV, cwd=ROOT, capture_output=True)
        app.terminate()
        time.sleep(1)
        dst = ROOT / ".harness" / "runs" / NAME
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(RUN, dst)
        for p in list(WS.iterdir()):
            if p.name != ".gitkeep":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        for p in STASH.iterdir():
            shutil.move(str(p), WS / p.name)
        STASH.rmdir()
        print("기록", dst)


if __name__ == "__main__":
    main()
