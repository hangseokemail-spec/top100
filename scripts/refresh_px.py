"""TOP100 표(data/top100.json)의 가격으로 정해지는 칸을 공동 시세 풀 일봉으로 매일 다시 계산한다(서버 작업 top100-px).

석스님 2026-12-08 "데이터풀에 시세 데이터 있으니 그 정도는 자동으로 코드로 반영되게 해놔~ 몇일씩 걸리지 않게".
예전엔 Finviz를 받는 클로드 예약이 돌 때만 값이 바뀌어 snap이 며칠씩 묵었다(12/4 → 12/8).

- 다시 계산: px(종가) · mc(= 실효 주식 수 sh × 종가) · r1d · r1w(5거래일) · r1m(21) · r3m(63) · ytd(작년 마지막 종가)
  · r1y·r3y·r5y(같은 날짜, 그날이 휴장이면 그 전 거래일) · h52(252거래일 고가 대비) · pe(종가 ÷ eps, eps>0일 때).
  기준은 2026-12-07 Finviz 값과 대조해 정함(97곳 중앙 오차 0.003%p).
- 가격 비율로만 옮김: fpe·ps·eve(×새 가격/옛 가격) · dy(÷). 실적으로 정해지는 칸(eps·성장률·마진·목표가 등)은 그대로 —
  그 칸의 기준일은 fund(마지막 Finviz 스냅샷)로 남긴다.
- 100개 구성·순위는 그대로(순위는 월간 update_daily.py).
- 일봉: 허브 core/data/prices.py get_daily(공동 시세 풀 먼저, 없거나 묵으면 야후 직접) → 그래도 없으면 data 갈래 hist/<T>.json.
  마지막 봉이 마지막 미국 거래일이 아닌 종목은 옛 값을 그대로 둔다(묵은 값에 새 날짜를 붙이지 않음).

  python refresh_px.py            # 고쳐 쓰기(SITE_DIR/data/top100.json)
  python refresh_px.py --check    # 이미 최신이면 끝 코드 0, 할 일이 있으면 1 (실행기 skip_if)
"""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

SITE = os.environ.get('SITE_DIR', '..')
DATA = os.environ.get('DATA_DIR', '../d')
HUB = os.environ.get('RUNNER_HUB', '')
PATH = os.path.join(SITE, 'data', 'top100.json')
ET = ZoneInfo('America/New_York')
FAIL_RATIO = 0.2   # 이보다 많이 못 고치면 쓰지 않고 실패(실행기 retry → 끝까지 안 되면 편지)

prices = None
if HUB and os.path.isdir(os.path.join(HUB, 'core', 'data')):
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    try:
        import prices  # noqa: E402
    except Exception as e:  # 허브가 없어도 data 갈래 hist로 돈다
        print('공동 시세 풀 읽기 함수 못 씀:', e)
        prices = None


def session():
    """마지막 미국 거래일(마감 + 15분 지남, 휴장·반일장 반영) — 풀과 같은 판정"""
    if prices:
        return prices.last_us_session()
    d = dt.datetime.now(ET)
    d = d.date() if (d.hour, d.minute) >= (16, 15) else d.date() - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def snap_of(d):
    return dt.datetime(d.year, d.month, d.day, 16, 0, tzinfo=ET).isoformat(timespec='minutes')


def r2(x, n=2):
    return None if x is None else round(x, n)


def hist_bars(t):
    """data 갈래 hist: [[날짜, 시, 고, 저, 종, 거래량], …] → 행 dict"""
    try:
        b = json.load(open(os.path.join(DATA, 'hist', f'{t}.json'), encoding='utf-8'))['bars']
    except Exception:
        return []
    return [{'date': x[0], 'high': x[2], 'close': x[4]} for x in b]


def same_day_back(d, years):
    try:
        return d.replace(year=d.year - years)
    except ValueError:  # 2월 29일
        return d.replace(year=d.year - years, day=28)


