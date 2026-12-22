"""TOP100 ↔ 실적 레이더 잇기 — 레이더 공개판에서 기업별 최신 실적 카드 요점을 data/radar_link.json으로(토큰 0).

석스님 2026-12-08 "실적 레이더의 어닝콜과 연동되면 좋겠는데" · 13:34 "기업들 실적 레이더에서 최신 정보들 받아서 채우고".
O-top100-자동갱신 1단계 3번 — 레이더가 어닝콜을 한 번 읽으면 TOP100은 그 결과만 받는다(같은 조사를 두 번 하지 않음).

읽는 것: 허브 radar/index.html 안의 공개 자료(const R = {...}) — 판정·숫자·가이던스 방향·달라진 말 개수·체인 자리.
         (비공개 카드 원문·녹취는 읽지 않는다. 공개판 숫자만.)
쓰는 것: data/radar_link.json {"asof","built","n","companies":{티커:{...}}}  — 화면 기업 머리 '실적 레이더' 칸이 읽는다.
         --narr <top100-work narr 폴더>를 주면 narr/{T}_edited.json의 meta.fq와 레이더 분기가 다른 기업 목록(diff)만 찍는다(고치지 않음 —
         말 칸 고쳐 쓰기는 API batch 단계 몫, 전략실이 MU 시험 뒤 켬).

  python radar_link.py --hub <허브> [--site ..] [--narr ../../top100-work/narr]
"""
import argparse
import datetime as dt
import json
import os
import re

KST = dt.timezone(dt.timedelta(hours=9))


NOT_PERF = re.compile(r'비용|설비투자|지출|capex|대손|출점|자사주|관세|장비 시장|자금 조달|세율', re.I)


def load_R(hub):
    html = open(os.path.join(hub, 'radar', 'index.html'), encoding='utf-8').read()
    m = re.search(r'const R\s*=\s*', html)
    if not m:
        raise SystemExit('레이더 화면에서 자료(const R)를 못 찾음')
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(html[m.end():])
    return obj


def load_pages(hub):
    """허브 radar/v3/pages.json(새 틀 회사 쪽 목록, 12/17) — 없으면 빈 것"""
    try:
        return json.load(open(os.path.join(hub, 'radar', 'v3', 'pages.json'), encoding='utf-8')).get('pages') or {}
    except Exception:
        return {}


def norm_fq(s):
    """'FY26 4분기(…)'·'2026년 3분기(…)'·'FY2026Q4' → 'FY2026Q4'"""
    s = str(s)
    m = re.search(r'FY\s*(\d{2,4})\s*Q(\d)', s) or re.search(r'(?:FY\s*)?(\d{2,4})\s*(?:년|회계연도)?\s*(\d)\s*분기', s)
    if not m:
        return s.replace(' ', '')
    y = m.group(1)
    return f'FY{("20" + y) if len(y) == 2 else y}Q{m.group(2)}'


