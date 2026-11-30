# -*- coding: utf-8 -*-
"""개편 시안(정적 HTML → PNG). 실제 화면이 아니라 방향 확정용 시안이다."""
import pathlib, sys
H = pathlib.Path(__file__).parent
T = {k: (H / "thumbs" / f"{k}.jpg").as_uri() for k in ("lunge", "wallball", "warmup", "ropes", "pushup", "yoga")}
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)

BASE = """
*{box-sizing:border-box}html,body{margin:0;width:1920px;height:1080px;overflow:hidden}
body{font-family:'Noto Sans KR',sans-serif;background:#eef1f6;color:#141821;-webkit-font-smoothing:antialiased}
.app{position:absolute;inset:0;display:grid;grid-template-rows:72px 1fr;}
/* 상단: 서비스와 지금 만드는 기능 */
.top{display:flex;align-items:center;gap:22px;padding:0 36px;background:#fff;border-bottom:1px solid #e3e7ef}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:17px;letter-spacing:.02em;color:#2b3445}
.brand i{width:28px;height:28px;border-radius:8px;background:linear-gradient(135deg,#4f6bff,#7a5cff);display:inline-block}
.goal{display:flex;align-items:center;gap:12px;font-size:17px;color:#5b6474}
.goal b{color:#141821;font-weight:700}.goal .sep{color:#c4cad6}
.goal .now{background:#eef2ff;color:#3b4fe0;font-weight:700;padding:6px 14px;border-radius:999px;font-size:16px}
.topr{margin-left:auto;display:flex;align-items:center;gap:12px}
.pill{border:1px solid #dfe4ee;border-radius:999px;padding:8px 16px;font-size:15px;color:#3a4254;background:#fff;display:flex;align-items:center;gap:8px}
.pill .n{background:#141821;color:#fff;border-radius:999px;padding:1px 8px;font-size:13px;font-weight:700}
.dots{display:flex;gap:6px}.dots span{width:9px;height:9px;border-radius:50%;background:#d5dae4}.dots span.on{background:#4f6bff}.dots span.done{background:#9aa7ff}
/* 본문 */
.body{display:grid;gap:24px;padding:24px 36px 28px;min-height:0}
.card{background:#fff;border-radius:22px;box-shadow:0 1px 2px rgba(20,24,33,.04),0 8px 30px rgba(20,24,33,.06);min-height:0;position:relative}
.svc{padding:14px;display:flex;flex-direction:column}
.svcbar{display:flex;align-items:center;gap:10px;padding:2px 6px 12px;font-size:14px;color:#7b8496}
.svcbar .d{width:11px;height:11px;border-radius:50%;background:#e5e8ef}
.svcbar .run{margin-left:10px;display:flex;align-items:center;gap:7px;color:#3a4254}.svcbar .run::before{content:"";width:8px;height:8px;border-radius:50%;background:#22c55e}
.svcbar .open{margin-left:auto;color:#4f6bff;font-weight:600}
.screen{flex:1;border-radius:14px;overflow:hidden;position:relative;min-height:0}
/* 대화 */
.chat{display:flex;flex-direction:column;padding:22px 24px 18px}
.chat h4{margin:0 0 14px;font-size:15px;color:#7b8496;font-weight:600;display:flex;align-items:center;gap:10px}
.msgs{flex:1;display:flex;flex-direction:column;gap:14px;overflow:hidden;justify-content:flex-end}
.m{max-width:88%;font-size:18px;line-height:1.6}
.m.t{display:grid;grid-template-columns:40px 1fr;gap:12px;align-items:start}
.av{width:40px;height:40px;border-radius:12px;background:linear-gradient(135deg,#4f6bff,#7a5cff);display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800;font-size:15px}
.m.t .bb{background:#f3f5fa;border-radius:4px 18px 18px 18px;padding:12px 16px}
.m.t .who{font-size:13px;color:#7b8496;font-weight:600;margin-bottom:2px}
.m.s{align-self:flex-end;background:#141821;color:#fff;border-radius:18px 4px 18px 18px;padding:12px 18px}
.m.sys{align-self:center;font-size:14px;color:#7b8496;background:#f6f7fa;border-radius:999px;padding:6px 14px}
.m.sys b{color:#3a4254}
.inp{margin-top:14px;display:flex;gap:10px;align-items:center;border:1.5px solid #dfe4ee;border-radius:16px;padding:10px 10px 10px 18px}
.inp span{flex:1;color:#9aa2b1;font-size:17px}
.inp b{width:46px;height:46px;border-radius:12px;background:#4f6bff;display:flex;align-items:center;justify-content:center;color:#fff;font-size:20px}
.sugg{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}.sugg span{font-size:14px;color:#4a5263;border:1px solid #e3e7ef;border-radius:999px;padding:5px 12px;background:#fafbfd}
/* 구조 시각화 */
.viz{padding:26px 28px}
.viz h3{margin:0;font-size:22px}.viz .sub{color:#7b8496;font-size:15px;margin-top:4px}
.tag{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:700;border-radius:999px;padding:3px 10px}
.tag.obs{background:#e7f8ef;color:#13824a}.tag.obs::before{content:"";width:7px;height:7px;border-radius:50%;background:#22c55e}
.tag.inf{background:#fff4e0;color:#a15c00}.tag.con{background:#f0f1f5;color:#5b6474;border:1px dashed #b9c0cc}
.label{font-size:13px;color:#7b8496;font-weight:600;letter-spacing:.02em}
"""

