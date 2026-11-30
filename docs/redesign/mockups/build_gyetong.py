# -*- coding: utf-8 -*-
"""실무 계통도(역방향): 위 = 고급(요구사항·생각 정리), 아래 = 저급(하드웨어). 가로 = MOVE 기능을 만드는 순서."""
import pathlib, sys, json
H = pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1])
FEATS = [("①", "운동 영상 목록"), ("②", "골라서 재생"), ("③", "진행률 · 남은 시간"), ("④", "운동 완료 표시"), ("⑤", "다시 열어도 남는 기록"), ("⑥", "친구와 기록 공유"), ("⑦", "운동 동작 비교")]
LAYERS = [("요구사항 · 생각 정리", "무엇을, 왜"), ("서비스 설계", "화면 흐름 · 데이터"), ("코드", "웹 언어"), ("브라우저", "실행 환경"),
          ("네트워크 · 서버", "주고받기"), ("운영체제", "프로세스 · 파일"), ("하드웨어", "CPU · 메모리 · 디스크")]
# 칸: (층, 기능) → [(이름, 상태)]  상태: done 구현·관측함 / now 지금 / next 다음 차시 / deep 궁금하면 파고들기
D, W, X, P = "done", "now", "next", "deep"
C = {
 (0,0):[("목적 · 대상 사용자",D),("요구사항 정의",D)], (0,1):[("우선순위",D)], (0,2):[("요구사항 추가",D)], (0,3):[("요구사항 추가",D)], (0,4):[("새로 발견한 요구사항",W)], (0,5):[("공유 범위 정하기",X)], (0,6):[("정확도 기준",P)],
 (1,0):[("와이어프레임",D),("디자인 방향",D)], (1,1):[("상태 정의 · 고른 운동",D)], (1,2):[("표시 위치",D)], (1,3):[("완료 데이터",D)], (1,4):[("저장 범위 · 이 기기",W)], (1,5):[("데이터 모델 · 권한",X)], (1,6):[("동의 화면",P)],
 (2,0):[("HTML",D),("CSS",D)], (2,1):[("JavaScript",D)], (2,2):[("JavaScript",D)], (2,3):[("JavaScript",D)], (2,4):[("JSON",W)], (2,5):[("fetch",X),("SQL",X)], (2,6):[("모델 호출",P)],
 (3,0):[("DOM",D),("렌더링 엔진",D)], (3,1):[("이벤트 · 리스너",D),("상태 · 메모리",D)], (3,2):[("video 요소",D),("timeupdate",D)], (3,3):[("DOM 변경",D)], (3,4):[("휘발성",W),("localStorage",W)], (3,5):[("CORS",X)], (3,6):[("카메라 API · 권한",P)],
 (4,0):[("HTTP 요청·응답",D)], (4,1):[("Range 요청 · 버퍼",D)], (4,5):[("API · 서버",X),("데이터베이스",X),("DNS · TCP/IP",P)], (4,6):[("추론 서버",P)],
 (5,1):[("영상 디코딩 프로세스",P)], (5,2):[("타이머 스케줄링",P)], (5,4):[("파일 시스템 · 브라우저 프로필",P)], (5,5):[("서버 프로세스",P)],
 (6,1):[("GPU 디코딩",P)], (6,3):[("화면 출력",P)], (6,4):[("RAM vs 디스크",P)], (6,6):[("GPU 연산",P)],
}
CSS = """*{box-sizing:border-box}html,body{margin:0;width:1920px;height:1080px;overflow:hidden;font-family:'Noto Sans KR',sans-serif;background:#eef1f6;color:#141821}
.wrap{position:absolute;inset:24px 36px;background:#fff;border-radius:22px;box-shadow:0 8px 30px rgba(20,24,33,.08);padding:24px 30px}
.hd{display:flex;align-items:baseline;gap:16px}.hd h2{margin:0;font-size:26px}.hd span{color:#7b8496;font-size:15px}
.lg{margin-left:auto;display:flex;gap:14px;font-size:13.5px;color:#5b6474;align-items:center}.lg i{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:5px;vertical-align:-2px}
.body{display:grid;grid-template-columns:56px 1fr;gap:10px;margin-top:16px;height:930px}
.axis{display:flex;flex-direction:column;align-items:center;justify-content:space-between;padding:44px 0 6px;font-size:13px;font-weight:800;color:#4f6bff}
.axis .ln{flex:1;width:4px;margin:8px 0;border-radius:4px;background:linear-gradient(#4f6bff,#c9d0dc);position:relative}
.axis .ln::after{content:"";position:absolute;left:-7px;bottom:-4px;border:9px solid transparent;border-top:12px solid #c9d0dc;border-bottom:0}
.axis b{writing-mode:vertical-rl;letter-spacing:.15em}
.g{position:relative;display:grid;grid-template-columns:176px repeat(7,1fr);grid-template-rows:44px repeat(7,1fr)}
.ch{font-size:14.5px;font-weight:700;color:#3a4254;display:flex;align-items:center;justify-content:center;gap:6px;border-bottom:2px solid #e3e7ef;text-align:center;line-height:1.25}
.ch b{color:#4f6bff}
.rh{display:flex;flex-direction:column;justify-content:center;padding-left:4px;border-right:2px solid #e3e7ef;position:relative;z-index:2}.rh span{font-size:16px;font-weight:800}.rh small{color:#7b8496;font-size:12.5px}
.cell{border-bottom:1px solid #f0f2f6;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;padding:5px;position:relative;z-index:2}
.n{border-radius:9px;padding:4px 10px;font-size:13.5px;font-weight:600;border:2px solid #dfe4ee;background:#fff;white-space:nowrap}
.n.done{background:#4f6bff;border-color:#4f6bff;color:#fff}.n.now{background:#fff;border-color:#ff5a5f;color:#d23c41;box-shadow:0 0 0 4px rgba(255,90,95,.15)}
.n.next{border-style:dashed;border-color:#9aa7ff;color:#5b6474}.n.deep{border-style:dotted;color:#a3aab8;background:#fafbfd}
.band{position:absolute;border-radius:16px;z-index:0}
.band.today{background:rgba(79,107,255,.06);border:2.5px solid #4f6bff}
.band .bt{position:absolute;right:14px;bottom:12px;font-size:14px;font-weight:800;padding:3px 12px;border-radius:999px;background:#4f6bff;color:#fff}
.pin{position:absolute;z-index:5;font-size:13px;font-weight:800;color:#fff;background:#ff5a5f;border-radius:999px;padding:3px 10px;box-shadow:0 4px 12px rgba(255,90,95,.35)}
.dig{position:absolute;z-index:1;border-left:2px dashed #c9d0dc}"""
g = '<div class="g" id="g"><div></div>' + "".join(f'<div class="ch"><b>{a}</b>{b}</div>' for a, b in FEATS)
for li, (nm, sub) in enumerate(LAYERS):
    g += f'<div class="rh" id="r{li}"><span>{nm}</span><small>{sub}</small></div>'
    for fi in range(7):
        ns = "".join(f'<span class="n {s}">{t}</span>' for t, s in C.get((li, fi), []))
        g += f'<div class="cell" id="c{li}_{fi}">{ns}</div>'
