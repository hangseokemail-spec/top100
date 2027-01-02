"""TOP100 표(data/top100.json)의 실적·추정 칸을 코드로 매일 다시 채운다(서버 작업 top100-fund, 토큰 0).

석스님 2026-12-08 12:57 "수치들은 코드로 알아서 바로바로 바뀌면 좋겠어" — O-top100-자동갱신 1단계 1번.
예전엔 실적 칸(EPS·성장률·마진·목표가·추천)이 클로드 세션이 14일마다 Finviz를 받을 때만 바뀌었다.

읽는 것(새로 받지 않음 — 이미 서버가 모은 자료만):
  ① Finviz 스냅샷: 서버 freeze 작업(seoks-ledger tools/finviz_snap.py, 평일 07:20·08:50)이 받는 snap/finviz/screener.csv
     — 작업 원본 build_data.py와 같은 열 이름으로 읽는다. 열이 없으면 그 칸은 손대지 않고 fund_auto.json `missing`에 적는다.
     Finviz 키는 읽지도 옮기지도 않는다(결과 파일만).
  ② 공동 풀(허브 core/data): earnings_cal.json(실적 날짜·EPS 예상·실제) · fh_reco.json(추천 추세) · fh_insider.json(내부자 90일)
     · core/series/us_short.json(공매도 거래 비중) · ledger series:sec(매출·원가 분기 — 스냅샷이 없을 때 매출·성장률·총마진 보충)
쓰는 것:
  data/top100.json 각 줄의 실적 칸 + 새 칸 ins(내부자 90일)·shv(공매도 거래 비중 5일)·recd(추천 1달 변화)·esurp(최근 EPS 놀람)
  · 맨 위 fund(실적 칸 기준일). 시세 칸(px·mc·수익률·h52)은 top100-px 몫이라 건드리지 않고, pe·fpe는 새 eps·추정으로 다시 나눔.
  data/fund_auto.json — 칸마다 src·asof, 스냅샷에 없는 칸, 바꾸기 전 값과의 대조(칸별 중앙 오차).

  python refresh_fund.py [--snap 파일] [--dry]     # 기본 스냅샷 경로: $FINVIZ_SNAP → $LEDGER_DIR/snap/finviz/screener.csv
  python refresh_fund.py --check                  # 스냅샷이 fund보다 새것이면 1(할 일), 아니면 0
  python refresh_fund.py --pool-only              # 스냅샷 없이 공동 풀 칸만(ins·ins30·recd·esurp·shv·earn) — 스냅샷이 최신일 때도 매일

  ins30(2026-12-09 O-top100-내부자매수, 석스님 "매도보다는 매수가 잘 맞는 거 같으니까 매수에 좀 더 가점"): 허브 core/data/insider_signal.json
  (Finviz SEC Form 4, 30일)의 매수자 수·매수 금액·집단 매수·경영진 매수(CEO·CFO·사장·회장, 부사장·부회장 제외)·매도 — 화면 '내부자' 칸 맨 위 줄.
  점수·순위에는 넣지 않는다(I1 시험 뒤).

  sq(최근 분기 매출 성장, 2026-12-23): Finviz는 해외 기업 매출을 달러로 바꿔 셈해 회사 발표와 다르다(소니 +2.15% ↔ 엔화 +10.3%).
  달러로 발표하지 않는 회사와 해외 은행은 local_sq()가 회사 발표 통화·기준으로 다시 셈한다. sg(12개월)도 local_sg()가 같은 기준으로 셈한다.
  gc 칸은 그 회사 성장률을 셈한 통화(화면이 기준을 밝힐 때 씀).
"""
import csv
import datetime as dt
import json
import os
import statistics
import sys

SITE = os.environ.get('SITE_DIR', '..')
HUB = os.environ.get('RUNNER_HUB', '')
LEDGER = os.environ.get('LEDGER_DIR', '')
PATH = os.path.join(SITE, 'data', 'top100.json')
SIDE = os.path.join(SITE, 'data', 'fund_auto.json')
KST = dt.timezone(dt.timedelta(hours=9))