# ── MOVE 서비스 화면(디자인 A: 다크 프리미엄). 학습자가 고른 방향으로 Claude 가 구현한 결과를 가정한 시안
def move_a(state="list", done=(), sel="lunge", prog=38, remain="0:05", flash=None):
    names = [("lunge", "런지", "하체", "0:08"), ("wallball", "월볼", "전신", "0:16"), ("warmup", "준비 운동", "어깨", "0:07"),
             ("ropes", "배틀 로프", "상체", "0:07"), ("pushup", "팔굽혀펴기", "가슴", "0:15"), ("yoga", "요가", "스트레칭", "0:20")]
    cards = "".join(f"""<div class="mc{' on' if k==sel else ''}{' fin' if k in done else ''}"><div class="th" style="background-image:url({T[k]})">
      <span class="du">{d}</span>{'<span class="ck">✓</span>' if k in done else ''}</div><div class="mt"><b>{n}</b><small>{c}</small></div></div>""" for k, n, c, d in names)
    cur = dict((k, (n, c, d)) for k, n, c, d in names)[sel]
    pct = int(len(done) / 6 * 100)
    return f"""<div class="move">
<style>
.move{{position:absolute;inset:0;background:#0d0f14;color:#f2f4f8;display:grid;grid-template-columns:1fr 330px;font-family:'Noto Sans KR',sans-serif}}
.mv-main{{padding:26px 30px;display:flex;flex-direction:column;gap:16px;min-width:0}}
.mv-h{{display:flex;align-items:center;gap:14px}}.mv-logo{{font-weight:900;font-size:24px;letter-spacing:.08em}}.mv-logo i{{color:#c6ff3d;font-style:normal}}
.mv-h nav{{margin-left:auto;display:flex;gap:18px;font-size:14px;color:#8b93a5}}.mv-h nav b{{color:#fff}}
.mv-hero{{position:relative;border-radius:18px;overflow:hidden;flex:1;min-height:0;background:#000 url({T[sel]}) center/cover}}
.mv-hero::after{{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0) 45%,rgba(0,0,0,.82))}}
.mv-hero .in{{position:absolute;left:24px;right:24px;bottom:18px;z-index:2}}
.mv-hero .kk{{font-size:13px;color:#c6ff3d;font-weight:700;letter-spacing:.1em}}
.mv-hero h2{{margin:2px 0 12px;font-size:32px}}
.mv-bar{{height:6px;border-radius:9px;background:rgba(255,255,255,.22)}}.mv-bar i{{display:block;height:100%;width:{prog}%;background:#c6ff3d;border-radius:9px}}
.mv-ctl{{display:flex;align-items:center;gap:14px;margin-top:12px;font-size:14px;color:#cfd4de}}
.mv-ctl .pl{{width:44px;height:44px;border-radius:50%;background:#fff;color:#000;display:flex;align-items:center;justify-content:center;font-size:16px}}
.mv-ctl .rm{{margin-left:auto;font-weight:700;color:#fff;font-size:16px}}
.mv-ctl .dn{{background:{'#c6ff3d' if flash else 'rgba(255,255,255,.14)'};color:{'#0d0f14' if flash else '#fff'};border-radius:999px;padding:9px 18px;font-weight:800;{'box-shadow:0 0 0 6px rgba(198,255,61,.25)' if flash else ''}}}
.mv-row{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}
.mc{{border-radius:12px;overflow:hidden;background:#171a22;border:2px solid transparent}}.mc.on{{border-color:#c6ff3d}}
.mc .th{{height:120px;background:center/cover;position:relative}}
.mc .du{{position:absolute;right:6px;bottom:6px;font-size:11px;background:rgba(0,0,0,.65);padding:1px 6px;border-radius:6px}}
.mc .ck{{position:absolute;inset:0;background:rgba(198,255,61,.55);display:flex;align-items:center;justify-content:center;font-size:30px;color:#0d0f14;font-weight:900}}
.mc .mt{{padding:7px 9px}}.mc b{{font-size:14px;display:block}}.mc small{{color:#8b93a5;font-size:12px}}
.mv-side{{background:#12151c;padding:26px 22px;display:flex;flex-direction:column;gap:18px}}
.mv-side h5{{margin:0;font-size:14px;color:#8b93a5;font-weight:600}}
.ring{{width:150px;height:150px;border-radius:50%;margin:4px auto;background:conic-gradient(#c6ff3d {pct*3.6}deg,#262a35 0);display:flex;align-items:center;justify-content:center}}
.ring div{{width:118px;height:118px;border-radius:50%;background:#12151c;display:flex;flex-direction:column;align-items:center;justify-content:center}}
.ring b{{font-size:30px}}.ring small{{color:#8b93a5;font-size:12px}}
.wk{{display:flex;justify-content:space-between}}.wk span{{width:30px;text-align:center;font-size:12px;color:#8b93a5}}.wk span i{{display:block;height:30px;border-radius:8px;background:#262a35;margin-bottom:4px}}.wk span i.f{{background:#c6ff3d}}
.lg div{{display:flex;justify-content:space-between;font-size:14px;padding:9px 0;border-bottom:1px solid #222631}}.lg div span{{color:#8b93a5}}
</style>
<div class="mv-main"><div class="mv-h"><div class="mv-logo">MOVE<i>.</i></div><nav><b>오늘의 운동</b><span>기록</span><span>프로그램</span></nav></div>
<div class="mv-hero"><div class="in"><div class="kk">{cur[1]} · {cur[2]}</div><h2>{cur[0]}</h2><div class="mv-bar"><i></i></div>
<div class="mv-ctl"><span class="pl">❚❚</span><span>0:03 / {cur[2]}</span><span class="rm">{remain} 남음</span><span class="dn">✓ 운동 완료</span></div></div></div>
<div class="mv-row">{cards}</div></div>
<div class="mv-side"><h5>오늘의 진행</h5><div class="ring"><div><b>{len(done)}/6</b><small>완료</small></div></div>
<h5>완료 기록</h5><div class="lg">{''.join(f'<div><b>{cur_n}</b><span>방금</span></div>' for cur_n in [dict((k, n) for k, n, c, d in names)[x] for x in done]) or '<div><span>아직 없음</span></div>'}</div></div>
</div>"""

