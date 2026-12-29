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
      for (; k < a.path.length; k++) { const c = a.path[k].cloneNode(false); if (c.id) c.removeAttribute('id'); if (c.tagName === 'DETAILS') c.open = true; if (c.tagName === 'TABLE') { const th = a.path[k].tHead || a.path[k]._th; if (th) { a.path[k]._th = th; if (!a.els.includes(th)) c.appendChild(th.cloneNode(true)) } } (k ? cur[k - 1].el : z).appendChild(c); cur.push({src: a.path[k], el: c}) }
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
function title(pg, name, i) { const hs = [...pg.querySelectorAll('h4,.ttl,.q5 h3,.words h3,.gcard h5,h5,summary,dt')].map(h => { const c = h.cloneNode(true); c.querySelectorAll('small,.note,.lv,tf-j').forEach(x => x.remove()); return short(c.textContent) }).filter(Boolean); return hs[0] || (i ? name + ' ' + (i + 1) : name) }
let cur = null, ft;
/* 글꼴이 늦게 오면 글 높이가 달라지니 다시 맞춘다 */
const refit = () => { if (!cur) return; if (cur.one) return cur.one(); cur.pages.forEach((p, i) => { p.classList.add('on'); cur.pages.forEach((q, j) => q.classList.toggle('on', i === j)); fill(p) }); cur.pages.forEach((q, j) => q.classList.toggle('on', j === cur.i)) };
if (document.fonts) document.fonts.addEventListener('loadingdone', () => { clearTimeout(ft); ft = setTimeout(refit, 60) });
function lay(el, o) {
  document.documentElement.classList.toggle('fit', on()); if (o.nav) o.nav.innerHTML = ''; cur = null; if (!on()) return;
  el.classList.remove('laid'); el.querySelectorAll('details').forEach(d => { d.open = true; const m = d.querySelector('summary'); if (m) m.textContent = m.textContent.replace(/ 펼치기$/, '') }); even(el);
  const cs = getComputedStyle(el), cap = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom); if (cap < 100) return;
  const A = atoms(el, [], cap, []); if (!A.length) return; sizes(A); const pages = build(split(A, cap * 1.02));
  el.replaceChildren(...pages); el.classList.add('laid');
  pages.forEach((p, i) => { pages.forEach((q, j) => q.classList.toggle('on', i === j)); fill(p) });
  const used = {}, names = pages.map((p, i) => { let n = title(p, o.name, i); if (used[n]) n = n + ' ' + (used[n] = used[n] + 1); else used[n] = 1; return n });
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
const W3 = [[1, 1, 1], [4, 6, 5], [4, 5, 6], [5, 6, 4], [3, 5, 4], [3, 4, 5], [3, 6, 4], [3, 5, 6], [2.6, 5, 5], [2.4, 4, 5.6], [4, 4.5, 6], [4, 5, 7], [3.6, 4, 6], [2.4, 5.4, 4.6], [2.4, 6, 4.4]], W2 = [[1, 1], [5, 6], [6, 5], [5, 7], [7, 5], [4, 6.4]];
function one(el, o) {
  document.documentElement.classList.toggle('fit', on()); if (o.nav) o.nav.innerHTML = ''; cur = null; if (!on()) return; if (o.nav) o.nav.style.display = 'none';
  const cs = getComputedStyle(el), H = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom), W = el.clientWidth; if (H < 100) return;
  let top = o.top && o.top.isConnected && o.top.textContent.trim() ? o.top : null, pg = document.createElement('div'), z = document.createElement('div'); pg.className = 'fp one on'; z.className = 'fo'; pg.dataset.textfit = 'off'; pg.appendChild(z);
  const rows = n => { const R = []; for (let i = 0; i < o.cards.length; i += n) { const d = document.createElement('div'); d.className = 'fr'; d.append(...o.cards.slice(i, i + n)); R.push(d) } z.replaceChildren(...(top ? [top] : []), ...R); return R };
  el.replaceChildren(pg); el.classList.add('laid'); z.classList.add('try'); const G = 10; let best = null;
  const tryAt = (R, n, s) => { const T = n === 3 ? W3 : W2; z.style.zoom = s; z.style.width = W / s + 'px'; let sum = top ? top.offsetHeight : 0; const pick = R.map(d => { let b = [1e9]; for (const t of T) { d.style.gridTemplateColumns = t.map(x => `minmax(0,${x}fr)`).join(' '); const wide = [...d.querySelectorAll('.prow,.gs div,.dl div,.pr2,h3')].some(e => e.scrollWidth > e.clientWidth + 2), thin = [...d.querySelectorAll('.prow .tr')].some(e => e.clientWidth < 60); for (const two of d.querySelector('.dl') ? [0, 1] : [0]) { d.classList.toggle('dl2', !!two); const h = d.offsetHeight + (wide || thin || [...d.querySelectorAll('.dl span')].some(e => e.offsetHeight > 24 && two) ? 500 : 0); if (h < b[0] - 1) b = [h, t, two] } } return b }); sum += pick.reduce((a, b) => a + b[0], 0) + G * (R.length - (top ? 0 : 1)); return {ok: sum * s <= H, pick, s, n} };
  const search = () => {for (const n of W < 1000 && H > W ? [2] : W < 1000 ? [3, 2] : [3]) { const R = rows(n), need = s => tryAt(R, n, s);
    let lo = .62, hi = 1.3, got = null; for (let i = 0; i < 6; i++) { const m = (lo + hi) / 2, x = need(m); if (x.ok) { got = x; lo = m } else hi = m } got ||= need(.62); if (!best || got.s > best.s) best = got } };
  search(); if (best.s < .86 && top) { top = null; best = null; search() }   // 아주 낮은 창에서는 글자를 줄이는 대신 위 띠(실적 레이더로 가는 줄)를 뺀다
  const put = () => { const R = rows(best.n); z.classList.remove('try'); z.style.zoom = best.s; z.style.width = W / best.s + 'px'; z.style.height = (H - 1) / best.s + 'px'; const sum = best.pick.reduce((a, b) => a + b[0], 0), free = Math.max(0, H / best.s - sum - (top ? top.offsetHeight + G : 0) - G * (R.length - 1));
    R.forEach((d, i) => { d.classList.toggle('dl2', !!best.pick[i][2]); d.style.gridTemplateColumns = best.pick[i][1].map(x => `minmax(0,${x}fr)`).join(' '); d.style.height = Math.floor(best.pick[i][0] + free * best.pick[i][0] / sum) + 'px' }) };
  put(); for (let i = 0; i < 6 && o.cards.some(c => c.scrollHeight > c.clientHeight + 2); i++) { const n = best.n; z.classList.add('try'); z.style.height = ''; const R = rows(n); R.forEach(d => d.style.height = ''); best = {...best, ...tryAt(R, n, best.s * .97)}; put() }
  pg.dataset.zoom = best.s.toFixed(2); pg.dataset.left = 0; cur = {i: 0, pages: [], one: () => { const c = [...o.cards]; one(el, {...o, cards: c}) }, go: i => { if (i < 0) o.prev && o.prev(); else o.next && o.next() }}; if (window.PICK) PICK.ready(el);
  ct.forEach(clearTimeout); const me = cur; ct = [120, 320, 900].map(ms => setTimeout(() => { if (cur === me && o.cards.some(c => c.clientHeight && c.scrollHeight > c.clientHeight + 2)) me.one() }, ms));
}
window.FITP = {on, lay, one};
})();