def pick(c, pages=None):
    v = c.get('verdict') or {}
    n = c.get('numbers') or {}
    rx = c.get('reaction') or {}
    g = [x for x in (c.get('guide') or []) if x.get('vs_prev') in ('올림', '내림', '유지', '처음')]
    gd = {k: sum(1 for x in g if x['vs_prev'] == k) for k in ('올림', '내림', '유지')}
    # 실적(매출·이익·현금흐름) 전망만 따로 센다 — 설비투자·비용을 올린 것은 '전망을 올렸다'로 읽히면 안 된다(12/22 메타·JP모건·테슬라)
    perf = [x for x in g if not NOT_PERF.search(str(x.get('item') or ''))]
    gd['실적올림'], gd['실적내림'] = (sum(1 for x in perf if x['vs_prev'] == k) for k in ('올림', '내림'))
    cost = [str(x.get('item')) for x in g if x not in perf and x['vs_prev'] in ('올림', '내림')]
    if cost and not (gd['실적올림'] or gd['실적내림']):
        gd['그밖항목'] = re.sub(r'^(20\d\d년 )?(FY\d{4} )?((연간|\d분기) )?', '', cost[0]).strip()
    ch = c.get('changed') or []
    return {
        'status': c.get('status'), 'period': c.get('period'), 'fq': c.get('fq'), 'end': c.get('period_end'), 'call': c.get('call_date'),
        'next': c.get('next_date'), 'chain': c.get('chain'), 'node': c.get('node'),
        'verdict': {'tag': v.get('tag'), 'label': v.get('label'), 'line': v.get('line'), **({'guide_src': v['guide_src']} if v.get('guide_src') else {})},
        'num': {k: n.get(k) for k in ('revenue', 'rev_yoy', 'rev_yoy_prev', 'gm', 'gm_chg_bp', 'op_margin', 'eps', 'capex_yoy', 'rpo_yoy', 'guide_dir') if n.get(k) is not None},
        'guide': gd, 'changed_n': len(ch), 'changed_kinds': sorted({x.get('kind') for x in ch if x.get('kind')}),
        'warn_n': len(c.get('warnings') or []),
        'reaction': {k: rx.get(k) for k in ('d1', 'd1_excess', 'd5', 'read') if rx.get(k) is not None},
        # 12/19 전략실 요청 — 새 틀(/radar/v3/c/<티커>.html) 어닝콜 탭 #p5로 바로. 새 틀 목록에 없는 티커만 옛 링크(옛 화면이 새 틀로 넘김)
        'link': ((pages or {}).get(c.get('ticker')) or {}).get('url', '').strip() and (pages[c.get('ticker')]['url'] + '#p5') or f"/radar/#{c.get('ticker')}",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', required=True)
    ap.add_argument('--site', default='..')
    ap.add_argument('--narr')
    a = ap.parse_args()
    R = load_R(a.hub)
    tl = json.load(open(os.path.join(a.site, 'data', 'top100.json'), encoding='utf-8'))
    tops = {r['t'] for r in tl['rows']}
    pages = load_pages(a.hub)
    comp = {}
    for t, c in (R.get('companies') or {}).items():
        key = t if t in tops else (t.replace('.', '-') if t.replace('.', '-') in tops else None)
        if key and c.get('status') == 'reported':
            comp[key] = pick(dict(c, ticker=c.get('ticker') or t), pages)
    out = {'asof': R.get('asof'), 'built': dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M+09:00'),
           'from': '허브 radar/index.html 공개판(실적 레이더)', 'n': len(comp), 'companies': dict(sorted(comp.items()))}
    copy_period(a.hub, a.site)
    p = os.path.join(a.site, 'data', 'radar_link.json')
    old = None
    try:
        old = json.load(open(p, encoding='utf-8'))
    except Exception:
        pass
    if old and old.get('companies') == out['companies']:
        print(f'레이더 잇기: 바뀐 것 없음({len(comp)}곳, 레이더 {out["asof"]})')
        return
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'레이더 잇기: {len(comp)}곳 씀(레이더 {out["asof"]}) — TOP100 {len(tops)}곳 중')
    if a.narr:
        diff = []
        for t, c in comp.items():
            f = os.path.join(a.narr, f'{t}_edited.json')
            if not os.path.exists(f):
                continue
            try:
                fq = (json.load(open(f, encoding='utf-8')).get('meta') or {}).get('fq')
            except Exception:
                continue
            if fq and c.get('fq') and norm_fq(fq) != norm_fq(c['fq']):
                diff.append([t, fq, c['fq']])
        print('보고서 분기 ≠ 레이더 분기:', len(diff), diff[:20])


def copy_period(hub, site):
    """허브 core/radar/period/index.json(회사별 지금 분기 단일 원천, 석스님 12/10 결정 ①) → data/period.json. 목록 티커 옆 꼬리표가 읽는다."""
    src = os.path.join(hub, 'core', 'radar', 'period', 'index.json')
    if not os.path.isfile(src):
        return
    P = json.load(open(src, encoding='utf-8'))
    out = {'built': P.get('built'), 'src': P.get('src'), 'companies': P.get('companies') or {}}
    dst = os.path.join(site, 'data', 'period.json')
    try:
        if json.load(open(dst, encoding='utf-8')).get('companies') == out['companies']:
            return
    except Exception:
        pass
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"분기 꼬리표: {len(out['companies'])}곳 씀(data/period.json)")


if __name__ == '__main__':
    main()
