"""기업 TOP150 순위 판정 — 매주 토요일(미국 금요일 장 마감 뒤) 한 번, 토큰 0 (2026-12-19 석스님 "순위 판정은 매주 토요일 기준으로").

2027-01-02 석스님 "150개 수집하자 앞으로", "더 늘릴 생각은 없고" → 150위까지. 파일 이름(top100.json)과 주소는 그대로.

규칙(석스님 12/19 16:30~17:06): 오늘 Finviz 시가총액 순(미국 상장 전체·ADR 포함)으로 150위까지 다시 세운다.
  - 읽는 것: 서버 freeze가 받는 seoks-ledger snap/finviz/screener.csv (새로 받지 않음).
  - 순위 숫자는 Finviz 화면 그대로(12/20 석스님 "핀비즈 기준 … 심플하게"): 주식마다 한 칸, 150위 안의 주식만.
    같은 회사 두 주식(GOOG·GOOGL, BRK-A·B)은 한 줄 — 기존 목록에 있던 티커, 순위는 앞 칸. 그래서 줄 수는 150보다 적을 수 있다.
  - 순위 밖으로 밀린 기업의 보고서는 지우지 않는다(다시 들어오면 그대로 이어 쓴다).
  - 주중에는 순위로 넣고 빼지 않는다(시세 칸만 매일 — refresh_px).
쓰는 것:
  main  data/top100.json  rows(구성·순서·rank, 새로 들어온 줄은 스냅샷에서 만든 기본 칸 — 나머지 칸은 refresh_px·refresh_fund가 채움)
  main  data/universe.json  검색·순위 후보(시총 300백만달러 이상)
  main  data/rank_week.json  {date, basis, in, out, ranks[이번에 바뀐 줄]}
  data  meta.json  top·rankedAt·log (update_daily.py·common.py가 읽는 구성 목록)
사용:
  python3 scripts/rerank.py --site . --data ../d --snap <screener.csv> [--dry]
"""
import csv
import datetime as dt
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
TOP_N = 150


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def num(v):
    v = (str(v) if v is not None else '').replace('%', '').replace(',', '').strip()
    if v in ('', '-'):
        return None
    try:
        return round(float(v), 4)
    except ValueError:
        return None


def mcap(v):   # Finviz '1222034.26'(백만 달러) 또는 'x.xB' 모두
    v = (v or '').strip()
    m = {'K': 1e-3, 'M': 1, 'B': 1e3, 'T': 1e6}
    try:
        return float(v[:-1]) * m[v[-1]] if v and v[-1] in m else float(v.replace(',', ''))
    except ValueError:
        return None


def norm(n):
    return re.sub(r'\s+(Class [A-C]|ADR)$', '', n.strip())


