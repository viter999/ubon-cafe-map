import json, sys, re
T = open('template.html').read()
S = open('scene.js').read().rstrip()
assert S.endswith('</script>'); S = S[:-len('</script>')]
a = T.index('<script>window.DATA=/*DATA*/;</script>')
b = T.index('// ---------- sprites ----------')
T = T[:a] + S + T[b:]

def rep(old, new, count=1):
    global T
    assert T.count(old) == count, (old[:80], T.count(old))
    T = T.replace(old, new)

# labels: built from the city base data, shown by distance
a = T.index("const AREAS = [")
b = T.index("// group pins that sit close together")
T = T[:a] + r'''const build = () => {
  const big = D.lab.filter(l => (l[0]==='tm' && l[3] > 5000) || (l[0]==='g' && l[3] > 9000)).sort((a,b) => b[3]-a[3]).slice(0,160);
  big.filter(([,name]) => !window.LANDMARKS.some(([t]) => t.includes(name))).forEach(([k,name,[x,z],area]) => { const s = pill(name, '#3a2618', k==='tm' ? '#e0a21b' : '#5aa54a'); s.position.set(x, 18, z); s.userData.far = area > 40000 ? 2600 : 1500; scene.add(s); labels.push(s); });
  [['แม่น้ำมูล · Mun River',-60,430]].forEach(([t,x,z]) => { const s = pill(t, '#1e6fa8', '#2f8fd0'); s.position.set(x, 4, z); s.userData.far = 99999; scene.add(s); labels.push(s); });
  ZONES.filter(q => q.k !== 'outskirts').forEach(q => { const s = new THREE.Sprite(new THREE.SpriteMaterial({depthWrite:false, depthTest:false, transparent:true, sizeAttenuation:false}));
    s.center.set(.5,.5); s.renderOrder = 57; s.position.set(q.label[0], 40, q.label[1]); s.userData.zone = 1; s.userData.q = q; s.userData.n = -1; s.userData.fog = underCloud(q.label[0], q.label[1]); scene.add(s); labels.push(s); zoneSprites.push(s); });
  window.LANDMARKS.forEach(([t,x,z]) => {
    const s = pill(t, '#3a2618'); s.position.set(x, 26, z); s.renderOrder = 55; s.userData.lm = 1; s.userData.fog = underCloud(x, z); scene.add(s); labels.push(s); lmSprites.push(s);
    const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = c.height = 128; g.shadowColor = '#3a261855'; g.shadowBlur = 8; g.shadowOffsetY = 3;
    g.fillStyle = '#fffdf8'; g.beginPath(); g.arc(64, 62, 46, 0, 7); g.fill(); g.shadowColor = 'transparent'; g.lineWidth = 5; g.strokeStyle = '#e0a21b'; g.stroke();
    g.font = '52px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText([...t][0] === '\u{1F3DB}' ? '🏛️' : t.split(' ')[0], 64, 66);
    const ic = new THREE.Sprite(new THREE.SpriteMaterial({map:tex(c), depthWrite:false, depthTest:false, transparent:true, sizeAttenuation:false}));
    ic.userData.w = 80; ic.userData.h = 80; ic.position.set(x, 26, z); ic.renderOrder = 56; ic.userData.lmi = 1; ic.userData.fog = s.userData.fog; scene.add(ic); labels.push(ic); lmSprites.push(ic);
  });
  D.lab.filter(l => l[0]==='pl').forEach(([,name,[x,z],rank]) => { const s = pill(name, '#5c3820'); s.position.set(x, 30, z); s.userData.place = rank; scene.add(s); labels.push(s); });
  D.lab.filter(l => l[0]==='r').forEach(([,name,[x,z]]) => {
    const c = document.createElement('canvas'), g = c.getContext('2d'), f = '600 22px Sarabun, sans-serif'; g.font = f;
    const w = Math.ceil(g.measureText(name).width)+16; c.width = w*2; c.height = 64; g.scale(2,2); g.font=f; g.textBaseline='middle'; g.lineWidth=6; g.strokeStyle='#fff'; g.lineJoin='round'; g.strokeText(name,8,16); g.fillStyle='#8a7a64'; g.fillText(name,8,16);
    const s = new THREE.Sprite(new THREE.SpriteMaterial({map:tex(c), depthWrite:false, transparent:true, sizeAttenuation:false})); s.userData.w = w; s.userData.h = 32; s.userData.road = 1; s.renderOrder = 45; s.position.set(x,3,z); scene.add(s); labels.push(s);
  });
  D.cafes.forEach(c => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({map:PIN, depthWrite:false, depthTest:false, transparent:true, sizeAttenuation:false}));
    s.center.set(.5,0); s.position.set(c.p[0],1,c.p[1]); s.renderOrder = 8; s.userData.cafe = c; scene.add(s); pins.push(s);
  });
  sizeSprites(); render();
};
const zonePill = (q, n) => {
  const c = document.createElement('canvas'), g = c.getContext('2d'), f1 = '600 28px Mitr, Sarabun, sans-serif', f2 = '600 24px Mitr, Sarabun, sans-serif';
  const cnt = n + ' คาเฟ่'; g.font = f1; const w1 = g.measureText((innerWidth <= 720 ? q.name_th : zoneName(q))).width; g.font = f2; const wc = g.measureText(cnt).width;
  const w = Math.ceil(w1 + wc) + 74, h = 52; c.width = w*2; c.height = (h+8)*2; g.scale(2,2);
  g.shadowColor = '#3a261833'; g.shadowBlur = 6; g.shadowOffsetY = 2; g.fillStyle = '#fffdf8'; g.beginPath(); g.roundRect(3,3,w-6,h-6,(h-6)/2); g.fill(); g.shadowColor = 'transparent';
  g.fillStyle = q.color; g.beginPath(); g.arc(24, h/2, 8, 0, 7); g.fill();
  g.fillStyle = '#3a2618'; g.font = f1; g.textBaseline = 'middle'; g.fillText((innerWidth <= 720 ? q.name_th : zoneName(q)), 40, h/2+1);
  g.fillStyle = '#7b4a2a'; g.beginPath(); g.roundRect(46 + w1, 10, wc + 18, h-20, (h-20)/2); g.fill();
  g.fillStyle = '#fff'; g.font = f2; g.fillText(cnt, 55 + w1, h/2+1);
  return tex(c);
};
const zoneSprites = [];
const updateZoneLabels = list => {
  zoneSprites.forEach(s => { const q = s.userData.q, n = list.filter(c => c.ak === q.k).length; if (s.userData.n === n) return;
    s.userData.n = n; const old = s.material.map; s.material.map = zonePill(q, n); s.material.needsUpdate = true; old && old.dispose();
    const im = s.material.map.image; s.userData.w = im.width/2*1.25; s.userData.h = im.height/2*1.25; s.userData.empty = n === 0; });
  sizeSprites(); render();
};
const ZOOMED_OUT = 3500; let curDist = 0;
const underCloud = (x, z) => !window.REVEAL.some(r => inRing(x, z, r));
D.cafes.forEach(c => c.fog = underCloud(c.p[0], c.p[1]));
const showLabels = dist => {
  const t = controls.target;
  labels.forEach(s => {
    const u = s.userData, d = Math.hypot(s.position.x - t.x, s.position.z - t.z);
    if (u.zone) s.visible = showZones && dist > ZOOMED_OUT && !u.empty && !u.fog && (areaF === 'all' || u.q.k !== areaF);
    else if (u.road) s.visible = dist < 900 && d < 1400;
    else if (u.place) s.visible = !showZones && dist > 1600 && (u.place === 1 || dist < 7000) && d < dist*2.2;
    else if (u.place) s.visible = dist > 1600 && (u.place === 1 || dist < 7000) && d < dist*2.2;
    else if (u.lm) s.visible = dist > 1500 && dist <= 6000 && !u.fog && d < Math.max(2500, dist*2.5);
    else if (u.lmi) s.visible = dist > 6000 && !u.fog;
    else s.visible = dist < u.far && d < Math.max(1200, dist*1.6);
  });
  // landmark pills give way to zone labels and to each other
  const boxes = []; const rect = (s, k) => { v3.copy(s.position).project(camera); const x = (v3.x+1)/2*innerWidth, y = (1-v3.y)/2*innerHeight, w = (s.userData.w||120)*k*.25 + 4, h = (s.userData.h||30)*k*.25 + 2; return [x-w, y-h, x+w, y+h]; };
  const hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
  zoneSprites.forEach(s => { if (s.visible) boxes.push(rect(s, 1.25)); });
  let nh = 0; lmSprites.forEach(s => { if (!s.visible) return; const r = rect(s, s.userData.lmi ? .55 : 1); if (boxes.some(b => hit(r, b))) { s.visible = false; nh++; } else boxes.push(r); }); window.__lmHidden = nh;
};
const lmSprites = []; window.__lm = lmSprites;
''' + T[b:]

