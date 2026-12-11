"""TOP100 확장 줄 — 시가총액 101~150위(data/ext150.json). 서버 top100-fund 뒤에 매일, 토큰 0.

석스님 2026-12-11 "추천 풀에 들어가는건 시총으로 150위 정도까지만" — 표 이름·디자인은 TOP100 그대로 두고,
지금 100개 표 아래 '101~150위' 접힌 묶음에 숫자 표만 더한다. 글 보고서는 필요할 때만 따로(B 일감).

읽는 것(새로 받지 않음): refresh_fund.py와 같은 Finviz 스냅샷(서버 freeze → seoks-ledger snap/finviz/screener.csv).
  미국 상장(ADR 포함) 전체를 시가총액 순으로 세우고, TOP100 표(data/top100.json)에 이미 있는 기업과
  같은 회사 다른 주식(GOOG·BRK-B처럼 앞 이름이 같은 줄)·ETF·펀드를 빼고 다음 50곳.
  스냅샷이 없으면 허브 공동 풀 core/data/companies/us_profile.json(시총·업종·PER 등)으로 같은 규칙.
쓰는 것: data/ext150.json {at, snap, src, n, rows:[{rank,t,n,sec,ind,ctry,mc,px,r1d,pe,fpe,ps,eg,gm,om,nm,roe,dy,beta,h52,earn,rep}]}
  rank = 101부터(표 안 순서). 순위 밖으로 밀린 기업의 보고서는 지우지 않는다(이 파일은 목록만).

  python3 scripts/ext150.py [--site .] [--snap 파일] [--hub 허브] [--dry]
"""
import csv
import datetime as dt
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
N_EXT = 50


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


def root(t):
    """같은 회사 다른 주식 묶기: GOOG/GOOGL, BRK-A/BRK-B, PBR/PBR-A"""
    t = t.upper()
    t = re.sub(r'[-.][A-Z]$', '', t)
    return {'GOOG': 'GOOGL'}.get(t, t)


def from_snap(path):
    rows = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            ind = (r.get('Industry') or '')
            if 'Exchange Traded' in ind or (r.get('Sector') or '') == 'Financial' and ind == 'Asset Management' and 'ETF' in (r.get('Company') or ''):
                continue
            mc = num(r.get('Market Cap'))
            if not mc:
                continue
            rows.append({
                't': r['Ticker'], 'n': r.get('Company') or '', 'sec': r.get('Sector') or '', 'ind': ind,
                'ctry': r.get('Country') or '', 'mc': mc, 'px': num(r.get('Price')), 'r1d': num(r.get('Change')),
                'pe': num(r.get('P/E')), 'fpe': num(r.get('Forward P/E')), 'ps': num(r.get('P/S')),
                'eg': num(r.get('EPS Growth Next Year')), 'gm': num(r.get('Gross Margin')),
                'om': num(r.get('Operating Margin')), 'nm': num(r.get('Profit Margin')),
                'roe': num(r.get('Return on Equity')), 'dy': num(r.get('Dividend Yield')), 'beta': num(r.get('Beta')),
                'h52': num(r.get('52-Week High')), 'earn': (r.get('Earnings Date') or '').strip(),
                'vol': num(r.get('Volume')) or 0,
            })
    return rows


def pool(hub):
    p = os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json') if hub else ''
    if not p or not os.path.isfile(p):
        return None
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


def from_pool(d):
    ix = {c: i for i, c in enumerate(d['cols'])}
    g = lambda r, k: r[ix[k]] if k in ix and ix[k] < len(r) else None
    rows = []
    for r in d['rows']:
        mc = g(r, 'mcap')
        if not mc or g(r, 'etf'):
            continue
        rows.append({'t': g(r, 't'), 'n': g(r, 'name') or '', 'sec': g(r, 'sector') or '', 'ind': g(r, 'industry') or '',
                     'ctry': g(r, 'country') or '', 'mc': mc, 'pe': g(r, 'pe'), 'fpe': g(r, 'fpe'), 'nm': g(r, 'pm'),
                     'roe': g(r, 'roe'), 'dy': g(r, 'div_yield'), 'earn': g(r, 'earnings') or ''})
    return rows


