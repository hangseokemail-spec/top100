#!/usr/bin/env python3
"""TOP100 51~100위 가벼운 실적 갱신 — 숫자는 코드, 글은 3줄만 서버 API Batches(work 등급). 지금은 --dry만(틀).

O-top100-자동갱신 덧붙임 b(석스님 12/8 13:12 "토큰 쓸거 같으면 울트라 계정이 주는 클로드 api 활용").
- 대상: 허브 core/signal/top100/earn_status.json `new` 중 상위 50 밖(top50=false) — 서버 top100-earn-watch가 SEC 공시로 감지.
- 입력(새 조사 없음): 레이더 공개판 카드(data/radar_link.json — 레이더 밖이면 없음) + data/top100.json 그 기업 숫자 칸.
- 출력(켜진 뒤): 기업마다 {"fq", "lines":[3줄]} → top100-work narr/{T}_edited.json results 요약 칸 차이 목록(check_narr.py 통과분만).
- --dry: API를 부르지 않고 보낼 요청(기업·입력 크기·예상 토큰)만 찍는다. 켜기는 전략실이 MU 시험(12/17) 뒤.
- 한 달 상한(앱 top100 합) $40 — 넘으면 멈추고 hq 편지 '급함: 즉시'(켜질 때 senti_digest.py와 같은 장부 data/senti/_api.jsonl).

  python3 scripts/light_update.py --hub <허브> [--dry]
"""
import argparse
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, '..'))
MONTH_CAP = 40.0
SYSTEM = ("너는 미국 큰 기업 자료실 TOP100의 실적 정리 담당이다. 한국어 해라체 세 문장으로 쓴다. 주어진 카드·숫자에 있는 사실만 쓰고 "
          "새 사실·숫자·전망을 더하지 않는다. 매수·매도 의견, 목표가 금지. 말줄임표 금지. JSON {\"fq\":..., \"lines\":[3개]}만 답한다.")


def load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', required=True)
    ap.add_argument('--dry', action='store_true', default=True)
    a = ap.parse_args()
    st = load(os.path.join(a.hub, 'core', 'signal', 'top100', 'earn_status.json'), {}) or {}
    todo = [x for x in st.get('new') or [] if not x.get('top50')]
    if not todo:
        print('51~100위 새 실적 없음 — 끝')
        return
    rows = {r['t']: r for r in (load(os.path.join(SITE, 'data', 'top100.json'), {}) or {}).get('rows', [])}
    rl = (load(os.path.join(SITE, 'data', 'radar_link.json'), {}) or {}).get('companies', {})
    reqs = []
    for x in todo:
        t = x['t']
        r = rows.get(t, {})
        card = rl.get(t)
        nums = {k: r.get(k) for k in ('sales', 'sg', 'sq', 'eps', 'egt', 'gm', 'om', 'nm', 'earn', 'esurp') if r.get(k) is not None}
        body = {'t': t, 'forms': x.get('forms'), 'radar': card, 'nums': nums}
        txt = json.dumps(body, ensure_ascii=False)
        reqs.append({'custom_id': f'light-{t}', 'chars': len(txt), 'est_in_tok': len(txt) // 2 + len(SYSTEM) // 2, 'radar': bool(card)})
    est = sum(q['est_in_tok'] for q in reqs)
    print(f'--dry: 보낼 요청 {len(reqs)}곳 · 입력 어림 {est}토큰 · 레이더 카드 있는 곳 {sum(q["radar"] for q in reqs)}')
    for q in reqs:
        print(' ', q)
    print('API 호출 안 함(--dry). 켜기는 전략실 결정.')


if __name__ == '__main__':
    main()
