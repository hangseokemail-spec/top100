#!/usr/bin/env python3
"""TOP100 '시장의 시선' 기록 요약 — 오늘 기록이 바뀐 기업만, 최근 흐름 2~3문장(서버 API, work 등급 = 지금 Sonnet).

석스님 2026-12-08 13:37 "이거 api 써도 되 .. 이 정도면 소넷으로도 충분" · 13:12 "울트라 계정이 주는 클로드 api 활용".
- 입력은 그 기업의 쌓인 기록(최근 12줄)과 직전 요약뿐. 새 사실·숫자를 만들지 않는다(기록에 있는 것만), 매수·매도 의견 금지.
- 키: 서버 ANTHROPIC_API_KEY · ANTHROPIC_API_KEY_B(허브 chart/tools/claude_api.py가 첫 키 크레딧이 다하면 둘째 키로).
- 모델: 허브 core/models/roles.json tiers.work.model. 한 달 상한 $20(넘으면 멈추고 끝 코드 0 — 기록 자체는 senti_log.py가 이미 쌓음).
- 쓴 돈: data/senti/_api.jsonl 한 줄씩(앱 top100).

  python3 scripts/senti_digest.py --hub <허브> [--only NVDA,MU] [--dry]
"""
import argparse
import datetime as dt
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, '..'))
SD = os.path.join(SITE, 'data', 'senti')
MONTH_CAP = 20.0
SYSTEM = ("너는 미국 큰 기업 자료실 TOP100의 정리 담당이다. 한국어 해라체로 쓴다. 주어진 '석스 브리프 기록'에 있는 사실만 쓰고, "
          "기록에 없는 사실·숫자·전망을 더하지 않는다. 매수·매도·비중 의견, 목표가는 쓰지 않는다. 말줄임표 금지.")


def load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def spent_month():
    m = dt.datetime.now(KST).strftime('%Y-%m')
    tot = 0.0
    try:
        for l in open(os.path.join(SD, '_api.jsonl'), encoding='utf-8'):
            r = json.loads(l)
            if r.get('at', '').startswith(m):
                tot += r.get('usd', 0)
    except FileNotFoundError:
        pass
    return tot


def prompt(doc):
    rows = []
    for x in doc['log'][:12]:
        rows.append(f"- {x['date']} [{x['from']}] " + ' / '.join((x.get('facts') or [])[:3] + ([x['line']] if not x.get('facts') else [])))
    prev = (doc.get('digest') or {}).get('text') or '(없음)'
    return (f"기업: {doc.get('ko')}({doc['t']})\n직전 요약: {prev}\n\n석스 브리프 기록(최신이 위):\n" + '\n'.join(rows) +
            "\n\n이 기업에 대해 브리프가 지금까지 본 흐름을 2~3문장으로 정리하라. 첫 문장은 가장 최근 쟁점, 다음은 그 전과 무엇이 달라졌는지(처음이면 생략). "
            "다른 기업 이야기는 이 기업과 이어지는 만큼만. '가장 최근 쟁점은' 같은 틀 말 없이 바로 내용으로 쓰고, 문장은 짧게. 글만 답하라.")


def status(**kw):
    kw['at'] = dt.datetime.now(KST).isoformat(timespec='minutes')
    kw['keys'] = [n for n in ('ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B') if os.environ.get(n)]   # 이름만(값 없음)
    json.dump(kw, open(os.path.join(SD, '_digest_status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default=os.environ.get('RUNNER_HUB', os.path.join(SITE, '..', 'hangseokemail-spec.github.io')))
    ap.add_argument('--only')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    todo = a.only.split(',') if a.only else (load(os.path.join(SD, '_changed.json'), []) or [])
    if not a.only:   # 기록은 있는데 요약이 아직 없는 기업도(첫 실행·지난번 실패)
        for t, v in ((load(os.path.join(SD, 'index.json'), {}) or {}).get('tickers') or {}).items():
            if not v.get('digest') and t not in todo:
                todo.append(t)
    if not todo:
        print('요약할 기업 없음'); status(ok=True, n=0, why='요약할 기업 없음'); return 0
    if a.dry:
        for t in todo:
            doc = load(os.path.join(SD, f'{t}.json'))
            if doc: print(f'--- {t}\n' + prompt(doc)[:600])
        return 0
    if spent_month() >= MONTH_CAP:
        print(f'이번 달 상한 ${MONTH_CAP} 도달 — 요약 건너뜀(기록은 쌓임)'); status(ok=False, why='한 달 상한'); return 0
    sys.path.insert(0, os.path.join(a.hub, 'chart', 'tools'))
    try:
        import claude_api as C
    except Exception as e:
        status(ok=False, why=f'claude_api 불러오기 실패: {e}'); raise
    roles = load(os.path.join(a.hub, 'core', 'models', 'roles.json'), {}) or {}
    model = ((roles.get('tiers') or {}).get('work') or {}).get('model') or 'claude-sonnet-5-5'
    meter = C.Meter('top100-senti-digest', ','.join(todo))
    done, errs = [], []
    for t in todo:
        p = os.path.join(SD, f'{t}.json')
        doc = load(p)
        if not doc or not doc.get('log'):
            continue
        try:
            txt = C.call(meter, f'senti-{t}', model, [SYSTEM], [prompt(doc)], max_tokens=700, think_budget=0).strip()
        except BaseException as e:
            errs.append(f'{t}: {str(e)[:200]}'); print(f'{t}: 요약 실패 — {e}'); continue
        if not txt or '…' in txt or len(txt) > 600:
            print(f'{t}: 요약 형식 어긋남 — 건너뜀'); continue
        doc['digest'] = {'asof': doc['log'][0]['date'], 'text': txt, 'model': model, 'at': dt.datetime.now(KST).isoformat(timespec='minutes')}
        json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        done.append(t)
    if meter.calls:
        with open(os.path.join(SD, '_api.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'app': 'top100', 'job': 'senti-digest', 'model': model,
                                'n': len(done), 'usd': meter.usd, 'tokens_in': sum(c['in'] for c in meter.calls), 'tokens_out': sum(c['out'] for c in meter.calls)}, ensure_ascii=False) + '\n')
    print(f'요약 {len(done)}곳 {done} · 약 ${meter.usd:.3f}')
    status(ok=bool(done) or not todo, n=len(done), done=done, errors=errs[:5], usd=meter.usd, model=model)
    return 0


if __name__ == '__main__':
    sys.exit(main())
