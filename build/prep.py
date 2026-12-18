import json, math, re, collections
from rapidfuzz import fuzz
LAT0 = 15.2275
def dist(a, b):  # metres
    return math.hypot((a[1]-b[1])*math.cos(math.radians(LAT0))*111320, (a[0]-b[0])*110574)
STOP = r'coffee|cafe|café|caffe|คาเฟ่|คาเฟ|กาแฟ|ร้าน|shop|house|bar|and|&|ubon|ubonratchathani|อุบลราชธานี|อุบลฯ|อุบล|ratchathani|the|โรงคั่ว|roasters?|roastery|bakery|เบเกอรี่|specialty|สาขา|branch'
def norm(s):
    s = (s or '').lower(); s = re.sub(r'\(.*?\)', ' ', s); s = re.sub(STOP, ' ', s); s = re.sub(r'[^0-9a-z\u0e00-\u0e7f]+', ' ', s)
    return ' '.join(s.split())
def names_of(r):
    out = {r.get('name') or ''}
    nm = r.get('names') or {}
    if isinstance(nm, dict):
        for v in (nm.get('common') or {}).values() if isinstance(nm.get('common'), dict) else []: out.add(v)
    for part in re.split(r'\s[·/|]\s', r.get('name') or ''): out.add(part)
    return [n for n in out if n]
def sim(a, b):
    best = 0
    for x in names_of(a):
        for y in names_of(b):
            nx, ny = norm(x), norm(y)
            if not nx or not ny: continue
            best = max(best, fuzz.token_set_ratio(nx, ny) if min(len(nx), len(ny)) > 3 else (100 if nx == ny else 0))
    return best
for i in range(1, 6):
    pk = json.load(open(f'agents/pack_{i}.json'))
    ov = pk['overture_candidates']
    # coordinates shared by several different places = generic pins (city centre etc.)
    cc = collections.Counter((round(p['lat'], 5), round(p['lon'], 5)) for p in ov)
    for p in ov: p['shared_point'] = cc[(round(p['lat'], 5), round(p['lon'], 5))] >= 3
    # duplicate Overture records of one business: same normalized name within 300 m
    groups = []
    for p in sorted(ov, key=lambda p: -p['confidence']):
        g = next((g for g in groups if dist((g[0]['lat'], g[0]['lon']), (p['lat'], p['lon'])) < 300 and sim(g[0], p) >= 92), None)
        (g.append(p) if g else groups.append([p]))
    cands = []
    for g in groups:
        lead = dict(g[0]); lead['duplicate_overture_ids'] = [q['overture_id'] for q in g[1:]]; cands.append(lead)
    # pre-match existing records
    for r in pk['existing']:
        ms = []
        for c in cands:
            s = sim(r, c)
            if s < 80: continue
            d = None
            try: d = round(dist((float(r['lat']), float(r['lon'])), (c['lat'], c['lon'])))
            except (TypeError, ValueError, KeyError): pass
            if d is not None and d > 2500: continue
            ms.append({'overture_id': c['overture_id'], 'name': c['name'], 'score': s, 'dist_m_from_current_pin': d, 'confidence': c['confidence'], 'lat': c['lat'], 'lon': c['lon'], 'shared_point': c['shared_point']})
        r['overture_matches'] = sorted(ms, key=lambda m: (-m['score'], m['dist_m_from_current_pin'] or 0))[:4]
    matched = {m['overture_id'] for r in pk['existing'] for m in r['overture_matches']}
    pk['overture_candidates'] = sorted(cands, key=lambda c: -c['confidence'])
    pk['new_candidates_not_in_db'] = [c['overture_id'] for c in pk['overture_candidates'] if c['overture_id'] not in matched]
    json.dump(pk, open(f'agents/pack_{i}.json', 'w'), ensure_ascii=False, indent=1)
    print(i, 'overture raw', len(ov), 'after dedupe', len(cands), 'existing', len(pk['existing']), 'existing w/ match', sum(1 for r in pk['existing'] if r['overture_matches']),
          'new not in db', len(pk['new_candidates_not_in_db']), 'new conf>=.8', sum(1 for c in cands if c['overture_id'] in set(pk['new_candidates_not_in_db']) and c['confidence'] >= .8))
