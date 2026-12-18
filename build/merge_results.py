"""Merge the five zone agents' results into the master café database and the map café list.
Writes: cafe_db_v2.json / .csv, cafes_v4.json (map), agents/merge_report.json."""
import json, math, re, csv, glob, collections, datetime
from rapidfuzz import fuzz

CITY = '..'
S, N, W, E = 15.1175, 15.338, 104.7725, 104.9454
LAT0, LON0 = 15.2275, 104.866
KX = math.cos(math.radians(LAT0)) * 111320; KY = 110574
P = lambda lon, lat: [round((lon - LON0) * KX, 1), round(-(lat - LAT0) * KY, 1)]
ALLOWED = {'ODbL', 'CDLA-Permissive-2.0', 'CC0-1.0', 'Apache-2.0'}
db = json.load(open(f'{CITY}/cafe_db.json'))
old_map = json.load(open(f'{CITY}/cafes_v3.json'))
# every Overture point the agents could legitimately use (from their packs)
OV = {}
for f in glob.glob(f'{CITY}/agents/pack_*.json'):
    for c in json.load(open(f))['overture_candidates']:
        OV[c['overture_id']] = c
        for d in c.get('duplicate_overture_ids', []): OV.setdefault(d, c)
osm_ll = set()
for r in db:
    if str(r.get('coord_source', '')).startswith('OpenStreetMap'):
        try: osm_ll.add((round(float(r['lat']), 5), round(float(r['lon']), 5)))
        except (TypeError, ValueError): pass
for e in json.load(open(f'{CITY}/osm-allnames.json'))['elements']:
    la = e.get('lat') or e.get('center', {}).get('lat'); lo = e.get('lon') or e.get('center', {}).get('lon')
    if la: osm_ll.add((round(la, 5), round(lo, 5)))

results = []
for f in sorted(glob.glob(f'{CITY}/agents/result_*.json')):
    zone = int(re.search(r'result_(\d)', f).group(1))
    try: rs = json.load(open(f))
    except Exception as ex: print('BAD FILE', f, ex); continue
    for r in rs: r['_zone'] = zone; results.append(r)

rejects = []
NOTCAFE = re.compile(r'NOT MAINLY A CAF|LIKELY NOT A CAF|not a caf[eé]\b|EXCLUDE|out of scope|\bnot cafés?\b', re.I)
HOLD = {'4cb21edd-710a-4b74-b1d1-eb8b2ed62205': 'two allowed sources put this address 1.6 km apart'}
for r in results:
    if r.get('exclude_reason') or r.get('out_of_scope') or NOTCAFE.search(r.get('notes') or ''):
        r['_notcafe'] = r.get('exclude_reason') or (r.get('notes') or 'out of scope')[:120]
# a point used by 3+ different businesses is a generic pin
pc = collections.Counter((round(float(r['coord']['lat']), 5), round(float(r['coord']['lon']), 5)) for r in results if r.get('coord') and r['coord'].get('lat') is not None)
GENERIC = {k for k, v in pc.items() if v >= 3}
def coord_ok(r):
    c = r.get('coord')
    if not c: return None, 'no coordinate'
    try: lat, lon = float(c['lat']), float(c['lon'])
    except Exception: return None, 'bad numbers'
    if not (S <= lat <= N and W <= lon <= E): return None, 'outside map bounds'
    if c.get('license') not in ALLOWED: return None, f"licence not allowed: {c.get('license')}"
    if c.get('accuracy') == 'street': return None, 'street-level only'
    if (round(lat, 5), round(lon, 5)) in GENERIC: return None, 'point shared by 3+ businesses'
    if c.get('source_id') in HOLD: return None, 'held: ' + HOLD[c['source_id']]
    src = (c.get('source') or '') + ' ' + (c.get('source_id') or '')
    if 'Overture' in src:
        o = OV.get(c.get('source_id'))
        if not o: return None, 'Overture id not in packs'
        if abs(o['lat'] - lat) > 2e-5 or abs(o['lon'] - lon) > 2e-5: return None, 'coordinate differs from the Overture record'
        if o.get('shared_point'): return None, 'generic shared point'
        if (o.get('confidence') or 0) < .5: return None, 'Overture confidence < 0.5'
        lic = {s['license'] for s in o['sources']}
        if not lic & ALLOWED: return None, 'Overture source licence not allowed'
        return {'lat': lat, 'lon': lon, 'source': f"Overture Maps Places 2026-12-16.0 ({', '.join(sorted({s['dataset'] for s in o['sources']}))})",
                'source_id': c['source_id'], 'license': ', '.join(sorted(lic & ALLOWED)), 'confidence': o.get('confidence'), 'accuracy': c.get('accuracy') or 'poi',
                'date_checked': c.get('date_checked') or '2026-12-18', 'check': c.get('check', '')}, ''
    if 'OpenStreetMap' in src:
        if (round(lat, 5), round(lon, 5)) not in osm_ll: return None, 'OSM coordinate not found in OSM data'
        return {'lat': lat, 'lon': lon, 'source': 'OpenStreetMap', 'source_id': c.get('source_id', ''), 'license': 'ODbL', 'confidence': c.get('confidence'),
                'accuracy': c.get('accuracy') or 'poi', 'date_checked': c.get('date_checked') or '2026-12-18', 'check': c.get('check', '')}, ''
    return None, f"source not allowed: {src.strip()}"