def page(name, body_grid, html):
    doc = f"<!doctype html><html lang='ko'><head><meta charset='utf-8'><style>{BASE}.body{{grid-template-columns:{body_grid}}}</style></head><body><div class='app'>{html}</div></body></html>"
    (H / f"{name}.html").write_text(doc, encoding="utf-8")

def top(now, step):
    dots = "".join(f'<span class="{"done" if i < step else "on" if i == step else ""}"></span>' for i in range(5))
    return f"""<div class="top"><div class="brand"><i></i>CS Studio</div>
<div class="goal"><b>MOVE 운동 서비스</b><span class="sep">›</span><span class="now">{now}</span></div>
<div class="topr"><div class="dots">{dots}</div><div class="pill">🗺 지식 지도 <span class="n">{[0,2,5,7,9][step]}</span></div></div></div>"""

def svc(inner, note=""):
    return f"""<div class="card svc"><div class="svcbar"><span class="d"></span><span class="d"></span><span class="d"></span><span class="run">내가 만든 서비스 · 실행 중</span>{note}<span class="open">브라우저에서 열기 ↗</span></div><div class="screen">{inner}</div></div>"""

def chat(msgs, sugg=(), ph="Claude 에게 말하기 — 기능 요청, 질문, 아이디어 모두"):
    ms = ""
    for who, t in msgs:
        if who == "t": ms += f'<div class="m t"><div class="av">C</div><div><div class="who">Claude 선생님</div><div class="bb">{t}</div></div></div>'
        elif who == "s": ms += f'<div class="m s">{t}</div>'
        else: ms += f'<div class="m sys">{t}</div>'
    sg = f'<div class="sugg">{"".join(f"<span>{x}</span>" for x in sugg)}</div>' if sugg else ""
    return f'<div class="card chat"><div class="msgs">{ms}</div><div class="inp"><span>{ph}</span><b>➤</b></div>{sg}</div>'

# ① 서비스 구상: 디자인 방향을 대화로 고른다
def design_card(tag, title, desc, inner, on=False):
    return f"""<div class="dc{' on' if on else ''}"><div class="dimg">{inner}</div><div class="dtx"><span class="dtag">{tag}</span><b>{title}</b><p>{desc}</p></div></div>"""
