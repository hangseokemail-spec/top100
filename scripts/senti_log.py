#!/usr/bin/env python3
"""TOP100 '시장의 시선' 누적 기록 — 석스 브리프에 나온 기업 정보를 기업별로 쌓는다(코드, 토큰 0).

석스님 2026-12-08 13:34 "시장의 시선은 일간지에 그 기업에 대한 내용이 있으면 보고 수정 … 조사하진 않고 … 일간지에서 조사한 내용만"
           13:37 "일간지에 있는 기업들의 정보는 휘발되어 버리니까 그걸 top100 각 기업에 누적해서 기억해 두는 용도로"
           13:47 "일단 지금 바로 켜서 해봐"

읽는 것: 허브 core/brief/editions/<날짜>.json(공개된 판만). 숫자 토큰 {{nN}}은 그 판 nums의 표시값(d)으로 바꾼다.
쓰는 것: data/senti/<티커>.json  {"t","ko","updated","digest":{…}|null,"log":[{date,from,line,facts,cards,link}]}
         data/senti/index.json  {티커: {"n": 줄 수, "last": 마지막 날짜}}
- 같은 날·같은 칸이면 바꾸고, 새 날짜는 덧붙인다. 지우지 않는다(1년 넘은 줄 접기는 나중 단계).
- 새로 찾거나 읽지 않는다 — 브리프 글만 옮긴다. 요약(digest)은 senti_digest.py(API·work 등급)가 따로.

  python3 scripts/senti_log.py --hub <허브 폴더> [--date YYYY-MM-DD | --all] [--site ..]
"""
import argparse
import datetime as dt
import glob
import json
import os
import re

KST = dt.timezone(dt.timedelta(hours=9))
# data/<T>.json 의 ko가 없는 기업 + 브리프에서 흔히 쓰는 다른 이름(12/8 전략실)
ALIASES = {
    'TD': ['토론토도미니언', 'TD은행'], 'APH': ['암페놀'], 'PEP': ['펩시코', '펩시'], 'KLAC': ['KLA'], 'C': ['씨티그룹', '시티그룹'],
    'ARM': ['Arm', '암 홀딩스', 'ARM'], 'TTE': ['토탈에너지스'], 'BLK': ['블랙록'], 'ADI': ['아날로그디바이스', '아날로그 디바이스'],
    'BHP': ['BHP'], 'ABT': ['애보트'], 'QCOM': ['퀄컴'], 'WELL': ['웰타워'], 'TMUS': ['T모바일', 'T-모바일'], 'NEE': ['넥스트에라'],
    'SHOP': ['쇼피파이'], 'UNP': ['유니언퍼시픽', '유니언 퍼시픽'], 'DE': ['디어', '존디어'], 'SAN': ['산탄데르'], 'SONY': ['소니'],
    'SCHW': ['찰스슈왑', '찰스 슈왑', '슈왑'], 'DHR': ['다나허'], 'PFE': ['화이자'], 'COP': ['코노코필립스'], 'TJX': ['TJX'],
    'CRM': ['세일즈포스'], 'T': ['AT&T'], 'ISRG': ['인튜이티브서지컬', '인튜이티브 서지컬'], 'BX': ['블랙스톤'], 'CB': ['처브'],
    'GOOGL': ['알파벳', '구글'], 'GOOG': ['알파벳', '구글'], 'META': ['메타'], 'TSM': ['TSMC', '대만 TSMC'], 'AVGO': ['브로드컴'],
    'MU': ['마이크론'], 'ORCL': ['오라클'], 'NVDA': ['엔비디아'], 'BRK-B': ['버크셔'], 'LLY': ['일라이릴리', '일라이 릴리', '릴리'],
    'AMD': ['AMD'], 'TSLA': ['테슬라'], 'AMZN': ['아마존'], 'MSFT': ['마이크로소프트', 'MS'], 'AAPL': ['애플'], 'NFLX': ['넷플릭스'],
    'PLTR': ['팔란티어'], 'ASML': ['ASML'], 'INTC': ['인텔'], 'IBM': ['IBM'], 'CSCO': ['시스코'], 'DELL': ['델'],
}
SKIP_WORDS = {'MS': '모건스탠리'}   # 'MS'는 모건스탠리 약칭과 겹침 — 마이크로소프트 별칭에서만 쓰지 않음
TOK = re.compile(r'\{\{\s*(n\d+)\s*\}\}')


def load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def names(site):
    rows = (load(os.path.join(site, 'data', 'top100.json'), {}) or {}).get('rows') or []
    out = {}
    for r in rows:
        t = r['t']
        ko = (load(os.path.join(site, 'data', f'{t}.json'), {}) or {}).get('ko')
        al = [a for a in ([ko] if ko else []) + ALIASES.get(t, []) if a and a != 'MS']
        if len(t) >= 3 and t.isalpha():
            al.append(t)
        out[t] = {'ko': ko or (ALIASES.get(t) or [r.get('n') or t])[0], 'pat': sorted(set(al), key=len, reverse=True)}
    return out


HANGUL = re.compile(r'[가-힣]')
# 이름 뒤에 붙어도 되는 글자(조사·문장부호의 첫 글자) — 그 밖의 한글이 붙으면 다른 낱말(인텔리전스·모델)로 본다
PARTICLE = set('은는이가을를의에와과도로만처까보한측께며고서랑')


