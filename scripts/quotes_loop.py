# 장중 시세 반복 수집기(Seok's Chart의 chart-live와 같은 방식, 2026-11-26)
# 깃허브 예약 실행은 늦거나 빠지는 일이 잦다. 그래서 예약 4개는 '시작 신호'로만 쓰고,
# 시작된 실행 하나가 장 마감까지 이어 달리며 15분마다(정각·15·30·45분에서 2분 뒤) 시세를 받는다.
# - 뉴욕 정규장 9:30~16:00(반일장 13:00). 휴장일이면 바로 끝난다.
# - 장 시작 전에 켜졌으면 최대 3시간까지 기다렸다가 시작한다.
# - 마감 뒤 17분까지 받아 종가를 잡고(야후 값이 15분쯤 늦다), 마감 20분 뒤 일봉 갱신(daily.yml)을 바로 켠다.
# - 한 실행이 5시간 40분을 넘으면 다음 실행을 스스로 켜고 끝낸다(작업 한도 6시간).
# 시험: DRY=1 FAKE_NOW='2026-11-30 08:00' python3 quotes_loop.py  (받기·올리기·잠자기 없이 흐름만 찍는다)
import datetime as dt, os, subprocess, sys, time
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')
# NYSE 휴장일·반일장(NYSE 공식 달력, 해마다 새해 전에 다음 해를 더한다)
HOLIDAYS = {
    '2026-01-01', '2026-01-19', '2026-02-16', '2026-04-03', '2026-05-25', '2026-06-19', '2026-07-03',
    '2026-09-07', '2026-11-26', '2026-12-25',
    '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05',
    '2027-09-06', '2027-11-25', '2027-12-24',
}
HALF_DAYS = {'2026-11-27', '2026-12-24', '2027-11-26'}
OPEN = 9 * 60 + 30
STEP, OFFSET = 15, 2          # 15분마다, 정각·15·30·45분에서 2분 뒤
AFTER = 17                    # 마감 뒤 이만큼 더 받아 종가를 잡는다(16:17 차례 포함)
DAILY_AFTER = 20              # 마감 20분 뒤 일봉 갱신
MAX_RUN = 340 * 60            # 한 실행의 최대 길이
MAX_WAIT = 3 * 3600           # 장 시작 전 최대 대기
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.environ.get('DATA_DIR', 'd'))
DRY = os.environ.get('DRY') == '1'


class Clock:
    def __init__(self):
        f = os.environ.get('FAKE_NOW')
        self.fake = dt.datetime.strptime(f, '%Y-%m-%d %H:%M').replace(tzinfo=ET) if f else None
        self.t0 = time.time(); self.virt = 0.0

    def now(self):
        return self.fake + dt.timedelta(seconds=self.virt) if self.fake else dt.datetime.now(ET)

    def elapsed(self): return self.virt if self.fake else time.time() - self.t0

    def sleep(self, s):
        if self.fake: self.virt += s
        else: time.sleep(s)


C = Clock()


def trading(d): return d.weekday() < 5 and d.isoformat() not in HOLIDAYS


def close_min(d): return 13 * 60 if d.isoformat() in HALF_DAYS else 16 * 60


def at(d, m): return dt.datetime.combine(d, dt.time(m // 60, m % 60), ET)


def log(*a): print(C.now().strftime('%m-%d(%a) %H:%M ET'), *a, flush=True)


def sh(cmd, **kw):
    if DRY: log('  (시험) 생략:', cmd if isinstance(cmd, str) else ' '.join(cmd)); return 0
    return subprocess.call(cmd, shell=isinstance(cmd, str), **kw)


def fetch_and_push(force=False):
    # 일봉 작업과 같은 파일(quotes.json)을 고치므로, 매번 최신 data 가지에서 다시 계산해 올린다(충돌 없음)
    env = dict(os.environ, DATA_DIR=DATA, SITE_DIR=os.path.dirname(HERE), FORCE='1' if force else '0')
    for attempt in range(3):
        sh('git fetch -q origin data && git reset -q --hard origin/data', cwd=DATA)
        if sh([sys.executable, 'update_quotes.py'], cwd=HERE, env=env) != 0:
            log('시세 받기 실패(다음 차례에 다시)'); return
        if sh('git add -A && (git diff --cached --quiet || (git commit -q -m "시세 $(date -u +%FT%TZ)" && git push -q origin data))', cwd=DATA) == 0:
            return
        log('올리기 실패, 다시', attempt + 1); C.sleep(5)


def dispatch(wf, why, *extra):
    log(why)
    if sh(['gh', 'workflow', 'run', wf, '--ref', 'main', *extra]) != 0: log('  켜기 실패:', wf)


def sleep_until(t):
    """t까지 잔다. 실행 시간 한도에 먼저 걸리면 False"""
    left = (t - C.now()).total_seconds()
    if left <= 0: return True
    if C.elapsed() + left > MAX_RUN:
        C.sleep(max(0, MAX_RUN - C.elapsed())); return False
    C.sleep(left); return True


def main():
    n = C.now(); d = n.date()
    log('시작', os.environ.get('GITHUB_EVENT_NAME', ''))
    if os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch' and os.environ.get('CHAIN') != '1':
        log('수동 실행: 지금 값을 한 번 반영'); fetch_and_push(force=True)
    if not trading(d):
        log('휴장일(주말·공휴일): 끝낸다'); return
    cm = close_min(d)
    o, end, daily = at(d, OPEN), at(d, cm + AFTER), at(d, cm + DAILY_AFTER)
    if n >= daily:
        log('오늘 장은 이미 끝났다: 끝낸다'); return
    if n < o:
        wait = (o - n).total_seconds()
        if wait > MAX_WAIT:
            log('개장까지 %.1f시간: 3시간 넘게 남아 끝낸다(다음 예약이 다시 시작)' % (wait / 3600)); return
        log('개장(%s)까지 %.0f분 기다린다' % (o.strftime('%H:%M'), wait / 60))
    # 받을 시각: 개장 뒤 정각·15·30·45분 + 2분, 마감 17분 뒤까지
    t = o.replace(minute=(o.minute // STEP) * STEP) + dt.timedelta(minutes=OFFSET)
    while t < o: t += dt.timedelta(minutes=STEP)
    while True:
        while t < C.now() - dt.timedelta(minutes=1): t += dt.timedelta(minutes=STEP)   # 늦게 켜졌으면 지난 차례는 건너뛴다
        if t > end: break
        if not sleep_until(t):
            dispatch('quotes.yml', '실행 시간이 다 되어 다음 실행을 켠다', '-f', 'chain=1'); return
        fetch_and_push(); t += dt.timedelta(minutes=STEP)
    if sleep_until(daily):
        dispatch('daily.yml', '마감 20분 뒤: 일봉 갱신을 켠다')
    else:
        dispatch('quotes.yml', '실행 시간이 다 되어 다음 실행을 켠다', '-f', 'chain=1')
    log('오늘 장 끝')


if __name__ == '__main__':
    main()