rep("// ---------- render loop (only while something moves) ----------", "// ---------- render loop (only while something moves) ----------\nwindow.__t = {camera, controls, go:(x,z,d) => goTo(new THREE.Vector3(x-d*.25,d*.75,z+d*.6), new THREE.Vector3(x,0,z))};")
rep(".filters{display:flex;gap:6px;padding:0 14px 8px;overflow-x:auto;scrollbar-width:none}", ".filters{display:flex;gap:6px;padding:0 14px 8px;overflow-x:auto;scrollbar-width:none}#areaF{flex-wrap:wrap;overflow:visible;row-gap:6px}")
rep("  pins.forEach(s => s.userData.ok = vis.has(s.userData.cafe.id));", "  { const _a = areaF; areaF = 'all'; const onMap = new Set(shown().map(c => c.id)); areaF = _a; pins.forEach(s => s.userData.ok = onMap.has(s.userData.cafe.id) || vis.has(s.userData.cafe.id)); }")
rep("  $('empty').style.display = list.length ? 'none' : 'block';", "  $('empty').style.display = list.length ? 'none' : 'block'; if (!list.length) { const _h = hideChains; hideChains = false; const n = shown().length; hideChains = _h; $('empty').textContent = _h && n ? 'โซนนี้มีแต่ร้านเชน (' + n + ') · Only chain cafés here: tap Show chains' : 'ไม่พบคาเฟ่ · No cafés found'; }")
rep("café spots: OpenStreetMap, Google Maps</div>", "café spots: OpenStreetMap, Overture Maps (CDLA-Permissive-2.0)</div>")

