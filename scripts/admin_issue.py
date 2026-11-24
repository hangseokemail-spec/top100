# 관리자 명령 처리. 워크플로가 이슈 작성자가 저장소 주인인지 먼저 확인한 뒤에만 부른다.
import os, re, json
from common import *
title = os.environ.get('ISSUE_TITLE', '').strip(); body = os.environ.get('ISSUE_BODY', '') or ''
m = re.match(r'^\[TOP100\]\s+(ADD|REMOVE|KEEP|REPORT|SETPASS)(?:\s+([A-Za-z0-9.\-]+))?\s*$', title)
msg = '알 수 없는 명령이다. 제목 형식: [TOP100] ADD 티커'
if m:
    cmd, t = m.group(1), (m.group(2) or '').upper()
    if cmd == 'SETPASS':
        mm = re.search(r'\b([0-9a-f]{32}):([0-9a-f]{64}):(\d{5,7})\b', body)
        if mm:
            wr('admin.json', {'salt': mm.group(1), 'hash': mm.group(2), 'it': int(mm.group(3)), 'at': now_iso()})
            msg = '관리자 비밀번호(해시)를 바꿨다. 1~2분 뒤 새 비밀번호로 들어갈 수 있다.'
        else: msg = '본문에서 해시 값을 찾지 못했다. 화면의 관리자 창에서 다시 만들어 제출한다.'
    elif not TICK.match(t): msg = '티커 형식이 맞지 않는다.'
    else:
        cus = rd('custom.json', {}) or {}
        if cmd == 'ADD':
            uni = site_json('universe.json'); K = uni['keys']; row = next((dict(zip(K, r)) for r in uni['rows'] if r[0] == t), None)
            if not row: msg = f'{t}: 미국 상장 시가총액 3억 달러 이상 목록에 없다.'
            else:
                prev = cus.get(t, {})
                cus[t] = dict(row, t=t, exch='', addedAt=prev.get('addedAt') or now_iso(), lastClick=now_iso())
                wr('custom.json', cus)
                h = download([t], period='6y', interval='1d').get(t)
                if h:
                    wr(f'hist/{t}.json', {'bars': h[-800:], 'fetched': now_iso(), 'src': 'Yahoo Finance'})
                    b = rd('bases.json', {}) or {}; b[t] = bases_of(h); wr('bases.json', b)
                msg = f'{t}를 목록에 추가했다. 30일 동안 KEEP 없이 두면 목록에서 빠진다(기록은 남는다). 시세는 다음 자동 갱신 때 들어온다.'
        elif cmd in ('REMOVE', 'KEEP'):
            if t not in cus: msg = f'{t}는 추가한 기업 목록에 없다.'
            else:
                cus[t]['lastClick'] = '2000-01-01T00:00:00Z' if cmd == 'REMOVE' else now_iso()
                if cmd == 'REMOVE': cus[t]['removedAt'] = now_iso()
                wr('custom.json', cus); msg = f'{t}: ' + ('목록에서 뺐다.' if cmd == 'REMOVE' else '30일 더 목록에 둔다.')
        elif cmd == 'REPORT':
            req = rd('requests.json', []) or []
            req.append({'t': t, 'reason': 'report', 'at': now_iso(), 'issue': os.environ.get('ISSUE_NUMBER')})
            wr('requests.json', req[-200:])
            msg = f'{t} 상세 분석 요청을 남겼다. Claude에게 "요청된 분석 만들어줘"라고 하면 처리한다.'
open(os.environ.get('MSG_FILE', 'msg.txt'), 'w').write(msg)
print(msg)
