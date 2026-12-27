// body.js: loads a trainer and puts skin, clothes and hair on the joints.
// Every joint rests without a turn of its own, so a joint's turn is simply how far that part has turned since the resting pose.
import * as T from 'three';
export async function loadBody(name) {
  const [buf, pic] = await Promise.all([fetch(`people/${name}.body`).then(r => r.arrayBuffer()), new T.TextureLoader().loadAsync(`people/${name}.webp`)]);
  const dv = new DataView(buf), n = dv.getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))), base = 8 + n, K = { float32: Float32Array, int8: Int8Array, uint8: Uint8Array, int16: Int16Array, uint16: Uint16Array, uint32: Uint32Array };
  const arr = ([o, c, t]) => new K[t](buf, base + o, c), bones = {}, rest = {}, parent = {}, list = [];
  for (const [b, p, j] of head.bones) { const o = new T.Bone(); o.name = b; rest[b] = new T.Vector3(...j); parent[b] = p; bones[b] = o; list.push(o); if (p) { bones[p].add(o); o.position.copy(rest[b]).sub(rest[p]); } else o.position.copy(rest[b]); }
  const group = new T.Group(); group.add(bones.pelvis); group.updateMatrixWorld(true); const skel = new T.Skeleton(list), parts = {};
  pic.colorSpace = T.SRGBColorSpace; pic.wrapS = T.RepeatWrapping; pic.anisotropy = 4;
  const mats = {
    skin: new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .5, sheen: .35, sheenRoughness: .5, sheenColor: 0xff9d78, specularIntensity: .55 }), head: new T.MeshPhysicalMaterial({ map: pic, roughness: .48, sheen: .35, sheenRoughness: .5, sheenColor: 0xff9d78, specularIntensity: .55 }),
    legs: new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .82, sheen: .5, sheenRoughness: .6, sheenColor: 0x8f97ad, specularIntensity: .4 }), top: new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .88, sheen: .15, sheenRoughness: .7, sheenColor: 0xb9b4a8, specularIntensity: .35 }),
    eyes: new T.MeshPhysicalMaterial({ map: iris(), roughness: .12, clearcoat: 1, clearcoatRoughness: .05 }), lashes: new T.MeshBasicMaterial({ color: 0x14100e, side: T.DoubleSide, alphaMap: lash(), transparent: true, depthWrite: false }), hair: new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .55, specularIntensity: .35, side: T.DoubleSide })
  };
  for (const [k, d] of Object.entries(head.parts)) {
    const g = new T.BufferGeometry(), p = arr(d.pos), m = p.length / 4, c = arr(d.col), lin = new Uint16Array(m * 3); for (let i = 0; i < m; i++) for (let j = 0; j < 3; j++) lin[i * 3 + j] = Math.round((c[i * 4 + j] / 255) ** 2 * 65535);
    // Places are stored as whole numbers of 1/25000 metre.
    const q = new Float32Array(m * 3); for (let i = 0; i < m; i++) for (let j = 0; j < 3; j++) q[i * 3 + j] = p[i * 4 + j] / 25000 + (j === 1 ? 1 : 0);
    g.setAttribute('position', new T.BufferAttribute(q, 3)); g.setAttribute('normal', new T.BufferAttribute(arr(d.nor), 4, true)); g.setAttribute('color', new T.BufferAttribute(lin, 3, true)); g.setIndex(new T.BufferAttribute(arr(d.ix), 1)); if (d.uv) g.setAttribute('uv', new T.BufferAttribute(arr(d.uv), 2));
    let o;
    if (k === 'hair') { g.translate(...rest.head.clone().negate().toArray()); o = new T.Mesh(g, mats[k]); bones.head.add(o); }
    else {
      g.setAttribute('skinIndex', new T.BufferAttribute(arr(d.bi), 4)); g.setAttribute('skinWeight', new T.BufferAttribute(arr(d.bw), 4, true)); const names = ['blink', 'breath'].filter(x => d[x]);
      if (names.length) { g.morphTargetsRelative = true; g.morphAttributes.position = names.map(x => { const a = arr(d[x]), f = new Float32Array(m * 3); for (let i = 0; i < m; i++) for (let j = 0; j < 3; j++) f[i * 3 + j] = a[i * 4 + j] / 32767 * .04; const b = new T.BufferAttribute(f, 3); b.name = x; return b; }); }
      o = new T.SkinnedMesh(g, mats[k]); o.bind(skel, new T.Matrix4()); group.add(o); o.morphTargetDictionary ||= {}; names.forEach((x, i) => o.morphTargetDictionary[x] = i);
    }
    o.frustumCulled = false; o.castShadow = k !== 'lashes'; o.receiveShadow = k !== 'lashes' && k !== 'hair'; parts[k] = o;
  }
  const morph = (k, v) => { for (const o of Object.values(parts)) if (o.morphTargetDictionary && k in o.morphTargetDictionary) o.morphTargetInfluences[o.morphTargetDictionary[k]] = v; };
  return { group, bones, rest, parent, parts, mats, morph, skel };
}
function iris() {
  const c = document.createElement('canvas'), s = c.width = c.height = 256, g = c.getContext('2d'); g.fillStyle = '#ece4dc'; g.fillRect(0, 0, s, s); const e = g.createRadialGradient(128, 128, 40, 128, 128, 128); e.addColorStop(0, '#f3eee8'); e.addColorStop(1, '#d9b3a4'); g.fillStyle = e; g.fillRect(0, 0, s, s);
  const r = 33, i = g.createRadialGradient(128, 128, 9, 128, 128, r); i.addColorStop(0, '#5f3a20'); i.addColorStop(.55, '#4a2b17'); i.addColorStop(.86, '#2a170c'); i.addColorStop(1, '#1a0f0999'); g.fillStyle = i; g.beginPath(); g.arc(128, 128, r, 0, 7); g.fill();
  g.globalAlpha = .35; for (let k = 0; k < 70; k++) { const a = k / 70 * 6.283 + Math.sin(k * 7) * .03; g.strokeStyle = k % 3 ? '#8a5a34' : '#2a170c'; g.lineWidth = .8; g.beginPath(); g.moveTo(128 + Math.cos(a) * 14, 128 + Math.sin(a) * 14); g.lineTo(128 + Math.cos(a) * (24 + k * 13 % 7), 128 + Math.sin(a) * (24 + k * 13 % 7)); g.stroke(); } g.globalAlpha = 1; g.fillStyle = '#080506'; g.beginPath(); g.arc(128, 128, 13, 0, 7); g.fill();
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t;
}
function lash() { const c = document.createElement('canvas'); c.width = 256; c.height = 64; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 256, 64); for (let i = 0; i < 90; i++) { const x = i / 90 * 256, l = 30 + (i * 37 % 26), a = g.createLinearGradient(0, 64, 0, 64 - l); a.addColorStop(0, '#fff'); a.addColorStop(1, '#444'); g.strokeStyle = a; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x, 64); g.lineTo(x + (x - 128) * .05, 64 - l); g.stroke(); } return new T.CanvasTexture(c); }