mini_a = f"""<div style="position:absolute;inset:0;background:#0d0f14;padding:14px"><div style="color:#fff;font-weight:900;letter-spacing:.08em;font-size:13px">MOVE<span style="color:#c6ff3d">.</span></div>
<div style="margin-top:8px;height:118px;border-radius:10px;background:url({T['lunge']}) center/cover;position:relative"><div style="position:absolute;left:10px;bottom:8px;right:10px;height:4px;border-radius:4px;background:rgba(255,255,255,.3)"><i style="display:block;width:40%;height:100%;background:#c6ff3d;border-radius:4px"></i></div></div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:8px">{''.join(f'<div style="height:40px;border-radius:6px;background:url({T[k]}) center/cover"></div>' for k in ('wallball','warmup','ropes','yoga'))}</div></div>"""
mini_b = f"""<div style="position:absolute;inset:0;background:#f7f5f0;padding:14px;color:#1d1b17"><div style="font-weight:800;font-size:13px">move <span style="color:#ff6a3d">●</span></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px">{''.join(f'<div style="background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 2px 6px rgba(0,0,0,.08)"><div style="height:52px;background:url({T[k]}) center/cover"></div><div style="font-size:10px;padding:4px 6px;font-weight:700">{n}</div></div>' for k,n in (('lunge','런지'),('wallball','월볼'),('warmup','준비 운동'),('ropes','배틀 로프'),('pushup','팔굽혀펴기'),('yoga','요가')))}</div></div>"""
mini_c = f"""<div style="position:absolute;inset:0;background:linear-gradient(160deg,#1b2a4a,#0e1424);padding:14px;color:#fff;display:flex;flex-direction:column;align-items:center">
<div style="font-size:11px;opacity:.7;align-self:flex-start">MOVE · 타이머</div><div style="width:108px;height:108px;border-radius:50%;margin-top:6px;background:conic-gradient(#5eead4 250deg,rgba(255,255,255,.12) 0);display:flex;align-items:center;justify-content:center"><div style="width:88px;height:88px;border-radius:50%;background:#14203a;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800">0:05</div></div>
<div style="font-size:12px;margin-top:8px">런지 · 다음: 월볼</div><div style="display:flex;gap:6px;margin-top:8px">{''.join(f'<div style="width:36px;height:24px;border-radius:5px;background:url({T[k]}) center/cover"></div>' for k in ('lunge','wallball','warmup','ropes','yoga'))}</div></div>"""
dstyle = """<style>.dgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-top:22px}
.dc{border:2px solid #e3e7ef;border-radius:18px;overflow:hidden;background:#fff}.dc.on{border-color:#4f6bff;box-shadow:0 0 0 5px rgba(79,107,255,.14)}
.dimg{height:230px;position:relative}.dtx{padding:16px 18px}.dtx b{display:block;font-size:19px;margin:6px 0 4px}.dtx p{margin:0;color:#5b6474;font-size:15px;line-height:1.55}
.dtag{font-size:12.5px;font-weight:700;color:#4f6bff;background:#eef2ff;border-radius:999px;padding:3px 10px}
.wf{margin-top:26px;display:grid;grid-template-columns:1.2fr 1fr;gap:20px}
.wbox{border:2px dashed #c9d0dc;border-radius:16px;padding:16px;height:250px;display:grid;grid-template-columns:2fr 1fr;grid-template-rows:auto 1fr auto;gap:10px;background:#fafbfd}
.wbox div{border:1.5px solid #c9d0dc;border-radius:10px;display:flex;align-items:center;justify-content:center;color:#7b8496;font-size:14px;background:#fff}
.feat{border:1px solid #e3e7ef;border-radius:16px;padding:16px 18px}.feat .label{display:block;margin-bottom:10px}
.feat div{display:flex;align-items:center;gap:10px;font-size:16px;padding:8px 0;border-bottom:1px solid #f0f2f6}.feat div:last-child{border:0}
.feat i{font-style:normal;width:22px;height:22px;border-radius:6px;border:2px solid #c9d0dc;display:inline-block}.feat i.y{background:#4f6bff;border-color:#4f6bff}
.feat small{margin-left:auto;color:#9aa2b1;font-size:13px}</style>"""
page("01_서비스구상", "1.45fr 1fr", top("서비스 구상", 0) + f"""<div class="body"><div class="card viz">{dstyle}
<div class="label">CLAUDE 가 그린 디자인 방향 3가지</div><h3 style="margin-top:6px">어떤 느낌의 운동 서비스로 만들까요?</h3>
<div class="dgrid">{design_card('A','다크 프리미엄','영상이 화면을 채우는 몰입형. 썸네일 카드와 진행 현황', mini_a, True)}{design_card('B','밝은 카드형','잡지처럼 밝고 정돈된 목록. 고르기 쉬움', mini_b)}{design_card('C','타이머 중심','남은 시간과 다음 운동이 가장 크게. 따라 하기 집중', mini_c)}</div>
<div class="wf"><div><div class="label" style="margin-bottom:10px">와이어프레임 · A 기준</div><div class="wbox"><div style="grid-column:1/3;height:34px">상단 · 로고 · 메뉴</div><div style="grid-column:1;grid-row:2">영상 플레이어 · 진행률 · 남은 시간</div><div style="grid-column:2;grid-row:2/4">오늘의 진행 · 기록</div><div style="grid-column:1;grid-row:3;height:56px">운동 카드 6개</div></div></div>
<div class="feat"><span class="label">첫 화면에 들어갈 기능</span><div><i class="y"></i>운동 영상 목록 · 썸네일<small>필수</small></div><div><i class="y"></i>골라서 바로 재생<small>필수</small></div><div><i></i>재생 진행률 · 남은 시간<small>다음</small></div><div><i></i>운동 완료 표시<small>다음</small></div><div><i></i>기록 · 진행 현황<small>나중</small></div></div></div></div>
""" + chat([("t", "퇴근 후 집에서 영상을 따라 하는 운동 서비스를 만들어 볼게요. 먼저 화면 분위기를 정하면 좋겠어요. 세 가지 방향을 그려 봤는데, 어떤 게 끌려요?"),
            ("s", "A가 좋은데 운동 카드는 좀 더 크게 하고 싶어"),
            ("t", "좋아요. A 방향에 카드를 키워서 갈게요. 첫 버전은 <b>영상 목록과 골라서 바로 재생</b>까지만 만들고, 나머지는 써 보면서 하나씩 붙여요."),
            ("s", "응 그렇게 만들어 줘")], ("카드를 3열로 크게", "밝은 버전도 보고 싶어", "와이어프레임이 뭐야?")) + "</div>")

