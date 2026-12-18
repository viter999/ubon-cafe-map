<script>window.CAFES=/*CAFES*/;window.ZONES=/*ZONES*/;window.REVEAL=/*REVEAL*/;</script>
<script type="module">
import * as THREE from 'three';
import {MapControls} from 'three/addons/controls/MapControls.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const D = {cafes: window.CAFES, lab: []};

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
const toast = (t, ms=2600) => { const e=$('toast'); e.textContent=t; e.style.display='block'; clearTimeout(toast.h); toast.h=setTimeout(()=>e.style.display='none', ms); };

// zones: coloured areas of the city; each café's area is the zone it sits in
const ZONES = window.ZONES;
const inRing = (x, z, r) => { let c = false; for (let i = 0, j = r.length-1; i < r.length; j = i++) { const [xi,zi] = r[i], [xj,zj] = r[j]; if ((zi > z) !== (zj > z) && x < (xj-xi)*(z-zi)/(zj-zi) + xi) c = !c; } return c; };
const zoneAt = (x, z) => ZONES.find(q => q.rings.some((r,i) => inRing(x,z,r) && !(q.holes[i]||[]).some(h => inRing(x,z,h))))
  || ZONES.reduce((a,q) => Math.hypot(q.label[0]-x, q.label[1]-z) < Math.hypot(a.label[0]-x, a.label[1]-z) ? q : a);
const zoneName = q => q.name_th + ' · ' + q.name_en;
const areaOf = c => zoneName(zoneAt(c.p[0], c.p[1]));
const AREAS_F = [['all','ทั้งหมด<span class="en"> · All</span>'], ...ZONES.map(q => [q.k, q.name_th + '<span class="en"> · ' + q.name_en + '</span>'])];
const areaKey = a => (ZONES.find(q => zoneName(q) === a) || {}).k;
D.cafes.forEach((c,i) => { c.id = i; c.area = areaOf(c); c.ak = areaKey(c.area); });

// ---------- scene ----------
const stage = $('stage'), canvas = $('c');
const renderer = new THREE.WebGLRenderer({canvas, antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
const SKY = new THREE.Color('#cfe9f7');
scene.background = SKY;
scene.fog = new THREE.Fog(SKY, 1900, 4200);
const camera = new THREE.PerspectiveCamera(38, 1, 2, 9000);
const START = {pos:new THREE.Vector3(-470,640,820), target:new THREE.Vector3(-330,0,110)};
camera.position.copy(START.pos);
const controls = new MapControls(camera, canvas);
controls.target.copy(START.target); controls.enableDamping = true;
controls.maxPolarAngle = 1.12; controls.minDistance = 60; controls.maxDistance = 32000;
controls.zoomSpeed = 1.4;
scene.add(new THREE.HemisphereLight('#ffffff','#d6c9ad',2.2));
const sun = new THREE.DirectionalLight('#fff4e0',2.3);
sun.castShadow = true; sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-750,right:750,top:750,bottom:-750,near:10,far:4000});
scene.add(sun, sun.target);

const toShape = (ring, holes=[]) => { const s = new THREE.Shape(ring.map(([x,y]) => new THREE.Vector2(x,-y))); holes.forEach(h => s.holes.push(new THREE.Path(h.map(([x,y]) => new THREE.Vector2(x,-y))))); return s; };
const mat = (color, k=0, top=false) => { const m = new THREE.MeshLambertMaterial({color, depthWrite:false, transparent:top}); m.userData.ro = top ? 20 + k : 1 + k; return m; };
const flat = (list, material, y, parent=scene) => {
  if (!list.length) return null;
  const shapes = list.map(([r,h]) => toShape(r, h||[]));
  const m = new THREE.Mesh(new THREE.ShapeGeometry(shapes), material);
  m.rotation.x = -Math.PI/2; m.position.y = y; m.receiveShadow = true; m.renderOrder = material.userData.ro || 1; parent.add(m); return m;
};
// flat strips for roads, rivers and rails, with round joints
const mx = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0,1,0), col = new THREE.Color();
const disc = new THREE.CircleGeometry(1,10); disc.rotateX(-Math.PI/2);
const strips = (list, add, y, material, parent=scene, joints=true) => {
  if (!list.length) return;
  const pos = [], idx = []; let n = 0; const J = [];
  for (const [w, pts] of list) { for (let i=1;i<pts.length;i++) {
    const [ax,az] = pts[i-1], [bx,bz] = pts[i], dx=bx-ax, dz=bz-az, L=Math.hypot(dx,dz)||1, hw=(w+add)/2, nx=-dz/L*hw, nz=dx/L*hw;
    pos.push(ax+nx,y,az+nz, ax-nx,y,az-nz, bx+nx,y,bz+nz, bx-nx,y,bz-nz); idx.push(n,n+2,n+1, n+1,n+2,n+3); n += 4;
  } if (joints) for (const p of pts) J.push([p,(w+add)/2]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos,3)); g.setIndex(idx); g.computeVertexNormals();
  const m = new THREE.Mesh(g, material); m.receiveShadow = true; m.renderOrder = material.userData.ro || 1; parent.add(m);
  if (J.length) { const im = new THREE.InstancedMesh(disc, material, J.length); J.forEach(([[x,z],r],i) => im.setMatrixAt(i, mx.makeScale(r,1,r).setPosition(x,y,z))); im.receiveShadow = true; im.renderOrder = material.userData.ro || 1; parent.add(im); }
};
const M = {
  edge: mat('#d3c2a2',2), road: mat('#ffffff',3), edgeBig: mat('#cdb48d',2), roadBig: mat('#fff7e6',3),
  water: mat('#5cb8ec',1), farRoad: mat('#fffaf0',4,true), rail: mat('#9b8f86',2), aero: mat('#c9c6bd',2),
  fm: mat('#d5e8b0',.5), wd: mat('#9fd082',.6), rs: mat('#e9dcc2',.4), cm: mat('#efd6c2',.5), in: mat('#e0d8cf',.5), sc: mat('#f2e2c8',.6), g: mat('#a8d98a',.8), tm: mat('#f6e4b5',.9), ar: mat('#e1e0d2',.5)
};

