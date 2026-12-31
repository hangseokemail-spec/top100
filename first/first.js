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
    out += `<g data-k="${i}">` + txt(x(i), y, `${+mm}월`, i === ms.length - 1 ? 'b' : '') + (yy !== year ? txt(x(i), y + 17, `${yy.slice(2)}년`, 'yr') : '') + '</g>';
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
      const L = i === n - 1; o += `<g data-k="${i}">`;
      o += rect(x(i) - bw / 2, y0 - a * k, bw, a * k, L ? tone(a - v[i - 1])[0] : 'old');
      o += L ? txt(xe, ye, end, 'big ' + tone(a - v[i - 1])[1]) : txt(x(i), y0 - a * k - 8, num(a, c.unit), 'num');
      if (c.yearAgo && i === n - 5) o += txt(x(i), y0 - a * k - 26, '1년 전');
      o += '</g>';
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
      const L = i === n - 1, b = d[i], tu = tone(a - u[i - 1]), td = tone(b - d[i - 1]); o += `<g data-k="${i}">`;
      o += rect(x(i) - bw / 2, y0 - a * k, bw, a * k, L ? tu[0] : 'old') + rect(x(i) - bw / 2, y0, bw, -b * k, L ? td[0] : 'old2');
      o += txt(L ? pu[0] : x(i), L ? pu[1] : y0 - a * k - 7, num(a, c.unit), L ? 'big ' + tu[1] : 'num');
      o += txt(L ? pd[0] : x(i), L ? pd[1] : y0 - b * k + 17, num(b, c.unit), L ? 'big ' + td[1] : 'num') + '</g>';
    });
    return o + axis(w, y0) + months(ms, x, h - 22);
  },
  // 늘다가 줄어든 증가율. 0선 위아래
  change(c, w, h, tone, floor) {
    const v = c.values, n = v.length, names = c.names.some(t => wide(t) > w / n - 6) ? c.names.map(t => t.replace(/^20(\d\d)년 /, '$1년 ')) : c.names, neg = Math.max(0, ...v.map(a => -a)), pos = Math.max(0, ...v);
    let k = (floor - 30) / (pos || 1);
    if (!pos || neg * k > h - floor - 21) { k = (h - 60) / (pos + neg); floor = 30 + pos * k; }       // 내려간 폭이 크면 0선을 올린다
    const step = w / n, bw = Math.min(step * .58, 150), x = i => i * step + step / 2;
    let o = '';
    v.forEach((a, i) => {
      const L = i === n - 1, t = tone(a < 0 ? a : a - v[i - 1]), s = (a > 0 ? '+' : '−') + Math.abs(a) + '%'; o += `<g data-k="${i}">`;
      o += rect(x(i) - bw / 2, a > 0 ? floor - a * k : floor, bw, Math.abs(a) * k, L ? t[0] : 'old');
      o += txt(x(i), a > 0 ? floor - a * k - 8 : floor - a * k + 21, s, L ? 'big ' + t[1] : 'mid') + txt(x(i), a > 0 ? floor + 20 : floor - 8, names[i], L ? 'b' : '') + '</g>';
    });
    if (v[n - 1] < 0 && floor - v[n - 1] * k + 41 < h) o += txt(x(n - 1), floor - v[n - 1] * k + 39, '1년 전보다').replace('<text', `<text data-k="${n - 1}"`);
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
      const y = floor - bh - (r.length - 1 - i) * gap, own = i === 0; o += `<g data-k="${i}">`;
      if (own && c.band) o += rect(x0 + c.band[0] * k, y - 8, (c.band[1] - c.band[0]) * k, bh + 16, 'band') + txt(x0 + c.band[1] * k, y - 13, c.bandName, '', 'end');
      o += rect(x0, y, a.v * k, bh, own ? 'ink' : 'old') + txt(0, y + bh / 2 + 5, a.n, own ? 'b' : '', 'start');
      let end = a.v;
      if (c.band && a.v > c.band[0]) end = c.band[0] - 1;                        // 띠와 겹치지 않게 띠 앞에 적는다
      if (own && c.band && a.v > c.band[0]) o += `<path class="edge" d="M${(x0 + c.band[0] * k).toFixed(1)} ${y - 8}v${bh + 16}"/>`;
      o += txt(x0 + end * k - 8, y + bh / 2 + 7, Math.round(a.v) + c.unit, own ? (bh < 20 ? 'mid tw' : 'big tw') : 'mid', 'end') + '</g>';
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

/* 판단을 바꿀 조건(장부 future/firm/record의 breaks_if, 이름은 회사 화면과 같게). 첫 화면에는 하나만, 나머지는 누르면 나온다.
   이미 닿은 것이 먼저고, 없으면 위의 '확인' 줄과 겹치지 않는 것, 그 가운데 눈금에 놓을 숫자가 있는 것. 빨강은 '오르면'의 뜻이라 닿은 표시에 쓰지 않는다(디자인팀 12/31) */
const cond = s => { const r = [[/에 못 미침$/, '에 못 미치면'], [/늘어남$/, '늘면'], [/줄어듦$/, '줄면'], [/늦어짐$/, '늦어지면'], [/내림$/, '내리면'], [/아래$/, '아래로 내려가면'], [/말함$/, '말하면'], [/면 크게 다시 봄$/, '면']].find(x => x[0].test(s)); return r ? s.replace(r[0], r[1]) : s; };
const plain = s => s.replace(/\([^)]*\)/g, '').split(', ')[0].trim();
/* 조건 글에 주어가 따로 있으면 쉼표로 끊고, 그 주어가 이름에 이미 들어 있으면 이름을 뺀다 */
const full = b => { const m = plain(b.metric), l = b.state === '닿음' ? b.line : cond(b.line), who = /([가-힣]{2,})[이가] /.exec(b.line); return who ? m.includes(who[1]) ? l : `${m}, ${l}` : m + ((m.charCodeAt(m.length - 1) - 0xAC00) % 28 ? '이 ' : '가 ') + l; };
const figs = s => (s.match(/\d[\d,.]*/g) || []).filter(x => !/^20\d\d$/.test(x));
const pickBreak = it => { const L = it.breaks || [], w = figs(it.next.what), far = L.filter(b => !figs(b.line).some(x => w.includes(x))); return L.find(b => b.state === '닿음') || far.find(b => b.g) || far[0] || L[0]; };
const nowSay = b => { if (!b.now) return ''; const v = b.g && b.g.pair ? b.now.replace(/\([^)]*\)/g, '') : plain(b.now); return /전망|목표|어림/.test(v) ? v : '지금 ' + v; };
const mark = (it, b) => /닿음/.test(b.state) && b.on ? `${md(b.on)} ${b.state}` : `${it.next.when} 확인`;
const breakLine = it => { const b = pickBreak(it), n = b && nowSay(b); return b ? `<button class="bk${b.state === '닿음' ? ' hit' : ''}" aria-label="${esc(it.name)}, 판단을 바꿀 조건 모두 보기"><b>판단을 바꿀 조건</b><span class="kx">${esc(mark(it, b))} ›</span><span class="vx">${esc(full(b))}${n ? `. <i>${esc(n)}</i>` : ''}</span></button>` : ''; };
const breakRow = it => { const b = pickBreak(it), n = b && nowSay(b); return b ? `<small class="bw${b.state === '닿음' ? ' hit' : ''}"><b>판단을 바꿀 조건</b> ${esc(full(b))}${n ? `. ${esc(n)}` : ''} <i>${esc(mark(it, b))}</i></small>` : ''; };
/* 선과 지금 값을 한 줄에. 셈은 회사 화면과 같다(허브 core/radar/v3/gauge.py) */
const gauge = g => { if (!g) return '';
  const f = (v, u) => u === '만 달러' ? (v >= 1e4 ? `${Math.floor(v / 1e4)}억${v % 1e4 ? ' ' + (v % 1e4).toLocaleString('ko') + '만' : ''} 달러` : `${v.toLocaleString('ko')}만 달러`) : `${v < 0 ? '−' : ''}${Math.abs(v).toLocaleString('ko')}${u || ''}`;
  if (g.pair) { const m = Math.max(...g.pair.map(x => x[1])); return `<div class="g2">${g.pair.map(x => `<span>${esc(x[0])}</span><u style="width:${x[1] / m * 100}%"></u><b>${esc(f(x[1], g.unit))}</b>`).join('')}</div>`; }
  const v = [g.line, g.now, g.lo, g.hi].filter(x => x != null), a = Math.min(...v), w = Math.max(...v) - a || Math.abs(a) * .3 || 1, X = z => 24 + (z - a) / w * 52, at = z => `left:${X(z).toFixed(1)}%`, has = g.now != null;
  return `<div class="gz"><u></u>${g.lo != null && g.hi > g.lo ? `<q style="${at(g.lo)};width:${(X(g.hi) - X(g.lo)).toFixed(1)}%"></q>` : ''}<s style="${at(g.line)}"></s><em class="a" style="${at(g.line)}">선 ${f(g.line, g.unit)}</em>${has || g.lo === g.hi ? `<i class="${has ? '' : 'o'}" style="${at(has ? g.now : g.lo)}"></i>` : ''}<em class="n" style="${at(has ? g.now : (g.lo + g.hi) / 2)}">${has ? '지금 ' + f(g.now, g.unit) : '회사가 말한 값'}</em></div>`; };
