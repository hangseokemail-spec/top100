# 장 마감 뒤 하루 한 번: 일봉(hist/{T}.json), 수익률 기준 가격(bases.json), 한 달에 한 번 시가총액 순위(meta.json)
import datetime as dt, os
from common import *
# 비교용 ETF(1년 상대 성과·업종 비교, 작업 원본 tools/fetch.py의 ETFS와 같게): Finviz 구독 만료(2026-11-26)로 여기서 받는다
ETFS = ['SPY', 'QQQ', 'SMH', 'XLK', 'XLF', 'XLV', 'XLE', 'XLY', 'XLP', 'XLI', 'XLC', 'XLU', 'XLB', 'XLRE',
        'EWJ', 'EWT', 'EWG', 'EWU', 'EWC', 'EWY', 'FXI', 'EZU', 'IGV', 'IBB', 'KBE', 'ITA']
tks = tickers()
hist = download(list(dict.fromkeys(tks + ETFS)), period='6y', interval='1d')
# 덜 끝난 봉 버림(O-hq-시세판정점검): 장중·마감 직후에 돌면 야후가 오늘 봉을 주는데, 그것을 '종가'로 hist에 넣지 않는다
EXP = last_session()
for _b in hist.values():
    while _b and _b[-1][0] > EXP: _b.pop()
bases = rd('bases.json', {}) or {}
for t, b in hist.items():
    if len(b) < 30: continue
    wr(f'hist/{t}.json', {'bars': b[-800:], 'fetched': now_iso(), 'src': 'Yahoo Finance'})
    bases[t] = bases_of(b)
# 야후가 비거나 막힌 종목: 전에 받아 둔 일봉 끝에 토스 최근 일봉을 붙인다(2026-11-29 공지 1단계 — 두 번째 원천, 빈칸 보충만)
miss = [t for t in dict.fromkeys(tks + ETFS) if len(hist.get(t) or []) < 30]
tb = toss_bars(miss) if miss else {}
for t, nb in tb.items():
    nb = [x for x in nb if x[0] <= EXP]
    old = (rd(f'hist/{t}.json') or {}).get('bars') or []
    if len(old) < 30: continue
    b = merge_bars(old, nb)
    wr(f'hist/{t}.json', {'bars': b[-800:], 'fetched': now_iso(), 'src': 'Yahoo Finance · 최근 일부 토스증권'})
    bases[t] = bases_of(b)
if miss: print('야후 빠짐', len(miss), '개 · 토스로 채움', len(tb), '개')
wr('bases.json', bases)
print('일봉', len(hist), '개')
# 가격 날짜 검사: 목록 종목의 마지막 봉이 마지막 미국 거래일(EXP)인가. 일봉이 30개 안 되는 새 상장은 따로(short).
late, short = [], []
for t in tks:
    bb = (rd(f'hist/{t}.json') or {}).get('bars') or []
    if len(bb) < 30: short.append(t)
    elif bb[-1][0] != EXP: late.append([t, bb[-1][0]])
# yahoo_miss: 야후가 비거나 막힌 종목(토스로 채웠어도) — 대체 원천 그림자(alt_shadow.py, O-top100-미국일봉대체)가 읽는다
wr('health.json', {'at': now_iso(), 'expected': EXP, 'n': len(tks), 'late': late, 'short': short, 'ok': len(late) == 0, 'yahoo_miss': miss})
print('가격 날짜', EXP, '· 늦은 종목', len(late), late[:10], '· 짧은 일봉', short)

# 월간 순위: 30일이 지났으면 시가총액(지금 가격 × 발행주식수)으로 100위를 다시 매긴다
meta = rd('meta.json') or {}
last = meta.get('rankedAt', '2026-11-23T19:50:00Z')
if (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(last.replace('Z', '+00:00'))).days >= 30 or os.environ.get('RERANK') == '1':
    uni = site_json('universe.json'); K = uni['keys']
    rows = {r[0]: dict(zip(K, r)) for r in uni['rows']}
    cur = meta.get('top') or [r['t'] for r in site_json('top100.json')['rows']]
    pool = list(dict.fromkeys([r[0] for r in uni['rows'][:230]] + cur))
    px = download(pool, period='5d', interval='1d')
    mc = []
    for t in pool:
        u = rows.get(t); b = px.get(t)
        if u and b and u.get('sh'): mc.append((b[-1][4] * u['sh'], t))
    if len(mc) >= 150:
        new = [t for _, t in sorted(mc, reverse=True)[:100]]
        top_rows = {r['t'] for r in site_json('top100.json')['rows']}
        extra = {t: dict(rows[t], exch='', sp=False) for t in new if t not in top_rows and t in rows}
        add = [t for t in new if t not in cur]; drop = [t for t in cur if t not in new]
        meta = {'rankedAt': now_iso(), 'top': new, 'extra': extra, 'log': ([{'at': now_iso()[:10], 'added': add, 'dropped': drop}] + meta.get('log', []))[:12]}
        wr('meta.json', meta)
        print('순위 갱신', '편입', add, '탈락', drop)