# ---- group results that describe the same business (keys + also_keys), then fold in db records ----
parent = {}
def find(k):
    while parent.setdefault(k, k) != k: k = parent[k]
    return k
def union(a, b): parent[find(a)] = find(b)
for r in results:
    ks = [r['key']] + list(r.get('also_keys') or [])
    if r.get('duplicate_of'): ks.append(r['duplicate_of'])
    for k in ks: union(ks[0], k)
groups = collections.defaultdict(list)
for r in results: groups[find(r['key'])].append(r)

RANK = {'VERIFIED_ACTIVE': 6, 'NEEDS_LOCATION': 5, 'CLOSED': 4, 'UNCERTAIN': 3, 'OUTSIDE_AREA': 2, 'DUPLICATE': 1}
def norm(s): return re.sub(r'[^0-9a-z\u0e00-\u0e7f]', '', (s or '').lower())
out, used_db = [], set()
dupes = 0
for g in groups.values():
    main = max(g, key=lambda r: (RANK.get(r.get('status'), 0), bool(r.get('coord'))))
    dupes += len(g) - 1
    dbids = sorted({int(k[3:]) for r in g for k in [r['key']] + list(r.get('also_keys') or []) if str(k).startswith('db:')})
    used_db.update(dbids)
    base = db[dbids[0]] if dbids else {}
    status = main.get('status')
    if any(r.get('status') == 'CLOSED' for r in g) and status != 'VERIFIED_ACTIVE': status = 'CLOSED'
    coord, why = None, ''
    for r in sorted(g, key=lambda r: -RANK.get(r.get('status'), 0)):
        coord, why = coord_ok(r)
        if coord: break
    if not coord and why not in ('no coordinate',): rejects.append({'name': main.get('name_en') or main.get('name_th'), 'reason': why})
    flagged = 'REPLACE' in str(base.get('flag', ''))
    old_pin = None
    if base and base.get('list') == 'mapped':
        try: old_pin = (float(base['lat']), float(base['lon']))
        except Exception: pass
    # existing un-flagged OSM pins keep their OSM position when the agent gave none
    if not coord and base.get('list') == 'mapped' and not flagged and str(base.get('coord_source', '')).startswith('OpenStreetMap'):
        coord = {'lat': old_pin[0], 'lon': old_pin[1], 'source': 'OpenStreetMap', 'source_id': base['coord_source'].replace('OpenStreetMap ', '').replace(' (ODbL)', ''),
                 'license': 'ODbL', 'confidence': None, 'accuracy': 'poi', 'date_checked': '2026-12-18', 'check': 'kept existing OSM position'}
    if status == 'VERIFIED_ACTIVE' and not coord: status = 'NEEDS_LOCATION'
    if status == 'NEEDS_LOCATION' and coord: status = 'VERIFIED_ACTIVE'
    notcafe = next((r['_notcafe'] for r in g if r.get('_notcafe')), None)
    if notcafe and status != 'CLOSED': status = 'NOT_CAFE'
    on_map = bool(coord) and (status == 'VERIFIED_ACTIVE' or (status == 'UNCERTAIN' and base.get('list') == 'mapped'))
    kind = main.get('kind') or base.get('kind') or 'independent'
    name_en, name_th = (main.get('name_en') or '').strip(), (main.get('name_th') or '').strip()
    out.append({'name': name_th + (' · ' + name_en if name_en and norm(name_en) != norm(name_th) else '') if name_th else (name_en or base.get('name', '')),
                'name_th': name_th, 'name_en': name_en, 'kind': kind, 'brand': main.get('brand'), 'status': status, 'on_map': on_map,
                'address': main.get('address') or base.get('address', ''), 'zone_agent': main['_zone'],
                'lat': coord['lat'] if coord else None, 'lon': coord['lon'] if coord else None,
                'coord_source': coord['source'] if coord else '', 'coord_source_id': coord['source_id'] if coord else '', 'coord_license': coord['license'] if coord else '',
                'coord_accuracy': coord['accuracy'] if coord else '', 'coord_confidence': coord['confidence'] if coord else None,
                'coord_checked': coord['date_checked'] if coord else '', 'coord_check': coord['check'] if coord else '',
                'was_flagged': flagged, 'flag_replaced': flagged and bool(coord), 'moved_m': round(math.hypot((coord['lon']-old_pin[1])*KX, (coord['lat']-old_pin[0])*KY)) if coord and old_pin else None,
                'evidence': main.get('evidence') or [], 'keys': sorted({k for r in g for k in [r['key']] + list(r.get('also_keys') or [])}),
                'db_ids': dbids, 'prev_list': base.get('list', 'new'), 'notes': ' | '.join(r.get('notes', '') for r in g if r.get('notes'))})

