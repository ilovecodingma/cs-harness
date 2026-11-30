# -*- coding: utf-8 -*-
"""수업 종단 간 시험(자유 대화): 창 없는 Edge 가 학습자 역할로 대화창에 직접 말하고, 서비스를 조작하고, 새로고침한다.
실제 Claude 가 docs/curriculum/수업지침.md 대로 대화·구현한다. 정해진 대본·버튼 진행 없이 학습자의 말만으로 진행되는지 본다.
사용자 화면에 창을 띄우지 않는다. 단계마다 캡처, 끝나면 학습자 기록(learner.json)과 workspace 를 남기고 원래대로 복구.
사용: python -X utf8 tests/lesson_cycle_check.py <캡처폴더> [소재폴더=.harness/assets/workout_lesson] [--record 녹화.mp4]
--record: 창 없는 대신 오른쪽 모니터에 전체 화면으로 띄우고 그 모니터를 녹화한다(구현 대기 구간 시각은 marks.json 으로 남겨 편집에서 빨리 감기)."""
import json, os, sys, time, shutil, subprocess, pathlib, tempfile, urllib.request
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"
STASH = ROOT / ".harness" / "stash_workspace"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="cs_cycle_"))
REC = sys.argv[sys.argv.index("--record") + 1] if "--record" in sys.argv else None
POS = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--record"]
SHOT = pathlib.Path(POS[0]); SHOT.mkdir(parents=True, exist_ok=True)
ASSETS = pathlib.Path(POS[1] if len(POS) > 1 else ROOT / ".harness" / "assets" / "workout_lesson")
MARKS = []          # (시작, 끝) 녹화 기준 초 — 구현을 기다린 구간
REC_T0 = [None]
ENV = {k: v for k, v in os.environ.items() if k not in ("CS_STUDIO_PORT", "CS_AUTO_ACK")}
ENV.update(CS_HARNESS_RUN=str(RUN), PYTHONIOENCODING="utf-8", CS_LESSON="01_workout", CS_OPEN_BROWSER="0", CS_MAX_BLOCK_LINES="400", CS_LEARNER_DIR=str(RUN / "learner"))
LOG, T0 = [], time.time()


def log(*a):
    s = f"[{time.time() - T0:5.0f}s] " + " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


def tutor_prompt():
    src = (ROOT / "tests" / "record_lesson.py").read_text(encoding="utf-8")
    ns = {"LESSON": "01_workout"}
    exec(src[src.index("TUTOR = ("):src.index("\n\n\ndef http")], ns)
    return ns["TUTOR"]


