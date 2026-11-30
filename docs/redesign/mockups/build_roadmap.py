# -*- coding: utf-8 -*-
"""누적형 교육 로드맵(기획안 03_교육계통도_기획안.pdf 7쪽 구조) — 수업 화면에서 펼쳐 보는 시안."""
import pathlib, sys
H = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1])
D, W, N = "done", "now", ""
PARTS = [
 ("PART 01", "웹 서비스", "브라우저에서 하나의 서비스가 어떻게 작동하는지", "#2f6fdf", [
   ("1.1", "서비스 구상", "요구사항 · 첫 화면", [("요구사항", D), ("UI/UX", D), ("와이어프레임", D)], D),
   ("1.2", "화면 구현", "HTML · CSS", [("HTML", D), ("CSS", D), ("HTTP", D), ("렌더링", D)], D),
   ("1.3", "사용자 인터랙션", "이벤트 · DOM · 상태", [("JavaScript", D), ("DOM", D), ("Event Listener", D), ("이벤트 루프", D), ("상태", D)], D),
   ("1.4", "운동 기록", "배열 · 객체", [("변수", D), ("배열", D), ("객체", N), ("JSON", W)], W),
   ("1.5", "브라우저 저장", "휘발성 · 영속성", [("메모리", D), ("휘발성", W), ("영속성", W), ("localStorage", W)], W),
   ("1.6", "반응형 웹", "다양한 화면 크기", [("Viewport", N), ("Media Query", N)], N)]),
 ("PART 02", "백엔드 · 모바일", "여러 사람이 이용하는 시스템으로", "#0f8f7a", [
   ("2.1", "서버 및 API", "외부 프로그램 통신", [("API", N), ("REST", N)], N),
   ("2.2", "데이터베이스", "저장 · 조회", [("SQL", N), ("CRUD", N)], N),
   ("2.3", "회원 및 공유", "인증 · 접근 제어", [("인증", N), ("Token", N)], N),
   ("2.4", "클라우드 배포", "외부 접속", [("DNS", N), ("HTTPS", N)], N),
   ("2.5", "모바일 앱", "별도 클라이언트", [("Flutter", N), ("SDK", N)], N),
   ("2.6", "카메라 · 동기화", "하드웨어 · 데이터", [("Permission", N), ("Frame", N)], N)]),
 ("PART 03", "AI 기능 확장", "새 기술로 차별화된 가치를", "#7a4fd6", [
   ("3.1", "모델 추론", "기존 모델 활용", [], N), ("3.2", "관절 좌표 추출", "영상 → 좌표", [], N), ("3.3", "동작 비교", "정규화 · 유사도", [], N),
   ("3.4", "성과 기록", "분석 결과 통합", [], N), ("3.5", "AI 시스템 개론", "학습 · 추론 · LLM", [], N)]),
]
COMMON = [("Git", N), ("요구사항 정의", D), ("디버깅", W), ("테스트", N), ("리팩터링", N), ("보안", N), ("컨텍스트 관리", N), ("문서화", N)]
CSS = """*{box-sizing:border-box}html,body{margin:0;width:1920px;height:1080px;overflow:hidden;font-family:'Noto Sans KR',sans-serif;background:#eef1f6;color:#182234}
.wrap{position:absolute;inset:24px 36px;background:#fff;border-radius:22px;box-shadow:0 8px 30px rgba(20,24,33,.08);padding:26px 34px;display:flex;flex-direction:column}
.hd{display:flex;align-items:flex-end;gap:16px}.hd .k{font-size:13px;font-weight:800;color:#2f6fdf;letter-spacing:.06em}.hd h2{margin:2px 0 0;font-size:28px}
.hd .s{color:#6b7488;font-size:15px;margin-left:6px}
.lg{margin-left:auto;display:flex;gap:16px;font-size:13.5px;color:#4a5468;align-items:center}.lg i{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:6px;vertical-align:-2px}
.growth{display:flex;align-items:center;gap:10px;margin:18px 0 8px;font-size:14px;color:#4a5468}
.growth span{border-radius:999px;padding:5px 14px;border:2px solid #d7dde8;font-weight:700}.growth span.on{border-color:#2f6fdf;background:#2f6fdf;color:#fff}.growth span.now{border-color:#ff5a5f;color:#d23c41}.growth i{color:#b6bfce;font-style:normal}
.parts{flex:1;display:flex;flex-direction:column;justify-content:space-evenly;padding-top:18px}
.part{display:grid;grid-template-columns:200px 1fr;gap:18px;position:relative}
.ph .pk{font-size:13px;font-weight:800;letter-spacing:.05em}.ph h3{margin:2px 0 6px;font-size:24px}.ph p{margin:0;color:#6b7488;font-size:14.5px;line-height:1.5}
.mods{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;position:relative}
.m{min-height:150px;border:2px solid #dfe4ee;border-radius:14px;padding:16px 16px;background:#f7f9fc;position:relative;z-index:2}
.m .t{font-size:18px;font-weight:800}.m .t b{color:#9aa4b6;margin-right:6px}.m .d{font-size:14px;color:#6b7488;margin:3px 0 12px}
.m.done{background:#fff;border-color:#2f6fdf}.m.now{background:#fff;border-color:#ff5a5f;box-shadow:0 0 0 4px rgba(255,90,95,.12)}
.m.dim{opacity:.55}
.chips{display:flex;flex-wrap:wrap;gap:5px}.c{font-size:13.5px;font-weight:700;border-radius:8px;padding:2px 8px;border:1.5px dashed #c3cad8;color:#8a93a6}
.c.done{border:1.5px solid #2f6fdf;background:#2f6fdf;color:#fff}.c.now{border:1.5px solid #ff5a5f;color:#d23c41;background:#fff}
.band{position:absolute;z-index:1;border-radius:18px;background:rgba(47,111,223,.06);border:2.5px solid #2f6fdf}
.band .bt{position:absolute;left:14px;top:-15px;font-size:14px;font-weight:800;padding:3px 12px;border-radius:999px;background:#2f6fdf;color:#fff}
.pin{position:absolute;z-index:5;font-size:13px;font-weight:800;color:#fff;background:#ff5a5f;border-radius:999px;padding:3px 10px;box-shadow:0 4px 12px rgba(255,90,95,.35)}
.common{margin-top:auto;border-top:1px solid #e6eaf1;padding-top:14px;display:flex;align-items:center;gap:14px}
.common .lb{font-size:14px;font-weight:800;color:#4a5468;width:200px}.common small{color:#8a93a6;font-size:12.5px;margin-left:auto}"""
body = ""
for pk, name, goal, col, mods in PARTS:
    ms = ""
    for no, t, d, chips, st in mods:
        cs = "".join(f'<span class="c {s}">{c}</span>' for c, s in chips)
        cls = st or ("dim" if pk != "PART 01" else "")
        ms += f'<div class="m {cls}" id="m{no.replace(".", "_")}"><div class="t"><b>{no}</b>{t}</div><div class="d">{d}</div><div class="chips">{cs}</div></div>'
    body += f'<div class="part"><div class="ph"><div class="pk" style="color:{col}">{pk}</div><h3>{name}</h3><p>{goal}</p></div><div class="mods" id="{pk[-1]}">{ms}</div></div>'
