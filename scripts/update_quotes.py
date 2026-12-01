# 장중 10분마다(quotes_loop.py가 부름): 지금 가격·전일 대비를 모아 quotes.json에 쓴다(누가 보든 같은 값을 본다)
import datetime as dt
from common import *
n = dt.datetime.now(ET)
q0 = rd('quotes.json') or {}
openish = n.weekday() < 5 and (9 * 60 + 25) <= n.hour * 60 + n.minute <= (16 * 60 + 20)
if not openish and q0.get('tt', '') >= n.strftime('%Y-%m-%d') + ' 16:00' and __import__('os').environ.get('FORCE') != '1':
    print('장이 닫혀 있고 종가가 이미 반영됨'); raise SystemExit(0)
tks = tickers()
bars = download(tks, period='5d', interval='1d')
# 야후가 비거나 막힌 종목만 토스로(2026-11-29 공지 1단계): 일봉은 us_daily, 장중이면 마지막 값을 us_live로
miss = [t for t in tks if len(bars.get(t) or []) < 2]
n_toss = 0
if miss:
    tb = toss_bars(miss); lv = toss_live(miss) if openish else {}
    today = n.strftime('%Y-%m-%d')
    for t, b in tb.items():
        if t in lv:
            b = merge_bars(b, [[today, lv[t], lv[t], lv[t], lv[t], 0]]) if b[-1][0] != today else b[:-1] + [b[-1][:4] + [lv[t]] + b[-1][5:]]
        if len(b) >= 2: bars[t] = b; n_toss += 1
    print('야후 빠짐', len(miss), '개 · 토스로 채움', n_toss, '개')
bases = rd('bases.json', {}) or {}
rows = dict(q0.get('rows') or {})
tt = n.strftime('%Y-%m-%d %H:%M')
for t, b in bars.items():
    b = [x for x in b if x[0] <= n.strftime('%Y-%m-%d')]   # 미 동부 오늘보다 뒤 날짜 봉은 버림(시계·원천 오류 막기)
    if len(b) < 2: continue
    px, prev = b[-1][4], b[-2][4]
    day = b[-1][0]
    stamp = tt if day == n.strftime('%Y-%m-%d') else day + ' 16:00'
    rows[t] = [round(px, 4), round((px / prev - 1) * 100, 3) if prev else None, prev, stamp] + (bases.get(t) or [None] * 7)
if rows == (q0.get('rows') or {}) and __import__('os').environ.get('FORCE') != '1':
    print('시세 변화 없음(휴장 등): 쓰지 않음'); raise SystemExit(0)
# 가격 날짜(O-hq-시세판정점검): asOf는 '쓴 시각'이라 묵은 값도 새로 찍힌다 → 지금 목록 종목 가격 날짜의 최빈값을 px_date로 남긴다.
#   px_final: 그 날짜 장이 끝났나(마감 15분 뒤) · px_late: 끝난 마지막 장보다 옛날 날짜인 종목 수
from collections import Counter
_ds = Counter(str(rows[t][3])[:10] for t in tks if t in rows)
px_date = _ds.most_common(1)[0][0] if _ds else None
_exp = last_session()
px_late = sum(c for d0, c in _ds.items() if d0 < _exp)
wr('quotes.json', {'asOf': now_iso(), 'tt': tt, 'px_date': px_date, 'px_final': bool(px_date) and px_date <= _exp, 'px_expected': _exp, 'px_late': px_late, 'src': 'Yahoo Finance' + (f' · 일부({n_toss}종목) 토스증권' if n_toss else ''), 'rows': rows})
print('시세', len(bars), '개')
