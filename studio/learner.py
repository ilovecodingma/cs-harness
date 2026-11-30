# -*- coding: utf-8 -*-
"""학습자 기록(누적 지식 지도). 커리큘럼(docs/curriculum/move.json) 기준으로,
실제 계측 이벤트가 근거가 될 때만 기술 노드를 켠다. 차시를 넘어 .harness/learner/<이름>.json 에 쌓인다.
상태: observed(관측) · interpreted(관측에 근거한 해석) · impl(구현·결정으로 사용)"""
import json, os, pathlib, threading, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
EMPTY = ("[]", "{}", "null", "undefined", "0", "''", '""', "(없음)")


class Learner:
    def __init__(self, name=None, folder=None, curriculum="move"):
        self.cur = json.loads((ROOT / "docs" / "curriculum" / f"{curriculum}.json").read_text(encoding="utf-8"))
        self.name = name or os.environ.get("CS_LEARNER") or "learner"
        self.dir = pathlib.Path(folder or os.environ.get("CS_LEARNER_DIR") or ROOT / ".harness" / "learner")
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / f"{self.name}.json"
        self.lock = threading.Lock()
        self.data = {"name": self.name, "service": self.cur["service"]["name"], "module": None, "goal": None,
                     "features": [], "techs": {}, "arch": [], "questions": [], "common": {}}
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
            except Exception:
                pass
        self.last = {}            # 상태 변수의 마지막 관측값
        self.rerun = False         # 페이지가 한 번 이상 다시 실행됨
        self.request = ""         # 지금 요구사항(학습자 말)

    # ---------- 저장 ----------
    def save(self):
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.data))

    # ---------- 커리큘럼 ----------
    def module_of_tech(self, tech):
        for p in self.cur["parts"]:
            for m in p["modules"]:
                for g in m["goals"]:
                    if tech in g["techs"]:
                        return m["id"]
        return None

    def set_module(self, module, goal=None):
        with self.lock:
            self.data["module"], self.data["goal"] = module, goal
            for p in self.cur["parts"]:
                for m in p["modules"]:
                    if m["id"] == module and m.get("arch") and m["arch"] not in self.data["arch"]:
                        pass   # 아키텍처 단계는 실제 관측으로만 켠다(아래 observe)
            self.save()

    # ---------- 기술 켜기 ----------
    def _on(self, tech, state, ev, summary, out):
        t = self.data["techs"].get(tech)
        rank = {"impl": 1, "interpreted": 2, "observed": 3}
        if t and rank.get(t["state"], 0) >= rank.get(state, 0):
            return
        rec = {"state": state, "ts": time.time(), "event": ev.get("id"), "summary": summary,
               "module": self.data.get("module") or self.module_of_tech(tech), "goal": self.data.get("goal"), "request": self.request}
        if t:
            rec["ts"] = t["ts"]
        self.data["techs"][tech] = rec
        out.append({"tech": tech, "name": self.cur["techs"].get(tech, {}).get("name", tech), **rec})

    def _arch(self, stage, out):
        if stage not in self.data["arch"]:
            self.data["arch"].append(stage)
            out.append({"arch": stage})

    def observe(self, ev):
        """계측 이벤트 하나를 보고 새로 켜진 기술 목록을 돌려준다."""
        t, d = ev.get("type"), ev.get("data") or {}
        out = []
        with self.lock:
            if t == "HTTP_RESPONSE" and (d.get("status") or 0) < 400 and d.get("file") and not d["file"].startswith(("_mockups/", "videos/thumbs/")):
                f = d["file"]
                self._on("http", "observed", ev, f"HTTP 응답 {d.get('status')} · {f}", out)
                if f.endswith(".html"):
                    self._on("html", "observed", ev, f"{f} 를 받아 DOM 을 만듦", out)
                    self._arch("static", out)
                if f.endswith(".css"):
                    self._on("css", "observed", ev, f"{f} 적용", out)
            elif t == "VIDEO_CHUNK":
                self._on("video", "observed", ev, f"{d.get('file')} Range 요청 {d.get('bytes')}바이트", out)
            elif t == "DOM_EVENT":
                if d.get("event") == "timeupdate":
                    self._on("video", "observed", ev, f"timeupdate 초당 {d.get('rate')}회", out)
                elif d.get("by") == "사용자" and not d.get("media"):     # 영상 내부 이벤트(play 등)는 사용자 조작이 아니다
                    self._on("js", "observed", ev, f"{d.get('event')} 처리 코드 실행", out)
                    self._on("listener", "observed", ev, f"{d.get('event')} → 리스너 실행", out)
                    if d.get("waited") is not None:
                        self._on("eventloop", "observed", ev, f"이벤트가 {d.get('waited')}ms 기다린 뒤 처리", out)
                    self._arch("interaction", out)
            elif t == "DOM_CHANGE":
                self._on("dom", "observed", ev, f"DOM 변경 · {d.get('el', '')}", out)
                self._on("render", "interpreted", ev, "DOM 변경 뒤 화면을 다시 그림(해석)", out)
            elif t == "TRACE_END" and d.get("timer"):
                self._on("time", "observed", ev, "타이머 실행 간격 관측", out)
            elif t == "STATE":
                name, before, after = d.get("name", ""), str(d.get("before", "")), str(d.get("after", ""))
                if name and not name[:1].isupper():
                    if before == "(아직 없음)" and name in self.last:     # 페이지가 다시 실행되어 변수가 새로 선언됨(새로고침)
                        self.rerun = True
                        prev = self.last.get(name)
                        if prev and prev not in EMPTY and after.strip() in EMPTY:
                            self._on("volatile", "observed", ev, f"새로고침 뒤 {name}: {prev} → {after}", out)
                    self.last[name] = after
                    self._on("state", "observed", ev, f"{name}: {before} → {after}", out)
                    self._on("variable", "observed", ev, f"변수 {name}", out)
                    self._on("memory", "observed", ev, f"메모리의 {name} = {after}", out)
                    if after.startswith("["):
                        self._on("array", "observed", ev, f"{name} = {after}", out)
                    if after.startswith("{") or ("{" in after and after.startswith("[")):
                        self._on("object", "observed", ev, f"{name} = {after}", out)
            elif t == "STORAGE":
                v = str(d.get("value", ""))
                if d.get("op") in ("저장", "읽기"):
                    self._on("localstorage", "observed", ev, f"localStorage {d.get('op')}: {d.get('key')} = {v}", out)
                    self._arch("storage", out)
                if v[:1] in "[{":
                    self._on("json", "observed", ev, f"{d.get('key')} 를 JSON 문자열로 {d.get('op')}", out)
                if d.get("op") == "읽기" and (self.rerun or self.data["techs"].get("volatile")) and v not in EMPTY:
                    self._on("persist", "observed", ev, f"새로고침 뒤 localStorage 에서 {d.get('key')} = {v} 복원", out)
            elif t == "CHOICE":
                if any(o.get("img") for o in d.get("options") or []):
                    self._on("prototype", "impl", ev, "디자인 방향 · 와이어프레임 비교", out)
                    self._on("uiux", "impl", ev, f"{d.get('question', '')}", out)
            elif t == "CONTEXT" and d.get("kind") == "goal":
                self.request = d.get("text", "")
                self._on("requirements", "impl", ev, f"요구사항: {self.request}", out)
            elif t == "BUILT":
                self.data["features"].append({"module": self.data.get("module"), "goal": self.data.get("goal"), "request": self.request,
                                              "built": d.get("text", ""), "ts": time.time()})
                out.append({"feature": d.get("text", "")})
            elif t == "QUESTION":
                self.data["questions"].append({"text": d.get("text", ""), "module": self.data.get("module"), "ts": time.time()})
            if out:
                self.save()
        return out
