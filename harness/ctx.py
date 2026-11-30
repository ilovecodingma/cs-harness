# -*- coding: utf-8 -*-
"""개발 문맥(목적 → 기능 → 문제 → 대안 → 선택 → 검증)을 Studio 에 기록한다.
모든 개발 이벤트는 기록 시점의 목적·기능에 연결된다. hook 은 목적과 기능이 없으면 코드 쓰기를 막는다.

사용 (Claude 가 실행):
  python harness/ctx.py service  "서비스 전체 목적"
  python harness/ctx.py goal     "지금 이루려는 목적"            ← 새 목적이면 아래 항목이 비워진다
  python harness/ctx.py feature  "목적에 필요한 기능"
  python harness/ctx.py success  "이 목적의 성공 조건(검증 기준)"
  python harness/ctx.py limit    "지금 상태(기존 방식)로 안 되는 점"
  python harness/ctx.py problem  "해결해야 하는 문제"
  python harness/ctx.py option   "후보 기술/방법" --pro "장점" --con "단점"
  python harness/ctx.py decide   "선택한 것(또는 '새 기술 도입 안 함')" --why "이유"
  python harness/ctx.py experiment "무엇을 비교/재현" --kind real|compare   (real=실제 문제, compare=교육용 비교 실험)
  python harness/ctx.py verify   pass|fail "처음 목적을 달성했는지와 근거"
  python harness/ctx.py concept  "개념 이름" --means "한 줄 뜻(쉬운 말)" --why "지금 이 기능에 왜 필요한지" [--stage event|function|state|screen|page]
                                   ← 기능이 그 개념을 필요로 하는 순간에. Studio 맨 위 '지금 배우는 것' 에 크게 뜬다
  python harness/ctx.py ask "사람에게 물을 갈림길" --opt "안1::장점::단점[::_mockups/안1.html]" --opt "안2::장점::단점[::_mockups/안2.html]" [--why "왜 지금 정해야 하나"]
                                   ← 목적·기능 범위·부품(기술) 선택은 혼자 정하지 않고 사람에게 묻는다. 답할 때까지 기다렸다가 고른 답을 출력
  python harness/ctx.py wait       ← 답을 아직 못 받았으면 다시 기다리기
  python harness/ctx.py map "원하는 일" --part "맡는 부품" --seen "실제로 본 것(실측)"   ← 수업의 지도 표에 한 줄(학습자가 고른 뒤)
  python harness/ctx.py need "요구사항(기능)"                                     ← 키워드 노드 맵에 요구사항 줄 하나
  python harness/ctx.py key  "키워드" --need "요구사항" --means "한 줄 뜻" --say "Claude 에게 이렇게 말하세요" [--part events|memory|screen|video|files|browserstore] [--next]
                                   ← 그 요구사항을 맡는 기술 키워드 노드 하나(--part 를 주면 실측값이 노드에 붙는다, --next 는 다음 차시 예고)
  python harness/ctx.py module 1.4 --goal 05 --feature "완료 표시"   ← 학습자 요구사항을 커리큘럼(docs/curriculum/move.json) 모듈·실무 목표에 짝지음
  python harness/ctx.py end         ← 학습자가 수업을 마치겠다고 했을 때
  python harness/ctx.py listen      ← 수업 중 학습자의 지시·판단·질문을 기다림(최대 100초). 오면 출력, 수업이 끝났으면 「수업 끝」
  python harness/ctx.py built "구현·변경 내용(전문 용어로 한 줄)"     ← 지시받은 구현 완료(수업 화면이 앱을 다시 열고 학습자가 테스트)
  python harness/ctx.py diag  "원인 한 줄(실측 근거)" --part events|memory|screen|video|files|browserstore --say "다음에 이렇게 시키면 됨"
                                   ← 학습자가 「아직 안 돼요」라고 했을 때 원인 진단
  python harness/ctx.py show
"""
import json, os, sys, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN = pathlib.Path(os.environ.get("CS_HARNESS_RUN") or ROOT / ".harness")
KINDS = ("listen", "built", "diag", "module", "end", "need", "key", "map", "ask", "wait", "service", "concept", "goal", "feature", "success", "limit", "problem", "option", "decide", "experiment", "verify", "show")


