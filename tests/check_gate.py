# -*- coding: utf-8 -*-
"""실행 제어 검증. 시험용 포트에 Studio 를 따로 띄우고 hook 에 가짜 Claude 입력을 넣어 본다.
사용: python -X utf8 tests/check_gate.py"""
import json, os, sys, time, subprocess, pathlib, threading, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT / "workspace"
import tempfile
RUN = pathlib.Path(tempfile.mkdtemp(prefix="cs_gate_"))
ENV = {k: v for k, v in os.environ.items() if k != "CS_STUDIO_PORT"}
ENV.update(CS_OPEN_BROWSER="0", CS_HARNESS_RUN=str(RUN), PYTHONIOENCODING="utf-8", CS_AUTO_ACK="1")
BASE = None
results = []


def http(path, body=None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=3).read().decode("utf-8"))


def hook(payload):
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "harness" / "hook.py")], input=json.dumps(payload),
                       capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=ROOT)
    out = json.loads(r.stdout) if r.stdout.strip() else {}
    dec = out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")
    return dec, time.time() - t, out


def check(name, cond, detail=""):
    results.append((name, cond))
    print(("통과 " if cond else "실패 ") + name + (f"  ({detail})" if detail else ""), flush=True)


def pre(tool, inp):
    return {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp, "cwd": str(ROOT)}