def hit(text, pats):
    for a in pats:
        if re.fullmatch(r'[A-Za-z&\-]+', a):
            if re.search(r'(?<![A-Za-z])' + re.escape(a) + r'(?![A-Za-z])', text):
                return True
            continue
        for m in re.finditer(re.escape(a), text):
            pre = text[m.start() - 1] if m.start() else ''
            nxt = text[m.end()] if m.end() < len(text) else ''
            if pre and HANGUL.match(pre):
                continue
            if nxt and HANGUL.match(nxt) and nxt not in PARTICLE:
                continue
            return True
    return False


def resolve(s, nums):
    if not isinstance(s, str):
        return ''
    return TOK.sub(lambda m: str((nums.get(m.group(1)) or {}).get('d') or '…'), s).strip()


def sections(ed):
    """(칸 이름, 맞춰 볼 글, 기록할 한 줄, 근거 문장들, 카드) 목록."""
    F, B, nums = ed.get('front') or {}, ed.get('brief') or {}, ed.get('nums') or {}
    R = lambda s: resolve(s, nums)
    out = []
    for h in F.get('hot') or []:
        facts = [R(x) for x in (h.get('fact') or [])]
        body = ' '.join([R(h.get('title')), *facts, R(h.get('meaning')), R(h.get('wrong_if'))])
        out.append((f"핫이슈 {h.get('rank')}위 — {R(h.get('title'))}", body, R(h.get('meaning')), facts, h.get('cards') or []))
    if F.get('meaning'):
        out.append(('오늘의 의미', R(F['meaning']), R(F['meaning']), [], []))
    db = F.get('debate') or {}
    if db.get('q'):
        sides = [f"{s.get('who', '')}: {R(s.get('claim'))}" for s in db.get('sides') or []]
        out.append((f"오늘의 논쟁 — {R(db['q'])}", ' '.join([R(db['q'])] + sides), R(db['q']), sides, []))
    for c in F.get('contra') or [] if isinstance(F.get('contra'), list) else []:
        t = ' '.join(R(v) for v in c.values() if isinstance(v, str)) if isinstance(c, dict) else R(c)
        out.append(('반대로 보면', t, t, [], []))
    for key, lab in (('signals', '신호'), ('noise', '소음'), ('ifthen', '조건판')):
        for it in B.get(key) or []:
            if isinstance(it, dict):
                head = R(it.get('what') or it.get('if') or it.get('cond') or '')
                t = ' '.join(R(v) for v in it.values() if isinstance(v, str))
            else:
                head = t = R(it)
            out.append((f"{lab} — {head[:60]}", t, t, [], []))
    return out


def run(hub, site, dates):
    N = names(site)
    sd = os.path.join(site, 'data', 'senti'); os.makedirs(sd, exist_ok=True)
    changed = set()
    for d in dates:
        ed = load(os.path.join(hub, 'core', 'brief', 'editions', f'{d}.json'))
        if not ed or ed.get('rehearsal') or ed.get('sample'):
            continue
        no = ed.get('no')
        for ord_, (lab, body, line, facts, cards) in enumerate(sections(ed)):
            for t, nm in N.items():
                if not hit(body, nm['pat']):
                    continue
                p = os.path.join(sd, f'{t}.json')
                doc = load(p) or {'t': t, 'ko': nm['ko'], 'digest': None, 'log': []}
                mine = [f for f in facts if hit(f, nm['pat'])][:3]
                e = {'date': d, 'no': no, 'ord': ord_, 'from': lab, 'line': line, 'facts': mine, 'cards': cards[:6], 'link': f'/brief/#{d}'}
                old = next((x for x in doc['log'] if x['date'] == d and x['from'] == lab), None)
                if old == e:
                    continue
                doc['log'] = [x for x in doc['log'] if not (x['date'] == d and x['from'] == lab)] + [e]
                doc['log'].sort(key=lambda x: (x['date'], -x.get('ord', 99)), reverse=True)   # 날짜 최신 순, 같은 날은 판의 앞 칸(핫이슈 1위…)부터
                doc['updated'] = dt.datetime.now(KST).isoformat(timespec='minutes')
                doc['src'] = '석스 브리프(조사 없음 — 브리프 글을 그대로 쌓음)'
                json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                changed.add(t)
    idx = {}
    for p in sorted(glob.glob(os.path.join(sd, '*.json'))):
        t = os.path.basename(p)[:-5]
        if t.startswith('_') or t == 'index':
            continue
        doc = load(p) or {}
        if doc.get('log'):
            idx[t] = {'n': len(doc['log']), 'last': doc['log'][0]['date'], 'digest': bool(doc.get('digest'))}
    json.dump({'updated': dt.datetime.now(KST).isoformat(timespec='minutes'), 'tickers': idx}, open(os.path.join(sd, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(sorted(changed), open(os.path.join(sd, '_changed.json'), 'w'), ensure_ascii=False)
    print(f'시장의 시선 기록: 판 {len(dates)}개 · 바뀐 기업 {len(changed)}곳 {sorted(changed)} · 기록 있는 기업 {len(idx)}곳')
    return changed


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default=os.environ.get('RUNNER_HUB', '../hangseokemail-spec.github.io'))
    ap.add_argument('--site', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    ap.add_argument('--date')
    ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    eds = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(a.hub, 'core', 'brief', 'editions', '20*.json')))
    if a.date:
        ds = [a.date]
    elif a.all:
        ds = eds
    else:
        ds = eds[-3:]      # 기본: 최근 3판(수정판 반영)
    run(a.hub, a.site, ds)