def ko_map(d):
    if not d:
        return {}
    ix = {c: i for i, c in enumerate(d['cols'])}
    return {r[ix['t']]: r[ix['name_ko']] for r in d['rows'] if r[ix['name_ko']]}


def nkey(n):
    n = re.sub(r'\b(inc|corp|corporation|co|company|ltd|plc|sa|ag|nv|adr|class [a-z])\b', '', (n or '').lower())
    return re.sub(r'[^a-z0-9]', '', n)


def pick(rows, top):
    """TOP100에 없는 다음 50곳(같은 회사 다른 주식·같은 이름 다른 줄은 거래량 많은 쪽 하나 — SO/SONN)."""
    have = {root(t) for t in top}
    best = {}
    for r in rows:
        k = nkey(r['n']) or r['t']
        if k not in best or (r.get('vol') or 0) > (best[k].get('vol') or 0):
            best[k] = r
    rows = [r for r in rows if best.get(nkey(r['n']) or r['t']) is r]
    seen, out = set(), []
    for r in sorted(rows, key=lambda x: -(x['mc'] or 0)):
        k = root(r['t'])
        if k in have or k in seen:
            continue
        seen.add(k)
        r.pop('vol', None)
        out.append(r)
        if len(out) >= N_EXT:
            break
    return out


def main():
    site = arg('--site', os.environ.get('SITE_DIR', '.'))
    hub = arg('--hub', os.environ.get('RUNNER_HUB', ''))
    ledger = os.environ.get('LEDGER_DIR', '')
    snap = None
    for p in (arg('--snap'), os.environ.get('FINVIZ_SNAP'), os.path.join(ledger, 'snap', 'finviz', 'screener.csv') if ledger else None):
        if p and os.path.isfile(p):
            snap = p
            break
    top = json.load(open(os.path.join(site, 'data', 'top100.json'), encoding='utf-8'))
    tops = [r['t'] for r in top['rows']]
    pd = pool(hub)
    if snap:
        rows, src = from_snap(snap), 'Finviz 스냅샷(top100-fund와 같은 파일)'
        sd = top.get('fund') or ''
        mp = os.path.join(os.path.dirname(snap), 'meta.json')
        if os.path.isfile(mp):
            sd = (json.load(open(mp)).get('fetched_at_kst') or sd)
    elif pd:
        rows, sd = from_pool(pd), pd.get('updated') or ''
        src = '공동 풀 core/data/companies/us_profile.json'
    else:
        print('스냅샷도 허브도 없음 — 그대로 둠')
        return 0
    ext = pick(rows, tops)
    if len(ext) < 40:
        print('확장 후보가', len(ext), '곳뿐 — 자료가 이상해 그대로 둠')
        return 1
    reps = {}
    try:
        reps = json.load(open(os.path.join(site, 'data', 'reports.json'), encoding='utf-8')) or {}
    except Exception:
        pass
    ko = ko_map(pd)
    for i, r in enumerate(ext):
        r['rank'] = 101 + i
        if ko.get(r['t']):
            r['ko'] = ko[r['t']]
        r['rep'] = r['t'] in reps or os.path.isfile(os.path.join(site, 'data', r['t'] + '.json'))
        for k in [k for k, v in r.items() if v is None or v == '']:
            del r[k]
    out = {'at': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00'), 'snap': sd, 'src': src, 'n': len(ext),
           'rule': '미국 상장(ADR 포함) 시가총액 순 — TOP100 표에 있는 기업·같은 회사 다른 주식·ETF 제외, 다음 50곳',
           'rows': ext}
    path = os.path.join(site, 'data', 'ext150.json')
    old = None
    try:
        old = json.load(open(path, encoding='utf-8'))
    except Exception:
        pass
    if old and old.get('rows') == out['rows']:
        print('확장 줄 그대로', len(ext))
        return 0
    if '--dry' in sys.argv:
        print(json.dumps(out, ensure_ascii=False)[:800])
        return 0
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('확장 줄', len(ext), '곳 ·', ext[0]['t'], '…', ext[-1]['t'], '· 보고서 있음', sum(1 for r in ext if r.get('rep')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
