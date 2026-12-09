#!/usr/bin/env python3
"""보고서 '앞으로 볼 일정'(calendar) 가운데 날짜가 지난 줄을 찾는다 — data/cal_stale.json (토큰 0).

석스님 12/10 06:35 "지금 12월인데..11월 정보 업데이트가 안되었는걸??" — 글 칸은 새 실적 때만 다시 써서
실적 사이에 낡는다. 서버 top100-cal(화~토 07:50)이 매일 돌리고, 지난 줄이 생긴 기업은
「실적 레이더 · TOP100 보고서 갱신」 10:23 회차가 일정만 고치는 가벼운 손질 대상으로 줍는다
(top100-work doc/실적갱신_절차.md 2절 0-1)).

날짜 읽기는 화면(index.html calEnd)과 같은 규칙: 그 줄이 '늦어도 언제'인지(끝 날짜)를 구하고,
끝 날짜가 오늘(KST)보다 앞이면 지난 줄. '미정'·'수시'·'진행 중'처럼 날짜가 없으면 건너뜀.

    python3 scripts/cal_check.py [--site ..] [--today 2026-12-10]
"""
import argparse
import calendar as _cal
import datetime as dt
import glob
import json
import os
import re

PART = {'초': 10, '상순': 10, '중': 20, '중순': 20, '하순': 31, '말': 31}


def _last(y, m):
    return _cal.monthrange(y, m)[1]


def _ymd(y, m, d):
    try:
        return dt.date(y, m, min(d, _last(y, m)))
    except ValueError:
        return None


def cal_end(s, written):
    """일정 칸 글자 → 끝 날짜(date) 또는 None. written = 보고서 작성일(date) — 연도 없는 날짜의 해를 정함."""
    s = re.sub(r'\([^)]*\)', '', str(s or '')).strip()
    if '~' in s:
        s = s.split('~')[-1].strip() if re.search(r'\d', s.split('~')[-1]) and not re.match(r'^\d{1,2}월', s.split('~')[-1].strip()) or '년' in s.split('~')[-1] else re.sub(r'(\d{1,2})~(\d{1,2})', r'\2', s)
    wy, wm = written.year, written.month

    def guess(m):
        return wy + 1 if m < wm - 3 else wy
    m = re.search(r'(\d{4})[-./](\d{1,2})[-./](\d{1,2})', s)
    if m:
        return _ymd(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r'(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일', s)
    if m:
        return _ymd(int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r'^(\d{1,2})/(\d{1,2})', s)
    if m:
        mo, d = int(m[1]), int(m[2])
        return _ymd(guess(mo), mo, d) if 1 <= mo <= 12 else None
    m = re.match(r'^(\d{1,2})월\s*(\d{1,2})일', s)
    if m:
        mo = int(m[1])
        return _ymd(guess(mo), mo, int(m[2]))
    m = re.search(r'(?:(\d{4})년\s*)?(\d{1,2})월\s*(초|상순|중순|하순|중|말)?', s)
    if m and (m[1] or s.startswith(m[0])):
        mo = int(m[2])
        if not 1 <= mo <= 12:
            return None
        y = int(m[1]) if m[1] else guess(mo)
        return _ymd(y, mo, PART.get(m[3] or '', 31))
    m = re.search(r'(\d{4})년\s*(\d)분기', s)
    if m:
        q = int(m[2])
        return _ymd(int(m[1]), q * 3, 31) if 1 <= q <= 4 else None
    m = re.search(r'(\d{4})년\s*상반기', s)
    if m:
        return dt.date(int(m[1]), 6, 30)
    m = re.match(r'^(\d{4})년', s)
    if m:
        return dt.date(int(m[1]), 12, 31)
    if s.startswith('연말'):
        return dt.date(wy, 12, 31)
    return None


def written_of(d):
    w = str((d.get('meta') or {}).get('written') or '')
    m = re.search(r'(\d{4})\D(\d{1,2})\D(\d{1,2})', w)
    return dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default=os.environ.get('SITE_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
    ap.add_argument('--today')
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    out, nrow = {}, 0
    for p in sorted(glob.glob(os.path.join(a.site, 'data', '*.json'))):
        t = os.path.basename(p)[:-5]
        if t in ('top100', 'universe', 'reports', 'cal_stale', 'fund_auto', 'radar_link'):
            continue
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        cal, w = d.get('calendar'), written_of(d)
        if not isinstance(cal, list) or not w:
            continue
        rows = []
        for x in cal:
            e = cal_end(x[0], w) if isinstance(x, list) and x else None
            if e and e < today:
                rows.append({'when': x[0], 'what': x[1] if len(x) > 1 else '', 'end': e.isoformat()})
        if rows:
            out[t] = {'written': w.isoformat(), 'rows': rows}
            nrow += len(rows)
    res = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%dT%H:%M+09:00'), 'today': today.isoformat(),
           'companies': len(out), 'rows': nrow, 'stale': out,
           'about': 'scripts/cal_check.py(서버 top100-cal 화~토 07:50) — 날짜가 지난 일정 줄. 10:23 실적 레이더·TOP100 보고서 갱신 예약이 일정만 손질할 기업을 여기서 줍는다'}
    p = os.path.join(a.site, 'data', 'cal_stale.json')
    old = None
    try:
        old = json.load(open(p, encoding='utf-8'))
    except Exception:
        pass
    if not old or {k: v for k, v in old.items() if k != 'at'} != {k: v for k, v in res.items() if k != 'at'}:
        json.dump(res, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'지난 일정: {len(out)}곳 {nrow}줄 (오늘 {today})')


if __name__ == '__main__':
    main()