def main():
    site = arg('--site', '.')
    data = arg('--data', '')
    snap = arg('--snap') or os.path.join(os.environ.get('LEDGER_DIR', ''), 'snap', 'finviz', 'screener.csv')
    dry = '--dry' in sys.argv
    top = json.load(open(os.path.join(site, 'data', 'top100.json'), encoding='utf-8'))
    old_rows = top['rows']
    OLD = [r['t'] for r in old_rows]
    uni_p = os.path.join(site, 'data', 'universe.json')
    uni_old = json.load(open(uni_p, encoding='utf-8')) if os.path.exists(uni_p) else {'keys': [], 'rows': []}
    OLDU = set(OLD) | {r[0] for r in uni_old['rows']}

    rows = [r for r in csv.DictReader(open(snap, encoding='utf-8')) if mcap(r.get('Market Cap'))]
    rows.sort(key=lambda r: -mcap(r['Market Cap']))
    if len(rows) < 4000:      # 표가 비거나 잘리면 목록을 지우지 않고 앞 판을 둔다
        sys.exit(f'스냅샷이 이상함: 시가총액 있는 줄 {len(rows)}. 앞 순위를 그대로 둠')
    try:
        got = dt.datetime.fromisoformat(json.load(open(os.path.join(os.path.dirname(snap), 'meta.json'), encoding='utf-8'))['fetched_at_utc'])
        got = got if got.tzinfo else got.replace(tzinfo=dt.timezone.utc)
    except (OSError, ValueError, KeyError, TypeError):
        got = None
    if '--old-ok' not in sys.argv and not (got and dt.datetime.now(dt.timezone.utc) - got <= dt.timedelta(days=4)):
        sys.exit(f'스냅샷이 오래됐거나 받은 때를 모름({got}). 앞 순위를 그대로 둠')
    pick = {}
    for x in rows:
        k = norm(x['Company'])
        if k not in pick or (x['Ticker'] in OLDU and pick[k]['Ticker'] not in OLDU):
            pick[k] = x
    keep = {x['Ticker'] for x in pick.values()}
    # 석스님 12/20 05:08 "기준은 핀비즈 기준으로 가자..심플하게" — 순위 숫자는 Finviz 화면 그대로(GOOG·GOOGL, BRK-A·B도 한 칸씩 셈),
    # 150위 안에 든 주식만 넣는다. 같은 회사 두 주식이 다 들면 한 줄(앞 순위 숫자)이라 줄 수는 150보다 적을 수 있다.
    raw = {x['Ticker']: i for i, x in enumerate(rows, 1)}
    seen, uniq, first = set(), [], {}
    for x in rows:
        k = norm(x['Company'])
        first.setdefault(k, raw[x['Ticker']])
        if x['Ticker'] not in keep or k in seen:
            continue
        seen.add(k)
        uniq.append(x)
    new_top = [x for x in uniq if first[norm(x['Company'])] <= TOP_N]
    RANK = {x['Ticker']: first[norm(x['Company'])] for x in new_top}
    NEW = [x['Ticker'] for x in new_top]
    added = [t for t in NEW if t not in OLD]
    dropped = [t for t in OLD if t not in NEW]
    by_old = {r['t']: r for r in old_rows}

    out_rows = []
    for i, x in enumerate(new_top, 1):
        t = x['Ticker']
        i = RANK[t]
        if t in by_old:
            r = dict(by_old[t])
            r['rank'] = i
        else:   # 새로 들어온 줄 — 스냅샷에서 있는 칸만. 나머지는 refresh_px·refresh_fund가 채운다
            mc = mcap(x.get('Market Cap')); px = num(x.get('Price'))
            r = dict(t=t, n=x['Company'], sym=t.replace('-', '.'), sec=x.get('Sector'), ind=x.get('Industry'),
                     ctry=x.get('Country'), exch=None, adr=('ADR' in x['Company']), fx=(x.get('Country') != 'USA'), sp=False,
                     mc=mc, sh=(mc / px if mc and px else num(x.get('Shares Outstanding'))), px=px, r1d=num(x.get('Change')),
                     r1w=num(x.get('Performance (Week)')), r1m=num(x.get('Performance (Month)')), r3m=num(x.get('Performance (Quarter)')),
                     ytd=num(x.get('Performance (YTD)')), r1y=num(x.get('Performance (Year)')), r3y=num(x.get('Performance (3 Years)')),
                     r5y=num(x.get('Performance (5 Years)')), eg=num(x.get('EPS Growth Next Year')), pe=num(x.get('P/E')),
                     fpe=num(x.get('Forward P/E')), ps=num(x.get('P/S')), gm=num(x.get('Gross Margin')), om=num(x.get('Operating Margin')),
                     nm=num(x.get('Profit Margin')), roe=num(x.get('Return on Equity')), roic=num(x.get('Return on Invested Capital')),
                     dy=num(x.get('Dividend Yield')), beta=num(x.get('Beta')), h52=num(x.get('52-Week High')),
                     earn=(x.get('Earnings Date') or '')[:10], rank=i)
        out_rows.append(r)

    today = dt.datetime.now(KST).date().isoformat()
    changed = [(t, by_old[t]['rank'], RANK[t]) for t in NEW if t in by_old and by_old[t]['rank'] != RANK[t]]
    rank_week = {'date': today, 'snap': got and got.astimezone(KST).date().isoformat(), 'basis': 'Finviz 화면 순위 그대로(미국 상장 전체·ADR 포함, 주식마다 한 칸 — 같은 회사 두 주식은 한 줄에 앞 순위)', 'in': added, 'out': dropped,
                 'moved': len(changed), 'top': NEW}
    print('들어옴', added, '나감', dropped, '순위만 바뀐 줄', len(changed))
    if dry:
        return

    top['rows'] = out_rows
    if added:      # 새 줄의 시세는 스냅샷 날짜 것이라 표의 날짜와 다를 수 있다. top100-px가 이어서 맞춘다
        top['px_miss'] = sorted(set(top.get('px_miss') or []) & set(NEW) | set(added))
    json.dump(top, open(os.path.join(site, 'data', 'top100.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    keys = uni_old.get('keys') or ['t', 'n', 'sym', 'sec', 'ind', 'ctry', 'mc', 'sh', 'sg', 'eg', 'pe', 'fpe', 'gm', 'om', 'roe', 'dy']
    uni = []
    for x in uniq:
        mc = mcap(x['Market Cap'])
        if mc is None or mc < 300:
            continue
        px = num(x.get('Price'))
        f = dict(t=x['Ticker'], n=x['Company'], sym=x['Ticker'].replace('-', '.'), sec=x.get('Sector'), ind=x.get('Industry'),
                 ctry=x.get('Country'), mc=round(mc), sh=round(mc / px, 1) if px else None, sg=None, eg=num(x.get('EPS Growth Next Year')),
                 pe=num(x.get('P/E')), fpe=num(x.get('Forward P/E')), gm=num(x.get('Gross Margin')), om=num(x.get('Operating Margin')),
                 roe=num(x.get('Return on Equity')), dy=num(x.get('Dividend Yield')))
        uni.append([f.get(k) for k in keys])
    json.dump(dict(snap=top.get('snap'), keys=keys, rows=uni), open(uni_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(rank_week, open(os.path.join(site, 'data', 'rank_week.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if data:
        mp = os.path.join(data, 'meta.json')
        meta = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {}
        now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        meta['rankedAt'] = now
        meta['top'] = NEW
        meta['log'] = ([{'at': today, 'added': added, 'dropped': dropped}] + meta.get('log', []))[:12]
        json.dump(meta, open(mp, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
