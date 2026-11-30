/* CS 하네스 브라우저 계측. webserve.py 가 HTML 에 넣는다. 페이지 안에서 실제로 일어난 일만 Studio 로 보낸다.
   - 이벤트(클릭·입력·영상 재생 시간 등)와 그 이벤트를 처리한 함수
   - workspace 의 .js 맨 바깥 function 의 호출: 인자 값, 반환 값
   - 맨 바깥 let/var/const 변수(상태)의 값 변화
   - 화면(DOM) 변화: 속성·스타일·글자·자식 요소
   - 오류, console 출력, 페이지가 받은 파일
   같은 출처(예: 영상 timeupdate, setInterval 타이머)가 잦으면 초당 4번까지만 보내고, 그 사이 변화는 다음 보낼 때 합쳐 보낸다. */
(function () {
  if (window.__cs) return;
  const OUT = [], SEND_MS = 150, MAX_RATE_MS = 900;
  let seq = 0, CUR = null, OPEN = null;
  const PG = (Date.now() % 1679616).toString(36);                       // 페이지를 새로 열 때마다 다른 추적 번호
  const VARS = [], FILES = {}, LASTSER = {}, LASTSENT = {}, REPEAT = {}, recent = [];
  const nat = { setTimeout: window.setTimeout.bind(window), setInterval: window.setInterval.bind(window), raf: window.requestAnimationFrame && window.requestAnimationFrame.bind(window), fetch: window.fetch.bind(window), log: console.log.bind(console), error: console.error.bind(console), warn: console.warn.bind(console) };
  function push(type, data, status) { OUT.push({ type, data, status: status || 'ok' }); }
  function flush() { if (!OUT.length) return; const b = OUT.splice(0, OUT.length); nat.fetch('/__cs/ev', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ events: b }), keepalive: true }).catch(() => {}); }
  nat.setInterval(flush, SEND_MS);
  const ADD = (t, f, o) => EventTarget.prototype.addEventListener.call(window, t, f, o);
  ADD('pagehide', flush);

  /* ---- 값을 사람이 읽게 ---- */
  function desc(el) {
    if (!el) return '';
    if (el === window) return 'window'; if (el === document) return 'document';
    if (!el.tagName) return String(el.nodeName || el);
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id; else if (el.classList && el.classList.length) s += '.' + el.classList[0];
    return s;
  }
  function cssPath(el) {
    if (!el || !el.tagName) return '';
    const parts = [];
    for (let e = el; e && e.nodeType === 1 && e !== document.documentElement; e = e.parentElement) {
      if (e.id) { parts.unshift('#' + CSS.escape(e.id)); break; }
      let i = 1; for (let s = e.previousElementSibling; s; s = s.previousElementSibling) if (s.tagName === e.tagName) i++;
      parts.unshift(e.tagName.toLowerCase() + ':nth-of-type(' + i + ')');
    }
    return parts.join('>');
  }
  function ser(v, d) {
    d = d || 0;
    if (v === null) return 'null'; if (v === undefined) return 'undefined';
    const t = typeof v;
    if (t === 'string') return "'" + (v.length > 60 ? v.slice(0, 60) + '…' : v) + "'";
    if (t === 'number') return String(Math.round(v * 100) / 100);
    if (t === 'boolean') return String(v);
    if (t === 'function') return 'ƒ ' + (v.name || '익명');
    if (v instanceof Element) return '<' + desc(v) + '>';
    if (v instanceof Event) return v.type + ' 이벤트(' + desc(v.target) + ')';
    if (Array.isArray(v)) { if (d > 1) return '[' + v.length + '개]'; return '[' + v.slice(0, 3).map(x => ser(x, d + 1)).join(', ') + (v.length > 3 ? ', …총 ' + v.length + '개' : '') + ']'; }
    if (t === 'object') { if (d > 1) return '{…}'; const ks = Object.keys(v); return '{' + ks.slice(0, 5).map(k => k + ': ' + ser(v[k], d + 1)).join(', ') + (ks.length > 5 ? ', …' : '') + '}'; }
    return String(v);
  }
  const isDomish = v => v instanceof Node || v instanceof NodeList || v instanceof HTMLCollection || typeof v === 'function';
  function media(el) {
    if (!(el instanceof HTMLMediaElement)) return null;
    let ahead = 0; try { for (let i = 0; i < el.buffered.length; i++) if (el.buffered.start(i) <= el.currentTime + 0.1 && el.buffered.end(i) >= el.currentTime) ahead = el.buffered.end(i) - el.currentTime; } catch (_) {}
    const q = el.getVideoPlaybackQuality ? el.getVideoPlaybackQuality() : null;
    return { currentTime: Math.round(el.currentTime * 10) / 10, duration: isFinite(el.duration) ? Math.round(el.duration * 10) / 10 : null, paused: el.paused, ended: el.ended,
      src: (el.currentSrc || el.src || '').split('/').pop(), ahead: Math.round(ahead * 10) / 10, w: el.videoWidth || 0, h: el.videoHeight || 0,
      frames: q ? q.totalVideoFrames : null, dropped: q ? q.droppedVideoFrames : null };
  }

  /* ---- 추적 단위(trace): 이벤트 하나, 타이머 한 번, 처음 실행 ---- */
  function begin(source, kind) {
    if (OPEN && OPEN.source === source && !OPEN.done) return OPEN;
    const now = performance.now(), n = REPEAT[source] = (REPEAT[source] || 0) + 1;
    const quiet = n > 1 && now - (LASTSENT[source] || 0) < MAX_RATE_MS;       // 잦은 반복은 표본만 보냄
    if (!quiet) LASTSENT[source] = now;
    const t = { id: 'B' + PG + '.' + (++seq), source, kind, n, quiet, done: false };
    if (OPEN && !OPEN.done) end(OPEN);
    OPEN = t; nat.setTimeout(() => end(t), 0);
    return t;
  }
  function end(t) {
    if (!t || t.done) return; t.done = true; if (OPEN === t) OPEN = null;
    const muts = mo.takeRecords(); pend.push(...muts);
    if (t.quiet) { const s = t.source, at = performance.now(); nat.setTimeout(() => { if ((LASTSENT[s] || 0) < at && !(OPEN && OPEN.source === s)) { LASTSENT[s] = performance.now(); pend.push(...mo.takeRecords()); domChanges(t.id); stateDiff(t.id); push('TRACE_END', { trace: t.id, source: s, kind: t.kind, repeat: t.n }); } }, MAX_RATE_MS + 50); return; }   // 보내지 않은 변화는 다음에 합쳐 보냄
    domChanges(t.id); stateDiff(t.id);
    push('TRACE_END', { trace: t.id, source: t.source, kind: t.kind, repeat: t.n, timer: t.timer });
  }
  const cur = () => CUR || (OPEN && !OPEN.done ? OPEN : null) || begin('script', 'async');
  function note(s) { recent.push({ t: performance.now(), s }); if (recent.length > 60) recent.shift(); }

  /* ---- 상태(맨 바깥 변수) ---- */
  function readVar(n) { try { return { ok: true, v: (0, eval)(n) }; } catch (e) { return { ok: false }; } }
  function snapshot() { const o = {}; for (const n of VARS) { const r = readVar(n); if (r.ok && !isDomish(r.v) && !(r.v && typeof r.v === 'object' && Object.values(r.v).length && Object.values(r.v).every(isDomish))) o[n] = ser(r.v); } return o; }
  function stateDiff(trace) {
    const s = snapshot();
    for (const [k, v] of Object.entries(s)) if (LASTSER[k] !== v) { push('STATE', { trace, name: k, before: k in LASTSER ? LASTSER[k] : '(아직 없음)', after: v }); note(`상태 ${k}: ${k in LASTSER ? LASTSER[k] : '(없음)'} → ${v}`); LASTSER[k] = v; }
  }

  /* ---- 화면(DOM) 변화 ---- */
  const pend = [];
  const mo = new MutationObserver(m => pend.push(...m));
  const skipNode = n => n && n.nodeType === 1 && n.closest && n.closest('[data-cs-overlay]');
  function domChanges(trace) {
    const recs = pend.splice(0, pend.length), by = new Map();
    for (const r of recs) {
      const el = r.type === 'characterData' ? r.target.parentElement : r.target;
      if (!el || skipNode(el) || [...(r.addedNodes || []), ...(r.removedNodes || [])].some(n => n.nodeType === 1 && n.hasAttribute && n.hasAttribute('data-cs-overlay'))) continue;
      if (r.type === 'childList' && [...r.addedNodes, ...r.removedNodes].every(n => n.nodeType === 3 && !n.textContent.trim())) continue;
      let what, value;
      if (r.type === 'attributes') { what = r.attributeName; value = el.getAttribute(r.attributeName); if (what === 'src' || what === 'poster') value = String(value || '').split('/').pop(); }
      else if (r.type === 'characterData' || (r.type === 'childList' && el.childNodes.length === 1 && el.firstChild.nodeType === 3)) { what = '글자'; value = el.textContent.trim(); }
      else { what = '자식 요소'; value = `${el.children.length}개`; }
      by.set(desc(el) + '|' + what, { el: desc(el), sel: cssPath(el), what, value: String(value == null ? '' : value).slice(0, 120) });
    }
    let i = 0;
    for (const c of by.values()) { if (i++ >= 10) break; push('DOM_CHANGE', { trace, ...c }); note(`화면 ${c.el} ${c.what} = ${c.value}`); }
  }

  /* ---- 함수 감싸기 (webserve.py 가 각 .js 맨 위에서 호출) ---- */
  function wrapFn(file, name, line, params) {
    const o = window[name];
    if (typeof o !== 'function' || o.__cs) return;
    const w = function (...a) {
      const t = cur(), args = {};
      (params.length ? params : a.map((_, i) => 'arg' + i)).forEach((p, i) => { args[p] = { value: ser(a[i]), type: a[i] === null ? 'null' : Array.isArray(a[i]) ? 'array' : typeof a[i] }; });
      if (!t.quiet) { push('CALL', { trace: t.id, fn: name, file, line, args }); note(`${name}(${Object.entries(args).map(([k, v]) => k + '=' + v.value).join(', ')})`); }
      const r = o.apply(this, a);
      if (!t.quiet) push('RETURN', { trace: t.id, fn: name, file, line, value: ser(r), type: typeof r });
      return r;
    };
    w.__cs = o; Object.defineProperty(w, 'name', { value: name });
    try { window[name] = w; } catch (e) {}
  }

  /* ---- 이벤트 처리 함수 감싸기 ---- */
  let LRUNS = 0;
  const RATES = {};
  function rateOf(k) { const now = performance.now(), a = RATES[k] = (RATES[k] || []).filter(x => now - x < 1000); return a.length; }
  function tick(k) { (RATES[k] = RATES[k] || []).push(performance.now()); }
  const LIST = new WeakMap();
  function wrapListener(target, type, fn) {
    if (typeof fn !== 'function') return fn;
    let m = LIST.get(fn); if (!m) { m = {}; LIST.set(fn, m); }
    const key = type;
    if (m[key]) return m[key];
    const user = /^(click|dblclick|input|change|submit|keydown|keyup|pointerdown|pointerup|mousedown|mouseup|touchstart|touchend)$/.test(type);
    return m[key] = function (ev) {
      const src = user ? `${type}@${desc(ev.currentTarget || target)}@${Math.random()}` : `${type}@${desc(ev.currentTarget || target)}`;
      LRUNS++; tick(type); const t = begin(src, user ? 'user' : (ev.target instanceof HTMLMediaElement ? 'media' : 'event'));
      if (!t.quiet && !t.evSent) {
        t.evSent = true;
        const tg = ev.target, txt = tg && tg.innerText ? tg.innerText.trim().replace(/\s+/g, ' ').slice(0, 40) : '';
        push('DOM_EVENT', { trace: t.id, waited: Math.max(0, Math.round((performance.now() - ev.timeStamp) * 10) / 10), rate: rateOf(type), event: type, target: desc(tg), sel: cssPath(tg), current: desc(ev.currentTarget || target), text: txt, handler: fn.name || '(이름 없는 함수)', by: ev.isTrusted ? '사용자' : 'Claude 자동 조작', media: media(tg), key: ev.key || undefined, value: tg && 'value' in tg && typeof tg.value === 'string' ? tg.value.slice(0, 60) : undefined });
        note(`이벤트 ${type} ← ${desc(tg)}${txt ? ' 「' + txt + '」' : ''}`);
      }
      const prev = CUR; CUR = t;
      try { return fn.call(this, ev); } catch (e) { report(e); throw e; } finally { CUR = prev; }
    };
  }
  const oAdd = EventTarget.prototype.addEventListener; const IADD = (t, f, o) => oAdd.call(window, t, f, o); const oRem = EventTarget.prototype.removeEventListener;
  EventTarget.prototype.addEventListener = function (type, fn, opt) { return oAdd.call(this, type, wrapListener(this, type, fn), opt); };
  EventTarget.prototype.removeEventListener = function (type, fn, opt) { const m = fn && LIST.get(fn); return oRem.call(this, type, (m && m[type]) || fn, opt); };
  for (const proto of [HTMLElement.prototype, Document.prototype, Window.prototype]) {
    for (const k of ['onclick', 'oninput', 'onchange', 'onsubmit', 'onkeydown', 'ontimeupdate', 'onended', 'onplay', 'onpause', 'onloadedmetadata', 'onseeked', 'onload']) {
      const d = Object.getOwnPropertyDescriptor(proto, k); if (!d || !d.set) continue;
      Object.defineProperty(proto, k, { configurable: true, enumerable: d.enumerable, get() { return this['__cs_' + k] || d.get.call(this); }, set(fn) { this['__cs_' + k] = fn; d.set.call(this, wrapListener(this, k.slice(2), fn)); } });
    }
  }
  /* 타이머 */
  window.setInterval = function (fn, ms, ...a) {
    if (typeof fn !== 'function') return nat.setInterval(fn, ms, ...a);
    let id, last = performance.now(), start = last, n = 0;
    id = nat.setInterval(function () {
      const now = performance.now(), gap = now - last; last = now; n++;
      const t = begin(`setInterval#${id}(${fn.name || '익명'})`, 'timer'); t.timer = { ms, gap: Math.round(gap * 10) / 10, drift: Math.round((now - start - n * ms) * 10) / 10, n };
      const p = CUR; CUR = t; try { return fn.apply(this, a); } catch (e) { report(e); throw e; } finally { CUR = p; }
    }, ms); return id; };
  window.setTimeout = function (fn, ms, ...a) { if (typeof fn !== 'function') return nat.setTimeout(fn, ms, ...a); return nat.setTimeout(function () { const t = begin(`setTimeout(${fn.name || '익명'})`, 'timer'); const p = CUR; CUR = t; try { return fn.apply(this, a); } catch (e) { report(e); throw e; } finally { CUR = p; } }, ms); };
  if (nat.raf) window.requestAnimationFrame = fn => nat.raf(ts => { const t = begin(`requestAnimationFrame(${fn.name || '익명'})`, 'timer'); const p = CUR; CUR = t; try { return fn(ts); } catch (e) { report(e); throw e; } finally { CUR = p; } });

  /* ---- 브라우저 저장소(localStorage) ---- */
  try {
    const oSet = Storage.prototype.setItem, oGet = Storage.prototype.getItem, oRemove = Storage.prototype.removeItem;
    Storage.prototype.setItem = function (k, v) { const r = oSet.call(this, k, v); push('STORAGE', { trace: CUR ? CUR.id : (OPEN && !OPEN.done ? OPEN.id : null), op: '저장', key: k, value: String(v).slice(0, 200), bytes: String(v).length }); return r; };
    Storage.prototype.getItem = function (k) { const v = oGet.call(this, k); push('STORAGE', { trace: CUR ? CUR.id : (OPEN && !OPEN.done ? OPEN.id : null), op: '읽기', key: k, value: v == null ? '(없음)' : String(v).slice(0, 200) }); return v; };
    Storage.prototype.removeItem = function (k) { push('STORAGE', { trace: CUR ? CUR.id : null, op: '지움', key: k }); return oRemove.call(this, k); };
  } catch (_) {}
  /* ---- 화면 그리기 횟수(초당) ---- */
  if (nat.raf) { let fr = 0, t0 = performance.now(), last = -1; const loop = () => { fr++; const now = performance.now(); if (now - t0 >= 2000) { const fps = Math.round(fr * 1000 / (now - t0)); if (Math.abs(fps - last) >= 3) { push('FRAME_STATS', { fps }); last = fps; } fr = 0; t0 = now; } nat.raf(loop); }; nat.raf(loop); }
  /* ---- 오류 · console ---- */
  function report(e, file, line) {
    const st = String((e && e.stack) || e || ''), m = st.match(/\/([^\/\s)]+\.js):(\d+)/);
    const f = file || (m && m[1]) || '?', l = line || (m && +m[2]) || 0;
    push('ERROR', { trace: CUR ? CUR.id : null, message: String(e && e.message || e), traceback: `${e && e.name || 'Error'}: ${e && e.message || e}\n  File "${f}", line ${l}` }, 'error');
    note('오류 ' + (e && e.message || e)); e && (e.__csSent = 1);
  }
  IADD('error', ev => { if (ev.error && ev.error.__csSent) return; if (ev.target && ev.target !== window && ev.target.tagName) { push('ERROR', { message: `파일을 불러오지 못함: ${ev.target.src || ev.target.href}`, traceback: `파일을 불러오지 못함: <${desc(ev.target)}> ${ev.target.src || ev.target.href}` }, 'error'); return; } report(ev.error || ev.message, (ev.filename || '').split('/').pop(), ev.lineno); }, true);
  IADD('unhandledrejection', ev => report(ev.reason));
  /* 사람이 누른 것은 받아 주는 곳이 없어도 기록한다(「눌러도 아무 일도 없음」 도 관측값) */
  IADD('click', ev => { if (!ev.isTrusted) return; const n0 = LRUNS, tg = ev.target, txt = tg && tg.innerText ? tg.innerText.trim().replace(/\s+/g, ' ').slice(0, 40) : '';
    nat.setTimeout(() => push('USER_INPUT', { event: 'click', target: desc(tg), sel: cssPath(tg), text: txt, handled: LRUNS > n0 }), 450); }, true);
  for (const k of ['log', 'warn', 'error']) console[k] = function (...a) { nat[k](...a); push('PROCESS_OUTPUT', { stream: k === 'log' ? 'stdout' : 'stderr', text: 'console.' + k + ': ' + a.map(x => typeof x === 'string' ? x : ser(x)).join(' ').slice(0, 500), trace: CUR ? CUR.id : null }, k === 'error' ? 'error' : 'ok'); };

  /* ---- 페이지가 받은 파일 ---- */
  IADD('load', () => nat.setTimeout(() => {
    const files = performance.getEntriesByType('resource').map(r => r.name.replace(location.origin + '/', '')).filter(n => !n.startsWith('__cs/'));
    push('PAGE_LOAD', { page: location.pathname, files: [location.pathname.replace(/^\//, '') || 'index.html', ...new Set(files)], vars: Object.keys(snapshot()) });
  }, 300));

  /* ---- poke.py 가 보낸 조작 ---- */
  function find(target) {
    if (!target) return document.body;
    try { const e = document.querySelector(target); if (e) return e; } catch (_) {}
    const all = [...document.querySelectorAll('button,a,[role=button],li,label,[onclick],input,select,article,div,span,h1,h2,h3,p')].filter(e => e.offsetParent !== null && (e.innerText || '').includes(target));
    all.sort((a, b) => (a.innerText || '').length - (b.innerText || '').length);
    return all[0] || null;
  }
  function ring(el, label, color) {
    label = label || 'Claude 가 누름'; color = color || '#ffb020';
    const r = el.getBoundingClientRect(), d = document.createElement('div');
    d.setAttribute('data-cs-overlay', '1');
    d.style.cssText = `position:fixed;left:${r.left - 4}px;top:${r.top - 4}px;width:${r.width + 8}px;height:${r.height + 8}px;border:3px solid ${color};border-radius:10px;z-index:2147483647;pointer-events:none;box-shadow:0 0 0 4px ${color}44`;
    d.innerHTML = '<span style="position:absolute;left:-3px;top:-24px;background:${color};color:#111;font:600 12px system-ui;padding:2px 7px;border-radius:6px;white-space:nowrap">${label}</span>';
    document.documentElement.appendChild(d); nat.setTimeout(() => d.remove(), 1400);
  }
  IADD('message', ev => {
    const d = ev.data || {}; if (!d.cs) return;
    let el = null; try { el = document.querySelector(d.sel); } catch (_) {}
    if (el && el.getBoundingClientRect().width) ring(el, d.label, d.color);
  });
  async function run(c) {
    const t0 = performance.now(), el = find(c.target);
    if (c.op !== 'read' && c.op !== 'js' && !el) return { ok: false, error: `찾지 못함: ${c.target}` };
    if (c.op === 'click') { el.scrollIntoView({ block: 'nearest' }); ring(el); await new Promise(r => nat.setTimeout(r, 450)); el.click(); }
    else if (c.op === 'type') { el.focus(); el.value = c.text; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }
    else if (c.op === 'js') { const p = CUR; CUR = begin('Claude 가 직접 실행한 코드', 'poke'); let v; try { v = (0, eval)(c.text); } finally { CUR = p; } await new Promise(r => nat.setTimeout(r, 50)); await new Promise(r => nat.setTimeout(r, +(c.wait || 0) * 1000)); return { ok: true, value: ser(v), state: snapshot(), happened: recent.filter(x => x.t >= t0).map(x => x.s) }; }
    await new Promise(r => nat.setTimeout(r, 700 + (+(c.wait || 0)) * 1000));
    const box = c.op === 'read' ? (el || document.body) : document.body;
    return { ok: true, text: (box.innerText || '').replace(/\n{2,}/g, '\n').slice(0, 1500), state: snapshot(), media: [...document.querySelectorAll('video,audio')].map(media), happened: recent.filter(x => x.t >= t0).map(x => x.s) };
  }
  nat.setInterval(async () => {
    if (window.top === window) return;          // Claude 의 조작(poke)은 Studio 미리보기 화면에서만 받는다. 실제 브라우저 창은 사람이 직접 쓰는 곳
    let c; try { c = (await (await nat.fetch('/__cs/next')).json()).cmd; } catch (_) { return; }
    if (!c) return;
    let r; try { r = await run(c); } catch (e) { r = { ok: false, error: String(e) }; }
    flush();
    nat.fetch('/__cs/result', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: c.id, ...r }) });
  }, 300);

  window.__cs = {
    wrap(file, fns, vars) {
      FILES[file] = fns;
      for (const v of vars) if (!VARS.includes(v)) VARS.push(v);
      pend.push(...mo.takeRecords()); pend.length = 0;                 // HTML 을 읽어 들이며 생긴 요소는 '변화' 가 아니다
      begin('처음 실행: ' + file, 'script');
      for (const [n, l, p] of fns) wrapFn(file, n, l, p);
    },
    loaded(file) { if (OPEN && OPEN.source === '처음 실행: ' + file) end(OPEN); else stateDiff(null); }
  };
  mo.observe(document.documentElement || document, { subtree: true, childList: true, attributes: true, characterData: true });
})();