# ② 구현 중: 서비스 영역이 주인공, 진행은 한 줄, 관련 개념 카드 하나
building = f"""<div style="position:absolute;inset:0;background:#0d0f14;display:flex;align-items:center;justify-content:center"><div style="text-align:center;color:#8b93a5">
<div style="width:64px;height:64px;border-radius:50%;border:5px solid #262a35;border-top-color:#c6ff3d;margin:0 auto 18px"></div><div style="font-size:22px;color:#fff;font-weight:700">Claude 가 MOVE 를 만들고 있어요</div>
<div style="margin-top:8px;font-size:16px">화면 구조 → 디자인 → 동작 순서로 · 0:24</div></div></div>"""
page("02_구현중", "1.55fr 1fr", top("영상 목록 · 골라서 재생", 1) + f"""<div class="body">{svc(building)}<div style="display:grid;grid-template-rows:auto 1fr;gap:24px;min-height:0">
<div class="card viz"><span class="tag con">개념 · 기다리는 동안</span><h3 style="margin-top:12px">브라우저는 화면을 어떻게 만들까?</h3>
<div style="display:flex;align-items:center;gap:14px;margin-top:18px;font-size:16px">{''.join(f'<div style="flex:1;border:1.5px {"dashed" if i else "solid"} #c9d0dc;border-radius:14px;padding:14px;text-align:center"><b style="display:block;font-size:17px">{a}</b><span style="color:#7b8496;font-size:14px">{b}</span></div>' + ('<span style="color:#9aa2b1">→</span>' if i < 2 else '') for i, (a, b) in enumerate([("HTML", "구조"), ("CSS", "모양"), ("JavaScript", "동작")]))}</div>
<p style="color:#5b6474;font-size:15.5px;line-height:1.65;margin:16px 0 0">Claude 가 세 파일을 만들면, 브라우저가 웹 서버에 <b>HTTP 요청</b>으로 받아 <b>DOM</b>을 만들고 화면에 그립니다. 완성되면 실제로 받은 파일을 같이 볼 수 있어요.</p></div>
""" + chat([("s", "응 그렇게 만들어 줘"), ("t", "만드는 중이에요. 다 되면 왼쪽에 바로 열릴 거예요."), ("s", "HTML 이랑 CSS 는 뭐가 달라?"),
            ("t", "HTML 은 <b>무엇이 있는지</b>(제목, 영상, 카드)를, CSS 는 <b>어떻게 보이는지</b>(색, 크기, 배치)를 정해요. 지금 고른 A 디자인은 거의 CSS 몫이에요.")]) + "</div></div>")

# ③ 기능 테스트: 학습자가 완료 버튼을 누르면 흐름 노드가 실측값으로 채워진다
flow_css = """<style>.fl{display:flex;flex-direction:column;gap:0;margin-top:14px}
.nd{display:grid;grid-template-columns:40px 1fr auto;align-items:center;gap:14px;border:2px solid #e3e7ef;border-radius:14px;padding:9px 14px;background:#fff}
.nd .ic{width:40px;height:40px;border-radius:12px;background:#f0f2f7;display:flex;align-items:center;justify-content:center;font-size:20px}
.nd b{font-size:17px}.nd small{display:block;color:#7b8496;font-size:13.5px}
.nd.hot{border-color:#4f6bff;box-shadow:0 0 0 5px rgba(79,107,255,.12)}.nd.hot .ic{background:#eef2ff}
.ar{height:14px;margin-left:36px;border-left:2px solid #c9d0dc;position:relative}.ar.hot{border-color:#4f6bff}
.ar.hot::after{content:"";position:absolute;left:-7px;top:3px;width:12px;height:12px;border-radius:50%;background:#4f6bff;box-shadow:0 0 0 5px rgba(79,107,255,.2)}
.mem{display:flex;align-items:center;gap:10px;font-family:'Consolas','Noto Sans KR',monospace;font-size:16px}
.mem .v{border-radius:10px;padding:5px 12px;background:#f3f5fa}.mem .v.new{background:#4f6bff;color:#fff;font-weight:700}
.mem .old{text-decoration:line-through;color:#9aa2b1}
.legend{display:flex;gap:10px;margin-top:12px;align-items:center;font-size:13px;color:#7b8496}</style>"""
def node(ic, t, s, right="", hot=False): return f'<div class="nd{" hot" if hot else ""}"><div class="ic">{ic}</div><div><b>{t}</b><small>{s}</small></div>{right}</div>'
def arr(hot=False): return f'<div class="ar{" hot" if hot else ""}"></div>'
page("03_기능테스트", "1.55fr 1fr", top("운동 완료 표시", 2) + f"""<div class="body">{svc(move_a(done=("lunge",), flash=True, prog=62, remain="0:03"))}<div style="display:grid;grid-template-rows:auto 1fr;gap:20px;min-height:0">
<div class="card viz" style="padding:20px 24px">{flow_css}<div style="display:flex;align-items:center;gap:10px"><h3>방금 누른 「운동 완료」</h3><span class="tag obs" style="margin-left:auto">실측 · 14:02:31</span></div>
<div class="fl">{node("👆","사용자 입력","click · 「✓ 운동 완료」 버튼",'<span class="tag obs">관측</span>')}{arr(True)}
{node("⚡","이벤트 리스너","완료하기 · 0.7ms 뒤 실행",'<span class="tag obs">관측</span>')}{arr(True)}
{node("🧠","메모리 · 상태","",'<div class="mem"><span class="v old">[]</span>→<span class="v new">["런지"]</span></div>',True)}{arr()}
{node("🧩","DOM 변경","런지 카드 · 완료 기록 목록 2곳",'<span class="tag obs">관측</span>')}{arr()}
{node("🖥","화면 반영","DOM 변경 뒤 브라우저가 다시 그림",'<span class="tag inf">해석</span>')}</div>
<div class="legend"><span class="tag obs">관측</span>실제 실행에서 잰 값 <span class="tag inf">해석</span>관측에 근거한 추론</div></div>
""" + chat([("s", "운동을 완료하면 기록이 남았으면 좋겠어"), ("t", "완료 버튼을 추가하고, 누르면 카드와 오른쪽 기록에 표시할게요."),
            ("sys", "<b>구현 완료</b> · 운동 완료 표시"), ("t", "눌러 보니 <b>메모리</b>의 완료 목록에 런지가 들어갔어요. 이 기록은 지금 JavaScript 상태 변수에만 있어요. 페이지를 새로고침하면 어떻게 될까요?")],
           ("직접 새로고침해 볼게", "상태 변수가 뭐야?")) + "</div></div>")