# chain cafés: hidden unless the "Chains" chip is on
rep("areaF = 'all', typeF = 'all';", "areaF = 'all', typeF = 'all', hideChains = false;")
rep("(areaF==='all' || c.ak===areaF) && (typeF==='all' || c.type===typeF));", "(areaF==='all' || c.ak===areaF) && (typeF==='all' || c.type===typeF) && (!hideChains || !c.ch));")
rep("chipRow($('areaF'), AREAS_F.filter(([k]) => k==='all' || used.has(k)), () => areaF, v => areaF = v);",
"""chipRow($('areaF'), AREAS_F.filter(([k]) => k==='all' || used.has(k)), () => areaF, v => { areaF = v; const q = ZONES.find(z => z.k === v);
  if (q) { const v2 = fitView(q.rings[0].filter((_,i) => i % 2 === 0)); goTo(v2.pos, v2.target); } else if (v === 'all') { frameCity(false); goTo(START.pos.clone(), START.target.clone()); } });
{ const b = document.createElement('button'); b.className = 'fc chain'; b.id = 'fChain'; b.setAttribute('aria-pressed','false'); b.textContent = 'ซ่อนร้านเชน · Hide chains';
  b.onclick = () => { hideChains = !hideChains; b.classList.toggle('on', hideChains); b.setAttribute('aria-pressed', hideChains); b.textContent = hideChains ? 'แสดงร้านเชน · Show chains' : 'ซ่อนร้านเชน · Hide chains'; renderList(); render(); }; $('areaF').after(b); }""")