def main():
    WS.mkdir(exist_ok=True)
    f_in = str(WS / "_gate_test.py")
    # 1. Studio 꺼짐 → 거부
    d, _, _ = hook(pre("Write", {"file_path": f_in, "content": "x"}))
    check("Studio 꺼져 있으면 작업 거부", d == "deny")
    srv = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "studio" / "server.py")], env=ENV, cwd=ROOT,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        global BASE
        for _ in range(50):
            if (RUN / "port.txt").exists():
                break
            time.sleep(0.2)
        BASE = "http://127.0.0.1:" + (RUN / "port.txt").read_text().strip()
        check("Studio 가 빈 포트를 잡고 자기임을 밝힘", http("/state").get("app") == "cs-studio", BASE)
        http("/speed", {"delay": 1.0})
        # 2. 같은 포트 두 번째 서버 → 실패
        r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "studio" / "server.py")],
                           env={**ENV, "CS_STUDIO_PORT": BASE.rsplit(":", 1)[1], "CS_HARNESS_RUN": str(RUN / "dup")}, cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", timeout=10)
        check("같은 포트 중복 실행 막힘", r.returncode != 0)
        # 목적이 기능을, 기능이 코드를: 목적·기능 없이 코드 쓰기 거부
        d, _, _ = hook(pre("Write", {"file_path": f_in, "content": "x"}))
        check("목적·기능이 없으면 코드 쓰기 거부", d == "deny")
        http("/context", {"kind": "service", "text": "시험 서비스"})
        http("/context", {"kind": "goal", "text": "시험 목적"})
        d, _, _ = hook(pre("Write", {"file_path": f_in, "content": "x"}))
        check("목적만 있고 기능이 없어도 거부", d == "deny")
        http("/context", {"kind": "feature", "text": "시험 기능"})
        # 3. workspace 밖 → 거부
        d, _, _ = hook(pre("Write", {"file_path": str(ROOT / "evil.txt"), "content": "x"}))
        check("작업 공간 밖 파일 쓰기 거부", d == "deny")
        d, _, _ = hook(pre("Edit", {"file_path": str(ROOT / "CLAUDE.md"), "old_string": "a", "new_string": "b"}))
        check("작업 공간 밖 파일 수정 거부", d == "deny")
        d, _, _ = hook(pre("Agent", {"prompt": "다 만들어"}))
        check("하위 에이전트 같은 기타 도구는 거부", d == "deny")
        d, dt, _ = hook(pre("Read", {"file_path": str(ROOT / "CLAUDE.md")}))
        check("읽기 도구는 바로 통과", d == "allow" and dt < 1.0, f"{dt:.2f}초")
        http("/pause", {"reason": "검증0"})
        box0 = {}
        th0 = threading.Thread(target=lambda: box0.update(r=hook(pre("PowerShell", {"command": "Get-Date"}))))
        th0.start(); time.sleep(3)
        check("PowerShell 도 일시정지 중 붙잡힘", th0.is_alive())
        http("/resume", {}); th0.join(15)
        big = "\n".join(f"x{i} = {i}" for i in range(80))
        d, _, out = hook(pre("Write", {"file_path": f_in, "content": big}))
        check("한 번에 80줄 쓰기는 거부(대량 일괄 작성 방지)", d == "deny")
        # 4. 정상 → 허용 + 지연
        d, dt, _ = hook(pre("Write", {"file_path": f_in, "content": "x"}))
        check("작업 공간 안 쓰기 허용 + 지연 적용", d == "allow" and dt >= 1.0, f"{dt:.2f}초")
        # 5. 일시정지 → 붙잡힘, 재개 → 진행
        http("/pause", {"reason": "검증"})
        box = {}
        th = threading.Thread(target=lambda: box.update(r=hook(pre("Bash", {"command": "echo hi"}))))
        th.start()
        time.sleep(4)
        check("일시정지 중 새 작업이 시작되지 않음", th.is_alive(), "4초 동안 대기 중")
        http("/resume", {})
        th.join(15)
        check("재개하면 붙잡혔던 작업이 진행됨", not th.is_alive() and box["r"][0] == "allow", f"{box.get('r', ('?', 0))[1]:.1f}초 걸림")
        # 6. 설명 명령은 정지 중에도 통과(지연 없음)
        http("/pause", {"reason": "검증2"})
        d, dt, _ = hook(pre("Bash", {"command": "python harness/say.py 설명"}))
        check("일시정지 중에도 설명(say) 은 바로 통과", d == "allow" and dt < 1.0, f"{dt:.2f}초")
        box2 = {}
        th2 = threading.Thread(target=lambda: box2.update(r=hook(pre("Bash", {"command": "python harness/ctx.py show; echo 몰래"}))))
        th2.start(); time.sleep(3)
        check("ctx.py 뒤에 다른 명령을 붙이면 일반 명령처럼 붙잡힘", th2.is_alive())
        http("/resume", {}); th2.join(15)
        # 7. 완료 판정은 실제 결과로
        pathlib.Path(f_in).write_text("x", encoding="utf-8")
        hook({"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": f_in, "content": "x"}, "tool_response": {}})
        hook({"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": str(WS / "_none.py")}, "tool_response": {}})
        ev = [e for e in http("/events") if e["type"] == "VALIDATE"]
        check("파일이 있으면 VALIDATE ok", any(e["status"] == "ok" and e["data"]["exists"] for e in ev))
        check("파일이 없으면 VALIDATE error", any(e["status"] == "error" and not e["data"]["exists"] for e in ev))
        # 8. 명령 출력 이벤트
        hook({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "echo hi"},
              "tool_response": {"stdout": "hi\n", "stderr": "", "interrupted": False}})
        ev = [e for e in http("/events") if e["type"] == "COMMAND_OUTPUT"]
        check("명령 출력이 원본 그대로 기록됨", ev and ev[-1]["data"]["stdout"] == "hi\n")
        # 9. 한글 cp949 요청에도 서버 생존
        raw = urllib.request.Request(BASE + "/pause", data='{"reason":"한글"}'.encode("cp949"), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(raw, timeout=3).read()
        check("cp949 요청에도 서버가 응답", http("/state")["reason"] == "한글")
        http("/resume", {})
        # 내용 검증: 파일이 있어도 내용이 다르면 실패
        pathlib.Path(f_in).write_text("전혀 다른 내용", encoding="utf-8")
        hook({"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": f_in, "content": "x = 1"}, "tool_response": {}})
        v = [e for e in http("/events") if e["type"] == "VALIDATE"][-1]
        check("파일이 있어도 내용이 다르면 VALIDATE error", v["status"] == "error" and v["data"]["content_ok"] is False)
        # 셸 명령으로 코드 파일을 바꾸면 경고
        sneaky = WS / "_sneaky.py"
        pl = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "echo x > workspace/_sneaky.py"}, "cwd": str(ROOT), "tool_use_id": "tu_sneak"}
        hook(pl)
        sneaky.write_text("print('몰래')", encoding="utf-8")
        hook({**pl, "hook_event_name": "PostToolUse", "tool_response": {"stdout": "", "stderr": ""}})
        fc = [e for e in http("/events") if e["type"] == "FILES_CHANGED_BY_COMMAND"]
        check("셸 명령이 코드 파일을 만들면 경고 이벤트", fc and fc[-1]["status"] == "error" and "_sneaky.py" in fc[-1]["data"]["code_touched"])
        sneaky.unlink()
        # 질문 전달: Studio 에서 질문하면 다음 작업 대신 질문이 Claude 에게 간다
        http("/ask", {"text": "이 값은 어디서 와?", "selected": {"type": "파라미터·값", "label": "destination"}})
        d, _, out = hook(pre("Bash", {"command": "python -V"}))
        reason = out.get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
        check("Studio 질문이 다음 작업 대신 Claude 에게 전달됨", d == "deny" and "이 값은 어디서 와?" in reason and "destination" in reason)
        st = http("/state")
        d2, _, _ = hook(pre("Write", {"file_path": f_in, "content": "y = 2"}))
        ex = [e for e in http("/events") if e["type"] == "PRESENT"][-1]
        check("과외 중에는 실험 작업이 허용되고 따로 표시됨", st["mode"] == "tutoring" and d2 == "allow" and ex["data"].get("explore") is True)
        http("/resume", {})
        evs = http("/events")
        code_evs = [e for e in evs if e["type"] in ("CREATE_FILE", "WRITE_CODE", "MODIFY_CODE")]
        check("코드 이벤트에 그 순간의 목적·기능이 연결됨", code_evs and all(e["ctx"]["goal"] and e["ctx"]["feature"] for e in code_evs),
              f"{code_evs[-1]['ctx'] if code_evs else ''}")
        c = http("/context")
        http("/context", {"kind": "goal", "text": "두 번째 목적"})
        c2 = http("/context")
        check("새 목적을 정하면 기능은 비고 지난 것은 history 로", c2["feature"] is None and c2["history"] and c2["history"][-1]["feature"]["text"] == "시험 기능")
        check("문맥이 파일로 남음(세션 이어가기)", (RUN / "context.json").exists())
        print("\n이벤트 기록:")
        for e in http("/events"):
            print(" ", e["id"], e["type"], e["status"], json.dumps(e["data"], ensure_ascii=False)[:80])
    finally:
        srv.terminate()
        for p in (WS / "_gate_test.py",):
            if p.exists():
                p.unlink()
    gate_view_test()
    n = sum(1 for _, c in results if c)
    print(f"\n{n}/{len(results)} 통과")
    sys.exit(0 if n == len(results) else 1)


