import json, math, re
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import linemerge, polygonize, unary_union
LAT0, LON0 = 15.2275, 104.866
KX = math.cos(math.radians(LAT0)) * 111320; KY = 110574
def P(lon, lat): return ((lon - LON0) * KX, -(lat - LAT0) * KY)
S, N, W, E = 15.1175, 15.338, 104.7725, 104.9454
rels = {e['id']: e for e in json.load(open('osm-zones.json'))['elements']}
def rel_poly(rid):
    e = rels[rid]
    ls = [LineString([P(p['lon'], p['lat']) for p in m['geometry']]) for m in e['members'] if m.get('role') in ('outer', '') and len(m.get('geometry') or []) > 1]
    return unary_union(list(polygonize(linemerge(ls)))).buffer(0)
mueang = rel_poly(18931767); warin = rel_poly(18935632)
Z = json.load(open('zones.json'))
ZP = {z['k']: unary_union([Polygon(r, h) for r, h in zip(z['rings'], z['holes'])]).buffer(0) for z in Z}
NAMES = {1: 'Old Town & central Muang', 2: 'North Ubon (Chayangkun road, bus terminal, north-west)', 3: 'East Ubon, Kham Yai, Pathum, airport', 4: 'South & west Muang (Chaeng Sanit, Thap Thai, Central, Chaeramae)', 5: 'Warin Chamrap (Warin town, Saen Suk, UBU, Kham Nam Saep)'}
def agent_xy(x, z):
    pt = Point(x, z)
    if warin.contains(pt) or ZP['warin'].contains(pt) or ZP['ubu'].contains(pt): return 5
    if ZP['old'].contains(pt): return 1
    if ZP['airport'].contains(pt): return 3
    if ZP['chaeng'].contains(pt): return 4
    if ZP['chayangkun'].contains(pt): return 3 if x > -600 else 2
    # outskirts in Muang
    if x > 1500: return 3
    if z < -5500: return 2 if x < -600 else 3
    return 4
def agent_area(a):
    a = a or ''
    if re.search('Warin|วาริน|UBU|ม.อุบล|Saen Suk|แสนสุข', a, re.I): return 5
    if re.search('East|Kham Yai|ขามใหญ่|Pathum|ปทุม|airport|สนามบิน', a, re.I): return 3
    if re.search('West|Chaeramae|แจระแม|Rai Noi|ไร่น้อย|Chaeng|แจ้งสนิท|Thap Thai|South', a, re.I): return 4
    if re.search('North|Chayangkun|ชยางกูร', a, re.I): return 2
    return 1
def inb(lat, lon):
    try: lat, lon = float(lat), float(lon)
    except (TypeError, ValueError): return False
    return S <= lat <= N and W <= lon <= E
# existing DB
db = json.load(open('cafe_db.json'))
packs = {i: {'agent': i, 'zone': NAMES[i], 'existing': [], 'overture_candidates': []} for i in NAMES}
for i, r in enumerate(db):
    r = dict(r, db_id=i)
    a = agent_xy(*P(float(r['lon']), float(r['lat']))) if inb(r.get('lat'), r.get('lon')) else agent_area(r.get('area', '') + ' ' + r.get('address', ''))
    packs[a]['existing'].append(r)
# Overture
ov = json.load(open('research/overture_places.json'))
kw = re.compile(r'coffee|caf[eé]|คาเฟ่|กาแฟ|espresso|roast|amazon|inthanin|อินทนิล|อเมซอน|starbucks|brew|barista|bakery|เบเกอรี่|มวลชน|punthai|พันธุ์ไทย|black canyon|doi chaang|ดอยช้าง', re.I)
n = 0
for p in ov['places']:
    bc = (p.get('basic_category') or '').strip('"'); tx = p.get('taxonomy') or ''
    nm = json.loads(p['names']) if p.get('names') else {}
    prim = (nm or {}).get('primary') or ''
    if not (bc in ('coffee_shop', 'cafe') or 'cafe' in tx or 'coffee' in tx or kw.search(prim)): continue
    if not inb(p['lat'], p['lon']): continue
    srcs = json.loads(p['sources']) if p.get('sources') else []
    rec = {'overture_id': p['id'], 'name': prim, 'names': nm, 'category': bc, 'confidence': round(p['confidence'] or 0, 3), 'operating_status': p.get('operating_status'),
           'lat': round(p['lat'], 6), 'lon': round(p['lon'], 6), 'addresses': json.loads(p['addresses']) if p.get('addresses') else None,
           'websites': json.loads(p['websites']) if p.get('websites') else None, 'socials': json.loads(p['socials']) if p.get('socials') else None,
           'phones': json.loads(p['phones']) if p.get('phones') else None, 'brand': json.loads(p['brand']) if p.get('brand') else None,
           'sources': [{'dataset': s.get('dataset'), 'license': s.get('license'), 'record_id': s.get('record_id'), 'update_time': s.get('update_time')} for s in srcs if s.get('dataset') != 'Overture']}
    packs[agent_xy(*P(p['lon'], p['lat']))]['overture_candidates'].append(rec); n += 1
for i, pk in packs.items():
    pk['overture_release'] = ov['release']
    json.dump(pk, open(f'agents/pack_{i}.json', 'w'), ensure_ascii=False, indent=1)
    print(i, NAMES[i], 'existing', len(pk['existing']), 'overture', len(pk['overture_candidates']))
print('overture cafe-like total', n)