rep("#toast{", "#fChain{justify-self:start;align-self:flex-start;width:auto;margin:0 0 8px 16px;font-size:12px;padding:5px 12px}#fChain.on{background:var(--brown);color:#fff;border-color:var(--brown)} #toast{")
rep("$('pnote').textContent = c.h ? 'เวลาเปิด · Hours: ' + c.h : '';", "$('pnote').textContent = (c.h ? 'เวลาเปิด · Hours: ' + c.h + ' · ' : '') + (c.ch ? 'ร้านเชน ข้อมูลจาก OpenStreetMap ยังไม่ได้ตรวจทีละสาขา · Chain branch from OpenStreetMap, not checked one by one' : '') + (c.uv ? 'ตำแหน่งร้านยังรอยืนยัน อาจคลาดเคลื่อน · Location still being verified, may be off' : '');")
# ---- city-wide first view: fit all cafés into the open part of the screen ----
rep("const START = {pos:new THREE.Vector3(-470,640,820), target:new THREE.Vector3(-330,0,110)};",
"const OLD = {pos:new THREE.Vector3(-470,640,820), target:new THREE.Vector3(-330,0,110)};\nconst START = {pos:OLD.pos.clone(), target:OLD.target.clone()};")
rep('<button id="locate" aria-label="Reset view"><svg viewBox="0 0 24 24"><path d="M3 11 21 3l-8 18-2-8z" fill="#3a2618"/></svg></button>',
'<button id="locate" class="rv" aria-label="Reset view: show the whole city" title="Reset View"><svg viewBox="0 0 24 24"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" fill="none" stroke="#3a2618" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg><span><i class="th">ทั้งเมือง · </i>Reset View</span></button>')
rep(".ctrls svg{width:22px;height:22px}", ".ctrls svg{width:22px;height:22px}\n.ctrls{align-items:flex-end}#zoneB{font:600 14px Mitr,sans-serif;color:#fff;background:#7b4a2a}#zoneB.off{background:var(--card);color:#3a2618}.ctrls button.rv{width:auto;border-radius:25px;padding:0 16px 0 14px;display:flex;gap:8px;align-items:center;font:600 14px Mitr,sans-serif;color:#3a2618}\n@media (max-width:720px){.ctrls button.rv{padding:0 12px}.ctrls button.rv span{font-size:12px}.ctrls .rv .th{display:none}}.ctrls .rv i{font-style:normal}")
rep("const goTo = (pos, target) =>", r"""// the part of the map not covered by the top bar, list, buttons or phone sheet
const viewRect = () => {
  const s = stage.getBoundingClientRect(), W = s.width, H = s.height; let l = 16, t = 16, r = W - 16, b = H - 30;
  const tp = document.querySelector('.top').getBoundingClientRect(); t = Math.max(t, tp.bottom - s.top + 14);
  const ct = $('zin').getBoundingClientRect(); if (!mobile()) r = Math.min(r, ct.left - s.left - 12);
  const sd = $('side').getBoundingClientRect();
  if (mobile()) b = Math.min(b, sd.top - s.top - 12);
  else if (!document.body.classList.contains('folded') && sd.width) l = Math.max(l, sd.right - s.left + 16);
  t += 50; // room for the pin heads above each café point
  return {l, t, r, b};
};
// camera that shows every café in that open area, from a gentle 3D angle
const fitView = pts => {
  const R = viewRect(), cam = camera.clone(), dir = new THREE.Vector3(-.12, .82, .56).normalize(), T = new THREE.Vector3(), W = stage.clientWidth, H = stage.clientHeight;
  pts.forEach(([x,z]) => { T.x += x/pts.length; T.z += z/pts.length; });
  const rc = new THREE.Raycaster(), gp = new THREE.Plane(new THREE.Vector3(0,1,0), 0), hit = new THREE.Vector3();
  const place = d => { cam.position.copy(T).addScaledVector(dir, d); cam.lookAt(T); cam.updateMatrixWorld(); };
  const boxOf = () => { let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9; for (const [x,z] of pts) { v3.set(x,0,z).project(cam); const px=(v3.x+1)/2*W, py=(1-v3.y)/2*H; x0=Math.min(x0,px); x1=Math.max(x1,px); y0=Math.min(y0,py); y1=Math.max(y1,py); } return {x0,y0,x1,y1}; };
  const ground = (px,py) => { rc.setFromCamera(new THREE.Vector2(px/W*2-1, 1-py/H*2), cam); return rc.ray.intersectPlane(gp, hit) ? hit.clone() : T.clone(); };
  let d = 3000;
  for (let it = 0; it < 4; it++) {
    let lo = 300, hi = 32000;
    for (let k = 0; k < 30; k++) { d = (lo+hi)/2; place(d); const b = boxOf(); if (b.x1-b.x0 <= (R.r-R.l)*.94 && b.y1-b.y0 <= (R.b-R.t)*.94) hi = d; else lo = d; }
    d = hi; place(d); const b = boxOf();
    T.add(ground((b.x0+b.x1)/2, (b.y0+b.y1)/2).sub(ground((R.l+R.r)/2, (R.t+R.b)/2)));
  }
  place(d); return {pos: cam.position.clone(), target: T.clone()};
};
let userMoved = false; controls.addEventListener('start', () => userMoved = true);
const frameCity = (jump) => {
  const v = fitView(D.cafes.filter(c => (!hideChains || !c.ch) && !(showZones && c.fog)).map(c => c.p));
  START.pos.copy(v.pos); START.target.copy(v.target);
  if (jump) { camera.position.copy(v.pos); controls.target.copy(v.target); controls.update(); render(); }
};
const goTo = (pos, target) =>""")
rep("$('locate').onclick = () => { $('pclose').onclick(); goTo(START.pos.clone(), START.target.clone()); };",
"$('locate').onclick = () => { $('pclose').onclick(); frameCity(false); goTo(START.pos.clone(), START.target.clone()); };")
rep("$('hCafe').onclick = () => { setMode('all'); goTo(START.pos.clone(), START.target.clone()); };",
"$('hCafe').onclick = () => { setMode('all'); goTo(OLD.pos.clone(), OLD.target.clone()); };")
rep("$('hCafe').onclick = () => { setMode('all'); goTo(OLD.pos.clone(), OLD.target.clone()); };", """$('zoneB').onclick = () => { showZones = !showZones; $('zoneB').setAttribute('aria-pressed', showZones); $('zoneB').classList.toggle('off', !showZones); render(); };
$('hCafe').onclick = () => { setMode('all'); goTo(OLD.pos.clone(), OLD.target.clone()); };
const flyZone = v => { const q = ZONES.find(z => z.k === v); if (q) { const v2 = fitView(q.rings[0].filter((_,i) => i % 2 === 0)); goTo(v2.pos, v2.target); } else if (v === 'all') { frameCity(false); goTo(START.pos.clone(), START.target.clone()); } };
$('areaF').addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (b) setTimeout(() => flyZone(areaF), 0); });""")
rep("const resize = () => {", "const resize = () => { if (B && !userMoved && !fly) setTimeout(() => frameCity(true), 0);")
rep('<button id="dim" aria-label="Switch 2D or 3D">2D</button>', '<button id="dim" aria-label="Switch 2D or 3D">2D</button>\n  <button id="zoneB" aria-label="Show or hide zones" aria-pressed="true" title="โซน · Zones">โซน</button>')
rep("""  pins.forEach(s => { s.visible = false; if (!s.userData.ok) return; v3.copy(s.position).project(camera);""", """  const bubbles = showZones && curDist > ZOOMED_OUT && areaF === 'all';
  pins.forEach(s => { s.visible = false; if (!s.userData.ok) return; if (bubbles && (s.userData.cafe.ak !== 'outskirts' || s.userData.cafe.fog) && !(sel && s.userData.cafe.id === sel.id)) return; v3.copy(s.position).project(camera);""")