# ④ 원인 분석: 새로고침 → 메모리가 비워지는 모습(실측)
mem_css = """<style>.cmp{display:grid;grid-template-columns:1fr 70px 1fr;align-items:center;margin-top:22px}
.box{border:2px solid #e3e7ef;border-radius:18px;padding:18px}.box h6{margin:0 0 12px;font-size:14px;color:#7b8496;font-weight:600}
.slot{border-radius:12px;background:#f3f5fa;padding:12px 14px;font-family:'Consolas','Noto Sans KR',monospace;font-size:16px;margin-top:8px;display:flex;justify-content:space-between}
.slot.gone{background:#fff1f1;color:#c0392b}.slot.gone span{text-decoration:line-through;opacity:.6}
.mid{text-align:center;color:#4f6bff;font-size:13px;font-weight:700}.mid div{font-size:30px}
.arch{margin-top:24px;display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.ac{border:2px solid #e3e7ef;border-radius:14px;padding:14px;text-align:center;font-size:15px}.ac b{display:block;font-size:16px;margin-bottom:2px}.ac small{color:#7b8496}
.ac.hot{border-color:#ef4444;background:#fff6f6}.ac.dim{border-style:dashed;color:#9aa2b1}</style>"""
page("04_원인분석", "1fr 1.15fr", top("운동 완료 표시", 2) + f"""<div class="body"><div class="card viz">{mem_css}<div style="display:flex;align-items:center;gap:10px"><h3>새로고침하면 메모리는 어떻게 될까</h3><span class="tag obs" style="margin-left:auto">실측 · 새로고침 14:03:05</span></div>
<div class="sub">페이지를 다시 불러오면 브라우저가 HTML·JS 를 다시 받아 처음부터 실행합니다.</div>
<div class="cmp"><div class="box"><h6>새로고침 전 · 메모리</h6><div class="slot"><b>완료한운동</b><span>["런지"]</span></div><div class="slot"><b>고른운동</b><span>"런지"</span></div></div>
<div class="mid"><div>↻</div>재실행</div>
<div class="box" style="border-color:#ef4444"><h6>새로고침 후 · 메모리</h6><div class="slot gone"><b>완료한운동</b><span>["런지"]</span>&nbsp;[]</div><div class="slot gone"><b>고른운동</b><span>"런지"</span>&nbsp;null</div></div></div>
<div class="label" style="margin-top:26px">지금 MOVE 의 구조</div>
<div class="arch"><div class="ac"><b>웹 서버</b><small>HTML·JS 다시 보냄</small></div><div class="ac"><b>이벤트 리스너</b><small>완료 클릭 처리</small></div><div class="ac hot"><b>메모리 · 상태</b><small>새로고침 시 초기화</small></div><div class="ac dim"><b>저장소</b><small>아직 없음</small></div></div>
<div class="label" style="margin-top:28px">새로고침 때 실제로 일어난 일</div>
<div style="margin-top:10px;display:flex;flex-direction:column;gap:8px"><div style="display:grid;grid-template-columns:70px 1fr auto;gap:14px;align-items:center;border:1.5px solid #e9ecf2;border-radius:12px;padding:10px 14px;font-size:15.5px"><span style="color:#9aa2b1;font-family:Consolas,monospace">+0ms</span><span>↻ 새로고침 요청</span><span class="tag obs">관측</span></div><div style="display:grid;grid-template-columns:70px 1fr auto;gap:14px;align-items:center;border:1.5px solid #e9ecf2;border-radius:12px;padding:10px 14px;font-size:15.5px"><span style="color:#9aa2b1;font-family:Consolas,monospace">+12ms</span><span>웹 서버가 index.html · app.js 다시 응답 (HTTP 200)</span><span class="tag obs">관측</span></div><div style="display:grid;grid-template-columns:70px 1fr auto;gap:14px;align-items:center;border:1.5px solid #e9ecf2;border-radius:12px;padding:10px 14px;font-size:15.5px"><span style="color:#9aa2b1;font-family:Consolas,monospace">+48ms</span><span>스크립트 처음부터 실행 → 상태 변수 선언</span><span class="tag obs">관측</span></div><div style="display:grid;grid-template-columns:70px 1fr auto;gap:14px;align-items:center;border:1.5px solid #e9ecf2;border-radius:12px;padding:10px 14px;font-size:15.5px"><span style="color:#9aa2b1;font-family:Consolas,monospace">+49ms</span><span>완료한운동 = [] · 고른운동 = null</span><span class="tag obs">관측</span></div><div style="display:grid;grid-template-columns:70px 1fr auto;gap:14px;align-items:center;border:1.5px solid #e9ecf2;border-radius:12px;padding:10px 14px;font-size:15.5px"><span style="color:#9aa2b1;font-family:Consolas,monospace"></span><span>이전 값은 저장된 곳이 없어 복원되지 않음</span><span class="tag inf">해석</span></div></div>
<div class="legend" style="display:flex;gap:10px;margin-top:16px;font-size:13px;color:#7b8496;align-items:center"><span class="tag obs">관측</span>실제 실행에서 잰 값 <span class="tag inf">해석</span>관측에 근거한 추론 <span class="tag con">개념</span>구조 상자는 설명용</div></div>
{chat([("s","운동을 완료하면 기록이 남았으면 좋겠어"),("sys","<b>구현 완료</b> · 운동 완료 표시"),("t","눌러 보니 완료 목록에 런지가 들어갔어요. 이 기록은 JavaScript 의 상태 변수에 있어요. 페이지를 새로고침하면 어떻게 될까요?"),("s","글쎄 그대로 있지 않을까?"),("t","직접 새로고침해 보세요."),("sys","학습자가 직접 새로고침"),("s","기록이 없어졌는데 왜 그런 거야?"),
       ("t","페이지가 다시 실행되면서 <b>메모리</b>의 상태가 처음 값으로 돌아갔기 때문이에요. 완료 표시 기능은 잘 동작했고, <b>다시 열어도 남는 것</b>은 새로운 요구사항이에요."),("s","브라우저를 껐다 켜도 남게 할 수 있어?")],
      ("휘발성이 뭐야?", "서버에 저장하면 안 돼?"))}</div>""")

