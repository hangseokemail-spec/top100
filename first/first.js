/* 기업 TOP100 첫 화면. 회사마다 그림 하나와 큰 숫자 한 줄. 자료는 data.json, 규칙은 ../전략팀에.md
   그림은 칸의 실제 너비로 그려서 글자 크기가 어느 화면에서나 같다. */
const N = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열'];
const MAX = 5;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const txt = (x, y, s, c = '', a = 'middle') => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${a}" class="${c}">${esc(s)}</text>`;
const rect = (x, y, w, h, c) => `<rect class="${c}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${Math.max(h, 0).toFixed(1)}"/>`;
const axis = (w, y) => `<line class="ax" x1="0" x2="${w}" y1="${y}" y2="${y}"/>`;
const NUM = (v, u) => { if (u === '만' && Math.abs(v) >= 1e4) return NUM(v / 1e4, '억'); const a = Math.abs(v) < 10 ? +Math.abs(v).toFixed(1) : Math.abs(v); return (v < 0 ? '−' : '') + (a < 10 && a % 1 ? a.toFixed(1) : Math.round(a).toLocaleString('ko')) + u; };   // 10보다 작으면 소수 한 자리. 반올림은 여기서 한 번만
const num = NUM;
const wide = (s, big) => [...s].reduce((n, c) => n + (c > '가' ? .92 : /[.,]/.test(c) ? .3 : .62), 0) * (big ? 22 : 14);                          // 글자가 차지할 너비
const hit = (x1, s1, x2, s2) => Math.abs(x1 - x2) < (wide(s1, true) + wide(s2)) / 2 + 6;
const last = (a, n) => a.slice(-n);
const fit = (w, n) => Math.max(5, Math.min(n, Math.floor(w / 54)));           // 좁으면 최근 분기만. 1년 전 분기는 늘 남는다
const edge = (x, half, w) => Math.min(Math.max(x, half), w - half);

function months(ms, x, y) {
  let out = '', year = null;
  ms.forEach((m, i) => {
    const [yy, mm] = m.split('-');
    out += txt(x(i), y, `${+mm}월`, i === ms.length - 1 ? 'b' : '');
    if (yy !== year) out += txt(x(i), y + 17, `${yy.slice(2)}년`, 'yr');
    year = yy;
  });
  return out;
}

