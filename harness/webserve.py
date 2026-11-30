# -*- coding: utf-8 -*-
"""브라우저 프로그램(HTML·CSS·JavaScript) 실행기. workspace 의 정적 파일을 내보내면서 브라우저 안에서 일어난 일을 Studio 로 보낸다.
(직접 쓰지 않는다. `python harness/run.py web workspace` 가 이걸 띄운다.)

- 파일 요청·응답(브라우저가 실제로 받아 간 파일)을 Studio 로 보낸다. 영상은 구간 요청(Range)을 지원한다.
- HTML 에는 계측 스크립트(harness/web/trace.js)를 넣고, workspace 의 .js 파일에는 맨 위 한 줄에
  "이 파일의 맨 바깥 함수·변수 목록" 을 알려 주는 호출을 붙인다(줄 번호는 바뀌지 않는다).
  → 브라우저 안의 이벤트, 함수 호출(인자·반환값), 변수(상태) 변화, 화면(DOM) 변화, 오류가 실제 값으로 Studio 에 나온다.
- poke.py 가 보낸 조작(누르기·입력·읽기)을 페이지에 전달하고 결과를 돌려준다.
"""
import os, re, sys, json, time, queue, pathlib, threading, itertools, mimetypes, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote, parse_qs

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN = pathlib.Path(os.environ.get("CS_HARNESS_RUN") or ROOT / ".harness")
WS = (ROOT / "workspace").resolve()
TRACE_JS = ROOT / "harness" / "web" / "trace.js"
DOC = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else WS
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("video/mp4", ".mp4")
mimetypes.add_type("video/webm", ".webm")


def studio():
    return "http://127.0.0.1:" + (os.environ.get("CS_STUDIO_PORT") or (RUN / "port.txt").read_text(encoding="utf-8").strip())


Q = queue.Queue()


def emit(t, data, status="ok"):
    Q.put({"type": t, "data": data, "status": status})


def sender():
    while True:
        b = [Q.get()]
        time.sleep(0.05)
        while not Q.empty() and len(b) < 300:
            b.append(Q.get_nowait())
        try:
            urllib.request.urlopen(urllib.request.Request(studio() + "/batch", data=json.dumps({"events": b}, ensure_ascii=False).encode("utf-8"),
                                                          headers={"Content-Type": "application/json"}), timeout=3).read()
        except Exception as e:
            sys.stderr.write(f"[webserve] Studio 전송 실패: {e}\n")


FN = re.compile(r"^(?:async\s+)?function\s*\*?\s*((?:[^\W\d]|\$)[\w$]*)\s*\(([^)]*)\)", re.M)
VAR = re.compile(r"^(?:let|var|const)\s+((?:[^\W\d]|\$)[\w$]*)\s*=", re.M)


def instrument_js(rel, text):
    fns = []
    for m in FN.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        params = [re.split(r"[=\s]", p.strip())[0] for p in m.group(2).split(",") if p.strip()]
        fns.append([m.group(1), line, params])
    vs = list(dict.fromkeys(VAR.findall(text)))
    head = f"window.__cs&&__cs.wrap({json.dumps(rel)},{json.dumps(fns)},{json.dumps(vs)});"
    return head + text + f"\n;window.__cs&&__cs.loaded({json.dumps(rel)});\n"