rep("const renderList = () => {\n  const list = shown(), vis = new Set(list.map(c => c.id));", "const renderList = () => {\n  const list = shown(), vis = new Set(list.map(c => c.id)); { const _a = areaF; areaF = 'all'; updateZoneLabels(shown()); areaF = _a; } { const q = ZONES.find(z => z.k === areaF); $('zoneTag').textContent = q && q.tag_th ? q.tag_th + ' · ' + q.tag_en : ''; $('zoneTag').style.display = q && q.tag_th ? 'block' : 'none'; }")
rep('<div id="list"></div>', '<p id="zoneTag"></p>\n  <div id="list"></div>')
rep("#toast{", "#zoneTag{display:none;margin:0 16px 8px;padding:8px 12px;border-radius:12px;background:#f6ecdc;color:#5c3820;font:600 13px Sarabun,sans-serif}\n#toast{")
# tap a zone bubble: fly to that zone
rep("  if (!best) return;\n  if (best.userData.cafe) focus(best.userData.cafe);", """  if (!best) { const zs = zoneSprites.find(s => { if (!s.visible) return false; v3.copy(s.position).project(camera); const x=(v3.x+1)/2*r.width, y=(1-v3.y)/2*r.height; return Math.abs(x-(e.clientX-r.left)) < s.userData.w*.25 && Math.abs(y-(e.clientY-r.top)) < s.userData.h*.25; });
    if (zs) { areaF = zs.userData.q.k; renderList(); document.querySelectorAll('#areaF .fc').forEach(b => b.classList.toggle('on', b.dataset.k === areaF)); flyZone(areaF); } return; }
  if (best.userData.cafe) focus(best.userData.cafe);""")
rep("s.userData.w = w; s.userData.h = h+8; s.center.set(.5,0); s.renderOrder = 6; return s;", "s.userData.w = w; s.userData.h = h+8; s.center.set(.5,0); s.renderOrder = 50; return s;")
rep("s.center.set(.5,0); s.position.set(c.p[0],1,c.p[1]); s.renderOrder = 8;", "s.center.set(.5,0); s.position.set(c.p[0],1,c.p[1]); s.renderOrder = 58;")
rep("c.center.set(.5,.2); c.renderOrder = 9;", "c.center.set(.5,.2); c.renderOrder = 59;")
# near me: anywhere inside the city map
rep("if (Math.abs(x) > 4000 || Math.abs(z) > 4000)", "if (!B || x < B.bb[0] || x > B.bb[2] || z < B.bb[1] || z > B.bb[3])")
rep("if (len < 60 || len > 1500) return;", "if (len < 60 || len > 32000) return;")