const DRAW = {
  // 갈수록 커지거나 줄어드는 한 가지 값
  columns(c, w, h, tone, floor) {
    if (c.unit === '만' && Math.max(...c.values) >= 1e4) c = { ...c, values: c.values.map(v => v / 1e4), unit: '억', two: true };     // 만과 억이 섞이면 모두 억으로, 소수 둘째 자리까지
    const num = (v, u) => c.two ? v.toFixed(2) + u : NUM(v, u);
    const n = fit(w, c.values.length), v = last(c.values, n), ms = last(c.months, n), y0 = floor;
    const step = w / n, bw = Math.min(step * .68, 90), x = i => i * step + step / 2;
    const end = num(v[n - 1], c.unit), xe = edge(x(n - 1), wide(end, true) / 2 + 2, w), near = hit(xe, end, x(n - 2), num(v[n - 2], c.unit));
    const k = (y0 - (near ? 50 : 32)) / Math.max(...v), up = y0 - v[n - 1] * k - 8;
    const ye = near ? Math.min(up, y0 - v[n - 2] * k - 26) : up;                     // 앞 막대의 숫자와 닿으면 한 줄 위로
    let o = '';
    v.forEach((a, i) => {
      const L = i === n - 1;
      o += rect(x(i) - bw / 2, y0 - a * k, bw, a * k, L ? tone(a - v[i - 1])[0] : 'old');
      o += L ? txt(xe, ye, end, 'big ' + tone(a - v[i - 1])[1]) : txt(x(i), y0 - a * k - 8, num(a, c.unit), 'num');
      if (c.yearAgo && i === n - 5) o += txt(x(i), y0 - a * k - 26, '1년 전');
    });
    return o + axis(w, y0) + months(ms, x, y0 + 20);
  },
  // 위와 아래가 서로 엇갈리는 두 값. 같은 단위, 같은 눈금. 이름은 막대 밖에 둔다(넓으면 왼쪽, 좁으면 위아래 빈 줄)
  updown(c, w, h, tone) {
    const g = w >= 480 ? 80 : 0, n = fit(w - g, c.up.length), u = last(c.up, n), d = last(c.down, n), ms = last(c.months, n);
    const top = g ? 46 : 58, bot = h - 88, k = (bot - top) / (Math.max(...u) + Math.max(...d.map(v => -v))), y0 = top + Math.max(...u) * k;
    const step = (w - g) / n, bw = Math.min(step * .66, 90), x = i => g + i * step + step / 2, [a1, a2] = c.downName;
    // 마지막 큰 숫자가 앞 막대의 숫자와 닿으면 한 줄 비켜 적는다
    const place = (v, y, ye, dir) => { const s = num(v[n - 1], c.unit), xe = edge(x(n - 1), wide(s, true) / 2 + 2, w); return [xe, hit(xe, s, x(n - 2), num(v[n - 2], c.unit)) ? (dir < 0 ? Math.min(ye, y - 18) : Math.max(ye, y + 23)) : ye]; };
    const pu = place(u, y0 - u[n - 2] * k - 7, y0 - u[n - 1] * k - 7, -1), pd = place(d, y0 - d[n - 2] * k + 17, y0 - d[n - 1] * k + 26, 1);
    let o = g ? txt(0, y0 - 10, c.upName, 'side', 'start') + txt(0, y0 + 22, a1, 'side', 'start') + txt(0, y0 + 42, a2, 'side', 'start')
      : txt(0, 16, c.upName, 'side', 'start') + txt(0, bot + 24, `${a1} ${a2}`, 'side', 'start');
    u.forEach((a, i) => {
      const L = i === n - 1, b = d[i], tu = tone(a - u[i - 1]), td = tone(b - d[i - 1]);
      o += rect(x(i) - bw / 2, y0 - a * k, bw, a * k, L ? tu[0] : 'old') + rect(x(i) - bw / 2, y0, bw, -b * k, L ? td[0] : 'old2');
      o += txt(L ? pu[0] : x(i), L ? pu[1] : y0 - a * k - 7, num(a, c.unit), L ? 'big ' + tu[1] : 'num');
      o += txt(L ? pd[0] : x(i), L ? pd[1] : y0 - b * k + 17, num(b, c.unit), L ? 'big ' + td[1] : 'num');
    });
    return o + axis(w, y0) + months(ms, x, h - 22);
  },
  // 늘다가 줄어든 증가율. 0선 위아래
  change(c, w, h, tone, floor) {
    const v = c.values, n = v.length, neg = Math.max(0, ...v.map(a => -a)), pos = Math.max(0, ...v);
    let k = (floor - 30) / (pos || 1);
    if (!pos || neg * k > h - floor - 21) { k = (h - 60) / (pos + neg); floor = 30 + pos * k; }       // 내려간 폭이 크면 0선을 올린다
    const step = w / n, bw = Math.min(step * .58, 150), x = i => i * step + step / 2;
    let o = '';
    v.forEach((a, i) => {
      const L = i === n - 1, t = tone(a < 0 ? a : a - v[i - 1]), s = (a > 0 ? '+' : '−') + Math.abs(a) + '%';
      o += rect(x(i) - bw / 2, a > 0 ? floor - a * k : floor, bw, Math.abs(a) * k, L ? t[0] : 'old');
      o += txt(x(i), a > 0 ? floor - a * k - 8 : floor - a * k + 21, s, L ? 'big ' + t[1] : 'mid') + txt(x(i), a > 0 ? floor + 20 : floor - 8, c.names[i], L ? 'b' : '');
    });
    if (v[n - 1] < 0 && floor - v[n - 1] * k + 41 < h) o += txt(x(n - 1), floor - v[n - 1] * k + 39, '1년 전보다');
    return o + axis(w, floor);
  },
  // 매출로 말할 수 없는 회사: 임상과 허가가 어디까지 왔나. 칸의 크기는 모두 같고 색도 오르내림 색을 쓰지 않는다
  stages(c, w, h) {
    const n = c.steps.length, gap = 6, rh = Math.min((h - 14) / n - gap, 76);
    return c.steps.map((s, i) => {
      const y = 8 + i * (rh + gap), now = i === c.to, stop = c.to < c.from && i === c.from, m = y + rh / 2 + 6;
      const right = stop ? c.stopName || '멈춤' : i === c.to + 1 && c.nextWhen || '';
      return rect(1, y, w - 2, rh, now ? 'ink' : i < c.to ? 'old' : stop ? 'yet stop' : 'yet')
        + txt(16, m, now ? c.nowName : s, now ? 'big tw' : i < c.to || stop ? 'mid' : 'side soft', 'start') + (right ? txt(w - 16, m, right, 'mid', 'end') : '');
    }).join('');
  },
  // 다른 회사와 나란히 놓는 값. band는 제 과거 범위
  peers(c, w, h, tone, floor) {
    const r = c.rows, x0 = Math.max(64, Math.max(...r.map(a => a.n.length)) * 14 + 10), gap = Math.min((floor - 54) / (r.length - 1), 56), bh = Math.min(26, gap - 6), max = Math.max(...r.map(a => a.v), c.band ? c.band[1] : 0), k = (w - x0 - 4) / max;
    let o = '';
    r.forEach((a, i) => {
      const y = floor - bh - (r.length - 1 - i) * gap, own = i === 0;
      if (own && c.band) o += rect(x0 + c.band[0] * k, y - 8, (c.band[1] - c.band[0]) * k, bh + 16, 'band') + txt(x0 + c.band[1] * k, y - 13, c.bandName, '', 'end');
      o += rect(x0, y, a.v * k, bh, own ? 'ink' : 'old') + txt(0, y + bh / 2 + 5, a.n, own ? 'b' : '', 'start');
      let end = a.v;
      if (c.band && a.v > c.band[0]) end = c.band[0] - 1;                        // 띠와 겹치지 않게 띠 앞에 적는다
      if (own && c.band && a.v > c.band[0]) o += `<path class="edge" d="M${(x0 + c.band[0] * k).toFixed(1)} ${y - 8}v${bh + 16}"/>`;
      o += txt(x0 + end * k - 8, y + bh / 2 + 7, Math.round(a.v) + c.unit, own ? (bh < 20 ? 'mid tw' : 'big tw') : 'mid', 'end');
    });
    return o;
  },
};