# db records the agents did not return: carry over unchanged (flagged pins come off the map)
for i, b in enumerate(db):
    if i in used_db: continue
    flagged = 'REPLACE' in str(b.get('flag', ''))
    on_map = b.get('list') == 'mapped' and not flagged
    st = {'mapped': 'UNCERTAIN', 'verified_unplaced': 'NEEDS_LOCATION', 'closed': 'CLOSED'}.get(b.get('list'), 'UNCERTAIN')
    out.append({'name': b['name'], 'name_th': '', 'name_en': '', 'kind': b.get('kind', 'independent'), 'brand': None, 'status': st if not on_map else 'UNCERTAIN',
                'on_map': on_map, 'address': b.get('address', ''), 'zone_agent': None, 'lat': b.get('lat') if on_map else None, 'lon': b.get('lon') if on_map else None,
                'coord_source': b.get('coord_source', '') if on_map else '', 'coord_source_id': '', 'coord_license': 'ODbL' if on_map else '', 'coord_accuracy': 'poi' if on_map else '',
                'coord_confidence': None, 'coord_checked': '', 'coord_check': 'not re-checked by agents', 'was_flagged': flagged, 'flag_replaced': False, 'moved_m': None,
                'evidence': [b.get('evidence', '')] if b.get('evidence') else [], 'keys': [f'db:{i}'], 'db_ids': [i], 'prev_list': b.get('list'), 'notes': 'not returned by agents'})

# ---- cross-agent duplicates: a no-pin record whose name matches a pinned one is the same business ----
def nn(r): return norm(re.sub(r'\(.*?\)', ' ', (r['name_en'] or r['name'] or '')))
pinned = [r for r in out if r['on_map']]
for r in out:
    if r['on_map'] or r['status'] in ('CLOSED', 'NOT_CAFE', 'DUPLICATE') or len(nn(r)) < 5: continue
    hit = next((p for p in pinned if fuzz.ratio(nn(p), nn(r)) >= 92 or (r['address'] and p['address'] and fuzz.token_set_ratio(nn(p), nn(r)) >= 95 and fuzz.partial_ratio(r['address'][:25], p['address']) >= 80)), None)
    if hit: r['status'] = 'DUPLICATE'; r['notes'] += ' | same business as pinned record ' + hit['name']; dupes += 1
