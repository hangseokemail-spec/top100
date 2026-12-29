/* 한 화면에 맞추기(12/29 15:30 석스님 "top100도 스크롤 내리지 않게.. 여차하면 탭을 더 만들어").
   탭 안의 내용을 재서 화면 한 장에 들어가는 '쪽'으로 나눈다. 글은 자르지 않고 쪽을 늘린다. 휴대폰(너비 760 미만)은 아래로 이어 읽는다.
   쓰는 법: FITP.lay(담는 곳, {nav: 쪽 단추 자리, name: 탭 이름, at: 처음 열 쪽, prev, next: 끝에서 넘어갈 때}) */
(() => {
const on = () => innerWidth >= 760 && innerHeight >= 560;
const SPLIT = '.prods,.grid3,.gcards,.rlist,.guide,.who,.defs,.fin,.fin-g,.g5,.wc,.words,.rn,.gw,table,tbody,details,.tblwrap,.scroll,.chips';
const box = e => { const r = e.getBoundingClientRect(); return r.height > .5 ? r : null };
const HEAD = e => e.matches('h1,h2,h3,h4,h5,.ttl,.mvr-h,.lede,.toR,summary,thead');
const TAIL = e => e.matches('.note,.legend,.srcl,.cap,.ec,.gap') || e.classList.contains('src');
/* 나눌 수 있는 조각으로 편다. path는 조각을 다시 감쌀 껍데기 */
function atoms(node, path, cap, out) {
  const kids = [...node.children].filter(c => !/^(TF-J|SCRIPT|STYLE)$/.test(c.tagName));
  const cols = getComputedStyle(node).columnCount !== 'auto' && +getComputedStyle(node).columnCount > 1;
  let row = null;
  for (const c of kids) {
    const r = box(c); if (!r) { if (out.length) out[out.length - 1].els.push(c); else out.push({els: [c], path, t: 0, b: 0, zero: 1}); row = null; continue }
    const bare = c.tagName === 'DIV' && !c.className && !c.id && !c.hasAttribute('data-pick') && c.children.length > 1 && !c.style.width;
    const big = r.height > cap * .5 && (c.matches('.grid2') || bare);
    if (!c.hasAttribute('data-pick') && (c.matches(SPLIT) || big) && c.children.length > (c.matches(SPLIT) ? 0 : 1) && !(c.matches('.wc') && r.height < 60)) { atoms(c, [...path, c], cap, out); row = null; continue }
    const k = getComputedStyle(node).display, side = /grid|flex/.test(k) && !big;
    if (side && row && Math.abs(r.top - row.t) < 6 && !cols && !(node.matches('.grid2') && Math.max(r.height, row.b - row.t) > cap)) { row.els.push(c); row.b = Math.max(row.b, r.bottom); continue }
    const a = {els: [c], path, t: r.top, b: r.bottom, head: HEAD(c), tail: TAIL(c), cols}; out.push(a); row = side ? a : null;
  }
  return out;
}
/* 조각마다 높이를 잰다. 옆으로 나란한 것과 여러 단 글은 이어 붙였을 때의 높이로 바꾼다 */
function sizes(A) {
  for (let i = 0; i < A.length; i++) { const a = A[i], p = A[i - 1]; a.h = (a.b - a.t) / (a.cols ? 2 : 1); a.soft = Math.max(0, ...a.els.map(e => [e, ...e.querySelectorAll('.chart')].reduce((m, c) => m + (c.matches('.chart') && c.clientHeight > 40 && !c.closest('.q5') ? Math.max(0, c.clientHeight - 185) : 0), 0))); a.gap = !p || a.zero ? 0 : Math.max(0, Math.min(40, a.t - p.b)) / (a.cols ? 2 : 1) }
}
function split(A, cap) {
  const n = A.length, best = Array(n + 1).fill(null); best[n] = {c: 0, to: n, n: 0};
  for (let i = n - 1; i >= 0; i--) { let h = 0, f = 0; for (let j = i; j < n; j++) { h += A[j].h + (j > i ? A[j].gap : 0); f += A[j].soft; const m = h - f; if (m > cap * 1.12 && j > i) break; const nx = best[j + 1]; if (!nx) continue; let bad = 0;
      if (j + 1 < n) { if (A[j].head) bad += 9; if (A[j + 1].tail || A[j + 1].zero) bad += 3; if (!A[j + 1].head && A[j + 1].path.length && A[j + 1].path.at(-1) === A[j].path.at(-1)) bad += .12; else if (!A[j + 1].head) bad += .35 }
      const e = Math.max(0, 1 - h / cap), c = 1.15 + e * e + bad + (m > cap ? (m / cap - 1) * 5 : 0) + (h > cap ? Math.min(.15, (h / cap - 1) * .4) : 0) + nx.c; if (!best[i] || c < best[i].c) best[i] = {c, to: j + 1} } }
  const P = []; for (let i = 0; i < n; i = best[i].to) P.push(A.slice(i, best[i].to)); return P;
}
function build(P) {
  return P.map(list => { const pg = document.createElement('div'), z = document.createElement('div'); pg.className = 'fp'; z.className = 'fz'; pg.appendChild(z); let cur = [];
    for (const a of list) { let k = 0; while (k < cur.length && k < a.path.length && cur[k].src === a.path[k]) k++; cur.length = k;
      for (; k < a.path.length; k++) { const c = a.path[k].tagName === 'DETAILS' ? document.createElement('div') : a.path[k].cloneNode(false); if (c.id) c.removeAttribute('id'); if (c.tagName === 'TABLE') { const th = a.path[k].tHead || a.path[k]._th; if (th) { a.path[k]._th = th; if (!a.els.includes(th)) c.appendChild(th.cloneNode(true)) } } (k ? cur[k - 1].el : z).appendChild(c); cur.push({src: a.path[k], el: c}) }
      for (const e of a.els) { (cur.length ? cur.at(-1).el : z).appendChild(e) } }
    return pg });
}
const nat = pg => { pg.style.height = 'auto'; const h = pg.offsetHeight; pg.style.height = ''; return h };
const tight = z => [...z.querySelectorAll('.stack,.gs div,.flow>div,.kpi,td,.prow')].some(e => e.clientWidth && e.scrollWidth > e.clientWidth + 3);
/* 남는 자리는 그래프를 키우고, 그다음 글과 그림을 함께 키우고, 그래도 남으면 사이를 벌린다 */
function fill(pg) {
  const z = pg.firstElementChild, H = pg.clientHeight - (pg._cut || 6), ch = [...z.querySelectorAll('.chart')].filter(c => c.clientHeight > 40); z.style.zoom = 1; z.classList.remove('sp'); z.style.minHeight = '';
  if (ch.length) { for (const c of ch) c.style.height = (c._h ||= c.clientHeight) + 'px'; const rows = new Set(ch.map(c => Math.round(c.getBoundingClientRect().top / 8))).size, d = H - nat(pg); for (const c of ch) { const b = c.clientHeight; c.style.height = Math.round(Math.max(150, Math.min(b * 2.6, b + (d - 2) / rows))) + 'px' } }
  const top = ch.length ? 1.12 : 1.4, was = tight(z); let ok = 1;
  if (nat(pg) <= H) { for (let s = 1.02; s <= top + .001; s += .02) { z.style.zoom = s; if (nat(pg) > H || (!was && tight(z))) break; ok = s } }
  else for (let s = .98; s >= .68; s -= .02) { z.style.zoom = ok = s; if (nat(pg) <= H) break }
  z.style.zoom = ok.toFixed(2); z.classList.remove('sp'); const left = H - nat(pg); pg.dataset.left = left; pg.dataset.zoom = ok.toFixed(2);
  if (left > 20) { z.classList.add('sp'); z.style.minHeight = (H - 1) / ok + 'px' }
}
/* 글자 맞춤(textfit.js)이 나중에 줄을 다시 나누면 높이가 달라진다. 쪽을 열고 조금 뒤 넘쳤는지 다시 본다 */
let ct = []; const settle = () => { ct.forEach(clearTimeout); ct = [220, 500, 1100, 2000].map(ms => setTimeout(() => { const p = cur && cur.pages[cur.i]; if (!p || !p.clientHeight || nat(p) - (p._cut ? 0 : 0) <= p.clientHeight + 1) return; const z = p.firstElementChild; if (z.classList.contains('sp')) { z.classList.remove('sp'); z.style.minHeight = ''; if (nat(p) <= p.clientHeight + 1) return } p._cut = Math.min(90, (p._cut || 6) + nat(p) - p.clientHeight + 8); fill(p) }, ms)) };
/* 카드가 4장과 1장으로 갈리면 줄마다 고르게 */
function even(el) { for (const g of el.querySelectorAll('.prods,.rlist,.guide,.grid3,.who,.gw')) { const n = g.children.length, c = getComputedStyle(g).gridTemplateColumns.split(' ').length; if (n < 2) continue; let k = c; if (n < c) k = n; else if (n % c) { if (n === 5 && g.clientWidth > 1080) k = 5; else for (let q = c, b = 0; q > 1; q--) { const v = (n % q || q) / q; if (v > b + .01) { b = v; k = q } } } if (k !== c) g.style.gridTemplateColumns = `repeat(${k},minmax(0,1fr))` } }
const short = s => { s = String(s || '').replace(/\s+/g, ' ').trim(); const c = s.split(/ · |\(|, |: /)[0].trim(); return c.length <= 17 ? c : '' };
function title(pg, name, i) { const hs = [...pg.querySelectorAll('h4,.ttl,.q5 h3,.words h3,.gcard h5,h5,summary,dt')].map(h => { const c = h.cloneNode(true); c.querySelectorAll('small,.note,.lv,tf-j').forEach(x => x.remove()); return short(c.textContent) }).filter(Boolean); return hs[0] || '' }
let cur = null, ft;
/* 글꼴이 늦게 오면 글 높이가 달라지니 다시 맞춘다 */
const refit = () => { if (!cur) return; if (cur.one) return cur.one(); cur.pages.forEach((p, i) => { p.classList.add('on'); cur.pages.forEach((q, j) => q.classList.toggle('on', i === j)); fill(p) }); cur.pages.forEach((q, j) => q.classList.toggle('on', j === cur.i)) };
if (document.fonts) document.fonts.addEventListener('loadingdone', () => { clearTimeout(ft); ft = setTimeout(refit, 60) });
const PAGED = /[?&]paged/.test(location.search);   // '한눈에' 말고 나머지 탭을 쪽으로 나누는 틀. 디자인팀이 고치라고 한 곳을 마치면 true로 바꾼다
function lay(el, o) {
  document.documentElement.classList.toggle('fit', PAGED && on()); if (o.nav) o.nav.innerHTML = ''; cur = null; if (!PAGED || !on()) return;
  el.classList.remove('laid'); el.querySelectorAll('details').forEach(d => { d.open = true; const m = d.querySelector('summary'); if (m) m.textContent = m.textContent.replace(/ 펼치기$/, '') }); even(el);
  const cs = getComputedStyle(el), cap = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom); if (cap < 100) return;
  const A = atoms(el, [], cap, []); if (!A.length) return; sizes(A); const pages = build(split(A, cap * 1.02));
  el.replaceChildren(...pages); el.classList.add('laid');
  pages.forEach((p, i) => { pages.forEach((q, j) => q.classList.toggle('on', i === j)); fill(p) });
  let last = o.name; const used = {}, names = pages.map((p, i) => { let n = title(p) || last; last = n; if (used[n]) n = n + ' ' + (used[n] = used[n] + 1); else used[n] = 1; return n });
  const nav = o.nav; nav.innerHTML = `<div class="fn">${pages.length > 1 ? names.map((n, i) => `<button type="button" data-i="${i}"></button>`).join('') : ''}</div><div class="fb"><button type="button" class="fv">이전 쪽</button><span></span><button type="button" class="fv">다음 쪽</button></div>`;
  nav.querySelectorAll('.fn button').forEach((b, i) => { b.textContent = names[i]; b.onclick = () => go(i) });
  const [pv, nx] = nav.querySelectorAll('.fv'), ct = nav.querySelector('.fb span');
  const go = i => { if (i < 0) return o.prev && o.prev(); if (i >= pages.length) return o.next && o.next(); if (window.PICK) PICK.clear(el); cur.i = i; pages.forEach((p, j) => p.classList.toggle('on', i === j)); nav.querySelectorAll('.fn button').forEach((b, j) => b.setAttribute('aria-current', i === j)); const c = nav.querySelector('.fn [aria-current=true]'); if (c) c.scrollIntoView({inline: 'nearest', block: 'nearest'}); ct.textContent = `${i + 1}/${pages.length}`; o.at && o.at(i); settle() };
  pv.onclick = () => go(cur.i - 1); nx.onclick = () => go(cur.i + 1); cur = {i: 0, go, pages}; go(Math.min(pages.length - 1, o.start === -1 ? pages.length - 1 : o.start || 0)); if (window.PICK) PICK.ready(el);
}
addEventListener('keydown', e => { if (!cur || e.target.closest('input,select,textarea') || e.metaKey || e.ctrlKey || e.altKey) return; if (e.key === 'ArrowRight' || e.key === 'PageDown') { e.preventDefault(); cur.go(cur.i + 1) } if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); cur.go(cur.i - 1) } });
let sx = null; addEventListener('touchstart', e => { sx = e.touches.length === 1 && !e.target.closest('.ctabs,.map') ? [e.touches[0].clientX, e.touches[0].clientY] : null }, {passive: true});
addEventListener('touchend', e => { if (!cur || !sx) return; const d = e.changedTouches[0], x = d.clientX - sx[0], y = d.clientY - sx[1]; sx = null; if (Math.abs(x) > 70 && Math.abs(x) > Math.abs(y) * 2) cur.go(cur.i + (x < 0 ? 1 : -1)) }, {passive: true});
/* '한눈에'처럼 카드 여섯 장을 반드시 한 쪽에(12/29 17:31 석스님 "구성 요소들의 크기와 배치를 조절해봐"). 줄 나누기와 칸 너비를 여러 가지로 놓아 보고 글자가 가장 크게 들어가는 배치를 고른다 */
const W3 = [[1, 1, 1], [4, 6, 5], [4, 5, 6]], W2 = [[1, 1], [5, 6], [6, 5]];
function one(el, o) {
  document.documentElement.classList.toggle('fit', on()); if (o.nav) o.nav.innerHTML = ''; cur = null; if (!on()) return; if (o.nav) o.nav.style.display = 'none';
  const cs = getComputedStyle(el), H = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom), W = el.clientWidth; if (H < 100) return;
  const top0 = o.top && o.top.textContent.trim() ? o.top : null, pg = document.createElement('div'), z = document.createElement('div'); pg.className = 'fp one on'; z.className = 'fo'; pg.dataset.textfit = 'off'; pg.appendChild(z);
  el.replaceChildren(pg); el.classList.add('laid'); const G = 10, n = W < 1000 ? 2 : 3, floor = (innerHeight < 640 ? 12 : 13) / 14;   // 카드 안에서 가장 작은 글자가 14px이니 이 배율 아래로는 줄이지 않는다
  let top = top0, R = [];
  const rows = () => { R = []; for (let i = 0; i < o.cards.length; i += n) { const d = document.createElement('div'); d.className = 'fr'; d.append(...o.cards.slice(i, i + n)); R.push(d) } z.replaceChildren(...(top ? [top] : []), ...R) };
  /* 모자랄 때 줄이는 차례(디자인팀): 실적 발표 띠, 성장과 위험을 네 줄 세 줄로, 파는 것을 다섯 가지와 그 밖으로 */
  const less = k => { top = k ? null : top0; const m = k < 2 ? 9 : k < 3 ? 4 : 3; for (const c of o.cards) { const L = [...c.querySelectorAll('.grw li')], P = [...c.querySelectorAll('.pr2>:not(tf-j)')]; L.forEach((e, i) => e.classList.toggle('cut', i >= m)); P.forEach((e, i) => e.classList.toggle('cut', i >= (m + 1) * 4)); c.classList.toggle('few', L.length > m || P.length > (m + 1) * 4); c.classList.toggle('sum5', k > 3) } rows() };
  const tryAt = s => { z.classList.add('try'); z.style.height = ''; z.style.zoom = s; z.style.width = W / s + 'px'; const pick = R.map((d, i) => { d.style.height = ''; let b = [1e9]; for (const t of n === 2 ? W2 : i ? W3 : [[1, 1, 1]]) { d.style.gridTemplateColumns = t.map(x => `minmax(0,${x}fr)`).join(' '); const bad = [...d.querySelectorAll('.prow,.gs div,.dl div,.pr2,h3')].some(e => e.scrollWidth > e.clientWidth + 2) || [...d.querySelectorAll('.prow .tr')].some(e => e.clientWidth && e.clientWidth < 50), h = d.offsetHeight + (bad ? 500 : 0); if (h < b[0] - 1) b = [h, t] } return b });
    const used = pick.reduce((a, b) => a + b[0], 0) + (top ? top.offsetHeight : 0) + G * (R.length - (top ? 0 : 1)); return {ok: used * s <= H, pick, s, free: H / s - used} };
  const search = () => { let lo = floor * .8, hi = 1.3, got = null; for (let i = 0; i < 7; i++) { const m = (lo + hi) / 2, x = tryAt(m); if (x.ok) { got = x; lo = m } else hi = m } return got || tryAt(floor * .8) };
  let best = null, k = 0; const step = () => { for (; k < 5; k++) { less(k); best = search(); pg.dataset.less = k; if (best.s >= floor) break } }; step();
  /* 남는 높이는 낮은 줄부터 채워 줄 높이를 같게 한다 */
  const put = () => { z.classList.remove('try'); z.style.zoom = best.s; z.style.width = W / best.s + 'px'; z.style.height = (H - 1) / best.s + 'px'; const h = best.pick.map(p => p[0]); let f = Math.max(0, best.free); while (f > .5) { const lo = Math.min(...h), I = h.flatMap((v, i) => v < lo + .5 ? [i] : []), nx = Math.min(...h.filter(v => v >= lo + .5)), d = Math.min(f / I.length, nx - lo); I.forEach(i => h[i] += d); f -= d * I.length }
    R.forEach((d, i) => { d.style.gridTemplateColumns = best.pick[i][1].map(x => `minmax(0,${x}fr)`).join(' '); d.style.height = Math.floor(h[i]) + 'px' });
    for (const q of z.querySelectorAll('.sq')) { q.style.width = '122px'; const b = q.parentNode; q.style.width = Math.floor(Math.max(122, Math.min(b.clientWidth * .46, b.clientHeight - 2))) + 'px'; if ([...b.querySelectorAll('.dl span')].some(e => e.offsetHeight > 24) || b.scrollWidth > b.clientWidth + 2) q.style.width = Math.floor(Math.max(122, Math.min(b.clientWidth * .36, b.clientHeight - 2))) + 'px' }
    for (const g of z.querySelectorAll('.gs')) { g.classList.remove('big'); if ([...g.children].every(e => e.clientHeight > 105)) { g.classList.add('big'); if (g.scrollHeight > g.clientHeight + 1 || [...g.children].some(e => e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 2)) g.classList.remove('big') } } };
  const cut = () => o.cards.some(c => c.clientHeight && c.scrollHeight > c.clientHeight + 2);
  put(); for (let i = 0; i < 14 && cut(); i++) { if (best.s * .98 < floor && k < 4) { k++; step() } else best = tryAt(best.s * .98); put() }
  pg.dataset.zoom = best.s.toFixed(2); pg.dataset.min = (best.s * 14).toFixed(1); pg.dataset.left = 0; const me = cur = {i: 0, pages: [], one: () => one(el, o), go: i => { if (i < 0) o.prev && o.prev(); else o.next && o.next() }}; if (window.PICK) PICK.ready(el);
  ct.forEach(clearTimeout); ct = [120, 320, 900].map(ms => setTimeout(() => { if (cur === me && cut()) me.one() }, ms));
}
window.FITP = {on, lay, one, PAGED};
})();
