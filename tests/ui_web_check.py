# -*- coding: utf-8 -*-
"""브라우저 프로그램 계측 확인: 시험용 플레이어(tests/fixtures/web_app)를 실제 Studio 창에 띄우고,
poke.py 로 실제로 눌러 본 뒤 Studio 에 들어온 이벤트(이벤트·함수·상태·화면 변화)와 화면 캡처를 남긴다.
사용: python -X utf8 tests/ui_web_check.py <캡처폴더>"""
import json, os, sys, time, shutil, subprocess, pathlib, tempfile, urllib.request
from PIL import ImageGrab

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN = pathlib.Path(tempfile.mkdtemp(prefix="cs_web_"))
SHOT = pathlib.Path(sys.argv[1]); SHOT.mkdir(parents=True, exist_ok=True)
APPDIR = ROOT / "workspace" / "_webtest"
ENV = {k: v for k, v in os.environ.items() if k not in ("CS_STUDIO_PORT", "CS_AUTO_ACK")}
ENV.update(CS_OPEN_BROWSER="0", CS_HARNESS_RUN=str(RUN), PYTHONIOENCODING="utf-8", CS_STUDIO_PIN="1")
PY = [sys.executable, "-X", "utf8"]


def http(base, path, body=None):
    r = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=5).read().decode("utf-8"))


