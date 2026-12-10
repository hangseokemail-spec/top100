#!/usr/bin/env python3
"""공식 자료만 보이기(index.html OFFICIAL_ONLY)의 금지 낱말 거르개 — 화면과 같은 낱말표로, 남은 칸에서 빠지는 문장을 뽑아 본다.
쓰기: python3 scripts/official_filter.py [티커 …] [--md]   (자료는 바꾸지 않는다. 화면이 보여 줄 때만 뺀다)"""
import json, os, re, sys

OFF_RE = re.compile(r'목표가|컨센서스|애널리스트|증권사|월가|시장\s?예상|시장\s?전망치|시장의?\s?기대|예상치|기대치|투자\s?의견|(?<![사주])(?<!한 )주가|시가총액|시총|밸류에이션|P/E|PER\b|PBR|52주|이동\s?평균|평균선|RSI|과열|매수\s?의견|매도\s?의견|LSEG|FactSet|팩트셋|Visible Alpha')
SKIP = {'bars', 'fx', 'pe_band', 'quarters', 'annual', 'peers', 'peer_median', 'rel', 'splits', 'tax', 'meta', 'brand', 'rv',
        'sources', 'consensus', 'comp', 'val', 'senti', 'tone', 'calendar', 'events'}
SPLIT = re.compile(r'(?<=[.!?。])\s+')


def walk(v, path, out):
    if isinstance(v, str):
        if OFF_RE.search(v):
            for x in SPLIT.split(v):
                if OFF_RE.search(x):
                    out.append((path, x.strip()))
    elif isinstance(v, list):
        if v and isinstance(v[0], str) and OFF_RE.search(v[0]) and len(v) <= 4:
            out.append((path, '[줄 통째] ' + ' | '.join(str(y) for y in v if isinstance(y, (str, int, float)))))
            return
        for i, x in enumerate(v):
            walk(x, f'{path}[{i}]', out)
    elif isinstance(v, dict):
        for k, x in v.items():
            walk(x, f'{path}.{k}' if path else k, out)


def main():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    md = '--md' in sys.argv
    reps = json.load(open(os.path.join(here, 'reports.json')))
    tick = args or sorted(reps.keys() if isinstance(reps, dict) else [r['t'] for r in reps])
    total = 0
    for t in tick:
        f = os.path.join(here, f'{t}.json')
        if not os.path.isfile(f):
            continue
        D = json.load(open(f))
        out = []
        for k, v in D.items():
            if k not in SKIP:
                walk(v, k, out)
        if out:
            print(f'\n### {t} ({len(out)})' if md else f'== {t} {len(out)}')
            for p, x in out:
                print(f'- `{p}` {x}' if md else f'  {p}: {x}')
        total += len(out)
    print(f'\n합계 {total}문장/줄')


if __name__ == '__main__':
    main()