# render loop
a = T.index("  // keep the view over the mapped area")
b = T.index("  sun.position.copy(controls.target)")
T = T[:a] + '''  // keep the view over the city: the map can't be dragged away
  const t = controls.target;
  if (B) { const [x0,z0,x1,z1] = B.bb, cx = Math.min(x1, Math.max(x0, t.x)), cz = Math.min(z1, Math.max(z0, t.z));
    if (cx !== t.x || cz !== t.z) { camera.position.x += cx - t.x; camera.position.z += cz - t.z; t.x = cx; t.z = cz; t.y = 0; need = true; } }
  const now = performance.now(); if (need && now - lastTileCheck > 250) { lastTileCheck = now; updateTiles(); }
  if (!need) return; need = false;
  const dist = camera.position.distanceTo(controls.target);
  camera.near = Math.max(2, dist/80); camera.far = dist*5 + 6000; camera.updateProjectionMatrix();
  scene.fog.near = Math.max(1900, dist*1.6); scene.fog.far = Math.max(4200, dist*4.5);
  const sh = Math.min(2600, Math.max(750, dist*.9)), sc = sun.shadow.camera;
  if (sc.right !== sh) { sc.left = sc.bottom = -sh; sc.right = sc.top = sh; sc.updateProjectionMatrix(); }
  sun.castShadow = dist < 3200;
  curDist = dist; showLabels(dist); farG.visible = dist > 3500;
  window.__props && window.__props(dist); window.__candle && window.__candle(dist);
  { const sp = $('dim') && $('dim').querySelectorAll('span'); if (sp && sp.length) { const v = controls.getPolarAngle() < .15 ? 2 : 3; sp.forEach(s => s.classList.toggle('on', +s.dataset.v === v)); } }
  { const zf = Math.min(1, Math.max(0, (dist-1100)/2400)); zoneG.visible = showZones && zf > 0; zoneMats.forEach(([m,o]) => m.opacity = o*zf);
    if (cloudMesh) { cloudMesh.visible = showZones; cloudMesh.material.uniforms.fade.value = Math.min(1, .55 + dist/4000); } }
  cluster();
''' + T[b:]

# startup: load the city base first, with progress
rep("(document.fonts?.load('600 26px Mitr') ?? Promise.resolve()).catch(()=>{}).then(() => { build(); renderList(); });",
'''const ld = $('load'), size = /*BASESIZE*/0;
Promise.all([(document.fonts?.load('600 26px Mitr') ?? Promise.resolve()).catch(()=>{}),
  fetchJSON('base.json', got => { ld.querySelector('b').textContent = size ? Math.min(99, Math.round(got/size*100)) + '%' : Math.round(got/1e6*10)/10 + ' MB'; })])
  .then(([,b]) => { B = b; buildBase(); build(); renderList(); ld.remove(); frameCity(true); updateTiles(); render(); })
  .catch(e => { ld.querySelector('b').textContent = ''; ld.querySelector('span').textContent = 'โหลดแผนที่ไม่ได้ · The map could not load. Please refresh.'; console.error(e); });''')

rep('<div id="toast" role="status"></div>', '<div id="toast" role="status"></div>\n<div id="load" role="status"><span>กำลังโหลดแผนที่ทั้งเมือง · Loading the city map</span> <b>0%</b></div>')
rep('#toast{', '#load{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:5;background:#fffdf8;color:var(--brown);padding:14px 20px;border-radius:14px;box-shadow:var(--shadow);font:600 15px Mitr,Sarabun,sans-serif;text-align:center;max-width:86vw}\n#toast{')
rep('A cheerful 3D café finder map of a riverside old town,', 'A cheerful 3D café finder map of a whole riverside city,')

# ---- café categories: label in the list + optional filter chips ----
rep("D.cafes.forEach(c => c.fog = underCloud(c.p[0], c.p[1]));", "D.cafes.forEach(c => { c.fog = underCloud(c.p[0], c.p[1]); c.type = c.cat || (c.ch ? 'chain' : 'cafe'); });\nconst CATS = {cafe:['☕','คาเฟ่','Café'], bakery:['🥐','เบเกอรี่ & กาแฟ','Bakery & Coffee'], restaurant:['🍽️','คาเฟ่ & ร้านอาหาร','Café & Restaurant'], nightlife:['🍸','คอฟฟี่บาร์ & ไนท์ไลฟ์','Coffee Bar & Nightlife'], chain:['🏪','ร้านเชน','Coffee Chain']};\nconst catLab = c => { const k = CATS[c.type] || CATS.cafe; return k[0] + ' ' + k[2]; };")
rep("renderList(); render(); }; $('areaF').after(b); }", """renderList(); render(); }; $('areaF').after(b);
}""")
rep("#areaF{flex-wrap:wrap;overflow:visible;row-gap:6px}", "#areaF,#typeF{flex-wrap:wrap;overflow:visible;row-gap:6px}#typeF{padding-top:2px}")
# ---- 2D: looking straight down, buildings and props go flat so nothing leans like a fish-eye ----
rep("window.__props && window.__props(dist); window.__candle && window.__candle(dist);", "window.__props && window.__props(dist); window.__candle && window.__candle(dist);\n  { const f = Math.min(1, Math.max(.04, (controls.getPolarAngle() - .06) / .3)); scene.children.forEach(o => { if (o.userData.tile || o === propsG || o === candleG) { if (o.userData.tile) o.scale.y = f; else o.children.forEach(ch => ch.scale.y = ch.scale.x * f); } }); }")