def h(*a):
    r = subprocess.run(PY + [str(ROOT / "harness" / a[0])] + list(a[1:]), env=ENV, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return (r.stdout + r.stderr).strip()


def shot(name):
    ImageGrab.grab(bbox=(1920, 0, 3840, 1080), all_screens=True).save(SHOT / f"{name}.png")


def main():
    if APPDIR.exists():
        shutil.rmtree(APPDIR)
    shutil.copytree(ROOT / "tests" / "fixtures" / "web_app", APPDIR, ignore=shutil.ignore_patterns("videos"))
    (APPDIR / "videos").mkdir()
    for v in ("lunge.mp4", "yoga.mp4"):
        shutil.copy(ROOT / ".harness" / "assets" / "workout" / "videos" / v, APPDIR / "videos" / v)
    app = subprocess.Popen(PY + [str(ROOT / "studio" / "app.py"), "--x", "1922", "--y", "0", "--w", "1916", "--h", "1040"], env=ENV, cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        http(base, "/step", {"step": "01", "title": "시험"})
        http(base, "/context", {"kind": "service", "text": "운동 플레이어 — 시험"})
        http(base, "/context", {"kind": "goal", "text": "고른 운동 영상을 보며 바로 따라 할 수 있게"})
        http(base, "/context", {"kind": "feature", "text": "운동을 누르면 그 영상이 재생"})
        http(base, "/context", {"kind": "concept", "text": "이벤트", "means": "사용자가 누른 것을 브라우저가 프로그램에 알려 주는 신호",
                                "why": "누른 순간을 알아야 그 영상을 틀 수 있어서", "stage": "event"})
        for a in (["node", "files", "운동 파일", "--role", "HTML·CSS·JS·영상을 내줌", "--kind", "files", "--files", "_webtest"],
                  ["node", "events", "이벤트 줄", "--role", "클릭·영상 알림·타이머", "--kind", "events"],
                  ["node", "memory", "메모리", "--role", "고른 운동·재생 여부", "--kind", "memory"],
                  ["node", "screen", "화면 그리기", "--role", "목록·진행 막대", "--kind", "screen"],
                  ["node", "video", "영상 재생기", "--role", "영상 조각을 받아 풀어 보여 줌", "--kind", "video"],
                  ["link", "files", "screen", "HTML·CSS"], ["link", "files", "video", "영상 조각"], ["link", "events", "memory", "고른 운동"],
                  ["link", "memory", "screen", "다시 그림"], ["link", "video", "events", "재생 시간"], ["link", "memory", "video", "영상 바꿈"]):
            h("arch.py", *a)
        (APPDIR / "_mockups").mkdir(exist_ok=True)
        (APPDIR / "_mockups" / "a.html").write_text('<body style="margin:0;background:#0d1117;font:28px sans-serif;color:#fff"><div style="display:flex;gap:20px;padding:30px"><div style="width:380px">' + "".join(f'<div style="background:#1f2937;border-radius:16px;padding:22px;margin-bottom:14px">{t}</div>' for t in ("런지", "요가", "팔굽혀펴기", "배틀 로프")) + '</div><div style="flex:1;height:620px;background:linear-gradient(135deg,#2563eb,#7c3aed);border-radius:20px"></div></div></body>', encoding="utf-8")
        (APPDIR / "_mockups" / "b.html").write_text('<body style="margin:0;background:#0d1117;font:28px sans-serif;color:#fff"><div style="padding:30px;text-align:center"><div style="font-size:160px;margin-top:150px">00:30</div><div style="margin-top:30px;color:#9ca3af">운동 타이머</div></div></body>', encoding="utf-8")
        c = http(base, "/choice", {"question": "첫 화면에서 먼저 되게 할 것은?", "why": "한 번에 하나씩 만들어야 실제로 확인할 수 있어서",
                                   "options": [{"text": "운동 고르고 바로 보기", "pro": "가장 빨리 써 볼 수 있음", "con": "시간 재기는 나중", "img": "_webtest/_mockups/a.html"},
                                               {"text": "운동 타이머부터", "pro": "운동 시간을 관리", "con": "따라 할 영상이 아직 없음", "img": "_webtest/_mockups/b.html"}]})
        time.sleep(2.5); shot("w_choice")
        http(base, "/choice/answer", {"id": c["id"], "answer": "운동 고르고 바로 보기"})
        (APPDIR / "_mockups" / "wf.html").write_text('<body style="margin:0;background:#f4f1ea;font:30px sans-serif"><div style="display:flex;gap:24px;padding:40px"><div style="width:360px">' + "".join('<div style="border:4px dashed #555;height:110px;margin-bottom:20px;border-radius:14px"></div>' for _ in range(4)) + '</div><div style="flex:1;border:4px dashed #555;height:560px;border-radius:20px;display:flex;align-items:center;justify-content:center;color:#555">영상 자리</div></div></body>', encoding="utf-8")
        h("say.py", "와이어프레임은 상자만으로 그린 화면 배치도예요. 색·글씨보다 먼저 '무엇이 어디에 놓이나' 를 정합니다.", "--ask", "왜 상자로만 그려요?|버튼 위치는 언제 정해요?", "--pic", "_webtest/_mockups/wf.html")
        time.sleep(3); shot("w_say")
        for a2 in (["need", "화면 표시"], ["key", "HTTP 요청·응답", "--need", "화면 표시", "--means", "브라우저가 서버에 파일을 요청하고 받는 통신", "--say", "이 페이지가 로드될 때 어떤 HTTP 요청이 오가는지 보여 줘", "--part", "files"],
                   ["key", "렌더링", "--need", "화면 표시", "--means", "DOM 과 CSS 로 화면을 그리는 과정", "--say", "이 변경이 화면에 렌더링되지 않는 이유를 찾아 줘", "--part", "screen"],
                   ["need", "클릭 시 영상 전환"], ["key", "이벤트 리스너", "--need", "클릭 시 영상 전환", "--means", "특정 이벤트가 발생하면 실행되도록 등록한 코드", "--say", "운동 카드에 클릭 이벤트 리스너를 추가해 줘", "--part", "events"],
                   ["key", "상태(state)", "--need", "클릭 시 영상 전환", "--means", "프로그램이 현재 기억하고 있는 값", "--say", "선택한 운동을 상태로 저장해 줘", "--part", "memory"],
                   ["need", "기록 공유", "--next"], ["key", "서버 · 데이터베이스", "--need", "기록 공유", "--means", "여러 사용자가 같은 데이터를 보게 하는 저장 구조", "--next"]):
            h("ctx.py", *a2)
        print(h("run.py", "web", "workspace/_webtest"))
        time.sleep(8); shot("w_00_load")
        print(h("poke.py", "click", "런지"))
        for i in range(14):
            time.sleep(1.0); shot(f"w_01_{i:02d}")
        print(h("poke.py", "click", "#toggle"))
        time.sleep(6); shot("w_02_pause")
        print(h("poke.py", "read", "#time"))
        evs = http(base, "/events")
        kinds = {}
        for e in evs:
            kinds[e["type"]] = kinds.get(e["type"], 0) + 1
        print("이벤트 종류:", kinds)
        for e in evs:
            if e["type"] in ("DOM_EVENT", "CALL", "STATE", "DOM_CHANGE", "TRACE_END", "PAGE_LOAD", "ERROR"):
                print(e["type"], json.dumps(e["data"], ensure_ascii=False)[:200])
    finally:
        h("run.py", "stop")
        app.terminate()
        time.sleep(1)
        shutil.rmtree(APPDIR, ignore_errors=True)


if __name__ == "__main__":
    main()