def studio_port():
    if os.environ.get("CS_STUDIO_PORT"):
        return os.environ["CS_STUDIO_PORT"]
    try:
        return (RUN / "port.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return "0"


def flag(args, name):
    if name in args:
        i = args.index(name)
        v = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
        return v
    return ""


def wait_answer(base, cid=None):
    import time
    t0 = time.time()
    while time.time() - t0 < 100:          # Bash 기본 시간 제한(2분) 안에서 기다리고, 없으면 wait 로 다시
        c = json.loads(urllib.request.urlopen(base + "/choice", timeout=3).read().decode("utf-8"))
        if c.get("answer") and (cid is None or c.get("id") == cid):
            print(f"[사용자 답 {c['id']}] {c['question']} → {c['answer']}" + (" (직접 쓴 답)" if c.get("free") else ""))
            print("이 답대로 진행하세요. 필요하면 ctx.py decide 로 남기세요.")
            return 0
        time.sleep(1)
    print("아직 답이 없습니다. `python harness/ctx.py wait` 로 다시 기다리세요(다른 작업은 하지 말 것).")
    return 2


def main():
    args = sys.argv[1:]
    if not args or args[0] not in KINDS:
        sys.exit(__doc__)
    kind = args.pop(0)
    if kind == "listen":
        import time
        base = f"http://127.0.0.1:{studio_port()}"
        t0 = time.time()
        while time.time() - t0 < 100:
            st = json.loads(urllib.request.urlopen(base + "/lesson/state", timeout=3).read().decode("utf-8"))
            m = json.loads(urllib.request.urlopen(urllib.request.Request(base + "/lesson/take", data=b"{}", headers={"Content-Type": "application/json"}), timeout=3).read().decode("utf-8")).get("msg")
            if m and m.get("kind") == "말":
                print(f"[학습자] {m.get('text')}")
                print("수업 지침(docs/curriculum/수업지침.md)대로 대화하라: 요구사항이면 module → goal → feature 후 구현, 질문이면 say.py 로 답, 예측을 물을 땐 질문으로. 끝나면 다시 listen.")
                return
            if m and m.get("kind") == "지시":
                print(f"[학습자 지시 · {m.get('round')}회차] {m.get('text')}")
                print(f"(요구사항: {m.get('problem', '')})")
                print("docs/lessons 의 개발 지침대로: 지시한 것만 가장 단순하게 workspace 에 만들고, 다 되면 ctx.py built → 쓰인 기술 ctx.py key 1~2개 → 다시 listen.")
                return
            if m and m.get("kind") == "판단":
                print(f"[학습자 판단 · {m.get('round')}회차] 미충족: {m.get('text')}")
                print(f"(요구사항: {m.get('problem', '')} / 마지막 지시: {m.get('order', '')})")
                print(f"(화면이 실측한 것: {m.get('seen', '')})")
                print("실제 파일과 poke.py read 로 원인을 확인하고, 코드는 고치지 말고 ctx.py diag 로 원인·구성 요소·「이렇게 시키기」를 남긴 뒤 키워드 ctx.py key 1~2개 → 다시 listen.")
                return
            q = json.loads(urllib.request.urlopen(urllib.request.Request(base + "/question/take", data=b"{}", headers={"Content-Type": "application/json"}), timeout=3).read().decode("utf-8")).get("question")
            if q:
                print(f"[학생 질문 {q['id']}] {q['text']}")
                print(f"(지금 장면: {st.get('name', '')} — {st.get('question', '')})")
                print("실제 파일·측정값을 확인해 say.py 로 두 문장 이내, 전문 용어로 답하세요. 답한 뒤 다시 listen.")
                return
            if st.get("done"):
                print("수업 끝")
                return
            time.sleep(1)
        print("질문 없음. 다시 listen 하세요.")
        return
    if kind in ("ask", "wait"):
        base = f"http://127.0.0.1:{studio_port()}"
        if kind == "wait":
            sys.exit(wait_answer(base))
        opts, why = [], flag(args, "--why")
        while "--opt" in args:
            i = args.index("--opt")
            parts = (args[i + 1] if i + 1 < len(args) else "").split("::")
            opts.append({"text": parts[0].strip(), "pro": (parts[1] if len(parts) > 1 else "").strip(), "con": (parts[2] if len(parts) > 2 else "").strip(),
                         "img": (parts[3] if len(parts) > 3 else "").strip().replace("\\", "/").removeprefix("workspace/")})
            del args[i:i + 2]
        q = " ".join(args).strip()
        if not q or len(opts) < 2:
            sys.exit("질문과 --opt 두 개 이상이 필요합니다.")
        req = urllib.request.Request(base + "/choice", data=json.dumps({"question": q, "options": opts, "why": why}, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        c = json.loads(urllib.request.urlopen(req, timeout=3).read().decode("utf-8"))
        print(f"Studio 에 물었습니다({c['id']}). 사람이 고를 때까지 기다립니다…", flush=True)
        sys.exit(wait_answer(base, c["id"]))
    if kind == "module":
        base = f"http://127.0.0.1:{studio_port()}"
        b = {"module": flag(args, "--module"), "goal": flag(args, "--goal"), "feature": flag(args, "--feature")}
        if not b["module"] and args:
            b["module"] = args.pop(0)
        if not b["module"]:
            sys.exit("모듈 번호가 필요합니다. 예: python harness/ctx.py module 1.4 --goal 05 --feature \"운동 완료 표시\"")
        urllib.request.urlopen(urllib.request.Request(base + "/learner/module", data=json.dumps(b, ensure_ascii=False).encode("utf-8"),
                                                      headers={"Content-Type": "application/json"}), timeout=3).read()
        print(f"지금 모듈: {b['module']} {b['goal']} {b['feature']}")
        return
    if kind == "end":
        base = f"http://127.0.0.1:{studio_port()}"
        urllib.request.urlopen(urllib.request.Request(base + "/lesson/state", data=json.dumps({"done": True}).encode("utf-8"),
                                                      headers={"Content-Type": "application/json"}), timeout=3).read()
        print("수업 끝")
        return
    if kind in ("built", "diag"):
        base = f"http://127.0.0.1:{studio_port()}"
        d = {"text": "", "part": flag(args, "--part"), "say": flag(args, "--say")}
        d["text"] = " ".join(args).strip()
        if not d["text"]:
            sys.exit("내용이 비어 있습니다.")
        req = urllib.request.Request(base + "/event", data=json.dumps({"type": "BUILT" if kind == "built" else "DIAG", "data": d}, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3).read()
        print("수업 화면에 알렸습니다. 이어서 키워드(ctx.py key) 후 다시 listen." )
        return
    body = {"kind": kind}
    if kind == "option":
        body.update(pro=flag(args, "--pro"), con=flag(args, "--con"))
    elif kind == "key":
        body.update(need=flag(args, "--need"), means=flag(args, "--means"), say=flag(args, "--say"), part=flag(args, "--part"))
        if "--next" in args:
            args.remove("--next")
            body["next"] = True
    elif kind == "need":
        if "--next" in args:
            args.remove("--next")
            body["next"] = True
    elif kind == "map":
        body.update(part=flag(args, "--part"), seen=flag(args, "--seen"))
    elif kind == "concept":
        body.update(means=flag(args, "--means"), why=flag(args, "--why"), stage=flag(args, "--stage"))
    elif kind == "decide":
        body.update(why=flag(args, "--why"))
    elif kind == "experiment":
        body.update(exp_kind=flag(args, "--kind") or "compare")
    elif kind == "verify":
        body.update(result=(args.pop(0) if args else "").lower())
        if body["result"] not in ("pass", "fail"):
            sys.exit("verify 는 pass 또는 fail 다음에 근거를 씁니다.")
    body["text"] = " ".join(args).strip()
    if kind != "show" and not body["text"]:
        sys.exit("내용이 비어 있습니다.")
    base = f"http://127.0.0.1:{studio_port()}"
    req = urllib.request.Request(base + "/context", data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    ctx = json.loads(urllib.request.urlopen(req, timeout=3).read().decode("utf-8"))
    print(json.dumps(ctx, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