# 작업 원본 tools/build_data.py와 같은 열 이름 → 표 칸 (2026-12-08 기준)
FV = {
    'sg': 'Sales Year Over Year TTM', 'sq': 'Sales Growth Quarter Over Quarter', 'eg': 'EPS Growth Next Year',
    'egt': 'EPS Year Over Year TTM', 'eps': 'EPS (ttm)', 'gm': 'Gross Margin', 'om': 'Operating Margin',
    'nm': 'Profit Margin', 'roe': 'Return on Equity', 'roic': 'Return on Invested Capital', 'beta': 'Beta',
    'tgt': 'Target Price', 'rec': 'Analyst Recom', 'earn': 'Earnings Date', 'emp': 'Employees', 'sales': 'Sales',
    'fpe': 'Forward P/E', 'eve': 'EV/EBITDA',
}
# 다른 화면(스크리너 내보내기)에서 쓰는 다른 이름
ALT = {
    'Sales Year Over Year TTM': ['Sales Y/Y TTM', 'Sales growth Y/Y TTM'], 'Sales Growth Quarter Over Quarter': ['Sales Q/Q', 'Sales growth quarter over quarter'],
    'EPS Growth Next Year': ['EPS next Y', 'EPS growth next year'], 'EPS Year Over Year TTM': ['EPS Y/Y TTM', 'EPS growth Y/Y TTM'],
    'EPS (ttm)': ['EPS'], 'Return on Invested Capital': ['ROIC', 'Return on Investment', 'ROI'], 'Return on Equity': ['ROE'],
    'Target Price': ['Target', 'Price Target'], 'Analyst Recom': ['Recom', 'Recommendation'], 'Earnings Date': ['Earnings'],
    'Forward P/E': ['Fwd P/E'], 'Gross Margin': ['Gross M'], 'Operating Margin': ['Oper M', 'Oper. Margin'], 'Profit Margin': ['Profit M'],
}
TEXT = {'earn'}


def num(v):
    v = (str(v) if v is not None else '').replace('%', '').replace(',', '').strip()
    if v in ('', '-'):
        return None
    try:
        return round(float(v), 4)
    except ValueError:
        return None


def r2(x, n=2):
    return None if x is None else round(x, n)


def hub_json(*p):
    for base in (HUB, os.path.join(SITE, '..', 'hangseokemail-spec.github.io')):
        f = os.path.join(base, *p) if base else ''
        if f and os.path.exists(f):
            try:
                return json.load(open(f, encoding='utf-8'))
            except Exception as e:
                print('읽기 실패', f, e)
    return None


def snap_path(arg):
    for p in (arg, os.environ.get('FINVIZ_SNAP'), os.path.join(LEDGER, 'snap', 'finviz', 'screener.csv') if LEDGER else None):
        if p and os.path.exists(p):
            return p
    return None


def snap_asof(p):
    """스냅샷 날짜: 같은 폴더 meta.json의 at/asof → 없으면 파일 시각(KST)."""
    try:
        m = json.load(open(os.path.join(os.path.dirname(p), 'meta.json'), encoding='utf-8'))
        for k in ('asof', 'at', 'date', 'got_at', 'fetched_at_kst'):   # 이 이름이 빠져 내려받은 시각이 기준일로 적히던 것을 바로잡음
            if m.get(k):
                return str(m[k])[:10]
    except Exception:
        pass
    return dt.datetime.fromtimestamp(os.path.getmtime(p), KST).strftime('%Y-%m-%d')


