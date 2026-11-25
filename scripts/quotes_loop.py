# 장중 시세 반복 수집기
# 깃허브 예약 실행은 몇 시간씩 늦게 돌아서(2026-11-24~25 확인) "10분마다 새 실행" 방식으로는 장중 시세가 안 들어온다.
# 그래서 한 번 시작한 실행이 장 마감까지 깨어 있으면서 10분마다 시세를 받아 data 가지에 올린다.
# - 장 전이면 개장(미 동부 9:20)까지 기다린다(7시간 이내일 때만).
# - 한 실행은 최대 5시간 40분. 그 뒤에도 장중이거나 기다리는 중이면 자기 자신을 다시 실행시키고 끝낸다.
# - 장이 끝나면(16:40 뒤) 종가를 한 번 더 받고 끝낸다.
# 시험: DRY=1 FAKE_NOW='2026-11-30 08:00' python quotes_loop.py  (받기·올리기·잠자기 없이 흐름만 찍는다)
import datetime as dt, os, subprocess, sys, time
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')
OPEN, CLOSE = 9 * 60 + 20, 16 * 60 + 40      # 미 동부 기준 분
MAX_RUN = 340 * 60                             # 한 실행의 최대 길이(작업 제한 6시간보다 짧게)
MAX_WAIT = 7 * 3600                            # 개장까지 이만큼 이내일 때만 기다린다
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.environ.get('DATA_DIR', 'd'))
DRY = os.environ.get('DRY') == '1'


class Clock:
    def __init__(self):
        f = os.environ.get('FAKE_NOW')
        self.fake = dt.datetime.strptime(f, '%Y-%m-%d %H:%M').replace(tzinfo=ET) if f else None
        self.t0 = time.time(); self.virt = 0.0

    def now(self):
        if self.fake: return self.fake + dt.timedelta(seconds=self.virt)
        return dt.datetime.now(ET)

    def elapsed(self): return self.virt if self.fake else time.time() - self.t0

    def sleep(self, s):
        if self.fake: self.virt += s
        else: time.sleep(s)


C = Clock()


def mins(n): return n.hour * 60 + n.minute


def next_open(n):
    d = n.date()
    while True:
        o = dt.datetime.combine(d, dt.time(9, 20), ET)
        if d.weekday() < 5 and o > n: return o
        d += dt.timedelta(days=1)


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


def chain():
    log('실행 시간이 다 되어 다음 실행을 이어 붙인다')
    if sh(['gh', 'workflow', 'run', 'quotes.yml', '--ref', 'main']) != 0:
        log('이어 붙이기 실패(다음 예약 실행이 다시 시작한다)')


def sleep_until(t):
    """t까지 잔다. 실행 시간 한도에 먼저 걸리면 False"""
    left = (t - C.now()).total_seconds()
    if left <= 0: return True
    if C.elapsed() + left > MAX_RUN:
        C.sleep(max(0, MAX_RUN - C.elapsed())); return False
    C.sleep(left); return True


def main():
    log('시작', os.environ.get('GITHUB_EVENT_NAME', ''))
    n = C.now()
    if os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch' and not (n.weekday() < 5 and OPEN <= mins(n) <= CLOSE):
        log('수동 실행: 장 밖이라 지금 값을 한 번 반영'); fetch_and_push(force=True)
    while True:
        n = C.now(); m = mins(n)
        if n.weekday() < 5 and OPEN <= m <= CLOSE:
            fetch_and_push()
            n = C.now()
            nxt = n.replace(second=0, microsecond=0) + dt.timedelta(minutes=10 - n.minute % 10)
            if mins(nxt) > CLOSE: nxt = n.replace(hour=16, minute=41, second=0, microsecond=0)
            if not sleep_until(nxt): chain(); return
            continue
        if n.weekday() < 5 and CLOSE < m <= CLOSE + 60:
            log('장 마감: 종가 반영'); fetch_and_push(force=True)
        o = next_open(n); wait = (o - n).total_seconds()
        if wait > MAX_WAIT:
            log('다음 개장(%s)까지 %.1f시간: 기다리지 않고 끝낸다' % (o.strftime('%m-%d %H:%M'), wait / 3600)); return
        log('개장(%s)까지 %.0f분 기다린다' % (o.strftime('%m-%d %H:%M'), wait / 60))
        if not sleep_until(o): chain(); return


if __name__ == '__main__':
    main()
