// fountain.js — 야외 정원 소원 분수대: 던진 보석이 물속에서 반짝이고, 소원을 빌면 비둘기가 날아오른다
import * as THREE from '../vendor/three.module.js';

const GEM_COLORS = {
  sapphire: ['#3d6fe6', '#8fb4ff'],
  ruby: ['#d63b58', '#ff9db0'],
  emerald: ['#2b9a6b', '#8fe6be'],
  amethyst: ['#8a4fd3', '#d0aaff'],
  topaz: ['#d99a1f', '#ffe08a']
};

function glowTex() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(32, 32, 1, 32, 32, 31);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(0.35, 'rgba(255,255,255,0.55)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  return t;
}

export function createFountainFX(holder, fountainLocal) {
  const fx = new THREE.Group();
  fx.name = 'fountain-fx';
  const fc = fountainLocal && fountainLocal.pos ? fountainLocal.pos : [0, -2.0];
  fx.position.set(fc[0], 0, fc[1]);
  holder.add(fx);
  const waterY = 0.62;
  const gTex = glowTex();
  const gems = [];
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

  function addGem(hall, animate = false) {
    const col = GEM_COLORS[hall] || GEM_COLORS.sapphire;
    const g = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({
      color: col[0], emissive: col[0], emissiveIntensity: 1.35,
      metalness: 0.45, roughness: 0.18, transparent: true, opacity: 0.95
    });
    const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.22, 0), mat);
    gem.scale.set(0.9, 1.3, 0.9);
    g.add(gem);
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(1.25, 1.25),
      new THREE.MeshBasicMaterial({ map: gTex, color: col[1], transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    glow.rotation.x = -Math.PI / 2;
    glow.position.y = -0.02;
    g.add(glow);
    // 물 밖으로 크게 솟지 않게 분수 반경 안쪽에 흩어 놓는다
    const a = rnd() * Math.PI * 2, rr = 0.3 + rnd() * 0.95;
    const px = Math.cos(a) * rr, pz = Math.sin(a) * rr;
    g.position.set(px, waterY, pz);
    g.userData = { phase: rnd() * 6.28, baseY: waterY, spin: (rnd() - 0.5) * 1.2, dropAt: animate ? performance.now() : 0 };
    gems.push(g);
    fx.add(g);
    return g;
  }

  function hydrate(fountainGems) {
    while (fx.children.length && fx.children[0].userData && fx.children[0].userData.isFx) fx.remove(fx.children[0]);
    // 기존 보석 메쉬 정리
    for (const g of gems) fx.remove(g);
    gems.length = 0;
    (fountainGems || []).forEach((fg) => addGem(fg.hall, false));
  }

  // ── 비둘기 ──────────────────────────────────────────
  const white = new THREE.MeshStandardMaterial({ color: '#ffffff', emissive: '#dfe6ff', emissiveIntensity: 0.35, roughness: 0.45, metalness: 0.05 });
  function buildDove() {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.2, 18, 12), white);
    body.scale.set(0.85, 0.8, 1.5);
    g.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 10), white);
    head.position.set(0, 0.17, 0.26);
    g.add(head);
    const beak = new THREE.Mesh(new THREE.ConeGeometry(0.035, 0.12, 8), new THREE.MeshStandardMaterial({ color: '#f2a23a', roughness: 0.6 }));
    beak.rotation.x = Math.PI / 2; beak.position.set(0, 0.15, 0.39);
    g.add(beak);
    const wings = [];
    for (const s of [-1, 1]) {
      const wg = new THREE.Group();
      wg.position.set(s * 0.12, 0.1, 0.02);
      const wing = new THREE.Mesh(new THREE.SphereGeometry(0.3, 12, 8), white);
      wing.scale.set(1.5, 0.12, 0.6);
      wing.position.x = s * 0.32;
      wg.add(wing);
      for (let i = 0; i < 3; i++) {
        const f = new THREE.Mesh(new THREE.ConeGeometry(0.055, 0.26, 6), white);
        f.rotation.z = -s * Math.PI / 2;
        f.position.set(s * (0.6 + i * 0.03), 0, -0.12 + i * 0.12);
        wg.add(f);
      }
      g.add(wg);
      wings.push({ wg, side: s });
    }
    const tail = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.34, 8), white);
    tail.rotation.x = Math.PI / 2; tail.position.set(0, 0.02, -0.36); tail.scale.y = 0.35;
    g.add(tail);
    return { g, wings, head };
  }

  const doveParts = buildDove();
  const dove = doveParts.g;
  const doveWings = doveParts.wings;
  dove.visible = false;
  // 부리에 문 소원 두루마리(빛나는 종이)
  const scroll = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.22, 8),
    new THREE.MeshStandardMaterial({ color: '#fff3c8', emissive: '#ffd86b', emissiveIntensity: 1.2, roughness: 0.4 }));
  scroll.rotation.z = Math.PI / 2; scroll.position.set(0, 0.08, 0.42);
  dove.add(scroll);
  const wishGlow = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8),
    new THREE.MeshBasicMaterial({ color: '#ffe9a8', transparent: true, opacity: 0.35, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
  wishGlow.position.set(0, 0.08, 0.42);
  dove.add(wishGlow);
  dove.scale.setScalar(1.5);
  fx.add(dove);

  // ── 분수대 둘레를 걷는 비둘기들 ─────────────────────────
  const walkers = [];
  const walkerCount = 5;
  for (let i = 0; i < walkerCount; i++) {
    const d = buildDove();
    const sc = 0.62 + (i % 3) * 0.06;
    d.g.scale.setScalar(sc);
    const st = {
      g: d.g, wings: d.wings, head: d.head, sc,
      ang: (i / walkerCount) * Math.PI * 2 + rnd() * 0.5,
      rad: 2.7 + rnd() * 1.5,
      speed: (0.18 + rnd() * 0.14) * (rnd() > 0.5 ? 1 : -1),
      phase: rnd() * 6.28,
      peck: 0, peckNext: 1.5 + rnd() * 4,
      hop: 0, hopNext: 3 + rnd() * 5
    };
    d.g.position.set(Math.cos(st.ang) * st.rad, 0, Math.sin(st.ang) * st.rad);
    fx.add(d.g);
    walkers.push(st);
  }

  let flyT = -1;
  let flyStart = 0;
  const flyDur = 6.5;
  function fly() {
    flyT = 0; flyStart = performance.now();
    dove.visible = true;
    dove.position.set(0, 1.1, 0);
    dove.rotation.set(0, 0, 0);
  }

  function update(dt, t) {
    // 분수대 둘레를 서성이는 비둘기들
    for (const w of walkers) {
      w.ang += w.speed * dt;
      w.rad += Math.sin(t * 0.6 + w.phase) * dt * 0.25;
      w.rad = Math.max(2.5, Math.min(4.4, w.rad));
      const px = Math.cos(w.ang) * w.rad, pz = Math.sin(w.ang) * w.rad;
      // 끄덕이며 걷기 • 가끔 쪼기 • 가끔 통통 뛰기
      w.peckNext -= dt;
      if (w.peckNext <= 0 && w.peck <= 0) { w.peck = 0.9; w.peckNext = 2.5 + Math.random() * 5; }
      if (w.peck > 0) w.peck -= dt;
      w.hopNext -= dt;
      if (w.hopNext <= 0 && w.hop <= 0) { w.hop = 0.45; w.hopNext = 4 + Math.random() * 6; }
      if (w.hop > 0) w.hop -= dt;
      const peck = w.peck > 0 ? Math.sin((1 - w.peck / 0.9) * Math.PI) : 0;
      const hop = w.hop > 0 ? Math.sin((1 - w.hop / 0.45) * Math.PI) : 0;
      const bob = Math.abs(Math.sin(t * 7 + w.phase)) * 0.012;
      w.g.position.set(px, 0.23 * w.sc + bob + hop * 0.1, pz);
      // 진행 방향으로 몸을 돌린다 (원의 접선)
      w.g.rotation.y = -w.ang - Math.PI / 2 * Math.sign(w.speed || 1);
      w.g.rotation.x = peck * 0.45;
      w.head.rotation.x = peck * 0.9;
      // 날개는 접어 두고, 통통 뛸 때만 살짝 편다
      for (const wg of w.wings) wg.wg.rotation.z = wg.side * (-1.28 + (hop > 0 ? 1.1 * hop : 0));
    }
    // 물속 보석 반짝임
    for (const g of gems) {
      const u = g.userData;
      // 던진 보석은 실제 시간 기준 0.7초 동안 포물선으로 물속에 들어간다
      let fall = 0;
      if (u.dropAt) {
        const el = (performance.now() - u.dropAt) / 1000;
        if (el < 0.7) fall = (1 - el / 0.7) * 1.6;
        else u.dropAt = 0;
      }
      g.position.y = u.baseY + fall * fall * 0.6 + (fall > 0 ? 0 : Math.sin(t * 2.1 + u.phase) * 0.045);
      g.rotation.y += dt * u.spin;
      g.rotation.z = Math.sin(t * 1.5 + u.phase) * 0.18;
      g.children[1].material.opacity = 0.45 + 0.3 * Math.sin(t * 3.2 + u.phase);
    }
    // 비둘기 비행 (프레임 속도와 무관하게 실제 시간 기준)
    if (flyT >= 0) {
      flyT = (performance.now() - flyStart) / 1000;
      const p = Math.min(1, flyT / flyDur);
      const e = 1 - Math.pow(1 - p, 2.2);
      const ang = flyT * 2.4;
      const rad = 0.4 + e * 5.2;
      dove.position.set(Math.cos(ang) * rad * 0.55, 1.15 + Math.pow(p, 1.25) * 11.5, Math.sin(ang) * rad * 0.55 + e * 1.2);
      dove.rotation.y = -ang + Math.PI / 2;
      dove.rotation.z = Math.sin(flyT * 6) * 0.1;
      const flap = Math.sin(flyT * 16) * 0.75;
      for (const w of doveWings) w.wg.rotation.z = w.side * (0.15 + flap);
      wishGlow.scale.setScalar(0.9 + Math.sin(flyT * 5) * 0.2);
      if (p >= 1) { flyT = -1; dove.visible = false; }
    }
  }

  return {
    group: fx, gems, dove, walkers,
    addGem, hydrate, fly, update,
    get flying() { return flyT >= 0; },
    get gemCount() { return gems.length; }
  };
}