def main():
    if STASH.exists():
        sys.exit(f"이전 보관본이 남아 있습니다(먼저 확인): {STASH}")
    STASH.mkdir(parents=True)
    for p in WS.iterdir():
        if p.name != ".gitkeep":
            shutil.move(str(p), STASH / p.name)
    shutil.copytree(ASSETS / "videos", WS / "videos")
    srv = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "studio" / "server.py")], env=ENV, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=open(SHOT / "server.err", "w"))
    tutor = None
    try:
        for _ in range(100):
            if (RUN / "port.txt").exists():
                break
            time.sleep(0.2)
        base = "http://127.0.0.1:" + (RUN / "port.txt").read_text().strip()
        with sync_playwright() as pw:
            if REC:
                br = pw.chromium.launch(channel="msedge", headless=False, args=["--autoplay-policy=no-user-gesture-required", "--window-position=1920,0", "--kiosk"])
                pg = br.new_context(no_viewport=True).new_page()
            else:
                br = pw.chromium.launch(channel="msedge", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
                pg = br.new_page(viewport={"width": 1916, "height": 1000})
            pg.goto(base + "/lesson.html")
            rec = None
            if REC:                                   # 오른쪽 모니터 전체 화면 강제 + 녹화 전 확인(다른 창이 보이면 녹화하지 않음)
                from PIL import ImageGrab
                cdp = pg.context.new_cdp_session(pg)
                wid = cdp.send("Browser.getWindowForTarget")["windowId"]
                cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}})
                cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"left": 1920, "top": 0, "width": 1920, "height": 1080}})
                cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "fullscreen"}})
                time.sleep(3)
                im = ImageGrab.grab(bbox=(1920, 0, 3840, 1080), all_screens=True)
                im.save(SHOT / "preflight.png")
                top, bot = im.getpixel((960, 6)), im.getpixel((960, 1074))
                if sum(top) < 740 or abs(bot[0] - 0xee) > 12 or abs(bot[2] - 0xf6) > 12:
                    raise SystemExit(f"오른쪽 모니터가 수업 화면만으로 채워지지 않아 녹화하지 않음(top={top}, bottom={bot})")
                rec = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "gdigrab", "-framerate", "15", "-offset_x", "1920", "-offset_y", "0",
                                        "-video_size", "1920x1080", "-draw_mouse", "0", "-i", "desktop", "-c:v", "libx264", "-preset", "ultrafast",
                                        "-crf", "18", "-pix_fmt", "yuv420p", REC], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=open(SHOT / "ffmpeg.log", "w"))
                REC_T0[0] = time.time() + 0.4
                globals().setdefault("RECS", []).append(rec)
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "run.py"), "web", "workspace"], env=ENV, cwd=ROOT, capture_output=True)
            tutor = subprocess.Popen(["claude", "-p", tutor_prompt(), "--permission-mode", "acceptEdits", "--allowedTools", "Read", "Write", "Edit", "Bash(python:*)", "--max-turns", "400"],
                                     cwd=ROOT, env=ENV, stdout=open(SHOT / "claude.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT, shell=(os.name == "nt"))
            n = [0]

            def shot(name):
                n[0] += 1
                pg.screenshot(path=str(SHOT / f"{n[0]:02d}_{name}.png"))
                log("캡처", name)

            cnt = lambda sel: pg.locator(sel).count()
            last_t = lambda: pg.locator(".m.t .bb").last.inner_text() if cnt(".m.t") else ""
            built_n = lambda: cnt(".m.sys:has-text('구현 완료')")

            def say(text):
                if REC:
                    time.sleep(2)
                    pg.locator("#q").click()
                    pg.locator("#q").type(text, delay=70)
                    time.sleep(0.8)
                else:
                    pg.locator("#q").fill(text)
                pg.locator("#q").press("Enter")
                log("학습자:", text)

            def wait_teacher(k0, timeout=300):
                t = time.time()
                while time.time() - t < timeout:
                    if cnt(".m.t") > k0:
                        time.sleep(7 if REC else 3)
                        log("Claude:", last_t()[:140])
                        return True
                    time.sleep(1)
                log("Claude 답 없음(시간 초과)")
                return False

            def wait_build(reply, timeout=600):
                """구현 완료까지 기다린다. 선택지가 뜨면 첫 안을 고르고, Claude 가 구현 없이 물어보고 멈추면 한 번 답한다."""
                b0, t, replied, k = built_n(), time.time(), False, cnt(".m.t")
                bstart = None
                while time.time() - t < timeout:
                    if cnt("#building.on") and bstart is None:
                        bstart = time.time()
                    if built_n() > b0:
                        if REC_T0[0] and bstart:
                            MARKS.append((bstart - REC_T0[0] + 2, time.time() - REC_T0[0] - 1))
                        log("구현 완료:", pg.locator(".m.sys:has-text('구현 완료')").last.inner_text()[:140])
                        time.sleep(4)
                        return True
                    if cnt("#choice.on .opt") or cnt("#viz.on .opt"):
                        time.sleep(4)
                        shot("선택지")
                        pg.locator("#choice.on .opt, #viz.on .opt").first.click()
                        log("선택: 첫 번째 안")
                        time.sleep(3)
                    last_cls = pg.locator("#msgs > .m").last.get_attribute("class") if cnt("#msgs > .m") else ""
                    if not replied and cnt(".m.t") > k and "m t" in (last_cls or "") and not cnt("#choice.on") and time.time() - t > 30:
                        txt = last_t()
                        if txt.rstrip().endswith("?") or "까요" in txt or "을까요" in txt:
                            say(reply)
                            replied = True
                    time.sleep(2)
                log("구현 완료 없음(시간 초과)")
                return False

            app = lambda: pg.frame_locator("#app")

            wait_teacher(0, 240)
            shot("인사")
            say("퇴근하고 집에서 영상 보면서 따라 할 수 있는 운동 서비스를 만들고 싶어")
            for _ in range(4):                      # 디자인 선택 단계도 built 로 알릴 수 있으므로 실제 앱이 뜰 때까지
                wait_build("영상 목록이랑 골라서 바로 재생하는 것부터 해 줘")
                if app().locator("text=런지").count():
                    break
            shot("첫_구현")
            app().locator("text=런지").first.click(timeout=30000)
            time.sleep(4)
            shot("카드_클릭_흐름")
            say("운동을 끝내면 완료 표시가 남았으면 좋겠어")
            time.sleep(20)
            shot("구현_중")
            for _ in range(3):                      # Claude 가 요청을 나눠 여러 번 구현할 수 있다
                wait_build("응 그렇게 해 줘")
                if app().locator("button:has-text('완료')").count():
                    break
            app().locator("text=런지").first.click(timeout=30000)
            time.sleep(1.5)
            app().locator("button:has-text('완료')").first.click(timeout=30000)
            time.sleep(4)
            shot("완료_클릭_흐름")
            time.sleep(15)
            pg.locator("#rl").click()
            time.sleep(5)
            shot("새로고침_메모리")
            k = cnt(".m.t")
            say("기록이 없어졌는데 왜 그런 거야?")
            wait_teacher(k)
            shot("왜_답")
            k = cnt(".m.t")
            say("브라우저를 껐다 켜도 기록이 남게 할 수 있어?")
            wait_teacher(k)
            if not wait_build("그럼 localStorage 로 해 줘", 420):
                say("localStorage 로 해 줘")
                wait_build("응", 420)
            app().locator("text=런지").first.click(timeout=30000)
            time.sleep(1.5)
            app().locator("button:has-text('완료')").first.click(timeout=30000)
            time.sleep(4)
            shot("저장_흐름")
            pg.locator("#rl").click()
            time.sleep(5)
            shot("새로고침_유지")
            try:
                app().locator("text=요가").first.click(timeout=15000)
                time.sleep(9)
                shot("영상_재생_흐름")
            except Exception as e:
                log("요가 클릭 실패", e)
            pg.locator("#rmbtn").click()
            time.sleep(2)
            shot("로드맵")
            pg.locator("#rmx").click()
            say("오늘은 여기까지 할게")
            for _ in range(180):
                st = json.loads(urllib.request.urlopen(base + "/lesson/state", timeout=3).read().decode("utf-8"))
                if st.get("done"):
                    break
                time.sleep(1)
            time.sleep(4)
            shot("마침")
            lr = json.loads(urllib.request.urlopen(base + "/learner", timeout=3).read().decode("utf-8"))
            (SHOT / "learner.json").write_text(json.dumps(lr, ensure_ascii=False, indent=1), encoding="utf-8")
            log("켜진 기술:", ", ".join(f"{k}({v['state']})" for k, v in lr.get("techs", {}).items()))
            log("아키텍처:", lr.get("arch"), "모듈:", lr.get("module"))
            log("종료")
            if rec:
                rec.stdin.write(b"q"); rec.stdin.flush(); rec.wait(60)
                (SHOT / "marks.json").write_text(json.dumps({"t0": REC_T0[0], "build": MARKS}), encoding="utf-8")
            br.close()
    finally:
        (SHOT / "log.txt").write_text("\n".join(LOG), encoding="utf-8")
        if tutor and tutor.poll() is None:
            subprocess.run(["taskkill", "/PID", str(tutor.pid), "/T", "/F"], capture_output=True)
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "run.py"), "stop"], env=ENV, cwd=ROOT, capture_output=True)
        srv.terminate()
        time.sleep(1)
        shutil.copytree(RUN, SHOT / "run", dirs_exist_ok=True)
        keep = SHOT / "workspace_built"
        if keep.exists():
            shutil.rmtree(keep)
        shutil.copytree(WS, keep, ignore=shutil.ignore_patterns("videos"))
        for p in list(WS.iterdir()):
            if p.name != ".gitkeep":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        for p in STASH.iterdir():
            shutil.move(str(p), WS / p.name)
        STASH.rmdir()


if __name__ == "__main__":
    main()
