# -*- coding: utf-8 -*-
"""수업 순환 끝까지 시험: 창 없는 Edge 가 학습자 역할(고르기·시키기·써 보기·판단)을 하고, 실제 Claude 가 뒤에서 만든다.
사용자 화면에 창을 띄우지 않는다. 장면마다 캡처를 남긴다.
사용: python -X utf8 tests/lesson_cycle_check.py <캡처폴더> [소재폴더=.harness/assets/workout_lesson]"""
import json, os, sys, time, shutil, subprocess, pathlib, tempfile, urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"
STASH = ROOT / ".harness" / "stash_workspace"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="cs_cycle_"))
SHOT = pathlib.Path(sys.argv[1]); SHOT.mkdir(parents=True, exist_ok=True)
ASSETS = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / ".harness" / "assets" / "workout_lesson")
LESSON = "01_workout"
ENV = {k: v for k, v in os.environ.items() if k not in ("CS_STUDIO_PORT", "CS_AUTO_ACK")}
ENV.update(CS_HARNESS_RUN=str(RUN), PYTHONIOENCODING="utf-8", CS_LESSON=LESSON, CS_OPEN_BROWSER="0", CS_MAX_BLOCK_LINES="400")
sys.path.insert(0, str(ROOT / "tests"))
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


def tutor_prompt():
    src = (ROOT / "tests" / "record_lesson.py").read_text(encoding="utf-8")
    ns = {"LESSON": LESSON}
    i = src.index("TUTOR = (")
    k = src.index("\n\n\ndef http")
    exec(src[i:k], ns)
    return ns["TUTOR"]


def main():
    if STASH.exists():
        sys.exit(f"이전 보관본이 남아 있습니다(먼저 확인): {STASH}")
    STASH.mkdir(parents=True)
    for p in WS.iterdir():
        if p.name != ".gitkeep":
            shutil.move(str(p), STASH / p.name)
    shutil.copytree(ASSETS / "videos", WS / "videos")
    srv = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "studio" / "server.py")], env=ENV, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tutor = None
    t_start = time.time()
    try:
        for _ in range(100):
            if (RUN / "port.txt").exists():
                break
            time.sleep(0.2)
        base = "http://127.0.0.1:" + (RUN / "port.txt").read_text().strip()
        with sync_playwright() as pw:
            br = pw.chromium.launch(channel="msedge", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
            pg = br.new_page(viewport={"width": 1916, "height": 1000})
            pg.goto(base + "/lesson.html")
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "run.py"), "web", "workspace"], env=ENV, cwd=ROOT, capture_output=True)
            tutor = subprocess.Popen(["claude", "-p", tutor_prompt(), "--permission-mode", "acceptEdits", "--allowedTools", "Read", "Write", "Edit", "Bash(python:*)", "--max-turns", "400"],
                                     cwd=ROOT, env=ENV, stdout=open(SHOT / "claude.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT, shell=(os.name == "nt"))
            n = [0]

            def shot(name):
                n[0] += 1
                pg.screenshot(path=str(SHOT / f"{n[0]:02d}_{name}.png"))
                log(f"[{time.time() - t_start:5.0f}s] 캡처 {name}")

            def click_text(sel, text, timeout=60000):
                pg.locator(sel, has_text=text).first.click(timeout=timeout)

            def send_order(pick_chip=True):
                pg.wait_for_selector(".it.order .chip", timeout=120000)
                pg.locator(".it.order .chip").first.click()
                txt = pg.locator(".it.order textarea").input_value()
                log("  지시:", txt)
                shot("지시")
                pg.locator(".it.order textarea").press("Enter")
                return txt

            def wait_build(kind="구현"):
                t0 = time.time()
                pg.wait_for_selector(".it.build:not(.done)", timeout=30000)
                time.sleep(20)
                shot(kind + "_중")
                pg.wait_for_selector(".it.build.done", timeout=600000)
                log(f"  {kind} 완료(캡처 대기 20초 이후): {time.time() - t0:.0f}초 —", pg.locator(".it.build.done .lab").last.inner_text())
                time.sleep(2.5)

            def app():
                return pg.frame_locator("#app")

            def judge(ok):
                pg.wait_for_selector(".judge button", timeout=60000)
                time.sleep(1)
                shot("판정_" + ("충족" if ok else "미충족"))
                pg.locator(".judge .y" if ok else ".judge .n").click()

            pg.wait_for_selector("button.go", timeout=120000)
            shot("시작")
            pg.locator("button.go").click()
            # 1바퀴: 운동 고르기
            pg.wait_for_selector(".it.ch button.o", timeout=30000)
            shot("요구사항")
            pg.locator(".it.ch button.o").first.click()
            send_order()
            wait_build()
            shot("구현_결과")
            app().locator("text=런지").first.click(timeout=30000)
            time.sleep(3)
            judge(True)
            time.sleep(4)
            shot("1회차_충족")
            pg.locator("button.go", has_text="다음").click()
            # 2바퀴: 완료 기록(실패 경로를 시험)
            click_text(".it.ch button.o", "완료")
            send_order()
            wait_build()
            shot("완료상태_구현결과")
            app().locator("text=런지").first.click(timeout=30000)
            time.sleep(1.5)
            app().locator("button", has_text="완료").first.click(timeout=30000)
            time.sleep(1.5)
            pg.locator("#reload").click()
            time.sleep(4)
            shot("새로고침_후")
            live = pg.locator(".it.live .bx").last.inner_text()
            log("  실측:", live.replace("\n", " / "))
            gone = "없음" in live
            judge(not gone)
            if gone:
                pg.wait_for_selector(".it.ch input", timeout=30000)
                pg.locator(".it.ch input").last.press("Enter")
                wait_build("원인분석")
                pg.wait_for_selector(".it.cause", timeout=60000)
                log("  원인 분석:", pg.locator(".it.cause").inner_text().replace("\n", " / "))
                shot("원인")
                send_order()
                wait_build()
                app().locator("text=런지").first.click(timeout=30000)
                time.sleep(1.5)
                app().locator("button", has_text="완료").first.click(timeout=30000)
                time.sleep(1.5)
                pg.locator("#reload").click()
                time.sleep(4)
                live = pg.locator(".it.live .bx").last.inner_text()
                log("  재구현 후 실측:", live.replace("\n", " / "))
                judge(True)
            time.sleep(4)
            shot("2회차_충족")
            pg.locator("button.go", has_text="다음").click()
            # 3바퀴: 남은 시간
            pg.wait_for_selector(".it.ch button.o", timeout=30000)
            pg.locator(".it.ch button.o").first.click()
            send_order()
            wait_build()
            app().locator("text=요가").first.click(timeout=30000)
            time.sleep(6)
            shot("남은시간_테스트")
            judge(True)
            time.sleep(4)
            pg.locator("button.go", has_text="다음").click()
            for _ in range(60):
                if urllib.request.urlopen(base + "/lesson/state", timeout=3).read().decode("utf-8").find('"done": true') >= 0:
                    break
                time.sleep(1)
            time.sleep(2)
            shot("정리")
            log(f"종료: {time.time() - t_start:.0f}초")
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
