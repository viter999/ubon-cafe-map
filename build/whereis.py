"""Usage: python3 agents/whereis.py LAT LON  -> nearest named roads (OSM) and map zone, to check a pin against an address."""
import json, glob, math, sys, pickle, os
from shapely.geometry import LineString, Point
LAT0, LON0 = 15.2275, 104.866
KX = math.cos(math.radians(LAT0)) * 111320; KY = 110574
P = lambda lon, lat: ((lon - LON0) * KX, -(lat - LAT0) * KY)
cache = 'agents/roads.pkl'
if not os.path.exists(cache):
    roads = {}
    for f in glob.glob('src/c_*.json'):
        try: d = json.load(open(f))
        except Exception: continue
        for e in d['elements']:
            t = e.get('tags', {})
            if e.get('type') == 'way' and 'highway' in t and t.get('name') and e.get('geometry'):
                roads[e['id']] = (t['name'] + (' / ' + t['name:en'] if t.get('name:en') else ''), [P(p['lon'], p['lat']) for p in e['geometry']])
    pickle.dump(roads, open(cache, 'wb'))
roads = pickle.load(open(cache, 'rb'))
lat, lon = float(sys.argv[1]), float(sys.argv[2]); pt = Point(P(lon, lat))
best = {}
for name, pts in roads.values():
    if len(pts) < 2: continue
    d = LineString(pts).distance(pt)
    if d < best.get(name, 1e9): best[name] = d
near = sorted(best.items(), key=lambda kv: kv[1])[:5]
zs = json.load(open('zones.json'))
from shapely.geometry import Polygon
zone = next((z['k'] for z in zs if any(Polygon(r).contains(pt) for r in z['rings'])), None)
print(json.dumps({'zone': zone, 'nearest_roads_m': [[n, round(d)] for n, d in near]}, ensure_ascii=False))
