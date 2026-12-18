"""Build map zones: real OSM borders (districts, Nai Mueang and Warin subdistricts) + an Old Town polygon,
the rest split around landmark seed points. Output zones.json in local map coordinates."""
import json, math
from shapely.geometry import Polygon, MultiPoint, Point, box, LineString
from shapely.ops import linemerge, polygonize, unary_union, voronoi_diagram
LAT0, LON0 = 15.2275, 104.866
KX = math.cos(math.radians(LAT0)) * 111320; KY = 110574
def P(lon, lat): return ((lon - LON0) * KX, -(lat - LAT0) * KY)
S, N, W, E = 15.1175, 15.338, 104.7725, 104.9454
CITY = box(*P(W, S)[0:1], *(0,)) if False else Polygon([P(W, S), P(E, S), P(E, N), P(W, N)])

rels = {e['id']: e for e in json.load(open('osm-zones.json'))['elements']}
def rel_poly(rid):
    e = rels[rid]
    ls = [LineString([P(p['lon'], p['lat']) for p in m['geometry']]) for m in e['members'] if m.get('role') in ('outer', '') and len(m.get('geometry') or []) > 1]
    return unary_union(list(polygonize(linemerge(ls)))).buffer(0)
mueang = rel_poly(18931767).intersection(CITY)
warin_d = rel_poly(18935632).intersection(CITY)
naimueang = rel_poly(17770581).intersection(CITY)
warin_t = rel_poly(17770580).intersection(CITY)
b = json.load(open('out/base.json'))
water = unary_union([Polygon(r, h) for r, h in b['w'] if len(r) > 2]).buffer(0)

# old town: the riverside core between Wat Supattanaram and Wat Tai, up to about Sappasit / Uparat roads
old = Polygon([P(104.8495, 15.2150), P(104.8710, 15.2150), P(104.8710, 15.2330), P(104.8495, 15.2330)]).intersection(mueang)
centre = naimueang.difference(old)
rest_m = mueang.difference(naimueang)
rest_w = warin_d.difference(warin_t)

def split(region, seeds):
    pts = MultiPoint([P(lo, la) for _, la, lo in seeds])
    cells = voronoi_diagram(pts, envelope=CITY.buffer(5000))
    out = {}
    for k, la, lo in seeds:
        p = Point(P(lo, la))
        c = next(g for g in cells.geoms if g.contains(p))
        out[k] = c.intersection(region)
    return out

# zones as locals name them (Old Town / Chayangkun-ring road / Chaeng Sanit-Thap Thai / Warin town / UBU)
zones = {'old': naimueang}
zones.update(split(mueang.difference(naimueang), [('chayangkun', 15.268, 104.846), ('khamyai', 15.300, 104.852), ('chaeng', 15.275, 104.795), ('thapthai', 15.232, 104.812),
                            ('airport', 15.250, 104.882), ('east', 15.222, 104.925), ('north', 15.330, 104.880), ('northwest', 15.320, 104.760)]))
zones.update(split(warin_d.difference(warin_t), [('warintown', 15.185, 104.868), ('ubu', 15.130, 104.905), ('westwarin', 15.185, 104.805), ('south', 15.130, 104.835)]))
zones['chayangkun'] = unary_union([zones.pop('chayangkun'), zones.pop('khamyai')]).buffer(0)
zones['chaeng'] = unary_union([zones.pop('chaeng'), zones.pop('thapthai')]).buffer(0)
zones['warin'] = unary_union([warin_t, zones.pop('warintown')]).buffer(0)
out_k = ['east', 'north', 'northwest', 'westwarin', 'south']
zones['outskirts'] = unary_union([zones.pop(k) for k in out_k]).buffer(0)
COL = {'outskirts': '#b9ad94', 'warin': '#d9534f', 'ubu': '#2fa58f', 'chayangkun': '#8e6fd1', 'airport': '#4f8fcf', 'chaeng': '#d36fb0', 'old': '#e8963a', 'centre': '#d9534f', 'chayangkun': '#8e6fd1', 'airport': '#4f8fcf', 'chaeng': '#d36fb0', 'central': '#d36fb0', 'khudua': '#2fa58f',
       'east': '#c9a227', 'north': '#7fae3e', 'warin': '#e0663a', 'saensuk': '#5aa9c9', 'ubu': '#3f7fd6', 'westwarin': '#9aaa3c'}
