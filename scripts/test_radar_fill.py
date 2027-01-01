"""레이더의 새 분기를 표로 옮기는 셈 시험(토큰 0, 바깥 자료 안 봄): python scripts/test_radar_fill.py"""
import copy
import refresh_fund as F

ENDS = ['2025-02-27', '2025-05-29', '2025-08-28', '2025-11-27', '2026-02-26', '2026-05-28', '2026-09-03']
REV = [8.053, 9.301, 11.315, 13.643, 23.86, 41.456, 54.229]
EPS = [1.41, 1.68, 2.83, 4.6, 12.07, 24.67, 32.93]
rep = {'meta': {'money': '$'}, 'splits': [], 'quarters': [{'end': e, 'rev': r, 'eps': p, 'yoy': 379.3} for e, r, p in zip(ENDS, REV, EPS)]}
card = {'status': 'reported', 'fq': 'FY2027Q1', 'period_end': '2026-12-03',
        'numbers': {'revenue': 63613.0, 'rev_yoy': 366.3, 'eps_gaap': 41.19, 'src': 'SEC XBRL'}}
row = {'ctry': 'USA', 'sq': 379.27, 'sales': 133188.0, 'sg': 256.33, 'eps': 74.21, 'egt': 884.73}


def go(r=None, c=None, p=None):
    return F.radar_fill({**row, **(r or {})}, {**card, **(c or {})}, p or rep)


got, why = go()
assert why is None and got['sq'] == 366.3 and got['sales'] == 183158.0 and got['eps'] == 110.86, got
assert go(got)[0] == {'sq': 366.3}, '두 번 돌려도 그대로'
assert set(go({'sales': 99999.0, 'eps': 50.0})[0]) == {'sq'}, '표의 기준이 다르면 12개월 값은 두기'
assert go({'ctry': 'Japan'}) == ({}, None)
assert go(c={'status': 'upcoming'}) == ({}, None)
assert go(c={'numbers': {**card['numbers'], 'src': 'TOP100 표'}}) == ({}, None)
bad = copy.deepcopy(rep)
bad['quarters'].append({'end': '2026-12-03', 'rev': 63.613, 'eps': 41.19, 'yoy': 300.0})
assert go(p=bad)[0] == {} and go(p=bad)[1], '보고서와 레이더가 다르면 쓰지 않기'
split = {**rep, 'splits': [['2026-10-01', 10]]}
assert 'eps' not in go(p=split)[0] and go(p=split)[0]['sales'] == 183158.0
gap = {**rep, 'quarters': rep['quarters'][:-1]}
assert set(go(p=gap)[0]) == {'sq'}, '빠진 분기가 있으면 더하지 않기'
print('통과')