def calc(row, bars, sess):
    """bars: 날짜 오름차순 행 dict(close·high). 마지막 봉이 sess여야 함"""
    c = [float(b['close']) for b in bars]
    ds = [b['date'] for b in bars]
    px = c[-1]
    old = row.get('px')
    k = px / old if old else None

    def td(n):
        return (px / c[-1 - n] - 1) * 100 if len(c) > n and c[-1 - n] else None

    def on_or_before(day):
        s = day.isoformat()
        i = None
        for j in range(len(ds) - 1, -1, -1):
            if ds[j] <= s:
                i = j
                break
        if i is None or (day - dt.date.fromisoformat(ds[i])).days > 7:   # 일봉이 그만큼 길지 않음
            return None
        return (px / c[i] - 1) * 100 if c[i] else None

    out = dict(row)
    out['px'] = r2(px)
    if row.get('sh'):
        out['mc'] = r2(row['sh'] * px)
    elif k and row.get('mc'):
        out['mc'] = r2(row['mc'] * k)
    def keep(key, v):   # 계산 못 하면(상장이 짧은 종목 등) 옛 값을 가격 비율로만 옮김
        if v is None and k and row.get(key) is not None:
            v = ((1 + row[key] / 100) * k - 1) * 100
        return r2(v) if v is not None else row.get(key)

    out['r1d'] = keep('r1d', td(1))
    out['r1w'] = keep('r1w', td(5))
    out['r1m'] = keep('r1m', td(21))
    out['r3m'] = keep('r3m', td(63))
    prev = [i for i, x in enumerate(ds) if x < f'{sess.year}-01-01']
    ok = prev and (sess - dt.date.fromisoformat(ds[prev[-1]])).days < 380 and c[prev[-1]]
    out['ytd'] = keep('ytd', (px / c[prev[-1]] - 1) * 100 if ok else None)
    for key, yrs in (('r1y', 1), ('r3y', 3), ('r5y', 5)):
        out[key] = keep(key, on_or_before(same_day_back(sess, yrs)))
    hi = max((float(b['high']) for b in bars[-252:] if b.get('high') is not None), default=None)
    if hi:
        out['h52'] = r2((px / hi - 1) * 100)
    eps = row.get('eps')
    if eps and eps > 0:
        out['pe'] = r2(px / eps)
    elif k and row.get('pe'):
        out['pe'] = r2(row['pe'] * k)
    if k:
        for f in ('fpe', 'ps', 'eve'):
            if row.get(f):
                out[f] = r2(row[f] * k)
        if row.get('dy'):
            out['dy'] = r2(row['dy'] / k)
    return out


def main():
    check = '--check' in sys.argv
    doc = json.load(open(PATH, encoding='utf-8'))
    sess = session()
    cur = (doc.get('snap') or '')[:10]
    redo = set(doc.get('px_miss') or []) if cur == sess.isoformat() else None   # 같은 날 다시: 지난번 못 고친 종목만
    if cur > sess.isoformat() or (redo is not None and not redo):
        print(f'이미 최신 — snap {cur}, 마지막 미국 거래일 {sess}')
        sys.exit(0)
    if check:
        print(f'할 일 있음 — snap {cur}, 마지막 미국 거래일 {sess}' + (f', 못 고친 종목 {sorted(redo)}' if redo else ''))
        sys.exit(1)
    rows = doc['rows']
    tick = [r['t'] for r in rows if redo is None or r['t'] in redo]
    pool = {}
    if prices:
        try:
            res = prices.get_daily(tick, since=same_day_back(sess, 5) - dt.timedelta(days=10), app='top100')
            pool = {t: list(b) for t, b in res.items() if not getattr(b, 'stale', False)}
            print('풀', len(pool), '· 묵음', len(res.meta.get('stale', [])), '· 야후 직접', len(res.meta.get('direct', [])),
                  '· 없음', len(res.meta.get('missing', [])))
        except Exception as e:
            print('풀 읽기 실패:', e)
    new, src, miss = [], {'pool': 0, 'hist': 0}, []
    for r in rows:
        t = r['t']
        if redo is not None and t not in redo:
            new.append(r)
            continue
        bars = pool.get(t)
        s = 'pool'
        if not bars or bars[-1]['date'] != sess.isoformat():
            bars, s = hist_bars(t), 'hist'
        if not bars or bars[-1]['date'] != sess.isoformat() or len(bars) < 2:
            miss.append(t)
            new.append(r)
            continue
        try:
            new.append(calc(r, bars, sess))
            src[s] += 1
        except Exception as e:
            print(t, '계산 실패:', e)
            miss.append(t)
            new.append(r)
    if redo is None and len(miss) > len(rows) * FAIL_RATIO:
        print(f'못 고친 종목이 너무 많음({len(miss)}/{len(rows)}) — 쓰지 않음:', miss[:20])
        sys.exit(2)
    if redo is not None and set(miss) == redo:
        print('다시 봤지만 바뀐 것 없음 — 못 고친 종목', sorted(redo))
        sys.exit(0)
    out = {k: v for k, v in doc.items() if k not in ('snap', 'rows', 'fund', 'px_by', 'px_miss')}   # 다른 작업이 더한 맨 위 칸은 남김(top100-fund 등)
    out.update({'snap': snap_of(sess), 'rows': new, 'fund': doc.get('fund') or doc.get('snap'),
                'px_by': f'서버 top100-px(공동 시세 풀) {dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}'})
    if miss:
        out['px_miss'] = miss
    json.dump(out, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'고침 — snap {cur} → {sess} · 풀 {src["pool"]} · data 갈래 {src["hist"]} · 옛 값 그대로 {len(miss)} {miss[:10]}')


if __name__ == '__main__':
    main()