common = "".join(f'<span class="c {s}">{c}</span>' for c, s in COMMON)
js = """const q=id=>document.getElementById(id).getBoundingClientRect(),W=document.querySelector('.wrap').getBoundingClientRect();
const a=q('m1_1'),b=q('m1_5');
document.querySelector('.wrap').insertAdjacentHTML('beforeend',`<div class="band" style="left:${a.left-W.left-8}px;top:${a.top-W.top-10}px;width:${b.right-a.left+16}px;height:${b.bottom-a.top+20}px"><span class="bt">오늘 수업 · 1차시 · 1.1 ~ 1.5</span></div>`);
const p=q('m1_5');document.querySelector('.wrap').insertAdjacentHTML('beforeend',`<span class="pin" style="left:${p.right-W.left-96}px;top:${p.top-W.top-12}px">📍 지금 여기</span>`);"""
doc = f"""<!doctype html><html lang='ko'><head><meta charset='utf-8'><style>{CSS}</style></head><body><div class="wrap">
<div class="hd"><div><div class="k">MOVE 운동 서비스 · 누적 교육 로드맵</div><h2>내가 만든 기능과 배운 기술</h2></div><span class="s">구현한 기능과 실제로 관측한 기술만 켜진다</span>
<div class="lg"><span><i style="background:#2f6fdf"></i>구현·관측함</span><span><i style="border:2px solid #ff5a5f"></i>지금</span><span><i style="border:2px dashed #c3cad8"></i>아직</span></div></div>
<div class="growth"><b style="margin-right:6px">서비스 구조</b><span class="on">정적 웹</span><i>→</i><span class="on">인터랙션</span><i>→</i><span class="now">데이터 저장</span><i>→</i><span>서버 · API</span><i>→</i><span>데이터베이스</span><i>→</i><span>모바일 앱</span><i>→</i><span>AI 동작 비교</span></div>
<div class="parts">{body}</div>
<div class="common"><span class="lb">공통 실무 기술</span><div class="chips">{common}</div><small>필요가 생긴 순간에 켜짐 · 디버깅: 새로고침 후 기록이 사라진 원인을 찾을 때</small></div>
</div><script>{js}</script></body></html>"""
(H / "07_교육로드맵.html").write_text(doc, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(channel="msedge", headless=True); pg = br.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto((H / "07_교육로드맵.html").as_uri()); pg.wait_for_timeout(600); pg.screenshot(path=str(OUT / "07_교육로드맵.png")); br.close()
print("ok")