const due1 = (it, b) => { const w = /분기마다/.test(b.when) ? '다음 분기 발표' : /발표$/.test(b.when) ? b.when : b.when + ' 발표', d = it.soon && !/연간/.test(b.when) ? it.next.when + ', ' : ''; return `${d}${w}에서`; };
const breakBox = it => `<form method="dialog"><h2>${esc(it.name)}, 판단을 바꿀 조건</h2><button aria-label="닫기">닫기</button></form><p class="bn">아래 가운데 하나라도 일어나면 이 회사를 다시 판단한다. 사고팔라는 신호는 아니다. 선은 회사가 낸 숫자를 바탕으로 여기서 정했다.</p><ul class="bl2">${rows(it.breaks, b => { const done = b.on && /닿음/.test(b.state);
  return `<h3>${esc(b.metric)}</h3><strong>${esc(b.state === '닿음' ? b.line : cond(b.line))}</strong>${gauge(b.g)}<dl>${b.now && (!b.g || b.g.now == null && !b.g.pair || /전망|목표|어림/.test(b.now)) ? `<dt>지금</dt><dd>${esc(b.now)}</dd>` : ''}${done ? `<dt>판정</dt><dd class="${b.state === '닿음' ? 'hit' : ''}">${md(b.on)} 발표에서 이 선에 ${b.state === '닿음' ? '닿았다' : '닿지 않았다'}${typeof b.got === 'string' ? `. ${esc(b.got)}` : ''}</dd>` : ''}${b.when ? `<dt>확인</dt><dd>${esc(due1(it, b))}</dd>` : ''}</dl>${b.why ? `<p>${esc(b.why)}</p>` : ''}`; })}</ul>`;