tseq = itertools.count(1)
CMDS, RESULTS, cmd_lock, cid = [], {}, threading.Lock(), itertools.count(1)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, o, code=200):
        self._send(code, json.dumps(o, ensure_ascii=False).encode("utf-8"))

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/__cs/ev":                       # 페이지 안 계측이 보낸 실제 실행 이벤트 → Studio
            for e in self._body().get("events", []):
                Q.put(e)
            return self._json({"ok": True})
        if u.path == "/__cs/cmd":                      # poke.py → 페이지
            b = self._body()
            with cmd_lock:
                b["id"] = next(cid)
                CMDS.append(b)
            emit("POKE", {"id": b["id"], "op": b.get("op"), "target": b.get("target", ""), "text": b.get("text", "")})
            return self._json({"id": b["id"]})
        if u.path == "/__cs/result":                   # 페이지 → poke.py
            b = self._body()
            RESULTS[int(b.get("id", 0))] = b
            return self._json({"ok": True})
        self._json({"error": "404"}, 404)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/__cs/trace.js":
            return self._send(200, TRACE_JS.read_bytes(), "text/javascript; charset=utf-8")
        if u.path == "/__cs/next":
            with cmd_lock:
                c = CMDS.pop(0) if CMDS else None
            return self._json({"cmd": c})
        if u.path == "/__cs/result":
            r = RESULTS.pop(int(q.get("id", ["0"])[0]), None)
            return self._json({"result": r})
        rel = unquote(u.path).lstrip("/") or "index.html"
        p = (DOC / rel).resolve()
        if p.is_dir():
            p = p / "index.html"
        rng = self.headers.get("Range")
        trace = None
        if not rng:                                    # 영상의 구간 요청은 하나하나 올리지 않는다(첫 요청만)
            trace = f"W{next(tseq)}"
            emit("HTTP_REQUEST", {"trace": trace, "method": self.command, "path": u.path, "client": "브라우저"})
        t0 = time.time()
        if DOC not in p.parents or not p.is_file():
            body = "파일이 없습니다: /" + rel
            self._send(404, body.encode("utf-8"), "text/plain; charset=utf-8")
            if trace:
                emit("HTTP_RESPONSE", {"trace": trace, "status": 404, "content_type": "text/plain", "body": body, "ms": 0}, "error")
            return
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        data = p.read_bytes()
        relws = p.relative_to(WS).as_posix() if WS in p.parents else p.name
        if p.suffix == ".html" and not relws.startswith("_mockups/"):   # 갈림길 예시 그림은 서비스가 아니므로 계측하지 않는다
            t = data.decode("utf-8", "replace")
            tag = '<script src="/__cs/trace.js"></script>'
            m = re.search(r"<head[^>]*>", t, re.I)
            t = (t[:m.end()] + tag + t[m.end():]) if m else tag + t
            data, ctype = t.encode("utf-8"), "text/html; charset=utf-8"
        elif p.suffix == ".js":
            data, ctype = instrument_js(relws, data.decode("utf-8", "replace")).encode("utf-8"), "text/javascript; charset=utf-8"
        elif p.suffix == ".css":
            ctype = "text/css; charset=utf-8"
        size = p.stat().st_size
        if rng and ctype.startswith(("video", "audio")):
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            a = int(m.group(1) or 0)
            b = min(int(m.group(2)) if m.group(2) else size - 1, size - 1)
            self._send(206, data[a:b + 1], ctype, {"Content-Range": f"bytes {a}-{b}/{size}", "Accept-Ranges": "bytes"})
            emit("VIDEO_CHUNK", {"file": p.name, "start": a, "end": b, "bytes": b - a + 1, "total": size, "ms": round((time.time() - t0) * 1000, 1)})
            return
        self._send(200, data, ctype, {"Accept-Ranges": "bytes"} if ctype.startswith(("video", "audio")) else None)
        if trace:
            emit("HTTP_RESPONSE", {"trace": trace, "status": 200, "content_type": ctype, "body": f"({ctype}, {size}바이트)",
                                   "ms": round((time.time() - t0) * 1000, 1), "file": relws})


def main():
    threading.Thread(target=sender, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    (RUN / "app_url.txt").write_text(url, encoding="utf-8")
    emit("PROCESS_START", {"pid": os.getpid(), "script": "(브라우저 프로그램) " + (DOC.relative_to(WS).as_posix() if DOC != WS else "workspace")})
    emit("APP_URL", {"url": url, "port": srv.server_address[1], "kind": "web"})
    print(f"브라우저 프로그램 주소 {url}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