# ⑤ 구조 비교: localStorage 도입 전후
cmp_css = """<style>.two{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:20px}
.col{border:2px solid #e3e7ef;border-radius:18px;padding:18px}.col.new{border-color:#22c55e;background:#fbfefc}
.col h6{margin:0 0 14px;font-size:15px;font-weight:700}
.st{display:flex;align-items:center;gap:10px;margin:7px 0;font-size:15.5px}.st i{font-style:normal;width:26px;height:26px;border-radius:8px;background:#f0f2f7;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:700;color:#5b6474}
.st.add i{background:#22c55e;color:#fff}.st.add{font-weight:700}.st.x{color:#c0392b}
.ls{margin-top:22px;border:2px solid #22c55e;border-radius:16px;padding:14px 18px;display:flex;align-items:center;gap:16px;background:#f3fcf6}
.ls code{font-family:Consolas,monospace;background:#fff;border-radius:8px;padding:6px 12px;font-size:16px;border:1px solid #cfeedd}</style>"""
page("05_구조비교", "1fr 1.15fr", top("다시 열어도 남는 완료 기록", 3) + f"""<div class="body"><div class="card viz">{cmp_css}<div style="display:flex;align-items:center;gap:10px"><h3>구조가 이렇게 바뀌었어요</h3><span class="tag obs" style="margin-left:auto">실측 · 새로고침 14:06:12</span></div>
<div class="two"><div class="col"><h6>이전 · 메모리만</h6>{''.join(f'<div class="st{c}"><i>{i}</i>{t}</div>' for i, t, c in [(1,"완료 클릭",""),(2,"메모리 상태 변경",""),(3,"화면 반영",""),("↻","새로고침",""),("✕","메모리 초기화 → 기록 사라짐"," x")])}</div>
<div class="col new"><h6>지금 · 메모리 + localStorage</h6>{''.join(f'<div class="st{c}"><i>{i}</i>{t}</div>' for i, t, c in [(1,"완료 클릭",""),(2,"메모리 상태 변경",""),(3,"JSON 직렬화"," add"),(4,"localStorage 저장"," add"),("↻","새로고침",""),(5,"localStorage 읽기"," add"),(6,"상태 복원 → 화면 반영"," add")])}</div></div>
<div class="ls"><span class="tag obs">관측</span><span>새로고침 뒤 읽은 값</span><code>완료한운동 = ["런지"]</code><span style="margin-left:auto;color:#13824a;font-weight:700">유지됨</span></div>
<div class="label" style="margin-top:22px">브라우저 구조에 추가된 구성 요소</div>
<div class="arch" style="margin-top:10px;display:grid;grid-template-columns:repeat(4,1fr);gap:12px">{''.join(f'<div style="border:2px solid {b};border-radius:14px;padding:12px;text-align:center;background:{bg}"><b style="display:block">{a}</b><small style="color:#7b8496">{s}</small></div>' for a, s, b, bg in [("웹 서버","파일 전송","#e3e7ef","#fff"),("이벤트 리스너","클릭 처리","#e3e7ef","#fff"),("메모리 · 상태","실행 중 값","#e3e7ef","#fff"),("localStorage","영속 저장 · 새로 추가","#22c55e","#f3fcf6")])}</div></div>
{chat([("s","브라우저를 껐다 켜도 남게 할 수 있어?"),("t","지금 단계에서는 <b>localStorage</b> 로 충분해요. 브라우저 안에 저장해 두고, 페이지가 열릴 때 꺼내 복원하는 방식이에요. 다른 기기에서도 보려면 그땐 서버가 필요해요."),
       ("s","그럼 localStorage 로 해 줘"),("sys","<b>구현 완료</b> · 완료 기록 localStorage 저장·복원"),("t","다시 새로고침해 보세요. 이번엔 런지 기록이 남아 있어요. 왼쪽에 바뀐 구조를 그려 뒀어요.")],
      ("JSON 직렬화가 뭐야?", "localStorage 는 어디에 저장돼?", "기록을 친구랑 보려면?"))}</div>""")

