// avatar.js — 은서(Candy) 3D 캐릭터
//   단발머리(깔끔한 진갈색·검정) · 밝은 얼굴 · 하늘색 단정한 원피스(흰 칼라) · 흰 양말 · 남색 단화.
//   걷기(팔·다리 스윙) / 서 있을 때 숨쉬기·고개 돌리기 / 벤치에 앉기 / 별빛 친구 등에 올라타기 자세.
import * as THREE from '../vendor/three.module.js';

const std = (o) => new THREE.MeshStandardMaterial(o);
const D2R = Math.PI / 180;
const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

// 모델은 발끝 y=0, 정수리는 y≈1.12 (여기에 S 를 곱해 실제 키가 된다)
const S = 1.1;
const HIP = 0.50;                 // 모델 좌표의 골반 높이

export function createCandyAvatar(scene) {
  const root = new THREE.Group();
  root.name = 'candy-avatar';
  root.scale.setScalar(S);
  scene.add(root);

  const bob = new THREE.Group();          // 숨쉬기·걷기 흔들림·몸 기울기
  root.add(bob);

  // ── 재질 ────────────────────────────────────────────
  const skin = std({ color: '#f7d6bb', roughness: 0.62, metalness: 0.0 });
  const skinSoft = std({ color: '#f3c8ad', roughness: 0.7 });
  const hair = std({ color: '#241a15', roughness: 0.45, metalness: 0.12 });
  const hairHi = std({ color: '#3a2a22', roughness: 0.42, metalness: 0.14 });
  const topMat = std({ color: '#7fc9ec', roughness: 0.62 });      // 하늘색 상의
  const skirtMat = std({ color: '#5fb3dd', roughness: 0.6, side: THREE.DoubleSide });
  const white = std({ color: '#fdfcf8', roughness: 0.6 });
  const navy = std({ color: '#2b3350', roughness: 0.5 });
  const eyeMat = std({ color: '#221a18', roughness: 0.2, metalness: 0.1 });
  const glint = std({ color: '#ffffff', emissive: '#ffffff', emissiveIntensity: 0.7, roughness: 0.3 });
  const cheekMat = std({ color: '#f5a9a3', roughness: 0.8, transparent: true, opacity: 0.55 });
  const mouthMat = std({ color: '#b8576a', roughness: 0.55 });

  // ── 다리 ────────────────────────────────────────────
  const makeLeg = (side) => {
    const hip = new THREE.Group();
    hip.position.set(side * 0.068, HIP, 0);
    bob.add(hip);
    const thigh = new THREE.Mesh(new THREE.CapsuleGeometry(0.053, 0.175, 5, 10), skin);
    thigh.position.y = -0.10;
    hip.add(thigh);
    const knee = new THREE.Group();
    knee.position.y = -0.20;
    hip.add(knee);
    const calf = new THREE.Mesh(new THREE.CapsuleGeometry(0.046, 0.15, 5, 10), skin);
    calf.position.y = -0.085;
    knee.add(calf);
    // 흰 양말
    const sock = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.048, 0.11, 12), white);
    sock.position.y = -0.155;
    knee.add(sock);
    // 남색 단화 (앞코는 -z)
    const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.055, 0.155), navy);
    shoe.position.set(0, -0.225, -0.026);
    knee.add(shoe);
    const toe = new THREE.Mesh(new THREE.SphereGeometry(0.043, 10, 8), navy);
    toe.scale.set(1, 0.62, 0.9);
    toe.position.set(0, -0.235, -0.1);
    knee.add(toe);
    const strap = new THREE.Mesh(new THREE.BoxGeometry(0.088, 0.016, 0.03), navy);
    strap.position.set(0, -0.196, -0.03);
    knee.add(strap);
    return { hip, knee };
  };
  const legL = makeLeg(-1);
  const legR = makeLeg(1);

  // ── 몸통 · 하늘색 원피스 ────────────────────────────
  const torso = new THREE.Group();
  torso.position.y = HIP;
  bob.add(torso);
  const blouse = new THREE.Mesh(new THREE.CylinderGeometry(0.104, 0.122, 0.30, 16), topMat);
  blouse.position.y = 0.16;
  torso.add(blouse);
  const waist = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.108, 0.045, 16), skirtMat);
  waist.position.y = 0.032;
  torso.add(waist);
  const skirt = new THREE.Mesh(new THREE.CylinderGeometry(0.112, 0.185, 0.20, 20, 1, true), skirtMat);
  skirt.position.y = -0.08;
  torso.add(skirt);
  const hem = new THREE.Mesh(new THREE.TorusGeometry(0.183, 0.007, 6, 22), white);
  hem.rotation.x = Math.PI / 2;
  hem.position.y = -0.178;
  torso.add(hem);
  // 흰 칼라 + 단추
  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.064, 0.074, 0.026, 14), white);
  collar.position.y = 0.316;
  torso.add(collar);
  const front = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.17, 0.012), white);
  front.position.set(0, 0.235, -0.104);
  torso.add(front);
  for (let i = 0; i < 3; i++) {
    const btn = new THREE.Mesh(new THREE.SphereGeometry(0.0085, 8, 6), white);
    btn.position.set(0, 0.27 - i * 0.05, -0.113);
    torso.add(btn);
  }

  // ── 팔 ──────────────────────────────────────────────
  const makeArm = (side) => {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.112, 0.30, 0);
    torso.add(shoulder);
    // 짧은 하늘색 소매 (어깨에서 팔 위쪽을 감싼다)
    const sleeve = new THREE.Mesh(new THREE.CapsuleGeometry(0.053, 0.062, 5, 12), topMat);
    sleeve.position.y = -0.05;
    shoulder.add(sleeve);
    const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.038, 0.095, 5, 10), skin);
    upper.position.y = -0.105;
    shoulder.add(upper);
    const elbow = new THREE.Group();
    elbow.position.y = -0.185;
    shoulder.add(elbow);
    const fore = new THREE.Mesh(new THREE.CapsuleGeometry(0.032, 0.10, 5, 10), skin);
    fore.position.y = -0.065;
    elbow.add(fore);
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.042, 10, 8), skinSoft);
    hand.scale.set(0.9, 1.0, 0.75);
    hand.position.y = -0.14;
    elbow.add(hand);
    return { shoulder, elbow };
  };
  const armL = makeArm(-1);
  const armR = makeArm(1);

  // ── 목 · 머리 ───────────────────────────────────────
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.046, 0.07, 12), skinSoft);
  neck.position.y = 0.345;
  torso.add(neck);

  const head = new THREE.Group();
  head.position.y = 0.375;             // 몸통 기준 목 위
  torso.add(head);

  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.116, 22, 18), skin);
  skull.scale.set(1.0, 1.04, 0.96);
  skull.position.set(0, 0.1, -0.004);
  head.add(skull);
  // 귀
  for (const s of [-1, 1]) {
    const ear = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 8), skinSoft);
    ear.scale.set(0.55, 0.95, 0.75);
    ear.position.set(s * 0.112, 0.092, -0.004);
    head.add(ear);
  }

  // ── 단발머리 ────────────────────────────────────────
  //  뒤통수~정수리를 덮는 둥근 단발 + 이마 앞머리 + 뺨 옆 머리
  const backHair = new THREE.Mesh(new THREE.SphereGeometry(0.127, 22, 16, 0, Math.PI, 0.1, Math.PI * 0.66), hair);
  backHair.position.set(0, 0.103, 0.006);
  head.add(backHair);
  const crown = new THREE.Mesh(new THREE.SphereGeometry(0.126, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.36), hair);
  crown.position.set(0, 0.1, -0.002);
  head.add(crown);
  const nape = new THREE.Mesh(new THREE.SphereGeometry(0.108, 16, 12), hair);
  nape.scale.set(0.86, 0.66, 0.74);
  nape.position.set(0, 0.055, 0.03);
  head.add(nape);
  // 앞머리(이마를 덮는 가지런한 단발 앞머리)
  const fringe = new THREE.Mesh(new THREE.SphereGeometry(0.112, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.44), hair);
  fringe.scale.set(1.01, 0.82, 1.02);
  fringe.rotation.x = 0.42;
  fringe.position.set(0, 0.108, -0.012);
  head.add(fringe);
  // 앞머리 끝 가지런한 결 (작은 머리카락 조각 3개)
  for (let i = -1; i <= 1; i++) {
    const tip = new THREE.Mesh(new THREE.SphereGeometry(0.034, 10, 8), hairHi);
    tip.scale.set(0.72, 0.5, 0.55);
    tip.position.set(i * 0.045, 0.155, -0.088 - Math.abs(i) * 0.006);
    head.add(tip);
  }
  // 양옆 머리(턱선까지 오는 단발)
  for (const s of [-1, 1]) {
    const sideHair = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 12), hair);
    sideHair.scale.set(0.62, 1.55, 0.98);
    sideHair.position.set(s * 0.104, 0.062, 0.0);
    head.add(sideHair);
    const sideLow = new THREE.Mesh(new THREE.SphereGeometry(0.042, 10, 10), hairHi);
    sideLow.scale.set(0.7, 1.15, 0.95);
    sideLow.position.set(s * 0.098, 0.0, 0.012);
    head.add(sideLow);
  }
  // 머리 윤기
  const shine = new THREE.Mesh(new THREE.SphereGeometry(0.03, 10, 8), std({
    color: '#8e7a6c', roughness: 0.25, metalness: 0.3, transparent: true, opacity: 0.22
  }));
  shine.scale.set(1.5, 0.5, 1.1);
  shine.position.set(-0.03, 0.196, -0.108);
  head.add(shine);

  // ── 얼굴 ────────────────────────────────────────────
  for (const s of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.0165, 12, 10), eyeMat);
    eye.scale.set(1, 1.25, 0.7);
    eye.position.set(s * 0.044, 0.098, -0.103);
    head.add(eye);
    const glow = new THREE.Mesh(new THREE.SphereGeometry(0.0055, 8, 6), glint);
    glow.position.set(s * 0.044 + 0.006, 0.104, -0.115);
    head.add(glow);
    const brow = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.006, 0.007), hair);
    brow.position.set(s * 0.045, 0.132, -0.099);
    brow.rotation.z = s * 0.12;
    head.add(brow);
    const cheek = new THREE.Mesh(new THREE.SphereGeometry(0.022, 10, 8), cheekMat);
    cheek.scale.set(1.05, 0.72, 0.3);
    cheek.position.set(s * 0.066, 0.062, -0.096);
    head.add(cheek);
  }
  // 웃는 입
  const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.019, 0.0048, 6, 14, Math.PI), mouthMat);
  mouth.rotation.z = Math.PI;
  mouth.position.set(0, 0.062, -0.104);
  head.add(mouth);

  // ── 발밑 그림자 ─────────────────────────────────────
  const shadowTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const x = c.getContext('2d');
    const g = x.createRadialGradient(32, 32, 2, 32, 32, 31);
    g.addColorStop(0, 'rgba(0,0,0,0.55)');
    g.addColorStop(0.6, 'rgba(0,0,0,0.22)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  })();
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(0.72, 0.72), new THREE.MeshBasicMaterial({
    map: shadowTex, transparent: true, opacity: 0.5, depthWrite: false
  }));
  shadow.rotation.x = -Math.PI / 2;
  shadow.renderOrder = 2;
  scene.add(shadow);

  // ── 자세 상태 ───────────────────────────────────────
  const st = {
    facing: 0, phase: 0, t: 0, gait: 0,
    hipL: 0, hipR: 0, kneeL: 0, kneeR: 0,
    armLX: 0, armRX: 0, armLZ: 0, armRZ: 0, elbL: -0.25, elbR: -0.25,
    lean: 0, headX: 0, headY: 0, bobY: 0, roll: 0
  };
  const angLerp = (cur, target, k) => {
    let d = ((target - cur + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
    return cur + d * k;
  };

  let visible = true;

  /**
   * @param {number} dt
   * @param {{x:number,z:number,y:number,yaw:number,speed:number,moveYaw:number|null,
   *          pose:'walk'|'sit'|'ride', groundY:number}} s
   */
  function update(dt, s) {
    st.t += dt;
    const speed = Math.max(0, s.speed || 0);
    const gaitTo = clamp(speed / 2.6, 0, 1);
    st.gait += (gaitTo - st.gait) * Math.min(1, dt * 9);
    st.phase += speed * dt * 3.6;

    const pose = s.pose || 'walk';
    const sit = pose === 'sit' ? 1 : 0;
    const ride = pose === 'ride' ? 1 : 0;
    const k = Math.min(1, dt * 9);

    // 위치
    root.position.set(s.x, s.y || 0, s.z);
    // 방향: 걷는 중에는 나아가는 쪽, 서 있으면 보는 쪽
    let want = s.yaw;
    if (speed > 0.3 && s.moveYaw != null) want = s.moveYaw;
    st.facing = angLerp(st.facing, want, Math.min(1, dt * 8));
    root.rotation.y = st.facing;

    // ── 걷기 ──
    const swing = Math.sin(st.phase) * 0.5 * st.gait;
    const kneeBendL = -Math.max(0, -Math.sin(st.phase - 0.35)) * 0.85 * st.gait;
    const kneeBendR = -Math.max(0, Math.sin(st.phase - 0.35)) * 0.85 * st.gait;
    const breathe = Math.sin(st.t * 1.55);
    const idle = 1 - st.gait;

    // ── 자세별 목표 각도 ──
    let hipL = swing, hipR = -swing;
    let kneeL = kneeBendL - 0.03, kneeR = kneeBendR - 0.03;
    let armLX = -swing * 0.72 + Math.sin(st.t * 1.4) * 0.03 * idle;
    let armRX = swing * 0.72 + Math.sin(st.t * 1.4 + 1.2) * 0.03 * idle;
    let armLZ = -0.06, armRZ = 0.06;
    let elbL = -0.28 - st.gait * 0.12, elbR = -0.28 - st.gait * 0.12;
    let lean = st.gait * 0.06;
    let headX = -st.gait * 0.05, headY = 0;

    if (sit) {
      hipL = lerp(hipL, 1.38, 1); hipR = lerp(hipR, 1.38, 1);
      kneeL = -1.42; kneeR = -1.42;
      armLX = lerp(armLX, 0.62, 1); armRX = lerp(armRX, 0.62, 1);
      armLZ = -0.1; armRZ = 0.1;
      elbL = -0.55; elbR = -0.55;
      lean = 0.02;
      headX = 0.02;
      headY = Math.sin(st.t * 0.42) * 0.16;
    } else if (ride) {
      hipL = lerp(hipL, 1.0, 1); hipR = lerp(hipR, 1.0, 1);
      kneeL = -1.16; kneeR = -1.16;
      armLX = 0.85; armRX = 0.85;
      armLZ = -0.3; armRZ = 0.3;
      elbL = -0.45; elbR = -0.45;
      lean = 0.17;
      headX = -0.06;
      headY = Math.sin(st.t * 0.5) * 0.12;
    } else {
      // 서 있을 때: 고개를 천천히 돌리며 주변을 살핀다
      headY = (Math.sin(st.t * 0.42) * 0.3 + Math.sin(st.t * 0.17) * 0.14) * idle;
    }

    st.hipL = lerp(st.hipL, hipL, k); st.hipR = lerp(st.hipR, hipR, k);
    st.kneeL = lerp(st.kneeL, kneeL, k); st.kneeR = lerp(st.kneeR, kneeR, k);
    st.armLX = lerp(st.armLX, armLX, k); st.armRX = lerp(st.armRX, armRX, k);
    st.armLZ = lerp(st.armLZ, armLZ, k); st.armRZ = lerp(st.armRZ, armRZ, k);
    st.elbL = lerp(st.elbL, elbL, k); st.elbR = lerp(st.elbR, elbR, k);
    st.lean = lerp(st.lean, lean, k);
    st.headX = lerp(st.headX, headX, k); st.headY = angLerp(st.headY, headY, k);

    legL.hip.rotation.x = st.hipL;
    legR.hip.rotation.x = st.hipR;
    legL.hip.rotation.z = sit || ride ? -0.06 : 0;
    legR.hip.rotation.z = sit || ride ? 0.06 : 0;
    legL.knee.rotation.x = st.kneeL;
    legR.knee.rotation.x = st.kneeR;
    if (ride) {
      legL.hip.rotation.z = -0.5;
      legR.hip.rotation.z = 0.5;
      legL.hip.rotation.y = 0.12;
      legR.hip.rotation.y = -0.12;
    } else {
      legL.hip.rotation.y = 0;
      legR.hip.rotation.y = 0;
    }

    armL.shoulder.rotation.x = st.armLX;
    armR.shoulder.rotation.x = st.armRX;
    armL.shoulder.rotation.z = st.armLZ;
    armR.shoulder.rotation.z = st.armRZ;
    armL.elbow.rotation.x = st.elbL;
    armR.elbow.rotation.x = st.elbR;

    head.rotation.y = st.headY;
    head.rotation.x = st.headX;
    torso.rotation.x = st.lean;
    // 숨쉬기 + 걷기 상하 흔들림
    st.bobY = lerp(st.bobY, Math.abs(Math.sin(st.phase)) * 0.022 * st.gait + breathe * 0.004 * idle, k);
    bob.position.y = st.bobY;
    torso.scale.y = 1 + breathe * 0.012 * idle;
    torso.rotation.z = Math.sin(st.t * 1.1) * 0.012 * idle;

    // 그림자: 발밑, 날아오르면 작고 옅게
    const alt = Math.max(0, (s.y || 0));
    shadow.position.set(s.x, (s.groundY || 0) + 0.012, s.z);
    const sc = 1 + alt * 0.06;
    shadow.scale.set(sc, sc, sc);
    shadow.material.opacity = 0.5 / (1 + alt * 0.55);
  }

  function setVisible(v) {
    visible = !!v;
    root.visible = visible;
    shadow.visible = visible;
  }

  return {
    root, shadow, model: root,
    head, torso, bob,
    height: 1.12 * S,
    hipY: HIP * S,
    seatY: (seatTop) => (seatTop == null ? 0.52 : seatTop) - HIP * S,
    rideY: (mountTop) => (mountTop == null ? 0.50 : mountTop) - HIP * S,
    update, setVisible,
    get visible() { return visible; },
    get pose() { return { ...st }; }
  };
}