# ---- 2D/3D: a small switch that shows which view is on ----
rep('<button id="dim" aria-label="Switch 2D or 3D">2D</button>', '<button id="dim" aria-label="Switch between 2D and 3D view"><span data-v="2">2D</span><span data-v="3" class="on">3D</span></button>')
rep("#zoneB.off{background:var(--card);color:#3a2618}", "#zoneB.off{background:var(--card);color:#3a2618}.ctrls button#dim{flex-direction:column;gap:0;height:64px;padding:4px 0;border-radius:25px;display:flex;justify-content:center}#dim span{display:block;width:40px;line-height:26px;border-radius:13px;font:600 13px Mitr,sans-serif;color:#9b8670}#dim span.on{background:#7b4a2a;color:#fff}")
rep("$('dim').textContent='2D'; }", "setDim(3); }")
rep("$('dim').textContent='3D'; }", "setDim(2); }")
rep("$('dim').onclick = () => {", "const setDim = v => $('dim').querySelectorAll('span').forEach(s => s.classList.toggle('on', +s.dataset.v === v));\n$('dim').onclick = () => {")
# ---- compass: needle shows north, tap turns the map back to north-up ----
rep('<button id="dim" aria-label="Switch between 2D and 3D view">', '<button id="north" aria-label="Point the map north (ทิศเหนือ)" title="ทิศเหนือ · North"><svg viewBox="0 0 40 40" width="40" height="40"><g id="needle"><path d="M20 3 L28 21 L20 17 L12 21 Z" fill="#cf4436"/><path d="M20 37 L12 19 L20 23 L28 19 Z" fill="#b9a993"/><text x="20" y="15.5" text-anchor="middle" font-size="8.5" font-weight="700" fill="#fff" font-family="Mitr,sans-serif">N</text></g></svg></button><button id="dim" aria-label="Switch between 2D and 3D view">')
rep("#zoneB.off{background:var(--card);color:#3a2618}", "#zoneB.off{background:var(--card);color:#3a2618}#north svg{display:block}#needle{transform-origin:20px 20px}")
rep("$('dim').onclick = () => {", """$('north').onclick = () => { const t = controls.target.clone(), off = camera.position.clone().sub(t), r = Math.hypot(off.x, off.z); goTo(t.clone().add(new THREE.Vector3(0, off.y, Math.max(r, .01))), t); };
$('dim').onclick = () => {""")
rep("{ const sp = $('dim') && $('dim').querySelectorAll('span');", "{ const nd = document.getElementById('needle'); if (nd) nd.style.transform = 'rotate(' + controls.getAzimuthalAngle() + 'rad)'; }\n  { const sp = $('dim') && $('dim').querySelectorAll('span');")
rep("body.nob #bottom{display:none}", "body.nob #bottom{display:none}#bottom,#hideB{display:none!important}")
# ---- QA fixes ----
# 1. search also finds English brand names for Thai-only branch names (and the other way round)
rep("(!f || c.n.toLowerCase().includes(f))", "(!f || c.s.includes(f))")
rep("D.cafes.forEach(c => { c.fog = underCloud(c.p[0], c.p[1]);", "const ALIAS = [['อเมซอน','cafe amazon café amazon'],['amazon','อเมซอน'],['อินทนิล','inthanin'],['inthanin','อินทนิล'],['พันธุ์ไทย','punthai pun thai'],['punthai','พันธุ์ไทย'],['สตาร์บัคส์','starbucks'],['starbucks','สตาร์บัคส์'],['แบล็คแคนยอน','black canyon'],['black canyon','แบล็คแคนยอน']];\nD.cafes.forEach(c => { const lo = c.n.toLowerCase(); c.s = lo + ' ' + ALIAS.filter(([k]) => lo.includes(k)).map(([,v]) => v).join(' ') + ' ' + lo.normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); c.fog = underCloud(c.p[0], c.p[1]);")
# 5. zone labels that would be cut off at the screen edge are hidden until panned into view
rep("zoneSprites.forEach(s => { if (s.visible) boxes.push(rect(s, 1.25)); });", "zoneSprites.forEach(s => { if (!s.visible) return; const r = rect(s, 1.25), sd = document.getElementById('side'), L = (innerWidth > 720 && sd && !document.body.classList.contains('folded')) ? sd.getBoundingClientRect().right + 4 : 4; if (r[0] < L || r[2] > innerWidth - 4 || r[1] < 60 || r[3] > innerHeight - 4) { s.visible = false; return; } boxes.push(r); });")
# 6. two pins in the same building: draw the second one a few metres aside so both can be tapped (data unchanged)
rep("s.center.set(.5,0); s.position.set(c.p[0],1,c.p[1]);", "s.center.set(.5,0); { const twin = pins.filter(o => Math.hypot(o.position.x - c.p[0], o.position.z - c.p[1]) < 12).length; s.position.set(c.p[0] + twin * 14, 1, c.p[1]); }")
# ---- phone layout: controls sit just above the list, never over it; shorter filter chips ----
rep("b.textContent = 'ซ่อนร้านเชน · Hide chains';", "b.innerHTML = 'ซ่อนร้านเชน<span class=\"en\"> · Hide chains</span>';")
rep("b.textContent = hideChains ? 'แสดงร้านเชน · Show chains' : 'ซ่อนร้านเชน · Hide chains';", "b.innerHTML = hideChains ? 'แสดงร้านเชน<span class=\"en\"> · Show chains</span>' : 'ซ่อนร้านเชน<span class=\"en\"> · Hide chains</span>';")
rep("  .ctrls{top:126px;transform:none;gap:8px}.ctrls button{width:44px;height:44px}", "  .ctrls{top:auto;bottom:142px;transform:none;gap:8px;transition:opacity .2s}.ctrls button{width:44px;height:44px}.ctrls .pair{display:none!important}\n  body.sheet .ctrls{opacity:0;pointer-events:none}body.sel .ctrls{bottom:178px}\n  #side{height:min(78%,600px)!important}\n  .fc{height:30px;padding:0 10px;font-size:12.5px}.fc .en{display:none}#areaF,#typeF{row-gap:6px;gap:6px}")
cafes = json.load(open('../data/cafes.json'))
import os
T = T.replace('/*CAFES*/', json.dumps(cafes, ensure_ascii=False, separators=(',', ':')))
Z = json.load(open('../data/zones.json'))
ORD = ['old','chayangkun','chaeng','airport','warin','ubu','outskirts']; Z.sort(key=lambda z: ORD.index(z['k']) if z['k'] in ORD else 99)
NAMES = {'old':('เมืองเก่า','Old Town'),'centre':('ใจกลางเมือง','City Centre'),'chayangkun':('ชยางกูร','Chayangkun'),'airport':('สนามบิน','Airport'),'central':('เซ็นทรัล','Central Plaza'),
 'khudua':('หาดคูเดื่อ','Hat Khu Duea'),'east':('ฝั่งตะวันออก','East Ubon'),'north':('ชานเมืองเหนือ','North outskirts'),'warin':('วาริน','Warin Town'),'saensuk':('แสนสุข','Saen Suk'),'ubu':('ม.อุบล','UBU'),'westwarin':('วารินฝั่งตะวันตก','West Warin'),'outskirts':('ชานเมือง','Outskirts')}
tags = {}
try: tags = {t['key']: t for t in json.load(open('zone_tags.json'))}
except Exception as ex: print('no zone tags yet', ex)
for z in Z:
    t = tags.get(z['k'], {})
    z['name_th'] = t.get('name_th') or NAMES[z['k']][0]; z['name_en'] = t.get('name_en') or NAMES[z['k']][1]
    z['tag_th'] = t.get('tag_th', ''); z['tag_en'] = t.get('tag_en', '')
T = T.replace('window.REVEAL=/*REVEAL*/;', 'window.REVEAL=/*REVEAL*/;window.LANDMARKS=' + open('../data/landmarks.json').read() + ';')
T = T.replace('/*REVEAL*/', open('reveal.json').read())
T = T.replace('/*ZONES*/', json.dumps(Z, ensure_ascii=False, separators=(',', ':')))
T = T.replace('/*BASESIZE*/0', str(os.path.getsize(sys.argv[1] + '/base.json')))
open(sys.argv[1] + '/index.html', 'w').write(T)
print('ok', len(T))