// 목록의 작은 글: '▼ 47.6%'는 47.6% 줄었다로 읽히니, 줄어든 폭이 아니라 줄어든 뒤의 값(level)이면 '47.6%로 낮아짐'으로 적는다
const small1 = s => { const v = esc(s.value) + (s.unit ? ' ' + esc(s.unit) : ''), c = v.charCodeAt(v.length - 1) - 0xAC00, b = c >= 0 && c < 11172 ? c % 28 : 0;
  return s.level && s.dir === 'down' ? `${v}${b && b !== 8 ? '으로' : '로'} 낮아짐` : (s.arrow ? '▼ ' : '') + v; };
const md = s => { const [, m, d] = s.split('-'); return `${+m}/${+d}`; };

// 기업 화면이 있는 회사는 이 앱으로, 없으면 실적 레이더로 간다
let HAVE = {}, BOOK = [];   // BOOK: 실적 발표마다 쌓은 기록이 있는 회사
const link = t => BOOK.includes(t) ? `../c/${encodeURIComponent(t)}.html` : HAVE[t] ? `../?all#co-${t.toLowerCase()}` : `/radar/v3/c/${encodeURIComponent(t)}.html`;

function card(it, cls, first) {
  const s = it.stat, was = it.before;
  return `<article class="${cls}" data-t="${esc(it.t)}"><header><h2><a href="${link(it.t)}">${esc(it.name)}</a></h2><small>${esc(it.t)}</small><button class="src" aria-label="${esc(it.name)} 숫자의 출처">출처</button></header>
${was ? `<p class="was"><b>${md(was.date)}</b><span>${esc(was.text)}</span></p>` : first ? '' : '<p class="was"><b>처음</b><span>앞서 적은 생각이 없다</span></p>'}<p class="now"><b>${md(it.now.date)}</b><span>${esc(it.now.text)}</span></p>
<small class="cap">${esc(it.chart.caption)}</small><div class="ch"></div>${s ? `<p class="st"><strong class="${{ up: 'r', down: 'bl' }[s.dir] || ''}">${s.dir === 'down' && s.arrow ? '▼ ' : ''}${esc(s.value)}</strong><span>${s.unit ? esc(s.unit) + ', ' : ''}${esc(s.words)}</span></p>` : ''}
<p class="nx"><b>${esc(it.next.when)} 확인</b><span>${esc(it.next.what)}</span></p></article>`;
}

function classes(n) {                                                              // 회사 수에 따른 자리
  if (n === 1) return ['w6'];
  if (n === 2 || n === 4) return Array(n).fill('w3');
  if (n === 5) return ['w3', 'w3', '', '', 'odd'];
  return Array(n).fill('').map((c, i) => (n === 3 && i === 2 ? 'odd' : c));
}

