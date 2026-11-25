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
bases = rd('bases.json', {}) or {}
rows = dict(q0.get('rows') or {})
tt = n.strftime('%Y-%m-%d %H:%M')
for t, b in bars.items():
    if len(b) < 2: continue
    px, prev = b[-1][4], b[-2][4]
    day = b[-1][0]
    stamp = tt if day == n.strftime('%Y-%m-%d') else day + ' 16:00'
    rows[t] = [round(px, 4), round((px / prev - 1) * 100, 3) if prev else None, prev, stamp] + (bases.get(t) or [None] * 7)
if rows == (q0.get('rows') or {}) and __import__('os').environ.get('FORCE') != '1':
    print('시세 변화 없음(휴장 등): 쓰지 않음'); raise SystemExit(0)
wr('quotes.json', {'asOf': now_iso(), 'tt': tt, 'src': 'Yahoo Finance', 'rows': rows})
print('시세', len(bars), '개')