def gate_view_test():
    """화면 없이(자동 확인 끔) 띄운 Studio: 화면이 없으면 거부, 화면이 늦게 확인하면 그만큼 기다림."""
    global BASE
    run2 = pathlib.Path(tempfile.mkdtemp(prefix="cs_view_"))
    env2 = {**ENV, "CS_HARNESS_RUN": str(run2)}
    env2.pop("CS_AUTO_ACK", None)
    srv = subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "studio" / "server.py")], env=env2, cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    old_env, old_base = dict(ENV), BASE
    try:
        for _ in range(50):
            if (run2 / "port.txt").exists():
                break
            time.sleep(0.2)
        BASE = "http://127.0.0.1:" + (run2 / "port.txt").read_text().strip()
        ENV.clear(); ENV.update(env2)
        http("/context", {"kind": "goal", "text": "화면 시험"})
        http("/context", {"kind": "feature", "text": "화면 확인 게이트"})
        f = str(WS / "_view_test.py")
        d, _, _ = hook(pre("Write", {"file_path": f, "content": "a = 1\n"}))
        check("화면(Studio 창)이 없으면 작업 거부", d == "deny")
        # 가짜 화면: SSE 에 붙어 있다가 PRESENT 를 받으면 2초 뒤 확인
        stop = threading.Event()
        def viewer():
            r = urllib.request.urlopen(BASE + "/stream", timeout=30)
            for raw in r:
                if stop.is_set():
                    break
                line = raw.decode("utf-8").strip()
                if line.startswith("data:"):
                    e = json.loads(line[5:])
                    if e["type"] == "PRESENT" and not e.get("backlog"):
                        time.sleep(2)
                        http("/ack", {"id": e["id"]})
        threading.Thread(target=viewer, daemon=True).start()
        time.sleep(1)
        d, dt, _ = hook(pre("Write", {"file_path": f, "content": "a = 1\n"}))
        check("화면이 다 보여 줄 때까지 실제 작업을 시작하지 않음", d == "allow" and dt >= 2.0, f"{dt:.1f}초")
        pres = [e for e in http("/events") if e["type"] == "PRESENT"]
        check("화면에 보낸 내용 = Claude 가 쓸 실제 코드", pres and pres[-1]["data"].get("content") == "a = 1\n")
        stop.set()
    finally:
        ENV.clear(); ENV.update(old_env); BASE = old_base
        srv.terminate()


if __name__ == "__main__":
    main()