// 달라진 회사가 없는 날 줄 끝에 놓는 작은 그림. 새 소식이 아니니 색을 쓰지 않는다
function small(c) {
  if (c.kind === 'stages') return { caption: c.caption, steps: c.steps.length, at: c.to, label: c.nowName };
  const p = c.kind === 'peers', v = p ? c.rows.map(r => r.v) : c.kind === 'updown' ? c.down : c.values, at = p ? 0 : v.length - 1;
  return { caption: p ? `${c.caption}. 맨 왼쪽이 ${c.rows[0].n}` : c.kind === 'updown' ? `${c.downName.join(' ')}, ${c.caption}` : c.caption, values: v, at, label: num(v[at], c.unit || '%'), names: c.kind === 'change' ? c.names : null };
}

function mini(m) {
  if (m.steps) return `<span class="mini"><small>${esc(m.caption)}</small><svg viewBox="0 0 200 56" width="200" height="56" role="img" aria-label="${esc(m.label)}">${Array.from({ length: m.steps }, (_, i) =>
    rect(i * 200 / m.steps + 1, 18, 200 / m.steps - 5, 20, i === m.at ? 'ink' : i < m.at ? 'old' : 'yet')).join('')}</svg><em>${esc(m.label)}</em></span>`;
  const W = 200, H = m.names ? 38 : 56, pos = Math.max(0, ...m.values), neg = Math.max(0, ...m.values.map(v => -v)), k = H / (pos + neg), y0 = pos * k, st = W / m.values.length;
  return `<span class="mini"><small>${esc(m.caption)}</small><span class="pic"><svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(m.caption + ' ' + m.label)}">${m.values.map((v, i) =>
    rect(i * st + st * .14, v > 0 ? y0 - v * k : y0, st * .72, Math.abs(v) * k, i === m.at ? 'ink' : 'old')).join('')}${axis(W, Math.min(y0, H - .5))}</svg>${m.names ? `<span class="nm">${m.names.map(n => `<i>${esc(n)}</i>`).join('')}</span>` : ''}</span><em>${esc(m.label)}</em></span>`;
}

const rows = (list, f) => list.map(i => `<li>${f(i)}</li>`).join('');

