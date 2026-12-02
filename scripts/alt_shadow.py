# 미국 일봉 대체 원천 그림자 (O-top100-미국일봉대체, 2026-12-03)
# top100-daily(06:52)가 야후에서 못 받은 종목(health.json yahoo_miss)과 날짜가 늦은 종목(late)만,
# 공동 시세 풀의 대체 일봉(허브 core/data/prices.py alt_daily — 키움 usa06012 → 알파카 SIP)에서
# 같은 날 종가를 읽어 '비교만' data 가지 shadow/에 적는다. 화면 값(hist·bases·quotes)은 건드리지 않는다.
# 원천(키움·알파카)을 직접 부르지 않고 풀이 받아 둔 파일만 읽는다. 서버 작업 top100-alt-shadow(alpaca-daily 뒤).
# 전환 판단(야후 실패가 주 2회 넘으면 키움 → 알파카)은 전략실 몫 — 여기서는 shadow/alt_status.json의 fail_days_7·switch_hint만 낸다.
import datetime as dt, json, os, sys
from common import DATA, rd, wr, now_iso

HUB = os.environ.get('RUNNER_HUB', '')


def pool_alt(syms, date):
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
        import prices
        return prices.alt_daily(syms, date=date), ''
    except Exception as e:  # 허브가 없거나 함수가 없으면 비교 없이 실패 날만 센다
        return {}, f'풀 읽기 안 됨: {type(e).__name__}'


def main():
    h = rd('health.json') or {}
    exp = h.get('expected')
    at = h.get('at') or ''
    now = dt.datetime.now(dt.timezone.utc)
    ran = bool(at) and (now - dt.datetime.fromisoformat(at.replace('Z', '+00:00'))) < dt.timedelta(hours=20)
    miss = list(h.get('yahoo_miss') or [])
    late = [t for t, _ in (h.get('late') or [])]
    fails = list(dict.fromkeys(miss + late)) if ran else []
    rows, note = [], ''
    if fails and exp:
        alt, note = pool_alt(fails, exp)
        for t in fails:
            hb = (rd(f'hist/{t}.json') or {})
            bars = hb.get('bars') or []
            app = next((b for b in reversed(bars) if b[0] == exp), None)
            r = {'t': t, 'yahoo': 'miss' if t in miss else 'late', 'app_date': bars[-1][0] if bars else None,
                 'app_close': app[4] if app else None, 'app_src': hb.get('src') or ''}
            for src, b in (alt.get(t) or {}).items():
                r[src] = b['close']
                if app and app[4] and b['close']:
                    r[src + '_pct'] = round((b['close'] / app[4] - 1) * 100, 3)
            if not alt.get(t):
                r['alt'] = '없음'
            rows.append(r)
        line = {'at': now_iso(), 'expected': exp, 'n_fail': len(fails), 'rows': rows}
        if note:
            line['note'] = note
        os.makedirs(os.path.join(DATA, 'shadow'), exist_ok=True)
        with open(os.path.join(DATA, 'shadow', 'alt_daily.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(line, ensure_ascii=False, separators=(',', ':')) + '\n')
    st = rd('shadow/alt_status.json') or {}
    days = [d for d in (st.get('days') or []) if d.get('d') != exp]
    if exp and ran:
        days.append({'d': exp, 'fail': len(fails), 'alt_got': sum(1 for r in rows if 'alt' not in r)})
    days = sorted(days, key=lambda d: d['d'])[-30:]
    cut = (now.date() - dt.timedelta(days=7)).isoformat()
    fd7 = [d['d'] for d in days if d['d'] >= cut and d['fail'] > 0]
    wr('shadow/alt_status.json', {
        'at': now_iso(), 'expected': exp, 'daily_ran': ran, 'n_fail': len(fails), 'fail_days_7': len(fd7), 'fail_dates_7': fd7,
        'switch_hint': len(fd7) > 2, 'order': ['kiwoom', 'alpaca'], 'note': note or ('top100-daily 기록이 20시간 넘게 묵음' if not ran else ''),
        'rule': '야후 실패(빈 종목·늦은 날짜)가 7일에 3일 이상이면 switch_hint — 전환은 전략실 판단(SOURCES.md 4절), 화면 값은 그대로',
        'days': days})
    print('대체 그림자', exp, '· 야후 실패', len(fails), '· 대체 값 있음', sum(1 for r in rows if 'alt' not in r), '· 7일 실패 날', len(fd7), note)


if __name__ == '__main__':
    main()
