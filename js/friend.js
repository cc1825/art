// friend.js — 날아다니는 3D 별빛 날개 친구 (어린이 도슨트)
// 참고 사진: 보라-블루~마젠타 그라데이션 몸, 고양이/표범 얼굴과 뾰족한 귀, 이마·가슴·앞발의 흰 초승달,
// 마디로 이어진 긴 꼬리의 흰 별·금빛 점, 양쪽의 넓은 깃털 날개.
import * as THREE from '../vendor/three.module.js';

const D2R = Math.PI / 180;
const std = (o) => new THREE.MeshStandardMaterial(o);

function gradientTex() {
  const c = document.createElement('canvas'); c.width = 64; c.height = 128;
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 64, 128);
  g.addColorStop(0.0, '#e05ac0');     // 머리·윗면 마젠타 핑크
  g.addColorStop(0.35, '#b44ad8');
  g.addColorStop(0.68, '#5d52e6');    // 중간 보라-블루
  g.addColorStop(1.0, '#3f55d8');     // 배 쪽 블루
  x.fillStyle = g; x.fillRect(0, 0, 64, 128);
  // 흐르는 듯한 3D프린팅 층 무늬
  x.globalAlpha = 0.10; x.strokeStyle = '#ffffff';
  for (let i = 0; i < 26; i++) { x.beginPath(); x.moveTo(0, i * 5 + 2); x.bezierCurveTo(20, i * 5, 44, i * 5 + 4, 64, i * 5 + 1); x.stroke(); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function wingTex() {
  const c = document.createElement('canvas'); c.width = 128; c.height = 64;
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 128, 64);
  g.addColorStop(0, '#5b4ee2');
  g.addColorStop(0.55, '#9a4fd8');
  g.addColorStop(1, '#e35ab6');
  x.fillStyle = g; x.fillRect(0, 0, 128, 64);
  x.globalAlpha = 0.16; x.strokeStyle = '#ffffff'; x.lineWidth = 2;
  for (let i = 0; i < 10; i++) { x.beginPath(); x.moveTo(0, i * 7); x.quadraticCurveTo(64, i * 7 + 8, 128, i * 7 + 3); x.stroke(); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// 흰 초승달 모양 (C자 아크)
function crescent(mat, r = 0.05, tube = 0.014, arc = 4.3) {
  const m = new THREE.Mesh(new THREE.TorusGeometry(r, tube, 8, 20, arc), mat);
  return m;
}

// 별 모양 (작은 흰 별)
function starShape(mat, r = 0.028) {
  const shape = new THREE.Shape();
  for (let i = 0; i < 10; i++) {
    const rad = i % 2 === 0 ? r : r * 0.45;
    const a = -Math.PI / 2 + i * Math.PI / 5;
    const px = Math.cos(a) * rad, py = Math.sin(a) * rad;
    if (i === 0) shape.moveTo(px, py); else shape.lineTo(px, py);
  }
  shape.closePath();
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 0.008, bevelEnabled: false });
  geo.center();
  return new THREE.Mesh(geo, mat);
}

function featherGeo(len = 0.5, wid = 0.16) {
  const s = new THREE.Shape();
  s.moveTo(0, 0);
  s.bezierCurveTo(len * 0.25, wid * 0.75, len * 0.72, wid * 0.8, len, wid * 0.12);
  s.bezierCurveTo(len * 0.82, -wid * 0.45, len * 0.3, -wid * 0.55, 0, 0);
  const g = new THREE.ShapeGeometry(s, 10);
  return g;
}