def polys(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    return [p for x in getattr(g, 'geoms', []) for p in polys(x)]
R1 = lambda v: round(v, 1)
out = []
cafes = json.load(open('cafes_v4.json'))
# ---- make the zones one clean partition: no overlaps, no slivers, no gaps ----
from shapely import coverage_simplify
keys = list(zones)
used = None; part = {}
for k in keys:
    g = zones[k].buffer(0)
    if used is not None: g = g.difference(used)
    part[k] = g; used = g if used is None else used.union(g)
# small holes inside the whole area (gaps between borders) go to the zone they touch most
whole = unary_union(list(part.values()))
gaps = []
for p in polys(whole):
    gaps += [Polygon(i) for i in p.interiors if Polygon(i).area < 3e6]
gaps += [g for g in polys(unary_union([p.buffer(30) for p in polys(whole)]).buffer(-30).difference(whole)) if g.area < 3e6]
def owner(piece, exclude=None):
    best, bl = None, -1
    for k, g in part.items():
        if k == exclude: continue
        l = piece.buffer(1).intersection(g).area
        if l > bl: best, bl = k, l
    return best
for gp in gaps:
    k = owner(gp); part[k] = part[k].union(gp).buffer(0)
# tiny stray bits of a zone join the neighbour they touch most
for k in keys:
    ps = polys(part[k])
    if len(ps) < 2: continue
    big = max(ps, key=lambda p: p.area)
    for p in ps:
        if p is big or p.area > 2e5: continue
        o = owner(p, exclude=k); part[k] = part[k].difference(p.buffer(0.5)).buffer(0); part[o] = part[o].union(p.buffer(0.5)).buffer(0)
# simplify all zones together so shared borders stay shared
order = [k for k in keys if not part[k].is_empty]
simp = coverage_simplify([part[k] for k in order], 15)
part = dict(zip(order, simp))
for k, g in part.items():
    ps = [p for p in polys(g) if p.area > 20000]
    if not ps: continue
    main = max(ps, key=lambda p: p.area)
    lab = main.difference(water).buffer(-150).representative_point() if not main.difference(water).buffer(-150).is_empty else main.representative_point()
    n = sum(1 for c in cafes if g.contains(Point(c['p'])))
    out.append({'k': k, 'color': COL[k], 'rings': [[[R1(x), R1(y)] for x, y in list(p.exterior.coords)[:-1]] for p in ps],
                'holes': [[[[R1(x), R1(y)] for x, y in list(i.coords)[:-1]] for i in p.interiors] for p in ps],
                'label': [R1(lab.x), R1(lab.y)], 'area_km2': round(g.area / 1e6, 1), 'cafes': n})
zones = part
# check: every café is inside one zone
allz = unary_union([z.buffer(0) for z in zones.values()])
miss = [c['n'] for c in cafes if not allz.contains(Point(c['p']))]
json.dump(out, open('zones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for z in out: print(z['k'], z['area_km2'], 'km2', z['cafes'], 'cafés', len(z['rings']), 'parts')
print('cafés outside every zone:', miss)

# ---- clear area for the cloud layer: around every café, smoothed into soft blobs ----
from shapely.geometry import mapping
pts = [Point(c['p']) for c in cafes]
reveal = CITY.buffer(0)  # the whole map area is clear; grey only outside it
rv = polys(reveal)
json.dump([[[R1(x), R1(y)] for x, y in list(p.exterior.coords)[:-1]] for p in rv], open('reveal.json', 'w'), separators=(',', ':'))
print('clear area', round(reveal.area / 1e6, 1), 'km2 in', len(rv), 'parts')
# zone labels go where that zone's cafés are, so no label sits under a cloud
zl = json.load(open('zones.json'))
for z in zl:
    zg = zones[z['k']].buffer(0)
    inside = [c['p'] for c in cafes if zg.contains(Point(c['p']))]
    if inside:
        from shapely.ops import polylabel
        cx = sum(p[0] for p in inside) / len(inside); cy = sum(p[1] for p in inside) / len(inside)
        core = zg.intersection(reveal).intersection(Point(cx, cy).buffer(2500)).difference(water).buffer(-200)
        core = max(polys(core), key=lambda p: p.area) if not core.is_empty else None
        q = polylabel(core, 20) if core is not None else Point(inside[0])
        if z['k'] == 'chaeng':  # keep it clear of the Old Town label and out from under the side panel
            from shapely.ops import nearest_points
            want = Point(-4300, -2700); q = want if zg.contains(want) else nearest_points(zg.buffer(-150), want)[0]
        z['label'] = [R1(q.x), R1(q.y)]
json.dump(zl, open('zones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
