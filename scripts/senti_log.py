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
RUN = dt.datetime.now(KST).strftime('%Y%m%d%H%M%S')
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
        en = re.sub(r'[^a-z]', '', (r.get('n') or '').split(' ')[0].lower())
        slug = {t.lower().replace('-', '')} | ({en} if len(en) >= 4 else set())
        out[t] = {'ko': ko or (ALIASES.get(t) or [r.get('n') or t])[0], 'pat': sorted(set(al), key=len, reverse=True), 'slug': slug}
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


def mentions(text, pats):
    """이름이 나온 자리들(시작 위치). hit()와 같은 경계 규칙."""
    pos = []
    for a in pats:
        if re.fullmatch(r'[A-Za-z&\-]+', a):
            pos += [m.start() for m in re.finditer(r'(?<![A-Za-z])' + re.escape(a) + r'(?![A-Za-z])', text)]
            continue
        for m in re.finditer(re.escape(a), text):
            pre = text[m.start() - 1] if m.start() else ''
            nxt = text[m.end()] if m.end() < len(text) else ''
            if (pre and HANGUL.match(pre)) or (nxt and HANGUL.match(nxt) and nxt not in PARTICLE):
                continue
            pos.append(m.start())
    return sorted(set(pos))


def listed_only(text, pos):
    """모든 언급이 'A·B·C' 같은 나열 속이면 True — 지나가는 언급."""
    for p in pos:
        around = text[max(0, p - 2):p] + text[p:p + 12]
        if '·' not in around and ',' not in around:
            return False
    return True


# 너무 잡다하지 않게(석스님 12/8 14:06) — 그 칸의 '주인공'일 때만 쌓는다
MAX_PER_DAY = 3


def relevant(sec, nm):
    """(쌓을지, 그 기업 문장들). sec = (칸 종류, 제목, 사실 문장들, 몸글, 카드)."""
    kind, head, facts, body, cards = sec
    pats = nm['pat']
    if mentions(head, pats):                       # 제목(핫이슈 제목·신호 what·논쟁 질문)에 나옴 → 주인공
        return True, [f for f in facts if mentions(f, pats)][:3]
    slugs = {w for c in cards for w in re.split(r'[:\-_]', str(c).lower())}
    by_card = bool(nm['slug'] & slugs)             # 근거 카드가 이 기업 카드
    mine = []
    for f in facts:
        pos = mentions(f, pats)
        if not pos:
            continue
        lead = pos[0] <= 25                        # 문장 앞쪽에서 주어로 나옴
        if (lead or len(pos) >= 2 or by_card) and not listed_only(f, pos):
            mine.append(f)
    if kind == 'hot':
        return (bool(mine) and (by_card or len(mine) >= 2 or any(mentions(f, pats) and mentions(f, pats)[0] <= 25 for f in mine))), mine[:3]
    # 의미·논쟁 몸글·신호 why: 두 번 넘게 나오고 나열이 아닐 때만
    pos = mentions(body, pats)
    return (len(pos) >= 2 and not listed_only(body, pos)), mine[:3]


def resolve(s, nums):
    if not isinstance(s, str):
        return ''
    return TOK.sub(lambda m: str((nums.get(m.group(1)) or {}).get('d') or '…'), s).strip()


def sections(ed):
    """(종류, 제목, 사실 문장들, 몸글, 카드, 칸 이름, 기록할 한 줄) 목록."""
    F, B, nums = ed.get('front') or {}, ed.get('brief') or {}, ed.get('nums') or {}
    R = lambda s: resolve(s, nums)
    out = []
    for h in F.get('hot') or []:
        facts = [R(x) for x in (h.get('fact') or [])]
        body = ' '.join([*facts, R(h.get('meaning')), R(h.get('wrong_if'))])
        out.append(('hot', R(h.get('title')), facts, body, h.get('cards') or [], f"핫이슈 {h.get('rank')}위 — {R(h.get('title'))}", R(h.get('meaning'))))
    if F.get('meaning'):
        out.append(('meaning', '', [], R(F['meaning']), [], '오늘의 의미', R(F['meaning'])))
    db = F.get('debate') or {}
    if db.get('q'):
        sides = [f"{s.get('who', '')}: {R(s.get('claim'))}" for s in db.get('sides') or []]
        out.append(('debate', R(db['q']), sides, ' '.join(sides), [], f"오늘의 논쟁 — {R(db['q'])}", R(db['q'])))
    for key, lab in (('signals', '신호'), ('noise', '소음'), ('ifthen', '조건판')):
        for it in B.get(key) or []:
            if isinstance(it, dict):
                head = R(it.get('what') or it.get('if') or it.get('cond') or '')
                t = ' '.join(R(v) for v in it.values() if isinstance(v, str))
            else:
                head = t = R(it)
            out.append(('brief', head, [], t, [], f"{lab} — {head[:60]}", t))
    return out