# ⑥ 누적 지식 지도(필요할 때 펼침)
tree = [("영상 및 화면 표시", "구현함 · 운동 목록", True, ["HTML", "CSS", "DOM", "브라우저 렌더링"]),
        ("사용자 조작", "구현함 · 골라서 재생 · 완료", True, ["JavaScript", "이벤트", "이벤트 리스너", "상태 관리"]),
        ("운동 기록 유지", "구현함 · 다시 열어도 남는 기록", True, ["메모리", "휘발성", "영속성", "localStorage", "JSON"]),
        ("운동 기록 공유", "다음 차시", False, ["HTTP", "API", "서버", "데이터베이스"]),
        ("모바일 환경 확장", "예정", False, ["클라이언트", "카메라 접근", "권한", "모바일 애플리케이션"]),
        ("운동 동작 비교", "예정", False, ["모델 추론", "포즈 추정", "관절 좌표", "유사도"])]
map_css = """<style>.ov{position:absolute;inset:0;background:rgba(20,24,33,.38)}
.drawer{position:absolute;right:0;top:0;bottom:0;width:1080px;background:#fff;box-shadow:-20px 0 60px rgba(0,0,0,.18);padding:34px 40px;display:grid;grid-template-columns:1fr 380px;gap:30px}
.tree .root{font-size:24px;font-weight:800;margin-bottom:18px}
.br{display:grid;grid-template-columns:220px 1fr;gap:14px;align-items:start;padding:12px 0;border-top:1px solid #f0f2f6}
.br .nm{font-weight:700;font-size:16.5px}.br .nm small{display:block;font-weight:500;color:#9aa2b1;font-size:13px}
.ks{display:flex;flex-wrap:wrap;gap:8px}.k{border-radius:10px;padding:6px 12px;font-size:15px;border:2px solid #e3e7ef}
.k.l{border-color:#4f6bff;background:#eef2ff;color:#2e3fc7;font-weight:700}.k.sel{background:#4f6bff;color:#fff}
.br.fut .k{border-style:dashed;color:#9aa2b1}.br.fut .nm{color:#9aa2b1}
.det{border-left:1px solid #eef0f4;padding-left:28px}.det h4{margin:6px 0 4px;font-size:26px}
.det .row{margin-top:16px}.det .row .label{display:block;margin-bottom:5px}.det .row p{margin:0;font-size:15.5px;line-height:1.6;color:#2b3242}
.q{background:#f3f5fa;border-radius:12px;padding:10px 14px;font-size:15px}.ba{display:grid;grid-template-columns:1fr 1fr;gap:8px}.ba div{border-radius:10px;padding:8px 12px;font-size:14px;background:#f6f7fa}</style>"""
page("06_지식지도", "1.55fr 1fr", top("다시 열어도 남는 완료 기록", 4) + f"""<div class="body">{svc(move_a(done=("lunge", "warmup"), prog=80, remain="0:02"))}{chat([("t","다시 새로고침해 보세요. 이번엔 기록이 남아 있어요.")])}</div>
{map_css}<div class="ov"></div><div class="drawer"><div class="tree"><div class="label">내가 만든 서비스와 배운 것 · 누적</div><div class="root">MOVE 운동 영상 서비스</div>
{''.join(f'<div class="br{"" if l else " fut"}"><div class="nm">{n}<small>{w}</small></div><div class="ks">{"".join(f"<span class=\"k{" l" if l else ""}{" sel" if k=="localStorage" else ""}\">{k}</span>" for k in ks)}</div></div>' for n, w, l, ks in tree)}
<div style="margin-top:14px;font-size:13px;color:#9aa2b1">점선은 아직 경험하지 않은 기술 · 실제로 구현하고 관측한 것만 진하게 표시</div></div>
<div class="det"><span class="tag obs">직접 구현 · 관측함</span><h4>localStorage</h4><div style="color:#5b6474">브라우저에 데이터를 영구 저장하는 Web Storage API</div>
<div class="row"><span class="label">필요했던 이유</span><p>새로고침하면 메모리의 완료 기록이 초기화되었다.</p></div>
<div class="row"><span class="label">MOVE 에서 맡은 역할</span><p>완료한 운동 목록을 저장하고, 페이지가 열릴 때 복원한다.</p></div>
<div class="row"><span class="label">내가 한 지시</span><div class="q">「브라우저를 껐다 켜도 기록이 남게 localStorage 로 해 줘」</div></div>
<div class="row"><span class="label">적용 전후 (실측)</span><div class="ba"><div>전 · 새로고침 후 <b>[]</b></div><div>후 · 새로고침 후 <b>["런지"]</b></div></div></div>
<div class="row"><span class="label">관련 기술</span><div class="ks"><span class="k l">영속성</span><span class="k l">JSON</span><span class="k l">메모리</span><span class="k">데이터베이스</span></div></div></div></div>""")

# 렌더링
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br = pw.chromium.launch(channel="msedge", headless=True)
    pg = br.new_page(viewport={"width": 1920, "height": 1080})
    for f in sorted(H.glob("0*.html")):
        pg.goto(f.as_uri()); pg.wait_for_timeout(500)
        pg.screenshot(path=str(OUT / (f.stem + ".png")))
        print("ok", f.stem)
    br.close()