def read_snap(p):
    with open(p, newline='', encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        rows = {}
        for x in rd:
            t = (x.get('Ticker') or x.get('ticker') or '').strip()
            if t:
                rows[t] = x
    use, missing = {}, []
    for key, name in FV.items():
        cand = [name] + ALT.get(name, [])
        hit = next((c for c in cand if c in cols), None)
        if hit:
            use[key] = hit
        else:
            missing.append(key)
    return rows, use, missing


def sec_fill(tickers):
    """series:sec(매출·원가 분기)로 sales(TTM 백만 달러)·sg·sq·gm — 스냅샷이 없을 때만 씀."""
    if not HUB:
        return {}
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    try:
        import ledger
    except Exception as e:
        print('ledger 못 씀:', e)
        return {}
    out = {}
    for t in tickers:
        try:
            s = ledger.get_series([f'sec:{t}.revenue', f'sec:{t}.cogs'])
        except Exception:
            continue
        rv = {r['date']: float(r['value']) for r in s.get(f'sec:{t}.revenue', []) if r.get('value') not in (None, '')}
        cg = {r['date']: float(r['value']) for r in s.get(f'sec:{t}.cogs', []) if r.get('value') not in (None, '')}
        ds = sorted(rv)
        if len(ds) < 8:
            continue
        last4, prev4 = ds[-4:], ds[-8:-4]
        ttm, pttm = sum(rv[d] for d in last4), sum(rv[d] for d in prev4)
        o = {'sales': r2(ttm / 1e6, 1), 'q_end': ds[-1]}
        if pttm > 0:
            o['sg'] = r2((ttm / pttm - 1) * 100)
        yago = ds[-5]
        if rv.get(yago):
            o['sq'] = r2((rv[ds[-1]] / rv[yago] - 1) * 100)   # Finviz Q/Q = 같은 분기 전년 대비
        if all(d in cg for d in last4) and ttm > 0:
            o['gm'] = r2((ttm - sum(cg[d] for d in last4)) / ttm * 100)
        out[t] = o
    return out


def _day(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _near(a, b, tol=0.01):
    return bool(a and b) and abs(a / b - 1) <= tol


def _yago(qs, end):
    """[(분기 말, 매출)]에서 end의 1년 전 같은 분기 매출."""
    return next((v for e, v in qs if 350 <= (end - e).days <= 380), None)


# 보고서 금액이 달러이거나 1년 전 분기가 없는 회사 — 회사 발표 분기 매출(현지 통화). 뒤 분기는 Yahoo가 잇는다
LOCAL_REV = {
    'TSM': {'2024-12-31': 868461e6, '2025-03-31': 839254e6, '2025-06-30': 933792e6, '2025-09-30': 989918e6},   # SEC 6-K 분기 보고서
    'BABA': {'2024-12-31': 280154e6, '2025-03-31': 236454e6, '2025-06-30': 247652e6, '2025-09-30': 247795e6},
    'SKHY': {'2024-12-31': 19.767e12},   # 회사 발표(2025.01.23)
}
SIGN = {'€': 'EUR', '¥': 'JPY', 'C$': 'CAD', '₩': 'KRW', 'DKK': 'DKK', '$': 'USD', 'NT$': 'TWD', '£': 'GBP', 'CHF': 'CHF'}


def local_growth(row, rep, yf, kept=None):
    """해외 기업의 매출 성장률을 회사가 발표하는 통화로 → {ccy, end, sq, sq_src, sg, q} 또는 None(고칠 회사가 아니거나 자료 없음).

    rep: 보고서 data/<티커>.json(회사 발표 분기 매출) · yf: 허브 core/radar/yf_fin.json의 그 회사(현지 통화 분기 매출, 하루 두 번)
    kept: 앞서 모아 둔 현지 통화 분기 매출({분기 말: 매출}) — Yahoo는 다섯 분기만 주므로 이어 붙여 둔다.
    달러로 발표하는 회사는 Finviz 값이 맞으므로 두되, 은행은 Finviz 매출이 이자 비용을 빼기 전 금액이라 회사 발표 총수익으로 센다.
    """
    if row.get('ctry') == 'USA':
        return None
    money = ((rep or {}).get('meta') or {}).get('money', '$').strip()
    rep_usd = money == '$'
    yccy = (yf or {}).get('ccy')
    bank = str(row.get('ind') or '').startswith('Banks')
    if (yccy == 'USD' or (not yccy and rep_usd)) and not bank:
        return None
    rq = []
    if not rep_usd or yccy == 'USD':   # TSMC·알리바바 보고서는 달러 금액이라 현지 통화 계산에 못 씀
        unit = {'조': 1e12}.get((rep or {}).get('meta', {}).get('unit'), 1e9)
        rq = sorted((_day(q.get('end')), q['rev'] * unit, q.get('yoy')) for q in (rep or {}).get('quarters') or [] if _day(q.get('end')) and q.get('rev'))
    yq = sorted((_day(q.get('end')), q['revenue']) for q in (yf or {}).get('q') or [] if _day(q.get('end')) and q.get('revenue')) if yccy else []
    seed = sorted((_day(e), v) for e, v in {**LOCAL_REV.get(row.get('t'), {}), **(kept or {})}.items())
    # Yahoo 매출이 회사 발표와 같은 정의일 때만(겹치는 분기가 모두 1% 안) Yahoo를 쓴다 — 은행은 정의가 다를 수 있음
    if rq:
        pairs = [(v, q[1]) for e, v in yq for q in rq[-5:] if abs((e - q[0]).days) <= 10]
        if len(pairs) < 2 or not all(_near(a, b) for a, b in pairs):
            yq = []
    quarters = []
    for src in (yq, [q[:2] for q in rq], seed):   # 앞선 출처가 먼저, 같은 분기(±10일)는 한 번만
        quarters += [(e, v) for e, v in src if not any(abs((e - x[0]).days) <= 10 for x in quarters)]
    quarters.sort()
    if not quarters:
        return None
    end, rev = quarters[-1]
    base = _yago(quarters, end)
    sq = r2((rev / base - 1) * 100) if base else (rq[-1][2] if rq and rq[-1][0] == end else None)
    if sq is None:
        return None
    last8 = quarters[-8:]
    whole = len(last8) == 8 and all(80 <= (b[0] - a[0]).days <= 100 for a, b in zip(last8, last8[1:]))
    sg = r2((sum(v for _, v in last8[4:]) / sum(v for _, v in last8[:4]) - 1) * 100) if whole else None
    return {'ccy': yccy or SIGN.get(money), 'end': end.isoformat(), 'sq': sq, 'src': '회사 발표' if not yq else '회사 발표·Yahoo', 'sg': sg,
            'q': {} if rq else {e.isoformat(): v for e, v in quarters[-12:]}}


def gap_fill(row, rep, yf):
    """새로 들어온 회사의 빈 칸(매출, 성장률)을 회사 보고서의 분기 숫자로, 없으면 Yahoo로 → [(칸, 값, 출처)]. 달러로 발표하는 미국 회사만."""
    if row.get('ctry') != 'USA':
        return []
    out = []
    for src, qs, unit in (('보고서', [(_day(q.get('end')), q.get('rev')) for q in (rep or {}).get('quarters') or []] if ((rep or {}).get('meta') or {}).get('money', '$') == '$' and not ((rep or {}).get('meta') or {}).get('unit') else [], 1e3),
                          ('Yahoo', [(_day(q.get('end')), q.get('revenue')) for q in (yf or {}).get('q') or []] if (yf or {}).get('ccy') == 'USD' and row.get('sec') != 'Financial' else [], 1e-6)):
        qs = sorted(q for q in qs if q[0] and isinstance(q[1], (int, float)))[-8:]
        have = {k for k, _, _ in out}
        if len(qs) < 4 or not all(75 <= (b[0] - a[0]).days <= 110 for a, b in zip(qs, qs[1:])):
            continue
        base = _yago(qs, qs[-1][0])
        new = {'sales': r2(sum(v for _, v in qs[-4:]) * unit, 1), 'sq': r2((qs[-1][1] / base - 1) * 100) if base else None,
               'sg': r2((sum(v for _, v in qs[4:]) / sum(v for _, v in qs[:4]) - 1) * 100) if len(qs) == 8 and sum(v for _, v in qs[:4]) > 0 else None}
        out += [(k, v, f'{src} {qs[-1][0]}') for k, v in new.items() if v is not None and k not in have]
    return out


def _ttm(vals, k):
    """끝에서 k분기 앞까지의 네 분기 합. 빈 분기가 있으면 None."""
    w = vals[len(vals) - k - 4:len(vals) - k] if len(vals) - k >= 4 else []
    return sum(w) if len(w) == 4 and all(v is not None for v in w) else None


def _behind(vals, now, rel, ab):
    """표의 값이 지금 분기까지의 합이 아니라 앞 분기까지의 합과 같은지. 둘 다와 비슷하면 옮기지 않는다."""
    def like(t):
        return t is not None and now is not None and abs(now - t) <= max(abs(t) * rel, ab)
    return not like(_ttm(vals, 0)) and any(like(_ttm(vals, k)) for k in (1, 2, 3))


def radar_fill(row, card, rep):
    """실적 레이더가 읽은 새 분기를 표에도 → {칸: 값}, 못 쓴 까닭(없으면 None). 미국 회사만(해외는 local_growth 몫).

    석스님 2027-01-02 "실적 레이더 업데이트 되면 기업 top100도 같이 업데이트". Finviz는 발표 뒤 며칠 늦고 스냅샷에 매출·EPS 열이 없어
    마이크론(12/17 발표)이 열흘 넘게 앞 분기로 남았다.
    sq: 레이더의 SEC 공시 값. 보고서(data/<티커>.json)에 같은 분기가 있는데 값이 다르면 쓰지 않는다.
    sales·sg, eps·egt: 지금 표 값이 앞 분기까지의 12개월 합과 맞을 때만 새 분기까지로 옮긴다(기준이 같다는 증거).
    """
    n = (card or {}).get('numbers') or {}
    end = _day((card or {}).get('period_end') or n.get('period_end'))
    if row.get('ctry') != 'USA' or (card or {}).get('status') != 'reported' or not end or not str(n.get('src') or '').startswith('SEC XBRL'):
        return {}, None
    meta = (rep or {}).get('meta') or {}
    qs = sorted((_day(q.get('end')), q) for q in (rep or {}).get('quarters') or [] if _day(q.get('end')))
    same = next((q for e, q in qs if abs((e - end).days) <= 10), None)
    if qs and (qs[-1][0] - end).days > 10:
        return {}, '보고서가 레이더보다 새 분기'
    yoy = n.get('rev_yoy')
    if same and isinstance(same.get('yoy'), (int, float)) and isinstance(yoy, (int, float)) and abs(same['yoy'] - yoy) > 0.3:
        return {}, f'레이더 {yoy} ≠ 보고서 {same["yoy"]}'
    out = {}
    if isinstance(yoy, (int, float)):
        out['sq'] = yoy
    if meta.get('money', '$').strip() != '$' or meta.get('unit') not in (None, '', 'B', '십억'):
        return out, None
    rev = [(e, q.get('rev') and q['rev'] * 1000, q.get('eps')) for e, q in qs]   # 백만 달러
    if not same:
        rev.append((end, n.get('revenue'), n.get('eps_gaap', n.get('eps'))))
    rev = rev[-8:]
    # 코스트코, 펩시코는 회계 분기가 12주와 16~17주
    if len(rev) < 5 or not all(80 <= (b[0] - a[0]).days <= 125 for a, b in zip(rev, rev[1:])):
        return out, None
    wrote = _day(str(meta.get('written') or '').replace('.', '-'))
    for val, grow, i, rel, ab in (('sales', 'sg', 1, 0.002, 1), ('eps', 'egt', 2, 0.005, 0.015)):
        v = [x[i] for x in rev]
        if i == 2 and any(not wrote or (_day(x[0] if isinstance(x, list) else x.get('d')) or dt.date.max) > wrote for x in (rep or {}).get('splits') or []):
            continue   # 보고서를 쓴 뒤 주식을 쪼갰으면 보고서의 주당 이익이 옛 기준이다
        t, p = _ttm(v, 0), _ttm(v, 4)
        if t is None or not _behind(v, row.get(val), rel, ab):
            continue
        out[val] = r2(t, 1 if i == 1 else 2)
        out[grow] = r2((t / p - 1) * 100) if p and p > 0 else None   # 못 셈하면 옛 성장률을 남기지 않는다
    return out, None


def radar_cards():
    if not HUB:
        return {}
    try:
        from radar_link import load_R
        return load_R(HUB).get('companies') or {}
    except (Exception, SystemExit) as e:
        print('레이더를 못 읽음, 실적 칸은 그대로:', e)
        return {}


import re
EXEC = re.compile(r'\b(CEO|CFO|Chief Executive|Chief Financial|President|Chairman|Chairwoman|Chairperson|Chair)\b', re.I)
NOT_EXEC = re.compile(r'\b(Vice[- ]President|Vice[- ]Chair\w*|VP|EVP|SVP)\b', re.I)


def is_exec(title):
    """insider_signal 규칙과 같게: CEO·CFO·사장·회장 = 경영진, 부사장·부회장(Vice …, EVP·SVP) 제외."""
    t = title or ''
    if not EXEC.search(t):
        return False
    rest = NOT_EXEC.sub('', t)   # 'EVP & CFO'처럼 부사장 겸 CFO는 CFO로 본다
    return bool(EXEC.search(rest))


def earn_fmt(d, hour):
    y, m, dd = d.split('-')
    return f'{int(m)}/{int(dd)}/{y} ' + {'bmo': 'BMO', 'amc': 'AMC'}.get(hour or '', '')


def main():
    args = sys.argv[1:]
    dry, check, pool_only = '--dry' in args, '--check' in args, '--pool-only' in args
    sp = None if pool_only else snap_path(args[args.index('--snap') + 1] if '--snap' in args else None)
    doc = json.load(open(PATH, encoding='utf-8'))
    fund = (doc.get('fund') or doc.get('snap') or '')[:10]
    sa = snap_asof(sp) if sp else None
    if check:
        print(f'스냅샷 {sa or "없음"} · fund {fund}')
        sys.exit(1 if sa and sa > fund else 0)
    rows = doc['rows']
    tick = [r['t'] for r in rows]
    now = dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00')
    side = {'at': now, 'by': '서버 top100-fund(refresh_fund.py)', 'snap': sa, 'snap_file': os.path.basename(sp) if sp else None,
            'missing': [], 'src': {}, 'check': {}, 'pool_asof': {}}
    old = {r['t']: dict(r) for r in rows}
    try:
        prev_side = json.load(open(SIDE, encoding='utf-8'))
    except (OSError, ValueError):
        prev_side = {}
    snap, use = {}, {}
    if sp:
        snap, use, side['missing'] = read_snap(sp)
        print(f'Finviz 스냅샷 {sa} · {len(snap)}종목 · 쓰는 칸 {len(use)} · 없는 칸 {side["missing"]}')
    else:
        print('공동 풀 칸만 고침(--pool-only)' if pool_only else 'Finviz 스냅샷 없음 — 공동 풀 칸만 고침')
    secf = sec_fill(tick) if not sp and not pool_only else {}

    cal = hub_json('core', 'data', 'earnings_cal.json') or {}
    reco = hub_json('core', 'data', 'fh_reco.json') or {}
    ins = hub_json('core', 'data', 'fh_insider.json') or {}
    isig = hub_json('core', 'data', 'insider_signal.json') or {}
    f4b = hub_json('core', 'data', 'insider_board.json') or {}   # 12/19 허브 sec_boards.py — 장부 SEC Form 4 30일 공시 건수(옵션 행사·보상 포함)
    yfin = (hub_json('core', 'radar', 'yf_fin.json') or {}).get('by') or {}
    shrt = hub_json('core', 'series', 'us_short.json') or {}
    side['pool_asof'] = {'earnings_cal': cal.get('at'), 'fh_reco': reco.get('at'), 'fh_insider': ins.get('at'), 'insider_signal': isig.get('at'), 'insider_board': f4b.get('made'), 'us_short': shrt.get('updated')}
    ci = {c: i for i, c in enumerate(cal.get('cols') or [])}
    nxt, last_rep = {}, {}
    today = dt.datetime.now(KST).date().isoformat()
    for r in cal.get('rows') or []:
        t = r[ci['symbol']]
        if r[ci['date']] >= today and (t not in nxt or r[ci['date']] < nxt[t][0]):
            nxt[t] = (r[ci['date']], r[ci['hour']])
        if r[ci['epsActual']] is not None and r[ci['epsEstimate']] not in (None, 0):
            if t not in last_rep or r[ci['date']] > last_rep[t][0]:
                last_rep[t] = (r[ci['date']], r[ci['epsActual']], r[ci['epsEstimate']])
    cards = radar_cards()
    sdays = sorted((shrt.get('data') or {}).keys())[-5:]

    changed = 0
    for r in rows:
        t = r['t']
        srcs = {}
        x = snap.get(t) or snap.get(t.replace('-', '.')) or snap.get(t.replace('.', '-'))
        if x:
            for key, col in use.items():
                v = (x.get(col) or '').strip()[:10] if key in TEXT else num(x.get(col))
                if v in (None, ''):
                    continue
                if key == 'fpe' and num(x.get('Price')) and r.get('px'):   # 스냅샷이 표의 주가보다 오래됐을 수 있다
                    k = r['px'] / num(x['Price'])
                    if not 0.6 < k < 1.7:   # 며칠 사이 이만큼 다르면 주식 분할일 수 있어 앞 값을 둔다
                        continue
                    v = r2(v * k)
                if r.get(key) != v:
                    changed += 1
                r[key] = v
                srcs[key] = 'finviz'
        elif t in secf:
            for key in ('sales', 'sg', 'sq', 'gm'):
                if secf[t].get(key) is not None:
                    r[key] = secf[t][key]
                    srcs[key] = 'sec:' + secf[t]['q_end']
        # 해외 기업 최근 분기 매출 성장률은 회사 발표 통화로(Finviz는 달러 환산)
        if r.get('ctry') != 'USA':
            try:
                rep = json.load(open(os.path.join(SITE, 'data', t + '.json'), encoding='utf-8'))
            except (OSError, ValueError):
                rep = None
            lg = local_growth(r, rep, yfin.get(t), ((prev_side.get('local') or {}).get(t) or {}).get('q'))
            if lg:
                r['gc'] = lg['ccy']
                for key in ('sq', 'sg'):
                    if lg[key] is not None:
                        r[key] = lg[key]
                        srcs[key] = lg['src']
                    elif key in srcs:   # 회사 자료로 못 셈하면 달러 환산 값으로 덮지 않고 앞 값을 둔다
                        r[key] = old[t].get(key)
                side.setdefault('local', {})[t] = lg
            else:
                r.pop('gc', None)
        else:
            try:
                rep = json.load(open(os.path.join(SITE, 'data', t + '.json'), encoding='utf-8'))
            except (OSError, ValueError):
                rep = None
            card = cards.get(t) or cards.get(t.replace('-', '.'))
            got, why = radar_fill(r, card, rep)
            for key, v in got.items():
                if r.get(key) != v:
                    changed += 1
                r[key] = v
                srcs[key] = 'radar:' + str(card.get('fq'))
            if why:
                side.setdefault('radar_skip', {})[t] = why
        was = {k: v for k, v in ((prev_side.get('src') or {}).get(t) or {}).items() if str(v).startswith('gap:') and k not in srcs and r.get(k) is not None}
        srcs.update(was)      # 이번에 출처가 비어도 채운 칸이라는 표시는 남긴다
        for key, v, src in gap_fill(r, rep, yfin.get(t)):
            if r.get(key) is None or key in was:
                if r.get(key) != v:
                    changed += 1
                r[key], srcs[key] = v, 'gap:' + src
        # 다음 실적일: 풀 달력이 2주 안이면 그것(스냅샷보다 새 정보)
        if t in nxt:
            r['earn'] = earn_fmt(*nxt[t])
            srcs['earn'] = 'earnings_cal'
        if t in last_rep:
            d, a, e = last_rep[t]
            r['esurp'] = {'d': d, 'a': a, 'e': e, 'pct': r2((a / e - 1) * 100 if e else None, 1)}
            srcs['esurp'] = 'earnings_cal'
        rc = (reco.get('data') or {}).get(t)
        if rc:
            def score(z):   # 1 = 적극 매수 … 5 = 적극 매도(Finviz 추천과 같은 방향)
                n = sum(z[1:6])
                return (z[1] * 1 + z[2] * 2 + z[3] * 3 + z[4] * 4 + z[5] * 5) / n if n else None
            s0, s1 = score(rc[0]), score(rc[1]) if len(rc) > 1 else None
            r['recd'] = {'p': rc[0][0], 'v': r2(s0), 'd': r2(s0 - s1) if s0 is not None and s1 is not None else None,
                         'buy': rc[0][1] + rc[0][2], 'hold': rc[0][3], 'sell': rc[0][4] + rc[0][5]}
            srcs['recd'] = 'fh_reco'
            if 'rec' not in srcs and s0 is not None and not (pool_only and r.get('rec') is not None):   # --pool-only는 Finviz 추천 값을 덮지 않음
                r['rec'] = r2(s0)
                srcs['rec'] = 'fh_reco'
        iv = (ins.get('data') or {}).get(t)
        if iv:
            r['ins'] = {'buy_usd': iv.get('buy_usd'), 'sell_usd': iv.get('sell_usd'), 'buy_n': iv.get('buy_n'), 'sell_n': iv.get('sell_n'),
                        'from': ins.get('from'), 'to': ins.get('to')}
            srcs['ins'] = 'fh_insider'
        sg = (isig.get('data') or {}).get(t) if isig else None
        if sg:
            buys = [x for x in sg.get('recent') or [] if len(x) > 4 and x[3] == 'B']
            r['ins30'] = {'buyers': sg.get('buyers'), 'buy_n': sg.get('buy_n'), 'buy_usd': sg.get('buy_usd'),
                          'sell_n': sg.get('sell_n'), 'sell_usd': sg.get('sell_usd'), 'cluster': bool(sg.get('cluster')),
                          'exec': any(is_exec(x[2]) for x in buys), 'last': sg.get('last'),
                          'win': isig.get('window_days') or 30, 'at': isig.get('at')}
            srcs['ins30'] = 'insider_signal'
        elif isig.get('data') is not None:
            r.pop('ins30', None)   # 30일 창에서 빠진 종목은 지난 값을 남기지 않는다
        fb = (f4b.get('syms') or {}).get(t.replace('.', '-')) if f4b else None
        if fb and fb.get('n30'):
            r['f4'] = {'n30': fb['n30'], 'last': fb.get('last'), 'win': f4b.get('win') or 30, 'asof': f4b.get('asof')}
            srcs['f4'] = 'insider_board'
        elif f4b.get('syms') is not None:
            r.pop('f4', None)
        sv = [shrt['data'][d]['top'].get(t) for d in sdays if t in (shrt['data'][d].get('top') or {})]
        sv = [v for v in sv if v is not None]
        if sv:
            r['shv'] = {'v': r2(sum(sv) / len(sv), 1), 'mkt': r2(sum(shrt['data'][d]['mkt'] for d in sdays) / len(sdays), 1), 'to': sdays[-1]}
            srcs['shv'] = 'us_short'
        # 가격으로 나누는 칸은 새 실적 값으로 다시
        px = r.get('px')
        if px and srcs.get('eps') and r.get('eps') and r['eps'] > 0:
            r['pe'] = r2(px / r['eps'])
        elif srcs.get('eps'):
            r['pe'] = None   # 적자로 바뀌면 옛 P/E를 남기지 않는다
        if str(srcs.get('sales', '')).startswith(('radar:', 'gap:')) and r.get('mc') and r['sales'] > 0:
            r['ps'] = r2(r['mc'] / r['sales'])
        if srcs.get('fpe') is None and px and old[t].get('fpe') and old[t].get('px'):
            pass   # 시세 비율 옮기기는 top100-px 몫
        side['src'][t] = srcs

    # 대조: 바꾸기 전 값(마지막 Finviz 판 + 시세 보정) vs 새 값 — 칸별 중앙 절대 오차
    for key in list(FV) + ['pe']:
        if key in TEXT:
            continue
        d = [abs(r[key] - old[r['t']][key]) for r in rows
             if isinstance(r.get(key), (int, float)) and isinstance(old[r['t']].get(key), (int, float)) and side['src'][r['t']].get(key)]
        if d:
            side['check'][key] = {'n': len(d), 'median_abs': r2(statistics.median(d), 4), 'max_abs': r2(max(d), 4)}
    if sp and not pool_only:
        doc['fund'] = sa
    side['fund'] = doc.get('fund')
    side['changed_cells'] = changed
    print(f'바뀐 칸 {changed} · 대조 {json.dumps(side["check"], ensure_ascii=False)[:600]}')
    if dry:
        print('--dry: 쓰지 않음')
        return
    json.dump(doc, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(side, open(SIDE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('씀', PATH, SIDE)


if __name__ == '__main__':
    main()