def run(hub, site, dates):
    N = names(site)
    sd = os.path.join(site, 'data', 'senti'); os.makedirs(sd, exist_ok=True)
    prev = {os.path.basename(p)[:-5]: (load(p) if isinstance(load(p), dict) else {}).get('updated') for p in glob.glob(os.path.join(sd, '*.json'))}
    changed = set()
    for d in dates:
        ed = load(os.path.join(hub, 'core', 'brief', 'editions', f'{d}.json'))
        if not ed or ed.get('rehearsal') or ed.get('sample'):
            continue
        no = ed.get('no')
        per_day = {}
        for ord_, (kind, head, facts, body, cards, lab, line) in enumerate(sections(ed)):
            for t, nm in N.items():
                ok, mine = relevant((kind, head, facts, body, cards), nm)
                if not ok or per_day.get(t, 0) >= MAX_PER_DAY:
                    continue
                per_day[t] = per_day.get(t, 0) + 1
                p = os.path.join(sd, f'{t}.json')
                doc = load(p) or {'t': t, 'ko': nm['ko'], 'digest': None, 'log': []}
                before = [{k: v for k, v in x.items() if k != '_run'} for x in doc['log'] if x['date'] == d and x.get('_run') != RUN]
                doc['log'] = [x for x in doc['log'] if x['date'] != d or x.get('_run') == RUN]   # 그날 판 기록은 이번 판정으로 새로(수정판·규칙 바뀜 반영)
                e = {'date': d, 'no': no, 'ord': ord_, 'from': lab, 'line': line, 'facts': mine, 'cards': cards[:6], 'link': f'/brief/#{d}', '_run': RUN}
                doc['log'].append(e)
                doc.setdefault('_before', {}).setdefault(d, before)
                doc['log'].sort(key=lambda x: (x['date'], -x.get('ord', 99)), reverse=True)
                doc['updated'] = dt.datetime.now(KST).isoformat(timespec='minutes')
                doc['src'] = '석스 브리프(조사 없음 — 브리프 글을 그대로 쌓음, 그 칸의 주인공일 때만)'
                json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                changed.add(t)
        # 이번 판에서 더는 주인공이 아닌 기업의 그날 옛 기록은 지운다(규칙이 좁아졌을 때)
        for p in glob.glob(os.path.join(sd, '*.json')):
            t = os.path.basename(p)[:-5]
            if t.startswith('_') or t == 'index' or t in per_day:
                continue
            doc = load(p) or {}
            keep = [x for x in doc.get('log', []) if x['date'] != d]
            if len(keep) != len(doc.get('log', [])):
                doc['log'] = keep
                if keep:
                    json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                else:
                    os.remove(p)
                changed.add(t)
    idx = {}
    for p in sorted(glob.glob(os.path.join(sd, '*.json'))):
        t = os.path.basename(p)[:-5]
        if t.startswith('_') or t == 'index':
            continue
        doc = load(p) or {}
        bf = doc.pop('_before', None)
        for x in doc.get('log', []):
            x.pop('_run', None)
        if bf is not None:
            same = all(sorted([x for x in doc['log'] if x['date'] == d0], key=lambda z: z.get('ord', 0)) ==
                       sorted(v, key=lambda z: z.get('ord', 0)) for d0, v in bf.items())
            if same and prev.get(t) is not None:
                doc['updated'] = prev[t]
                changed.discard(t)
        if doc.get('log'):
            json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            idx[t] = {'n': len(doc['log']), 'last': doc['log'][0]['date'], 'digest': bool(doc.get('digest'))}
    old_idx = load(os.path.join(sd, 'index.json'), {}) or {}
    stamp = dt.datetime.now(KST).isoformat(timespec='minutes') if (changed or old_idx.get('tickers') != idx) else old_idx.get('updated')
    json.dump({'updated': stamp, 'tickers': idx}, open(os.path.join(sd, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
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