// ---------- base map: the whole city, always shown ----------
let B = null; const zoneG = new THREE.Group(), zoneMats = []; let showZones = true; const farG = new THREE.Group(); farG.visible = false;
const fetchJSON = async (url, onp) => {
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
  if (!onp || !r.body) return r.json();
  const rd = r.body.getReader(), parts = []; let got = 0;
  for (;;) { const {done, value} = await rd.read(); if (done) break; parts.push(value); got += value.length; onp(got); }
  return JSON.parse(new TextDecoder().decode(await new Blob(parts).arrayBuffer()));
};
const buildBase = () => {
  const [x0,z0,x1,z1] = B.bb, cs = B.cs, nz = B.urb.length, nx = B.urb[0].length;
  // ground: greener in the countryside, sand-coloured where the town is
  const g = new THREE.PlaneGeometry(nx*cs, nz*cs, nx, nz); g.rotateX(-Math.PI/2); g.translate(x0+nx*cs/2, 0, z0+nz*cs/2);
  const p = g.attributes.position, cl = new Float32Array(p.count*3), rural = new THREE.Color('#d6e5b2'), town = new THREE.Color('#ece2cd');
  for (let k=0;k<p.count;k++) {
    const i = Math.min(nx-1, Math.max(0, Math.round((p.getX(k)-x0)/cs - .5))), j = Math.min(nz-1, Math.max(0, Math.round((p.getZ(k)-z0)/cs - .5)));
    let u = 0, n = 0; for (const [a,b] of [[0,0],[-1,0],[0,-1],[-1,-1]]) { const r = B.urb[j+b], v = r && r[i+a]; if (v !== undefined) { u += v; n++; } }
    col.copy(rural).lerp(town, Math.min(1, (u/n)*1.6)); cl.set([col.r,col.g,col.b], k*3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(cl,3));
  const gm = new THREE.Mesh(g, new THREE.MeshLambertMaterial({vertexColors:true})); gm.receiveShadow = true; scene.add(gm);
  const outer = new THREE.Mesh(new THREE.PlaneGeometry(200000,200000), new THREE.MeshLambertMaterial({color:'#d6e5b2'})); outer.rotation.x = -Math.PI/2; outer.position.y = -.5; scene.add(outer);
  const F = B.f;
  [['fm',.15],['rs',.2],['in',.22],['cm',.24],['ar',.26],['sc',.28],['wd',.3],['g',.34],['tm',.38]].forEach(([k,y]) => F[k] && flat(F[k], M[k], y));
  flat(B.w, M.water, .5);
  strips(B.wl, 0, .48, M.water);
  strips(B.ae, 0, .55, M.aero, scene, false);
  strips(B.rl.map(pts => [3,pts]), 0, .7, M.rail, scene, false);
  strips(B.r, 2.6, .8, M.edgeBig); strips(B.r, 0, 1.0, M.roadBig);
  // wider copies of the main roads, shown only when zoomed far out so they stay visible
  const big = B.r.filter(([w]) => w >= 11).map(([w,pts]) => [w*3.2, pts]);
  strips(big, 0, 1.2, M.farRoad, farG, false); scene.add(farG);
  D.lab = B.lab;
  ZONES.forEach(q => {
    const fo = q.k === 'outskirts' ? .07 : .27, eo = q.k === 'outskirts' ? 0 : .6;
    const fill = new THREE.MeshBasicMaterial({color:q.color, transparent:true, opacity:fo, depthWrite:false}); fill.userData.ro = 12;
    const edge = new THREE.MeshBasicMaterial({color:q.color, transparent:true, opacity:eo, depthWrite:false}); edge.userData.ro = 13;
    const m = new THREE.Mesh(new THREE.ShapeGeometry(q.rings.map((r,i) => toShape(r, q.holes[i]||[]))), fill);
    m.rotation.x = -Math.PI/2; m.position.y = 1.6; m.renderOrder = 12; zoneG.add(m);
    if (eo) strips(q.rings.map(r => [30, [...r, r[0]]]), 0, 1.7, edge, zoneG);
    zoneMats.push([fill,fo],[edge,eo]);
  });
  scene.add(zoneG);
  buildClouds(); buildProps(); buildCandle();
};
// clouds over the parts of the city with no cafés yet; the clear area is drawn into a soft mask
let cloudMesh = null;
const buildClouds = () => {
  const [x0,z0,x1,z1] = B.bb, pad = 6000, X0 = x0-pad, Z0 = z0-pad, SX = x1-x0+2*pad, SZ = z1-z0+2*pad;
  const cv = document.createElement('canvas'), N = 1024; cv.width = N; cv.height = Math.round(N*SZ/SX); const g = cv.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0,0,cv.width,cv.height); g.filter = 'blur(4px)'; g.fillStyle = '#fff';
  for (const r of window.REVEAL) { g.beginPath(); r.forEach(([x,z],i) => { const px = (x-X0)/SX*cv.width, pz = (z-Z0)/SZ*cv.height; i ? g.lineTo(px,pz) : g.moveTo(px,pz); }); g.closePath(); g.fill(); }
  const mask = new THREE.CanvasTexture(cv); mask.flipY = false;
  const mat = new THREE.ShaderMaterial({ transparent:true, depthWrite:false,
    uniforms: { mask:{value:mask}, org:{value:new THREE.Vector2(X0,Z0)}, size:{value:new THREE.Vector2(SX,SZ)}, ctr:{value:new THREE.Vector2((x0+x1)/2,(z0+z1)/2)}, rad:{value:new THREE.Vector2(SX*1.6,SZ*1.6)}, fade:{value:1} },
    vertexShader: `varying vec2 wp; void main(){ vec4 w = modelMatrix*vec4(position,1.); wp = w.xz; gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `uniform sampler2D mask; uniform vec2 org, size, ctr, rad; uniform float fade; varying vec2 wp;
      float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      float fbm(vec2 p){ float v = 0., a = .5; for (int k = 0; k < 5; k++){ v += a*n(p); p *= 2.03; a *= .5; } return v; }
      void main(){
        float m = texture2D(mask, (wp-org)/size).r;
        vec2 uv = (wp-org)/size; if (uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1.) m = 0.;
        float far = 1. - smoothstep(.55, 1., length((wp-ctr)/rad));
        float a = (1.-m) * .55 * far * fade;
        vec3 col = vec3(.20,.22,.25);
        gl_FragColor = vec4(col, a);
      }` });
  cloudMesh = new THREE.Mesh(new THREE.PlaneGeometry(SX*3.4, SZ*3.4), mat);
  cloudMesh.rotation.x = -Math.PI/2; cloudMesh.position.set((x0+x1)/2, 6, (z0+z1)/2); cloudMesh.renderOrder = 40; scene.add(cloudMesh);
};


// ---------- toy props: a plane, a train and river boats (grow when zoomed out so they read from far) ----------
const propsG = new THREE.Group(); scene.add(propsG);
const PM = c => new THREE.MeshLambertMaterial({color:c});
const part = (geo, m, x, y, z, parent) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = true; parent.add(o); return o; };
const prop = (x, z, ang, build) => { const g = new THREE.Group(); build(g); g.position.set(x, 0, z); g.rotation.y = -ang; propsG.add(g); return g; };
const flatP = (pts, depth, m, parent) => { const sh = new THREE.Shape(pts.map(([x,y]) => new THREE.Vector2(x,y))); const g = new THREE.ExtrudeGeometry(sh, {depth, bevelEnabled:false}); const o = new THREE.Mesh(g, m); o.castShadow = true; parent.add(o); return o; };
const BX = (w,h,d) => new THREE.BoxGeometry(w,h,d), CY = (rt,rb,h,n=12) => new THREE.CylinderGeometry(rt,rb,h,n);
const buildProps = () => {
  const W = PM('#ffffff'), BL = PM('#3f7fd6'), OR = PM('#e07032'), CR = PM('#fff3dc'), DK = PM('#5a4636'), RD = PM('#cf4436'), GY = PM('#8f99a3'),
        GL = PM('#2b3e55'), BK = PM('#2f2a28'), YL = PM('#ffd447'), LG = PM('#dfe4ea'), WD = PM('#7a5236'), WD2 = PM('#9b6b45'), SK = PM('#e8b48a'), TL = PM('#2fa58f');
  // ---- plane on the runway (nose = +x) ----
  const ra = Math.atan2(-3560 - -1695.2, 1627 - -716.9);
  prop(455 + 260*Math.cos(ra), -2627.6 + 260*Math.sin(ra), ra, g => {
    const Y = 6.4;
    part(CY(3.4,3.4,38,16), W, 0, Y, 0, g).rotation.z = Math.PI/2;                         // body
    const nose = part(new THREE.SphereGeometry(3.4,16,10), W, 19, Y, 0, g); nose.scale.set(2,1,1);
    const tail = part(CY(1,3.4,11,16), W, -24.5, Y+.9, 0, g); tail.rotation.z = Math.PI/2 + .09;  // tapered tail
    const cp = part(new THREE.SphereGeometry(3.45,16,8,0,Math.PI*2,0,.55), GL, 23.5, Y+.2, 0, g); cp.rotation.z = -1.15; cp.scale.set(1.2,1,.95);   // cockpit glass
    for (let x = -15; x <= 14; x += 2.2) [-1,1].forEach(sd => part(BX(1,1.1,.2), GL, x, Y+1.1, sd*3.38, g));   // cabin windows
    [-1,1].forEach(sd => { part(BX(36,.7,.15), BL, -1, Y-.4, sd*3.36, g); part(BX(1.5,3,.15), LG, 15, Y+.3, sd*3.4, g); });  // stripe, doors
    [-1,1].forEach(sd => {                                                                   // swept wings
      const wg = flatP([[6,0],[-7,23*sd],[-10,23*sd],[-5,0]], .8, W, g); wg.rotation.x = Math.PI/2; wg.position.y = Y-1.2;
      part(BX(2.6,3,.4), BL, -8.8, Y+.2, sd*23, g);                                           // winglet
      part(CY(1.7,1.7,7,14), LG, 2.5, Y-3.6, sd*8.5, g).rotation.z = Math.PI/2;               // engine
      part(CY(1.2,1.2,.3,14), BK, 6.1, Y-3.6, sd*8.5, g).rotation.z = Math.PI/2;
      part(BX(2,1.5,.5), LG, 1.5, Y-2.2, sd*8.5, g);
      const st = flatP([[-21,0],[-27,8*sd],[-29,8*sd],[-26,0]], .5, W, g); st.rotation.x = Math.PI/2; st.position.y = Y+1.6;
    });
    const fin = flatP([[-19.5,Y+2],[-27,Y+2],[-29,Y+11],[-25.5,Y+11]], .7, BL, g); fin.position.z = -.35;
    part(BX(2.4,2.4,.8), W, -26, Y+7, 0, g);                                                  // tail logo
    [[16,0],[-2,2.6],[-2,-2.6]].forEach(([x,z]) => { part(BX(.4,3,.4), GY, x, 2.4, z, g); const w = part(CY(1,1,1,12), BK, x, 1, z, g); w.rotation.x = Math.PI/2; });  // wheels
  });
  // ---- train at the station (end of the line): locomotive + 2 cars ----
  const ta = Math.atan2(2966.5 - 2812.8, -799.7 - -572.1);
  prop(-572.1 + 40*Math.cos(ta), 2812.8 + 40*Math.sin(ta), ta, g => {
    [0,1,2].forEach(i => {
      const x = i*25, loco = i === 0, body = loco ? OR : CR, band = loco ? CR : OR;
      part(BX(23,6.2,6), body, x, 4.6, 0, g);
      part(BX(23.1,1.6,6.1), band, x, 3, 0, g);
      part(BX(22.4,.9,5.4), LG, x, 8.1, 0, g);                                                // roof
      part(BX(4,1,3), GY, x - 5, 9, 0, g); part(BX(4,1,3), GY, x + 5, 9, 0, g);               // roof units
      [-1,1].forEach(sd => {
        if (loco) part(BX(3,2,.2), GL, x + 7.5, 5.9, sd*3.02, g);
        else for (let k = -4; k <= 4; k++) if (k !== 0 && Math.abs(k) !== 3) part(BX(1.8,1.8,.2), GL, x + k*2.3, 5.9, sd*3.02, g);
        if (!loco) [-6.9, 6.9].forEach(dx => part(BX(1.6,4.2,.22), DK, x + dx, 4.3, sd*3.03, g));   // doors
        [-7.5, 7.5].forEach(dx => [-1.6, 1.6].forEach(dd => { const w = part(CY(.9,.9,.5,12), BK, x + dx + dd, .9, sd*2.7, g); w.rotation.x = Math.PI/2; }));  // wheels
      });
      part(BX(21,1,5), BK, x, 1.4, 0, g);                                                     // underframe
      if (i < 2) part(BX(3,4.6,4), BK, x + 12.5, 4.4, 0, g);                                  // gangway
    });
    part(BX(.3,2.6,4.8), GL, -11.6, 6, 0, g);                                                 // windshield
    [-1.9, 1.9].forEach(z => part(BX(.3,.8,.9), YL, -11.6, 3, z, g));                          // headlights
    part(BX(.6,.6,1.6), BK, -11.8, 1.8, 0, g);                                                 // coupler
  });
  // ---- long-tail boats on the Mun (bow = +x) ----
  [[-1917, 711.3, 1.95], [-600, 500, 3.03], [900, 450, -.35], [2200.1, -241.7, -.64]].forEach(([x, z, a], i) => prop(x, z, a, g => {
    const top = [RD, BL, OR, TL][i];
    const hull = flatP([[-10,0],[7,0],[11.5,3.4],[10.6,3.8],[7,2],[-10,2],[-10.6,1]], 3.2, WD, g); hull.position.z = -1.6;
    [-1,1].forEach(sd => part(BX(17,.45,.2), top, -1.5, 1.7, sd*1.62, g));                     // painted rail
    part(BX(1.2,.7,1.4), top, 11, 3.9, 0, g);                                                  // prow garland
    for (let k = -6; k <= 4; k += 3.3) part(BX(.6,.3,3), WD2, k, 1.7, 0, g);                    // seats
    [[-5,-1.4],[-5,1.4],[2,-1.4],[2,1.4]].forEach(([px,pz]) => part(BX(.25,3,.25), WD2, px, 3.3, pz, g));   // posts
    part(BX(9,.35,3.8), top, -1.5, 4.9, 0, g);                                                // roof
    part(BX(1.8,1.3,1.3), GY, -10.2, 2.6, 0, g);                                              // engine
    const sh = part(CY(.15,.15,8,6), GY, -13.6, 1.1, 0, g); sh.rotation.z = 1.25;              // long tail shaft
    part(BX(.15,1,1), BK, -17.4, .1, 0, g);                                                    // propeller
    part(CY(.45,.55,1.6,8), [OR,BL,RD,YL][i], -8.4, 2.9, 0, g); part(new THREE.SphereGeometry(.45,8,6), SK, -8.4, 4, 0, g);   // driver
    const wk = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([new THREE.Vector2(7,-1.2),new THREE.Vector2(7,1.2),new THREE.Vector2(-9,4.5),new THREE.Vector2(-9,-4.5)])), new THREE.MeshBasicMaterial({color:'#ffffff', transparent:true, opacity:.45, depthWrite:false}));
    wk.rotation.x = -Math.PI/2; wk.position.set(-20, .15, 0); g.add(wk);                       // wake
  }));
};

// ---- Thung Si Mueang candle monument (OSM memorial node) ----
const candleG = new THREE.Group(); scene.add(candleG);
const buildCandle = () => {
  const G1 = new THREE.MeshLambertMaterial({color:'#e6b84a', emissive:'#3a2600'}), G2 = new THREE.MeshLambertMaterial({color:'#c8932c', emissive:'#2a1a00'}),
        WT = PM('#7cc4e8'), HG = PM('#5aa845'), PV = PM('#d8bf9a'), BR = PM('#c98f6b'), RIM = PM('#f3e6c8');
  const g = new THREE.Group(); g.position.set(-934.5, 0, -297.4); g.rotation.y = Math.PI; candleG.add(g);
  part(BX(52,.4,44), BR, 0, .2, 0, g);                                            // brick plaza
  part(CY(19,19,.4,40), PV, 0, .3, 0, g);                                          // paving circle
  part(CY(14.4,14.6,.9,40), HG, 0, .7, 0, g);                                       // hedge ring
  part(CY(13,13,1.8,40), G2, 0, 1.2, 0, g);                                         // carved pool wall
  for (let i = 0; i < 28; i++) { const a = i/28*Math.PI*2; const f = part(new THREE.ConeGeometry(.9, 1.6, 4), G1, Math.cos(a)*13.05, 2.4, Math.sin(a)*13.05, g); f.rotation.y = -a; }  // lotus-petal rim
  const rim = part(new THREE.TorusGeometry(12.9, .35, 8, 48), RIM, 0, 2.2, 0, g); rim.rotation.x = Math.PI/2;
  part(CY(12.2,12.2,.2,40), WT, 0, 2.05, 0, g);                                      // water
  // the golden boat (bow = +x), sitting in the middle of the pool
  const HULL = [[-10.5,0],[-8,-3.2],[-3,-4.1],[4,-4.1],[8.5,-3],[11,0],[8.5,3],[4,4.1],[-3,4.1],[-8,3.2]];
  const hull = flatP(HULL, 2.4, G2, g); hull.rotation.x = -Math.PI/2; hull.position.y = 1.9;      // hull
  const deck = flatP(HULL.map(([x,y]) => [x*.92, y*.86]), .35, G1, g); deck.rotation.x = -Math.PI/2; deck.position.y = 4.3;   // gold deck rim
  [-1,1].forEach(sd => { for (let k = -7; k <= 7; k += 1.75) part(new THREE.ConeGeometry(.45,1.2,4), G1, k, 4.4, sd*(4.1 - Math.abs(k)*.08), g); });   // carved side crest
  const prow = flatP([[0,0],[2.2,0],[3.4,3],[3.6,7],[2.8,10.5],[1.2,12],[.2,11.2],[1.7,9.6],[2,6.5],[1,3.2],[-.4,1.8]], 1.2, G1, g); prow.position.set(9.4, 2.6, -.6);   // swan neck prow
  part(new THREE.ConeGeometry(.55,2,6), G2, 10.8, 15.2, 0, g).rotation.z = .5;                                                            // prow crest
  const stern = flatP([[0,0],[-2,0],[-3.4,2.5],[-4.3,6],[-3.6,8],[-2.6,6.8],[-2.3,3.8],[-.6,1.6]], 1, G1, g); stern.position.set(-9.2, 2.6, -.5);  // tail
  // the candle tower in the middle of the boat
  let y = 4.6; const tier = (r1, r2, h, m) => { part(CY(r2, r1, h, 20), m, 0, y + h/2, 0, g); y += h; };
  tier(3.4, 2.9, 1.2, G2); tier(2.9, 3.2, .5, G1); tier(2.7, 2.2, 1.4, G1); tier(2.2, 2.5, .45, G2);   // lotus base
  for (let k = 0; k < 6; k++) { tier(1.6, 1.45, 2.3, G1); tier(1.75, 1.75, .32, G2); }                 // carved column with rings
  tier(1.45, 1.95, .8, G2); tier(1.95, 1.4, 1.1, G1);                                                  // crown
  part(new THREE.ConeGeometry(1.1, 4.2, 14), G1, 0, y + 2.1, 0, g); y += 4.2;
  part(new THREE.SphereGeometry(.42, 10, 8), G2, 0, y + .3, 0, g);
  // พญาครุฑ at the bow, facing forward with wings spread
  const gar = new THREE.Group(); gar.position.set(6.6, 4.6, 0); g.add(gar);
  part(CY(.9,1.4,3.6,12), G1, 0, 1.8, 0, gar);                                   // body
  part(CY(1.4,1.6,.8,12), G2, 0, .4, 0, gar);                                     // base
  part(new THREE.SphereGeometry(1, 12, 10), G1, .15, 4.3, 0, gar);                // head
  part(new THREE.ConeGeometry(.35,1,6), G2, 1.1, 4.2, 0, gar).rotation.z = -Math.PI/2;   // beak
  part(new THREE.ConeGeometry(.55,2,8), G2, 0, 5.8, 0, gar);                       // crown
  [-1,1].forEach(sd => {
    const w = flatP([[0,0],[1.6,2.5],[2.8,4.6],[3.3,7],[2,6.2],[1.2,4.6],[.2,2.6]], .35, G1, gar);   // raised wing
    w.rotation.y = sd > 0 ? -Math.PI/2 : Math.PI/2; w.position.set(-.3, 2.4, sd*.6); if (sd < 0) w.scale.x = -1, w.rotation.y = -Math.PI/2, w.position.z = -.6 - .35;
    const arm = part(CY(.25,.3,2.4,8), G1, .4, 3.6, sd*1.3, gar); arm.rotation.x = sd*-.9;      // arms raised
  });
  // naga heads rising around the rim
  for (let i = 0; i < 6; i++) { const a = i/6*Math.PI*2 + .5; const n = new THREE.Group(); n.position.set(Math.cos(a)*10.8, 2.1, Math.sin(a)*10.8); n.rotation.y = -a; g.add(n);
    const b1 = part(CY(.55,.7,2.2,8), G1, .3, 1, 0, n); b1.rotation.z = .5;               // coil out of the water
    const b2 = part(CY(.45,.55,2.6,8), G1, -.2, 2.9, 0, n); b2.rotation.z = -.3;          // neck
    const hd = part(BX(2.2,.9,1.1), G1, -1, 4.3, 0, n); hd.rotation.z = -.25;              // head
    part(new THREE.ConeGeometry(.35,1.4,5), G2, -.1, 5.2, 0, n).rotation.z = .4;          // crest
    [-.6,.6].forEach(zz => part(new THREE.ConeGeometry(.25,1,5), G2, .4, 5, zz, n).rotation.z = .6); }
  g.traverse(o => { if (o.isMesh) o.renderOrder = 30; });
};
window.__candle = dist => { const k = Math.min(4, Math.max(1, dist/1100)); candleG.children.forEach(o => o.scale.setScalar(k)); };

window.__props = dist => { const k = Math.min(16, Math.max(1, dist/650)); propsG.children.forEach(o => o.scale.setScalar(k)); };

// ---------- detail tiles: buildings, small roads, houses and trees near the camera ----------
const ROOFS = ['#cf4436','#e07032','#4f8fcf','#b8643f','#8f99a3','#e07032','#cf4436'], WALLS = ['#fff8ec','#f7e6cb','#efdcbf','#fbf0de','#ece2d2'];
const FROOF = ['#e08a6c','#eb9e5e','#8db6e0','#cfae86','#b3bbc2','#e08a6c'], FWALL = ['#f9f1e4','#f1e6d4','#f6ecdc'], GREENS = ['#6cbf4f','#5aa845','#7fcf5c','#4f9a3f'];
const bMat = new THREE.MeshLambertMaterial({vertexColors:true}), fMat = new THREE.MeshLambertMaterial({color:'#ffffff'}), leafMat = new THREE.MeshLambertMaterial({color:'#ffffff', flatShading:true}), trunkMat = new THREE.MeshLambertMaterial({color:'#9a6a42'});
const box = new THREE.BoxGeometry(1,1,1); box.translate(0,.5,0);
const tg = new THREE.IcosahedronGeometry(1,1); tg.translate(0,1.4,0);
const trunkG = new THREE.CylinderGeometry(.18,.24,1.4,6); trunkG.translate(0,.7,0);
const hash = (x,z) => { const s = Math.sin(x*12.9898 + z*78.233)*43758.5453; return s - Math.floor(s); };
const buildTile = (d) => {
  const G = new THREE.Group();
  strips(d.r, 2.4, .6, M.edge, G); strips(d.r, 0, .8, M.road, G);
  if (d.b.length) {
    const geos = d.b.map(([ring,h]) => {
      const c0 = ring[0], r = hash(c0[0],c0[1]), H = h > 0 ? Math.min(h,80) : 5 + Math.floor(r*5);
      const g = new THREE.ExtrudeGeometry(toShape(ring), {depth:H, bevelEnabled:false}); g.rotateX(-Math.PI/2);
      const nrm = g.attributes.normal, cl = new Float32Array(nrm.count*3), wall = new THREE.Color(WALLS[Math.floor(r*97)%WALLS.length]), roof = new THREE.Color(ROOFS[Math.floor(r*131)%ROOFS.length]);
      for (let k=0;k<nrm.count;k++) { const c = nrm.getY(k) > .5 ? roof : wall; cl.set([c.r,c.g,c.b], k*3); }
      g.setAttribute('color', new THREE.BufferAttribute(cl,3)); return g.index ? g.toNonIndexed() : g;
    });
    const bm = new THREE.Mesh(mergeGeometries(geos), bMat); geos.forEach(g => g.dispose()); bm.castShadow = bm.receiveShadow = true; G.add(bm);
  }
  if (d.f.length) {
    const fm = new THREE.InstancedMesh(box, fMat, d.f.length), fr = new THREE.InstancedMesh(box, fMat, d.f.length);
    d.f.forEach(([x,z,w,dd,h,a],i) => {
      const k = Math.floor(hash(x,z)*60); q.setFromAxisAngle(up,-a);
      fm.setMatrixAt(i, mx.compose(new THREE.Vector3(x,0,z), q, new THREE.Vector3(w,h,dd))); fm.setColorAt(i, col.set(FWALL[k%3]));
      fr.setMatrixAt(i, mx.compose(new THREE.Vector3(x,h,z), q, new THREE.Vector3(w+.6,1.4,dd+.6))); fr.setColorAt(i, col.set(FROOF[k%FROOF.length]));
    });
    [fm,fr].forEach(m => { m.castShadow = m.receiveShadow = true; G.add(m); });
  }
  if (d.tr.length) {
    const lv = new THREE.InstancedMesh(tg, leafMat, d.tr.length), tk = new THREE.InstancedMesh(trunkG, trunkMat, d.tr.length);
    d.tr.forEach(([x,z,s],i) => { const k = 5.5*s; mx.compose(new THREE.Vector3(x,0,z), q.identity(), new THREE.Vector3(k,k,k)); lv.setMatrixAt(i,mx); tk.setMatrixAt(i,mx); lv.setColorAt(i, col.set(GREENS[i%4])); });
    lv.castShadow = true; G.add(lv, tk);
  }
  G.userData.tile = 1; scene.add(G); return G;
};
const tiles = new Map(); let loading = 0, lastTileCheck = 0;
// tiles come in packs of 4×4 (2 km squares); keep the last few packs
const packs = new Map();
const getPack = k => { const [i,j] = k.split('_').map(Number), pk = Math.floor(i/B.pk) + '_' + Math.floor(j/B.pk);
  if (!packs.has(pk)) { packs.set(pk, fetchJSON('p/' + pk + '.json').catch(e => { packs.delete(pk); throw e; })); if (packs.size > 10) packs.delete(packs.keys().next().value); }
  const p = packs.get(pk); packs.delete(pk); packs.set(pk, p); return p; };
const dropTile = (k, t) => { if (t.g) { scene.remove(t.g); t.g.traverse(o => { if (o.geometry && o.geometry !== box && o.geometry !== tg && o.geometry !== trunkG && o.geometry !== disc) o.geometry.dispose(); if (o.isInstancedMesh) o.dispose(); }); } tiles.delete(k); };
// load and show only the tiles that are inside the camera's view, nearest first
const frus = new THREE.Frustum(), pmx = new THREE.Matrix4(), tb = new THREE.Box3(), tv0 = new THREE.Vector3(), tv1 = new THREE.Vector3();
const inView = (i, j, TS, pad=0) => { tb.min.set(i*TS-pad, -5, j*TS-pad); tb.max.set((i+1)*TS+pad, 70, (j+1)*TS+pad); return frus.intersectsBox(tb); };
const updateTiles = () => {
  if (!B) return;
  const TS = B.ts, dist = camera.position.distanceTo(controls.target), cx = camera.position.x, cz = camera.position.z;
  camera.updateMatrixWorld(); pmx.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); frus.setFromProjectionMatrix(pmx);
  // how far from the camera detail is worth drawing (less on phones)
  const maxD = dist > 4200 ? 0 : Math.min(innerWidth <= 720 ? 2600 : 3400, Math.max(2400, dist*2.2 + 700));
  const want = [];
  if (maxD) { const i0 = Math.floor((cx-maxD)/TS), i1 = Math.floor((cx+maxD)/TS), j0 = Math.floor((cz-maxD)/TS), j1 = Math.floor((cz+maxD)/TS);
    for (let i=i0;i<=i1;i++) for (let j=j0;j<=j1;j++) { const k = i+'_'+j; if (!B.tiles[k]) continue;
      const d = Math.hypot((i+.5)*TS-cx, (j+.5)*TS-cz); if (d > maxD + TS*.7 || !inView(i,j,TS)) continue; want.push([d,k]); } }
  want.sort((a,b) => a[0]-b[0]);
  const keep = new Set(want.map(w => w[1]));
  // tiles out of the frame: hide them, and drop them once they are far away or too many are kept
  let n = 0;
  for (const [k,tl] of tiles) { if (!tl.g) continue; const [i,j] = k.split('_').map(Number), seen = keep.has(k) || (maxD && inView(i,j,TS,60));
    tl.g.visible = !!seen; if (seen) tl.t = performance.now(); n++; }
  if (n) { const far = maxD*1.4 + TS, old = [...tiles].filter(([,tl]) => tl.g && !tl.g.visible).sort((a,b) => a[1].t - b[1].t);
    for (const [k,tl] of old) { const [i,j] = k.split('_').map(Number); if (!maxD || Math.hypot((i+.5)*TS-cx,(j+.5)*TS-cz) > far || n > 140) { dropTile(k, tl); n--; } } }
  for (const [,k] of want) {
    if (tiles.has(k) || loading >= 4) continue;
    tiles.set(k, {g:null, t:performance.now()}); loading++;
    getPack(k).then(p => p[k]).then(d => { const tl = tiles.get(k); if (tl) { tl.g = buildTile(d); tl.t = performance.now(); render(); } })
      .catch(() => tiles.delete(k)).finally(() => { loading--; updateTiles(); });
  }
};
</script>
