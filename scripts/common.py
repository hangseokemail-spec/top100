# 공용 함수: 자료 가지(data) 읽고 쓰기, 야후 파이낸스 일봉 받기
import json, os, re, time, datetime as dt
from zoneinfo import ZoneInfo
ET = ZoneInfo('America/New_York')
DATA = os.environ.get('DATA_DIR', 'd')          # data 가지를 꺼내 둔 폴더
SITE = os.environ.get('SITE_DIR', '.')          # main 가지(사이트) 폴더
TICK = re.compile(r'^[A-Z0-9][A-Z0-9.\-]{0,9}$')

def rd(name, default=None):
    p = os.path.join(DATA, name)
    try:
        with open(p) as f: return json.load(f)
    except Exception: return default

def wr(name, obj):
    p = os.path.join(DATA, name); os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p, 'w') as f: json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))

def site_json(name):
    with open(os.path.join(SITE, 'data', name)) as f: return json.load(f)

def now_iso(): return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def ysym(t): return t.replace('.', '-')

def tickers():
    """지금 목록: 월간 순위(meta.json) 또는 기본 TOP100 + 30일 안에 쓰인 추가 기업"""
    meta = rd('meta.json') or {}
    top = meta.get('top') or [r['t'] for r in site_json('top100.json')['rows']]
    cus = rd('custom.json', {}) or {}
    lim = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)
    act = [t for t, c in cus.items() if c.get('lastClick', '') >= lim.strftime('%Y-%m-%dT%H:%M:%SZ')]
    return list(dict.fromkeys(top + act))

def download(tks, **kw):
    import yfinance as yf
    out = {}
    for i in range(0, len(tks), 50):
        part = tks[i:i + 50]
        for attempt in range(3):
            try:
                df = yf.download([ysym(t) for t in part], group_by='ticker', auto_adjust=False, progress=False, threads=True, **kw)
                break
            except Exception as e:
                print('다시 시도', attempt, e); time.sleep(5 * (attempt + 1)); df = None
        if df is None: continue
        for t in part:
            try:
                s = df[ysym(t)] if len(part) > 1 else df
                s = s.dropna(subset=['Close'])
                out[t] = [[d.strftime('%Y-%m-%d'), round(float(r['Open']), 4), round(float(r['High']), 4), round(float(r['Low']), 4), round(float(r['Close']), 4), int(r['Volume'] or 0)] for d, r in s.iterrows()]
            except Exception as e:
                print('빠짐', t, e)
    return out

# ── 가격 신선도(O-hq-시세판정점검 2026-12-01): 마지막으로 '끝난' 미국 정규장 날짜.
#    휴장일·반일장은 허브 core/calendar.json(서버는 $RUNNER_HUB, 없으면 quotes_loop.py의 표). 마감 15분 뒤부터 그날을 끝난 장으로 본다.
#    공동 시세 풀(core/data/prices.py)이 생기면 그쪽 함수로 바꿔 끼운다.
def us_cal():
    for p in (os.path.join(os.environ.get('RUNNER_HUB', ''), 'core', 'calendar.json'), os.environ.get('CALENDAR_JSON', '')):
        try:
            with open(p) as f: u = json.load(f)['us']
            return set(u['closed']), set(u.get('half_days') or [])
        except Exception: pass
    from quotes_loop import HOLIDAYS, HALF_DAYS
    return set(HOLIDAYS), set(HALF_DAYS)

def last_session(now=None, margin_min=15):
    closed, half = us_cal()
    n = (now or dt.datetime.now(ET)).astimezone(ET); d = n.date()
    is_day = lambda x: x.weekday() < 5 and x.isoformat() not in closed
    close = (13 if d.isoformat() in half else 16) * 60
    if not is_day(d) or n.hour * 60 + n.minute < close + margin_min: d -= dt.timedelta(days=1)
    while not is_day(d): d -= dt.timedelta(days=1)
    return d.isoformat()

def bases_of(bars):
    """수익률 기준 가격: 1주·1개월·3개월·연초·1년·3년·5년 전 종가"""
    if not bars: return [None] * 7
    last = dt.date.fromisoformat(bars[-1][0])
    def at(d):
        k = d.isoformat(); v = None
        for b in bars:
            if b[0] <= k: v = b[4]
            else: break
        return v
    ytd = dt.date(last.year - 1, 12, 31)
    return [at(last - dt.timedelta(days=7)), at(last - dt.timedelta(days=30)), at(last - dt.timedelta(days=91)), at(ytd),
            at(last - dt.timedelta(days=365)), at(last - dt.timedelta(days=365 * 3)), at(last - dt.timedelta(days=365 * 5))]

# ── 토스증권 보충(2026-11-29 지휘 본부 공지, 1단계): 야후가 비거나 막힌 종목만 토스 자료로 채운다.
#    토스·한투는 직접 부르지 않고 허브 core/toss/read.py로만 읽는다(서버 작업은 $RUNNER_HUB/core/toss).
#    자료가 없거나 어떤 오류가 나도 조용히 원래 야후 결과 그대로 — 발행을 늦추지 않는다.
def _toss():
    import sys
    for p in (os.path.join(os.environ.get('RUNNER_HUB', ''), 'core', 'toss'), os.environ.get('TOSS_READ_DIR', '')):
        if p and os.path.exists(os.path.join(p, 'read.py')):
            if p not in sys.path: sys.path.insert(0, p)
            try:
                import read
                return read
            except Exception:
                return None
    return None

def _toss_key(data, t):
    for k in (t, ysym(t), t.replace('-', '.')):
        if k in data: return k
    return None

def toss_bars(tks, max_age_h=20):
    """{티커: [[날짜,시,고,저,종,거래량], ...] 오래된 순} — 토스 us_daily(최근 며칠치)."""
    out = {}
    try:
        r = _toss()
        doc = r.load('us_daily', max_age_h=max_age_h) if r else None
        data = (doc or {}).get('data') or {}
        for t in tks:
            k = _toss_key(data, t)
            if not k: continue
            bars = []
            for b in reversed(data[k] or []):
                try: bars.append([b['d'], round(float(b['o']), 4), round(float(b['h']), 4), round(float(b['l']), 4), round(float(b['c']), 4), int(float(b.get('v') or 0))])
                except (KeyError, TypeError, ValueError): pass
            if bars: out[t] = bars
    except Exception as e:
        print('토스 보충 건너뜀', e)
    return out

def toss_live(tks, max_age_h=1):
    """{티커: 지금 값} — 토스 us_live(1시간 안)."""
    try:
        r = _toss()
        doc = r.load('us_live', max_age_h=max_age_h) if r else None
        data = ((doc or {}).get('data') or {}).get('prices') or {}
        out = {}
        for t in tks:
            k = _toss_key(data, t)
            if k:
                try: out[t] = float(data[k]['p'])
                except (KeyError, TypeError, ValueError): pass
        return out
    except Exception as e:
        print('토스 장중 보충 건너뜀', e); return {}

def merge_bars(old, new):
    """날짜 기준으로 합친다(같은 날은 new가 이김)."""
    m = {b[0]: b for b in (old or [])}
    for b in new: m[b[0]] = b
    return [m[k] for k in sorted(m)]
