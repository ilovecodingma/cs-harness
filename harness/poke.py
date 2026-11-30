# -*- coding: utf-8 -*-
"""실행 중인 브라우저 프로그램(Studio 의 '실제 서비스' 화면)을 실제로 조작하고 결과를 읽는다.
조작은 페이지 안에서 진짜 이벤트로 일어나고(사람이 누른 것과 구분돼 'Claude 자동 조작' 으로 기록), 그 결과 실행된 함수·상태·화면 변화가 Studio 에 나온다.

  python harness/poke.py click "<CSS 선택자 또는 화면 글자>"   [--wait 초]   누르기
  python harness/poke.py type  "<선택자>" "<입력할 값>"                      입력하기
  python harness/poke.py read  ["<선택자>"]                                   화면 글자·상태 변수·영상 상태 읽기
  python harness/poke.py js    "<자바스크립트 식>" [--wait 초]               페이지에서 직접 실행(시험용: 예 영상 끝 근처로 이동)
  python harness/poke.py wait  "<학습자에게 시킬 것>"                         학습자가 직접 누르거나 새로고침할 때까지 기다렸다가(최대 100초) 실제로 일어난 일 출력
출력: 그 사이 실제로 일어난 일(이벤트·함수 호출·상태·화면 변화), 화면 글자, 상태 변수 값.
"""
import os, sys, json, time, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN = pathlib.Path(os.environ.get("CS_HARNESS_RUN") or ROOT / ".harness")


def req(base, path, body=None):
    r = urllib.request.Request(base + path, data=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"),
                               headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=5).read().decode("utf-8"))


def wait_user(what):
    port = os.environ.get("CS_STUDIO_PORT") or (RUN / "port.txt").read_text().strip()
    st = f"http://127.0.0.1:{port}"
    evs = req(st, "/events")
    last = evs[-1]["id"] if evs else 0
    req(st, "/event", {"type": "TRY_YOURSELF", "data": {"text": what}})
    t0 = time.time()
    got, trace, end = None, None, None
    while time.time() - t0 < 100:
        for e in req(st, f"/events?since={last}"):
            last = e["id"]
            d = e.get("data") or {}
            if got is None and (e["type"] in ("USER_INPUT", "PAGE_LOAD")):
                got, trace, end = e, d.get("trace"), time.time() + 2.5
        if end and time.time() > end:
            break
        time.sleep(0.4)
    req(st, "/event", {"type": "TRY_DONE", "data": {}})
    if not got:
        print("학습자가 아직 해 보지 않았습니다. 다시 기다리려면 같은 명령을 실행하세요.")
        return 2
    print("== 학습자가 직접 한 것 ==")
    d = got["data"]
    print(" · 새로고침" if got["type"] == "PAGE_LOAD" else f" · {d.get('event')} ← {d.get('target')} 「{d.get('text', '')}」" + ("" if d.get("handled") else "  (받아 준 곳 없음)"))
    print("== 그 뒤 실제로 일어난 일 ==")
    n = 0
    for e in req(st, f"/events?since={got['id'] - 1}"):
        dd = e.get("data") or {}
        if e["type"] == "STATE":
            print(f" · 메모리 {dd['name']}: {dd['before']} → {dd['after']}"); n += 1
        elif e["type"] == "DOM_CHANGE":
            print(f" · 화면 {dd['el']} {dd['what']} = {dd['value']}"); n += 1
        elif e["type"] == "STORAGE":
            print(f" · 저장소 {dd['op']} {dd['key']} = {dd.get('value', '')}"); n += 1
        elif e["type"] == "ERROR":
            print(f" · 오류 {dd.get('message')}"); n += 1
        if n >= 15:
            break
    if n == 0:
        print(" · (아무 일도 일어나지 않음: 이벤트를 받아 처리한 곳이 없음)")
    return 0


def main():
    a = sys.argv[1:]
    wait = 0.0
    if "--wait" in a:
        i = a.index("--wait")
        wait = float(a[i + 1])
        del a[i:i + 2]
    if a and a[0] == "wait":
        return wait_user(" ".join(a[1:]))
    if not a or a[0] not in ("click", "type", "read", "js"):
        sys.exit(__doc__)
    op = a[0]
    cmd = {"op": op, "wait": wait}
    if op == "js":
        cmd["text"] = a[1] if len(a) > 1 else ""
    else:
        cmd["target"] = a[1] if len(a) > 1 else ""
        if op == "type":
            cmd["text"] = a[2] if len(a) > 2 else ""
    uf = RUN / "app_url.txt"
    if not uf.exists():
        sys.exit("실행 중인 브라우저 프로그램이 없습니다. 먼저 `python harness/run.py web workspace` 로 띄우세요.")
    base = uf.read_text().strip().rstrip("/")
    cid = req(base, "/__cs/cmd", cmd)["id"]
    t0 = time.time()
    while time.time() - t0 < 15 + wait:
        r = req(base, f"/__cs/result?id={cid}").get("result")
        if r:
            break
        time.sleep(0.2)
    else:
        sys.exit("페이지가 응답하지 않았습니다(Studio 의 '실제 서비스' 화면에 페이지가 열려 있어야 합니다).")
    if not r.get("ok"):
        sys.exit("실패: " + str(r.get("error")))
    if r.get("happened"):
        print("== 실제로 일어난 일 ==")
        for s in r["happened"][:40]:
            print(" ·", s)
    if "value" in r:
        print("== 결과 값 ==\n", r["value"])
    if r.get("text"):
        print("== 화면 글자 ==\n" + r["text"])
    if r.get("state"):
        print("== 상태 변수 ==")
        for k, v in r["state"].items():
            print(f" {k} = {v}")
    if any(r.get("media") or []):
        print("== 영상 ==")
        for m in r["media"]:
            if m:
                print(f" {m['src']}  {m['currentTime']}초 / {m['duration']}초  {'멈춤' if m['paused'] else '재생 중'}{' · 끝남' if m['ended'] else ''}")


if __name__ == "__main__":
    sys.exit(main())