export function createStarFriend(camera) {
  const root = new THREE.Group();
  root.name = 'star-friend';
  camera.add(root);

  const bob = new THREE.Group();     // 상하 흔들림·기울임
  root.add(bob);
  const model = new THREE.Group();
  model.scale.setScalar(0.27);
  bob.add(model);

  const grad = gradientTex();
  const bodyMat = std({ map: grad, emissive: '#3a1f6e', emissiveIntensity: 0.22, metalness: 0.35, roughness: 0.3 });
  const pinkMat = std({ color: '#d95ac4', emissive: '#5a1a55', emissiveIntensity: 0.2, metalness: 0.35, roughness: 0.32 });
  const blueMat = std({ color: '#5350e0', emissive: '#181a5a', emissiveIntensity: 0.25, metalness: 0.35, roughness: 0.3 });
  const whiteMat = std({ color: '#fbf8ff', emissive: '#bfc4ff', emissiveIntensity: 0.35, roughness: 0.35 });
  const goldMat = std({ color: '#ffd24a', emissive: '#c98a10', emissiveIntensity: 0.55, metalness: 0.5, roughness: 0.3 });
  const darkMat = std({ color: '#1c1330', roughness: 0.3, metalness: 0.1 });
  const eyeMat = std({ color: '#120b22', roughness: 0.12, metalness: 0.2 });

  // ── 몸통 ────────────────────────────────────────────
  const body = new THREE.Mesh(new THREE.SphereGeometry(0.42, 24, 18), bodyMat);
  body.scale.set(1.0, 0.9, 1.22);
  model.add(body);

  // 가슴 초승달
  const chestCres = crescent(whiteMat, 0.075, 0.02, 4.4);
  chestCres.position.set(0, -0.1, 0.46);
  chestCres.rotation.z = 1.1;
  model.add(chestCres);
  // 몸통의 흰 별·금빛 점
  const bodyStars = [[-0.26, 0.2, 0.2], [0.28, 0.08, 0.16], [0.2, 0.22, -0.2]];
  bodyStars.forEach(([x, y, z], i) => {
    const st = starShape(whiteMat, 0.036 - (i % 2) * 0.008);
    st.position.set(x, y, z + 0.26);
    if (z < 0) st.position.z = z; else st.position.z = z + 0.16;
    st.lookAt(st.position.clone().multiplyScalar(2));
    model.add(st);
  });
  bodyStars.forEach(([x, y, z]) => {
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.022, 6, 5), goldMat);
    dot.position.set(x + 0.07, y - 0.05, z > 0 ? z + 0.26 : z - 0.02);
    model.add(dot);
  });

  // ── 머리 ────────────────────────────────────────────
  const head = new THREE.Group();
  head.position.set(0, 0.34, 0.3);
  model.add(head);
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.33, 22, 16), pinkMat);
  skull.scale.set(1.06, 0.94, 0.96);
  head.add(skull);
  // 볼·주둥이
  const muzzle = new THREE.Mesh(new THREE.SphereGeometry(0.16, 14, 10), std({ color: '#c45ad0', roughness: 0.4, metalness: 0.3 }));
  muzzle.position.set(0, -0.06, 0.26); muzzle.scale.set(1.15, 0.85, 0.8);
  head.add(muzzle);
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.045, 10, 8), darkMat);
  nose.position.set(0, -0.015, 0.39); nose.scale.set(1.2, 0.85, 0.8);
  head.add(nose);
  // 뾰족한 귀 2개
  for (const s of [-1, 1]) {
    const ear = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.3, 10), pinkMat);
    ear.position.set(s * 0.2, 0.28, -0.02);
    ear.rotation.z = -s * 0.3; ear.rotation.x = -0.1;
    head.add(ear);
    const inner = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.18, 8), std({ color: '#ffb2e4', emissive: '#7a2a6a', emissiveIntensity: 0.25, roughness: 0.4 }));
    inner.position.set(s * 0.2, 0.275, 0.03);
    inner.rotation.z = -s * 0.3; inner.rotation.x = -0.1;
    head.add(inner);
  }
  // 눈 (표범 같은 반짝이는 눈)
  for (const s of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.062, 12, 10), eyeMat);
    eye.position.set(s * 0.135, 0.04, 0.265);
    head.add(eye);
    const glint = new THREE.Mesh(new THREE.SphereGeometry(0.02, 8, 6), std({ color: '#ffffff', emissive: '#ffffff', emissiveIntensity: 0.9 }));
    glint.position.set(s * 0.135 + 0.02, 0.065, 0.315);
    head.add(glint);
    // 눈썹 위 표범 점
    for (let i = 0; i < 2; i++) {
      const dot = new THREE.Mesh(new THREE.SphereGeometry(0.014, 6, 5), goldMat);
      dot.position.set(s * (0.2 + i * 0.05), 0.16 - i * 0.045, 0.22);
      head.add(dot);
    }
  }
  // 이마의 흰 초승달
  const browCres = crescent(whiteMat, 0.075, 0.02, 4.2);
  browCres.position.set(0, 0.17, 0.265);
  browCres.rotation.z = -0.5;
  head.add(browCres);
  // 얼굴 별
  const cheekStar = starShape(whiteMat, 0.032);
  cheekStar.position.set(-0.22, -0.05, 0.2); cheekStar.rotation.y = -0.5;
  head.add(cheekStar);

  // ── 앞발 2개 (흰 초승달 무늬) ────────────────────────
  for (const s of [-1, 1]) {
    const paw = new THREE.Group();
    paw.position.set(s * 0.2, -0.3, 0.32);
    const leg = new THREE.Mesh(new THREE.CapsuleGeometry(0.085, 0.24, 6, 10), blueMat);
    leg.rotation.x = 1.15;
    leg.position.set(0, -0.05, 0.08);
    paw.add(leg);
    const toe = new THREE.Mesh(new THREE.SphereGeometry(0.1, 10, 8), pinkMat);
    toe.scale.set(1.1, 0.7, 1.2);
    toe.position.set(0, -0.15, 0.22);
    paw.add(toe);
    const mark = crescent(whiteMat, 0.038, 0.012, 4.2);
    mark.position.set(0, -0.09, 0.29);
    mark.rotation.x = -0.3; mark.rotation.z = 0.9;
    paw.add(mark);
    model.add(paw);
  }

  // ── 양쪽 넓은 깃털 날개 ──────────────────────────────
  const wtex = wingTex();
  const wingMats = [
    std({ map: wtex, color: '#ffffff', emissive: '#2a1a5a', emissiveIntensity: 0.28, metalness: 0.3, roughness: 0.4, side: THREE.DoubleSide }),
    std({ color: '#b455d6', emissive: '#3a1a55', emissiveIntensity: 0.25, metalness: 0.3, roughness: 0.42, side: THREE.DoubleSide }),
    std({ color: '#5a52e2', emissive: '#181a5a', emissiveIntensity: 0.28, metalness: 0.3, roughness: 0.42, side: THREE.DoubleSide })
  ];
  const wings = [];
  for (const s of [1, -1]) {
    const wg = new THREE.Group();                    // 어깨
    wg.position.set(s * 0.26, 0.16, -0.02);
    const flap = new THREE.Group();                  // 팔랑임 회전축
    wg.add(flap);
    const fan = 5;
    for (let i = 0; i < fan; i++) {
      const fg = featherGeo(0.56 - i * 0.035, 0.2);
      const f = new THREE.Mesh(fg, wingMats[i % wingMats.length]);
      // 날개 깃털을 부채꼴로 펼친다
      f.rotation.z = (i - (fan - 1) / 2) * 0.24;
      f.rotation.y = -0.12 * i;
      f.position.set(0, 0.03 * i, -0.05 * i);
      f.scale.x = s;                                // 왼쪽은 좌우 반전
      flap.add(f);
      // 깃털 끝 흰 별 장식 (깃털 하나에만)
      if (i === 2) {
        const st = starShape(whiteMat, 0.026);
        st.position.set(s * 0.34, 0.04, 0.04);
        flap.add(st);
      }
    }
    // 날개 앞쪽 덮개 깃 (3D 프린트 판처럼 넓은 깃털판)
    const plate = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 8), wingMats[1]);
    plate.scale.set(1.35, 0.16, 0.6);
    plate.position.set(s * 0.25, 0.0, -0.04);
    flap.add(plate);
    model.add(wg);
    wings.push({ wg, flap, side: s });
  }

  // ── 길게 이어진 마디 꼬리 ────────────────────────────
  const tailRoot = new THREE.Group();
  tailRoot.position.set(0, 0.06, -0.44);
  model.add(tailRoot);
  const segs = [];
  let parent = tailRoot;
  const N = 7;
  for (let i = 0; i < N; i++) {
    const seg = new THREE.Group();
    seg.position.set(0, i === 0 ? 0 : 0.02, i === 0 ? 0 : -0.2);
    const r = 0.2 - i * 0.012;
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 14, 10), i % 2 ? pinkMat : bodyMat);
    m.scale.set(0.95, 0.9, 1.08);
    seg.add(m);
    // 흰 별과 금빛 점 (마디마다 하나씩만 — 메쉬 수를 줄인다)
    if (i % 2 === 0) {
      const st = starShape(whiteMat, 0.036);
      st.position.set(0.05 * ((i % 3) - 1), r * 0.75, -0.04);
      st.rotation.x = -0.4; st.rotation.y = 0.4;
      seg.add(st);
    } else {
      const dot = new THREE.Mesh(new THREE.SphereGeometry(0.028, 6, 5), goldMat);
      dot.position.set(-0.05 + (i % 3) * 0.05, r * 0.65, -0.1);
      seg.add(dot);
    }
    parent.add(seg);
    parent = seg;
    segs.push(seg);
  }
  // 꼬리 끝의 작은 초승달 깃
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.26, 8), pinkMat);
  tip.rotation.x = -Math.PI / 2 - 0.35;
  tip.position.set(0, 0.1, -0.14);
  parent.add(tip);

  // ── 주변 반짝이 ─────────────────────────────────────
  const sparkles = [];
  for (let i = 0; i < 3; i++) {
    const sp = starShape(goldMat, 0.03);
    sp.position.set((i - 2) * 0.35, 0.3 + (i % 2) * 0.2, -0.2 - i * 0.1);
    model.add(sp);
    sparkles.push(sp);
  }

  // ── 상태 ────────────────────────────────────────────
  let enabled = true;
  let time = 0;
  let celebrateT = 0;
  let moveMix = 0;
  const pos = new THREE.Vector3(0.8, 0.45, -1.35);
  const vel = new THREE.Vector3();
  let sayText = '';
  let sayUntil = 0;
  const bubble = document.getElementById('friend-bubble');
  const tmpV = new THREE.Vector3();

  // ── 탑승(탈것) 모드 ─────────────────────────────────
  //  root 는 원래 camera 의 자식(화면에 붙은 도슨트). 탑승하면 scene 으로 옮겨
  //  월드 좌표에서 은서를 태우고, 내리면 다시 camera 로 돌아간다.
  const scene = camera.parent || camera;   // main 에서 scene.add(camera) 했으므로 parent 가 scene
  let mounted = false;
  let mountScale = 1.1;
  let mountPose = { x: 0, y: 0, z: 0, yaw: 0, roll: 0, pitch: 0 };
  let blendT = 1;                          // 0 → 1 : 카메라 자리에서 탈것 자리로 날아와 앉는다
  const blendFrom = new THREE.Vector3();
  let yawFrom = 0;

  function setMounted(on) {
    const want = !!on;
    if (want === mounted) return;
    if (want) {
      camera.updateMatrixWorld(true);
      root.updateMatrixWorld(true);
      root.getWorldPosition(blendFrom);
      yawFrom = root.rotation.y;
      blendT = 0;
      mounted = true;
      if (scene && scene !== camera) scene.attach(root);
    } else {
      mounted = false;
      if (camera) camera.attach(root);
      pos.set(0.8, 0.45, -1.35);
      root.rotation.set(0.06, -0.42, 0);
      root.position.copy(pos);
      model.scale.setScalar(0.27);
      blendT = 1;
    }
  }

  function setMountPose(p) {
    if (!p) return;
    mountPose.x = p.x; mountPose.y = p.y; mountPose.z = p.z;
    mountPose.yaw = p.yaw || 0;
    mountPose.roll = p.roll || 0;
    mountPose.pitch = p.pitch || 0;
  }

  function say(text, ms = 5200) {
    if (!enabled || !text) return;
    sayText = text;
    sayUntil = performance.now() + ms;
    if (bubble) {
      bubble.textContent = text;
      bubble.classList.remove('hidden');
      bubble.classList.add('show');
    }
  }
  function celebrate(msg) {
    celebrateT = 1.25;
    say(msg || '와! 정답이야! 💎 보석을 얻었어!', 3600);
  }
  function setEnabled(v) {
    enabled = !!v;
    root.visible = enabled;
    if (bubble) bubble.classList.toggle('hidden', !enabled);
  }

  function update(dt, camera, isMoving) {
    if (!enabled) { if (bubble) bubble.classList.add('hidden'); return; }
    time += dt;
    moveMix += ((isMoving ? 1 : 0) - moveMix) * Math.min(1, dt * 5);

    const narrow = window.innerWidth <= 768 || camera.aspect < 0.72;
    const mapHidden = document.body.classList.contains('map-hidden');

    if (mounted) {
      // ── 탑승: 은서를 태우고 월드 좌표를 따라간다 ──
      blendT = Math.min(1, blendT + dt * 3.0);
      const e = 1 - Math.pow(1 - blendT, 3);            // easeOutCubic
      const px = mountPose.x, py = mountPose.y, pz = mountPose.z;
      root.position.set(
        blendFrom.x + (px - blendFrom.x) * e,
        blendFrom.y + (py - blendFrom.y) * e,
        blendFrom.z + (pz - blendFrom.z) * e
      );
      const wantYaw = mountPose.yaw + Math.PI;          // 모델의 얼굴은 로컬 +z
      let d = ((wantYaw - yawFrom + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
      root.rotation.y = yawFrom + d * e;
      root.rotation.x = mountPose.pitch * 0.5;
      root.rotation.z = mountPose.roll;
      const cs = model.scale.x + (mountScale - model.scale.x) * Math.min(1, dt * 3.2);
      model.scale.setScalar(cs);
    } else {
      // 카메라 시야 기준 위치 (줌 FOV 에도 맞춘다)
      //  모바일(세로 화면 <=768px): 상단 미니맵·HUD·하단 버튼·조이스틱을 모두 피해 오른쪽 중단에 작게 띄운다.
      const dist = 1.4;
      const halfH = Math.tan(camera.fov * D2R / 2) * dist;
      const halfW = halfH * Math.max(0.5, camera.aspect);
      // 모바일에서 미니맵을 접으면(map-hidden) 우상단 빈 자리로 더 올라가 크게 보인다
      const ndcX = narrow ? (mapHidden ? 0.52 : 0.50) : 0.47;
      const ndcY = narrow ? (mapHidden ? 0.18 : 0.02) : 0.36;
      const tx = halfW * ndcX + Math.sin(time * 0.8) * (narrow ? 0.01 : 0.025);
      const ty = halfH * ndcY + Math.sin(time * 1.9) * (narrow ? 0.016 : 0.035) + moveMix * 0.02;
      const tz = -dist;
      // 부드럽게 따라오기 (스프링 감쇠)
      const k = 1 - Math.exp(-dt * 6);
      pos.x += (tx - pos.x) * k;
      pos.y += (ty - pos.y) * k;
      pos.z += (tz - pos.z) * k;
      root.position.copy(pos);
      // 크기: 모바일에서는 화면을 가리지 않도록 작게 (데스크톱 0.27)
      const scTo = narrow ? (mapHidden ? 0.105 : 0.09) : 0.27;
      const cs = model.scale.x + (scTo - model.scale.x) * Math.min(1, dt * 6);
      model.scale.setScalar(cs);
      root.rotation.y = -0.42 + Math.sin(time * 0.6) * 0.14 + moveMix * 0.06;
      root.rotation.x = 0.06 + Math.sin(time * 1.1) * 0.03;
      root.rotation.z = Math.sin(time * 0.9) * 0.05;
    }

    // 팔랑이는 날개 (탑승 중에는 힘차게 크게)
    const flapAmp = mounted ? 0.55 : 0.42 + moveMix * 0.14;
    const flap = Math.sin(time * (mounted ? 11.5 : (7.5 + moveMix * 2.5))) * flapAmp;
    for (const w of wings) {
      // 오른쪽(+1): 위아래로 크게, 왼쪽(-1): 대칭
      w.flap.rotation.z = w.side * (0.12 + flap * 0.55);
      w.flap.rotation.y = w.side * -0.1;
    }

    // 살랑살랑 마디 꼬리 — 뿌리부터 끝까지 파도처럼
    for (let i = 0; i < segs.length; i++) {
      const seg = segs[i];
      const amp = 0.11 + i * 0.028;
      seg.rotation.y = Math.sin(time * 3.4 - i * 0.72) * amp;
      seg.rotation.x = Math.sin(time * 2.1 - i * 0.5) * amp * 0.35 - 0.04;
      seg.rotation.z = Math.cos(time * 2.6 - i * 0.6) * amp * 0.35;
    }

    // 둥실둥실 + 축하 점프
    let jump = 0, spin = 0;
    if (celebrateT > 0) {
      celebrateT = Math.max(0, celebrateT - dt);
      const ct = 1.25 - celebrateT;
      jump = Math.abs(Math.sin(ct * 9)) * 0.09;
      spin = Math.sin(ct * 7) * 0.35;
      model.rotation.y = spin;
    } else {
      model.rotation.y += (0 - model.rotation.y) * Math.min(1, dt * 6);
    }
    bob.position.y = Math.sin(time * 1.7) * 0.035 + jump;
    bob.rotation.z = Math.sin(time * 1.3) * 0.06 - spin * 0.25;

    // 반짝이 회전
    for (let i = 0; i < sparkles.length; i++) {
      const sp = sparkles[i];
      sp.rotation.y += dt * 1.8;
      sp.position.y = 0.3 + (i % 2) * 0.2 + Math.sin(time * 2 + i) * 0.06;
    }

    // 말풍선 위치 (친구의 화면 좌표 위)
    if (bubble && !bubble.classList.contains('hidden')) {
      if (performance.now() > sayUntil) {
        bubble.classList.remove('show');
        bubble.classList.add('hidden');
      } else {
        camera.updateMatrixWorld(true);
        if (mounted) root.getWorldPosition(tmpV);
        else { tmpV.copy(pos); camera.localToWorld(tmpV); }
        tmpV.project(camera);
        const sx = (tmpV.x * 0.5 + 0.5) * window.innerWidth;
        const sy = (-tmpV.y * 0.5 + 0.5) * window.innerHeight;
        const narrowB = window.innerWidth <= 768;
        const halfBubble = narrowB ? Math.min(125, window.innerWidth * 0.3) : 150;
        const bx = Math.max(halfBubble, Math.min(window.innerWidth - halfBubble, sx - (narrowB ? 20 : 30)));
        // 말풍선이 별빛 친구 얼굴을 가리지 않도록 친구 머리 위에 띄운다 (모바일에선 상단 HUD 아래로).
        const bh = bubble.offsetHeight || 54;
        const radius = narrowB ? (document.body.classList.contains('map-hidden') ? 72 : 58) : 118;
        const by = Math.max(narrowB ? 200 : 96, sy - radius - bh);
        bubble.style.left = `${Math.round(bx)}px`;
        bubble.style.top = `${Math.round(by)}px`;
      }
    }
  }

  setEnabled(true);
  return {
    root, model, wings, tail: segs, bubble,
    update, say, celebrate, setEnabled,
    setMounted, setMountPose,
    set mountScale(v) { mountScale = v; },
    get mountScale() { return mountScale; },
    get mounted() { return mounted; },
    get enabled() { return enabled; },
    get saying() { return sayText && performance.now() < sayUntil; },
    get screenPos() {
      camera.updateMatrixWorld(true);
      tmpV.copy(pos); camera.localToWorld(tmpV); tmpV.project(camera);
      return { x: (tmpV.x * 0.5 + 0.5) * window.innerWidth, y: (-tmpV.y * 0.5 + 0.5) * window.innerHeight };
    },
    get screenRect() {
      camera.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(model);
      const xs = [], ys = [];
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
        tmpV.set(x, y, z).project(camera);
        xs.push((tmpV.x * 0.5 + 0.5) * window.innerWidth);
        ys.push((-tmpV.y * 0.5 + 0.5) * window.innerHeight);
      }
      const left = Math.min(...xs), right = Math.max(...xs), top = Math.min(...ys), bottom = Math.max(...ys);
      return { left: Math.round(left), right: Math.round(right), top: Math.round(top), bottom: Math.round(bottom),
        w: Math.round(right - left), h: Math.round(bottom - top) };
    }
  };
}