function card(it, cls, first) {
  const s = it.stat, was = it.before;
  return `<article class="${cls}" data-t="${esc(it.t)}"><header><h2><a href="${link(it.t)}">${esc(it.name)}</a></h2><small>${esc(it.t)}</small><button class="src" aria-label="${esc(it.name)} 숫자의 출처">출처</button></header>
${was ? `<p class="was"><b>${md(was.date)}</b><span>${esc(was.text)}</span></p>` : first ? '' : '<p class="was"><b>처음</b><span>앞서 적은 생각이 없다</span></p>'}<p class="now"><b>${md(it.now.date)}</b><span>${esc(it.now.text)}</span></p>
<small class="cap">${esc(it.chart.caption)}</small><div class="ch" data-pick></div>${s ? `<p class="st"><strong class="${{ up: 'r', down: 'bl' }[s.dir] || ''}">${s.dir === 'down' && s.arrow ? '▼ ' : ''}${esc(s.value)}</strong><span>${s.unit ? esc(s.unit) + ', ' : ''}${esc(s.words)}</span></p>` : ''}
<p class="nx"><b>${esc(it.next.when)} 확인</b><span>${esc(it.next.what)}</span></p>${breakLine(it)}</article>`;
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
  document.querySelector('.lede').innerHTML = fresh.length ? '새로 나온 숫자가 오르면 <b class="r">빨강</b>, 내리면 <b class="bl">파랑</b>이다. 좋고 나쁨이나 사고팔라는 뜻은 아니다. 누르면 그것만 진해진다.'
    : '다음에 생각이 달라질 수 있는 날을 가까운 차례로 적었다.';
  const g = document.querySelector('.g');
  const rs = document.querySelector('.rest'), nx = document.querySelector('.next');
  const row = i => `<li><a href="${link(i.t)}"><b>${esc(i.name)}</b><span>${esc(i.now.text)}<small>${md(i.now.date)}${i.stat ? ', ' + esc(i.stat.words.split('. ')[0]) + ' ' + small1(i.stat) : ''}</small>${breakRow(i)}</span>${mini(small(i.chart))}</a></li>`;
  const due = (i, full) => `<li><a href="${link(i.t)}"><strong>${esc(i.when)}</strong><b>${esc(i.name)}</b><span>${esc(i.what)}${!full || !i.now ? '' : `<small>지금 생각: ${esc(i.now)}</small>`}</span>${!full || !i.mini ? '' : mini(i.mini)}</a></li>`;
  const up = data.upcoming || [], title = `나머지 ${N[rest.length] || rest.length} 곳`;
  // 숫자의 출처는 누르면 열린다
  const dlg = document.querySelector('dialog');
  g.onclick = e => {
    const k = e.target.closest('.bk');
    if (k) { dlg.innerHTML = breakBox(show.find(x => x.t === k.closest('article').dataset.t)); dlg.showModal(); return; }
    const b = e.target.closest('.src');
    if (!b) return;
    const it = show.find(x => x.t === b.closest('article').dataset.t);
    dlg.innerHTML = `<form method="dialog"><h2>${esc(it.name)} 숫자의 출처</h2><button aria-label="닫기">닫기</button></form><ul>${rows(it.numbers || [], n => {
      const o = n.original;
      return `<b>${esc(n.value)}</b><div><span>${esc(n.what)}</span>` + (o ? `<a href="${esc(o.url)}" target="_blank" rel="noopener"><u>${esc(o.doc)}</u><small>${[o.id, o.date].filter(Boolean).map(x => `<i>${esc(x)}</i>`).join(' ')}</small></a>` : `<small>${esc(n.note || '아직 원문과 맞추지 않았다')}</small>`) + '</div>';
    })}</ul>`;
    dlg.showModal();
  };
  dlg.onclick = e => { if (e.target === dlg) dlg.close(); };

  /* 넓은 화면과 아이패드는 아래로 내리지 않는다(12/29 15:30 석스님 "스크롤 내리지 않게.. 여차하면 탭을 더 만들어").
     화면에 들어가는 만큼만 한 쪽에 두고, 넘치면 글을 자르지 않고 탭을 더 만든다. 휴대폰은 아래로 이어 읽는다 */
  const tb = document.querySelector('.tb'), main = document.querySelector('main'), paged = () => matchMedia('(min-width:700px) and (min-height:560px)').matches;
  let at = 0, V = [];
  const even = (list, cap) => { const k = Math.ceil(list.length / cap), o = []; for (let i = 0, s = 0; i < k; i++) { const m = Math.ceil((list.length - s) / (k - i)); o.push(list.slice(s, s += m)) } return o; };
  const cards = L => { const c = innerWidth < 1200 && L.length === 3 ? ['w3', 'w3', 'w6'] : classes(L.length); g.innerHTML = L.map((it, i) => card(it, c[i], !moved)).join(''); };
  /* 같은 줄에 선 회사는 글 칸의 높이를 맞춰, 그림과 큰 숫자와 '확인' 줄이 나란히 서게 한다 */
  const level = () => { const line = new Map(), A = [...g.children]; A.forEach(a => { const t = Math.round(a.getBoundingClientRect().top); line.set(t, [...(line.get(t) || []), a]); });
    line.forEach(R => { if (R.length > 1) ['.now', '.cap', '.st', '.nx', '.bk'].forEach(k => { const E = R.map(a => a.querySelector(k)).filter(Boolean), m = Math.max(...E.map(e => e.getBoundingClientRect().height)); E.forEach(e => e.style.minHeight = m + 'px'); }); }); };
  const graphs = L => (level(), [...g.children]).forEach((a, i) => {
    const it = L[i], el = a.querySelector('.ch'), low = innerWidth < 700 && it.chart.kind === 'peers';           // 휴대폰에서는 달 이름이 없는 그림의 아래 빈칸을 뺀다
    el.innerHTML = '';
    const w = Math.floor(el.clientWidth), h = paged() ? Math.floor(el.clientHeight) : innerWidth < 700 ? 214 : 240, tone = d => !d ? ['ink', ''] : d > 0 ? ['up', 'tu'] : ['dn', 'td'];
    el.innerHTML = `<svg width="${w}" height="${low ? h - 34 : h}" role="img" aria-label="${esc(it.chart.alt)}">${DRAW[it.chart.kind](it.chart, w, h, tone, h - 44)}</svg>`;
  });
  const face = v => {                                                             // 한 쪽을 화면에 놓는다
    g.hidden = v.kind !== 'cards'; rs.hidden = v.kind !== 'rest'; nx.hidden = v.kind !== 'due';
    if (v.kind === 'cards') { cards(v.list); graphs(v.list); }
    if (v.kind === 'rest') rs.innerHTML = v.list.map(row).join('');
    if (v.kind === 'due') { nx.className = 'next only'; nx.innerHTML = `<ol>${v.list.map(i => due(i, true)).join('')}</ol>`; }
  };
  const tight = v => { face(v); const b = v.kind === 'cards' ? g : v.kind === 'rest' ? rs : nx;
    return main.scrollHeight > main.clientHeight + 1 || b.scrollHeight > b.clientHeight + 1 || (v.kind === 'cards' ? [...g.children].some(a => a.scrollHeight > a.clientHeight + 1 || a.querySelector('.ch').clientHeight < 168)
      : [...b.querySelectorAll('li')].some(l => l.firstElementChild.scrollHeight > l.clientHeight + 1)); };
  const cut = (list, kind) => { if (!list.length) return []; let cap = kind === 'cards' ? MAX : 8; for (; cap > 1; cap--) if (!even(list, cap).some(L => tight({ kind, list: L }))) break; return even(list, cap).map(L => ({ kind, list: L })); };
  const turn = i => { at = Math.max(0, Math.min(V.length - 1, i)); [...tb.children].forEach((b, k) => { b.setAttribute('aria-selected', k === at); b.tabIndex = k === at ? 0 : -1; }); face(V[at]); };
  const build = () => {
    const on = paged(); document.documentElement.classList.toggle('one', on); tb.hidden = !on;
    if (!on) {                                                                   // 휴대폰: 모두 아래로 잇는다
      g.hidden = !show.length; cards(show); graphs(show);
      rs.hidden = !rest.length; rs.innerHTML = `<li><h2>${title}</h2></li>` + rest.map(row).join('');
      const soon = up.slice(0, !show.length ? 6 : show.length <= 3 ? 3 : 0); nx.hidden = !soon.length; nx.className = 'next' + (show.length ? '' : ' only');
      nx.innerHTML = (show.length ? '<h2>다음에 볼 것</h2>' : '') + `<ol>${soon.map(i => due(i, !show.length)).join('')}</ol>`; return;
    }
    tb.innerHTML = '<button role="tab">가</button>';                              // 탭 줄의 높이까지 넣고 잰다
    const A = cut(show, 'cards'), B = cut(rest, 'rest'), C = cut(up, 'due');
    V = [...A, ...B, ...C]; tb.hidden = V.length < 2;
    const nm = L => L.map(i => i.name).join(', '), no = (t, i, n) => n > 1 ? `${t} ${i + 1}` : t;
    /* 나뉜 '다음에 볼 것'은 번호 대신 날짜로. 두 쪽의 날짜가 같으면 번호를 쓴다 */
    const span = v => { const d = v.list.map(x => (/^\d+\/\d+/.exec(x.when) || [''])[0]), a = d[0], b = d.at(-1); return a && b ? a === b ? a : `${a}~${b}` : ''; }, all = C.map(span);
    const days = (v, i) => C.length > 1 && all[i] && new Set(all).size === C.length ? `다음에 볼 것 ${all[i]}` : no('다음에 볼 것', i, C.length);
    const put = long => tb.innerHTML = [...A.map((v, i) => A.length > 1 && long ? nm(v.list) : no(moved ? '생각이 달라진 곳' : `먼저 볼 ${N[show.length]} 곳`, i, A.length)), ...B.map((v, i) => no(title, i, B.length)), ...C.map((v, i) => days(v, i))].map(t => `<button role="tab">${esc(t)}</button>`).join('');
    put(true); if (tb.scrollWidth > tb.clientWidth + 1) put(false);
    turn(at);
  };
  tb.onclick = e => { const b = e.target.closest('button'); if (b) turn([...tb.children].indexOf(b)); };
  addEventListener('keydown', e => { if (!paged() || dlg.open || /INPUT/.test(e.target.tagName)) return; const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { turn(at + d); if (tb.contains(document.activeElement)) tb.children[at].focus(); } });
  let sx = null; main.addEventListener('touchstart', e => { sx = [e.touches[0].clientX, e.touches[0].clientY]; }, { passive: true });
  main.addEventListener('touchend', e => { if (!sx || !paged()) return; const dx = e.changedTouches[0].clientX - sx[0], dy = e.changedTouches[0].clientY - sx[1]; sx = null; if (Math.abs(dx) > 90 && Math.abs(dx) > 2 * Math.abs(dy)) turn(at + (dx < 0 ? 1 : -1)); }, { passive: true });
  build();
  document.fonts.ready.then(build);
  let w = innerWidth, hh = innerHeight, tm;
  addEventListener('resize', () => { if (innerWidth !== w || (paged() && innerHeight !== hh)) { w = innerWidth; hh = innerHeight; clearTimeout(tm); tm = setTimeout(build, 80); } });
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
  /* 세 앱이 한 주에 한 회사를 함께 본다(core/radar/gap.py가 월요일에 정한다). 여기는 공식 자료만 보이기로 해서(12/10 석스님) 이익 예상과 주가 숫자는 레이더로 넘긴다. 지난주 것이면 싣지 않는다 */
  fetch('/core/data/gap.json', { cache: 'no-cache' }).then(r => r.json()).then(x => {
    const p = x.week, a = document.querySelector('.wk'); if (!p || !p.t || Date.now() - Date.parse(p.from) > 8 * 864e5) return;
    a.innerHTML = `<span>이번 주<span class="lw"> 살필 회사</span> <b>${esc(p.n || p.t)}</b><span class="lw">, 이유는 실적 레이더에서</span></span>`; a.hidden = false;
  }).catch(() => {});
}).catch(() => location.replace('../?all#map'));                                    // 자료를 못 읽으면 지도와 표를 보인다