g += "</div>"
js = """const g=document.getElementById('g'),R=g.getBoundingClientRect(),q=id=>document.getElementById(id).getBoundingClientRect();
const a=q('c0_0'),b=q('c4_4');
g.insertAdjacentHTML('afterbegin',`<div class="band today" style="left:${a.left-R.left-4}px;top:${a.top-R.top-4}px;width:${b.right-a.left+8}px;height:${b.bottom-a.top+8}px"><span class="bt">오늘 수업 · 1차시 · 기능 ①~⑤ · 브라우저·HTTP 층까지</span></div>`);
const p=q('c0_4');g.insertAdjacentHTML('beforeend',`<span class="pin" style="left:${p.right-R.left-92}px;top:${p.top-R.top+4}px">📍 지금 여기</span>`);"""
doc = f"""<!doctype html><html lang='ko'><head><meta charset='utf-8'><style>{CSS}</style></head><body><div class="wrap">
<div class="hd"><h2>실무 계통도 · MOVE 운동 서비스</h2><span>요구사항에서 시작해, 필요할 때 아래 층으로 파고든다</span>
<div class="lg"><span><i style="background:#4f6bff"></i>구현·관측함</span><span><i style="border:2px solid #ff5a5f"></i>지금</span><span><i style="border:2px dashed #9aa7ff"></i>다음 차시</span><span><i style="border:2px dotted #b9c0cc"></i>궁금하면 파고들기</span></div></div>
<div class="body"><div class="axis"><span>고급</span><div class="ln"></div><span>저급</span></div>{g}</div></div><script>{js}</script></body></html>"""
(H / "07_실무계통도.html").write_text(doc, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(channel="msedge", headless=True); pg = br.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto((H / "07_실무계통도.html").as_uri()); pg.wait_for_timeout(600); pg.screenshot(path=str(OUT / "07_실무계통도.png")); br.close()
print("ok")