# chain branches with a bare brand name get their branch address from Overture
GENERIC_NAMES = re.compile(r'^(คาเฟ่ อเมซอน|café amazon|cafe amazon|amazon|กาแฟพันธุ์ไทย|punthai|อินทนิล|inthanin)( · (café amazon|cafe amazon|punthai coffee|inthanin))?$', re.I)
for r in out:
    if not r['on_map'] or not GENERIC_NAMES.match(r['name'].strip()): continue
    o = OV.get(r['coord_source_id']) or {}
    a = ((o.get('addresses') or [{}])[0] or {}).get('freeform') or r['address'] or ''
    a = re.sub(r'\s(อ\.|อำเภอ|จ\.|จังหวัด|Amphoe).*$', '', a).strip(' ,')[:42]
    if a: r['name'] = r['name'] + ' (' + a + ')'
# ---- safety: no two map pins for one business (same name within 60 m) ----
mp = [r for r in out if r['on_map']]
for a in mp:
    for b in mp:
        if a is b or not a['on_map'] or not b['on_map']: continue
        d = math.hypot((a['lon']-b['lon'])*KX, (a['lat']-b['lat'])*KY)
        if d < 60 and fuzz.token_set_ratio(norm(a['name']), norm(b['name'])) > 85:
            b['on_map'] = False; b['status'] = 'DUPLICATE'; b['notes'] += ' | merged into ' + a['name']; dupes += 1

json.dump(out, open(f'{CITY}/cafe_db_v2.json', 'w'), ensure_ascii=False, indent=1)
cols = ['name', 'name_th', 'name_en', 'kind', 'brand', 'status', 'on_map', 'address', 'lat', 'lon', 'coord_source', 'coord_source_id', 'coord_license', 'coord_accuracy',
        'coord_confidence', 'coord_checked', 'coord_check', 'was_flagged', 'flag_replaced', 'moved_m', 'evidence', 'notes']
with open(f'{CITY}/cafe_db_v2.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, cols, extrasaction='ignore'); w.writeheader()
    for r in out: w.writerow({**r, 'evidence': ' ; '.join(f"{e.get('url','')} ({e.get('date','')})" if isinstance(e, dict) else str(e) for e in r['evidence'])})

# ---- map list ----
cafes = []
for r in sorted([r for r in out if r['on_map']], key=lambda r: r['name'].lower()):
    c = {'n': r['name'], 'en': '', 'k': 'cafe', 'p': P(r['lon'], r['lat']), 'll': [r['lat'], r['lon']], 'h': '', 'src': r['coord_source'] + (' ' + r['coord_source_id'] if r['coord_source_id'] else '')}
    if r['kind'] == 'chain': c['ch'] = 1
    cafes.append(c)
json.dump(cafes, open(f'{CITY}/cafes_v4.json', 'w'), ensure_ascii=False)

cnt = collections.Counter(r['status'] for r in out)
rep = {'existing_mapped_before': len(old_map), 'total_mapped_now': len(cafes),
       'kept_from_before': sum(1 for r in out if r['on_map'] and r['prev_list'] == 'mapped'),
       'newly_added': sum(1 for r in out if r['on_map'] and r['prev_list'] != 'mapped'),
       'removed_from_map': sum(1 for r in out if not r['on_map'] and r['prev_list'] == 'mapped'),
       'flagged_total': sum(1 for r in out if r['was_flagged']), 'flagged_replaced': sum(1 for r in out if r['flag_replaced']),
       'verified_awaiting_coords': cnt['NEEDS_LOCATION'], 'uncertain': cnt['UNCERTAIN'], 'closed': cnt['CLOSED'], 'duplicates_removed': dupes,
       'outside_area': cnt['OUTSIDE_AREA'], 'chains_on_map': sum(1 for c in cafes if c.get('ch')), 'status_counts': cnt,
       'coord_rejects': collections.Counter(x['reason'] for x in rejects),
       'overture_leads_not_examined': len({c['overture_id'] for c in OV.values()} - {k[3:] for r in out for k in r['keys'] if k.startswith('ov:')}),
       'not_cafe_excluded': cnt['NOT_CAFE'], 'removed_names': [r['name'] + ' [' + r['status'] + ']' for r in out if not r['on_map'] and r['prev_list'] == 'mapped']}
json.dump(rep, open(f'{CITY}/agents/merge_report.json', 'w'), ensure_ascii=False, indent=1, default=str)
print(json.dumps(rep, ensure_ascii=False, indent=1, default=str))