function render(data) {
  const fresh = data.items.filter(it => it.now.date >= data.since);                 // 차례는 편집국이 정한 그대로
  const moved = fresh.filter(i => i.before).length, show = fresh.slice(0, MAX), rest = fresh.slice(MAX);
  document.querySelector('h1').textContent = moved ? `한 달 새 ${N[moved] || moved + '곳의'} 회사를 보는 생각이 달라졌다`
    : fresh.length ? `${N[fresh.length] || fresh.length + '곳의'} 회사를 보는 생각을 처음 적었다` : '한 달 새 생각이 달라진 회사가 없다';
  document.querySelector('.lede').innerHTML = fresh.length ? '새로 나온 숫자가 오르면 <b class="r">빨강</b>, 내리면 <b class="bl">파랑</b>이다. 좋고 나쁨이나 사고팔라는 뜻은 아니다.'
    : '다음에 생각이 달라질 수 있는 날을 가까운 차례로 적었다.';
  const cls = classes(show.length), g = document.querySelector('.g');
  g.hidden = !show.length;
  g.innerHTML = show.map((it, i) => card(it, cls[i], !moved)).join('');
  const r = document.querySelector('.rest'), nx = document.querySelector('.next');
  r.hidden = !rest.length;
  r.innerHTML = `<li><h2>나머지 ${N[rest.length] || rest.length} 곳</h2></li>` + rows(rest, i => `<a href="${link(i.t)}"><b>${esc(i.name)}</b><span>${esc(i.now.text)}<small>${md(i.now.date)}${i.stat ? ', ' + esc(i.stat.words.split('. ')[0]) + ' ' + small1(i.stat) : ''}</small></span>${mini(small(i.chart))}</a>`);
  // 회사가 적은 날은 남는 자리에 다음에 볼 것을 둔다
  const soon = (data.upcoming || []).slice(0, !show.length ? 6 : show.length <= 3 ? 3 : 0);
  nx.hidden = !soon.length;
  nx.style.setProperty('--n', Math.max(soon.length, 1));
  nx.className = 'next' + (show.length ? '' : ' only');
  nx.innerHTML = (show.length ? '<h2>다음에 볼 것</h2>' : '') + `<ol>${rows(soon, i => `<a href="${link(i.t)}"><strong>${esc(i.when)}</strong><b>${esc(i.name)}</b><span>${esc(i.what)}${show.length || !i.now ? '' : `<small>지금 생각: ${esc(i.now)}</small>`}</span>${show.length || !i.mini ? '' : mini(i.mini)}</a>`)}</ol>`;
  // 숫자의 출처는 누르면 열린다
  const dlg = document.querySelector('dialog');
  g.onclick = e => {
    const b = e.target.closest('.src,.ch');
    if (!b) return;
    const it = show[[...g.children].indexOf(b.closest('article'))];
    dlg.innerHTML = `<form method="dialog"><h2>${esc(it.name)} 숫자의 출처</h2><button aria-label="닫기">닫기</button></form><ul>${rows(it.numbers || [], n => {
      const o = n.original;
      return `<b>${esc(n.value)}</b><div><span>${esc(n.what)}</span>` + (o ? `<a href="${esc(o.url)}" target="_blank" rel="noopener"><u>${esc(o.doc)}</u><small>${[o.id, o.date].filter(Boolean).map(x => `<i>${esc(x)}</i>`).join(' ')}</small></a>` : `<small>${esc(n.note || '아직 원문과 맞추지 않았다')}</small>`) + '</div>';
    })}</ul>`;
    dlg.showModal();
  };
  dlg.onclick = e => { if (e.target === dlg) dlg.close(); };
  if (!show.length) return;

  const draw = () => {
    const wide = innerWidth >= 1000, box = [...g.children];
    box.forEach(a => a.querySelector('.ch').innerHTML = '');
    const lines = wide ? [...new Set(box.map(a => Math.round(a.getBoundingClientRect().top)))].length : 1;
    // 넓은 화면은 한 장을 꽉 채운다. 줄마다 글이 차지한 높이를 빼고 남은 것을 그림이 나눠 갖는다
    const free = wide ? innerHeight - document.querySelector('main').getBoundingClientRect().bottom - scrollY - 2 : 0;
    const each = wide ? Math.max(172, Math.min(lines === 1 ? 620 : 380, free / lines)) : innerWidth < 700 ? 214 : 240;
    const tops = new Map();
    box.forEach(a => { const t = Math.round(a.getBoundingClientRect().top); tops.set(t, Math.max(tops.get(t) || 0, a.scrollHeight)); a.dataset.top = t; });
    const need = box.map(a => { const t = +a.dataset.top, own = [...a.children].reduce((s, e) => s + e.getBoundingClientRect().height, 0); return [t, own]; });
    const most = t => Math.max(...need.filter(n => n[0] === t).map(n => n[1]));
    box.forEach((a, i) => {
      const it = show[i], el = a.querySelector('.ch'), w = Math.floor(el.clientWidth), h = Math.round(each + (innerWidth >= 700 ? most(need[i][0]) - need[i][1] : 0));
      const low = innerWidth < 700 && it.chart.kind === 'peers';                    // 휴대폰에서는 달 이름이 없는 그림의 아래 빈칸을 뺀다
      const tone = d => !d ? ['ink', ''] : d > 0 ? ['up', 'tu'] : ['dn', 'td'];
      el.innerHTML = `<svg width="${w}" height="${low ? h - 34 : h}" role="img" aria-label="${esc(it.chart.alt)}">${DRAW[it.chart.kind](it.chart, w, h, tone, h - 44)}</svg>`;
    });
  };
  draw();
  document.fonts.ready.then(draw);
  let w = innerWidth, hh = innerHeight;
  addEventListener('resize', () => { if (innerWidth !== w || (innerWidth >= 1000 && innerHeight !== hh)) { w = innerWidth; hh = innerHeight; draw(); } });
}

const get = f => fetch(f, { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error(f); return r.json(); });
const want = new URLSearchParams(location.search).get('data');
Promise.all([get(want && /^[\w가-힣.\-]+\.json$/.test(want) ? want : '../data/first.json'), get('../data/top100.json').catch(() => null), get('../data/reports.json').catch(() => ({})), get('../c/list.json').catch(() => [])]).then(([d, top, rep, book]) => {
  BOOK = book;
  const all = (top && top.rows) || [];
  Object.keys(rep).forEach(t => { HAVE[t] = 1; });
  render(d);
  const box = document.querySelector('.top input'), names = [...all.map(c => [c.t, (rep[c.t] || {}).ko || c.n || '']), ...d.items.map(i => [i.t, i.name])];
  document.querySelector('#co').innerHTML = [...new Map(names)].map(([t, n]) => `<option value="${esc(t)}">${esc(n)}</option>`).join('');
  box.onchange = () => {
    const q = box.value.trim().toLowerCase(), hit = q && ([...new Map(names)].find(([t, n]) => t.toLowerCase() === q || n.toLowerCase() === q) || [...new Map(names)].find(([, n]) => n.toLowerCase().includes(q)));
    if (hit) location.href = link(hit[0]);
  };
}).catch(() => location.replace('../?all#map'));                                    // 자료를 못 읽으면 지도와 표를 보인다
