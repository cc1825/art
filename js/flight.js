// flight.js — 별빛 친구 등에 타고 날아다니기(탑승 비행)
//   탑승하면 화면 우상단의 별빛 친구가 탈것 크기로 은서 앞에 내려와, 은서가 그 등에 올라탄다.
//   바닥에서 공중(2.2~3.8m)으로 부드럽게 떠올라 전시실·정원을 위에서 구경한다.
//   벽·천장·비밀 문 경계는 그대로 지키고(영역·문 판정), 내리면 은서가 바닥에 서고 친구는 도슨트 자리로 돌아간다.
export const FLY = {
  minAlt: 2.2,
  maxAlt: 3.8,
  cruise: 2.75,
  speed: 5.4,
  runSpeed: 7.4,
  climbRate: 1.9,     // ▲ 버튼(키) 초당 상승 m
  lookClimb: 2.0,     // 앞으로 나아가며 올려다볼 때 상승 계수
  rise: 2.6,          // 탑승 직후 떠오르는 속도
  land: 3.2,          // 내릴 때 내려오는 속도
  mountTop: 0.46      // 별빛 친구 등 높이(모델 스케일 1.1 기준)
};

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;

export function createFlight({ player, camera, friend, avatar, flyableAt, ui, input }) {
  const state = {
    mode: 'off',        // off | rise | fly | land
    alt: 0,
    wish: FLY.cruise,
    vx: 0,
    vz: 0,
    t: 0,
    bank: 0,
    lean: 0,
    up: false,
    down: false,
    cb: null
  };
  let onStateChange = null;

  const isFlying = () => state.mode === 'rise' || state.mode === 'fly' || state.mode === 'land';

  function enter() {
    if (isFlying()) return false;
    if (player.mode === 'seated') { player.standUp(); if (ui.hideSitCard) ui.hideSitCard(); }
    if (player.mode === 'auto') { player.route = null; player.routeOnArrive = null; }
    player.mode = 'fly';
    player.view = 'third';
    player.alt = 0.3;
    player.pitch = Math.min(0.04, player.pitch - 0.1);   // 살짝 내려다보며 떠오른다
    state.mode = 'rise';
    state.alt = 0.3;
    state.wish = FLY.cruise;
    state.vx = state.vz = 0;
    state.cb = null;
    friend.setMounted(true);
    friend.setMountPose({ x: player.pos.x, y: state.alt, z: player.pos.z, yaw: player.yaw });
    friend.say('올라타! 별빛 날개 타고 미술관 위를 날아 보자! ✨', 4200);
    if (ui.toast) ui.toast('🪽 별빛 친구 등에 올라탔어요 · ▲▼ 로 높이를 바꿔요');
    if (onStateChange) onStateChange(true);
    return true;
  }

  /** 내리기 — needCb 는 착지 후 이어서 할 일(예: 벤치로 걸어가 앉기) */
  function land(cb) {
    if (state.mode === 'off') { if (cb) cb(); return false; }
    if (state.mode === 'land') { state.cb = cb || state.cb; return false; }
    state.mode = 'land';
    state.cb = cb || null;
    state.up = state.down = false;
    friend.say('착륙! 이제 걸어서 구경하자 🚶', 2600);
    if (onStateChange) onStateChange(false);
    return true;
  }

  function finishLanding() {
    state.mode = 'off';
    state.alt = 0;
    state.vx = state.vz = 0;
    player.alt = 0;
    if (player.mode === 'fly') player.mode = 'free';
    friend.setMounted(false);
    player.applyCamera();
    const cb = state.cb;
    state.cb = null;
    if (ui.toast) ui.toast('🚶 내렸어요 · 다시 걸어서 구경해요');
    if (onStateChange) onStateChange(false);
    if (cb) cb();
  }

  /** 바로 내리기(순간이동·미니맵 이동처럼 비행을 끊어야 할 때) */
  function reset(quiet) {
    if (state.mode === 'off') return false;
    state.mode = 'land';
    state.alt = 0.01;
    state.cb = null;
    state.up = state.down = false;
    const toastFn = ui.toast;
    if (quiet) ui.toast = () => { };
    finishLanding();
    ui.toast = toastFn;
    return true;
  }

  function pressed(k) { return !!(input && input[k]); }

  function update(dt) {
    if (state.mode === 'off') return;
    state.t += dt;

    // ── 이동 입력 (카메라 기준) ──────────────────────────
    let fx = 0, fz = 0;
    if (state.mode !== 'land') {
      if (pressed('forward')) fz -= 1;
      if (pressed('back')) fz += 1;
      if (pressed('left')) fx -= 1;
      if (pressed('right')) fx += 1;
    }
    const len = Math.hypot(fx, fz);
    let tvx = 0, tvz = 0;
    const spd = pressed('run') ? FLY.runSpeed : FLY.speed;
    if (len > 0) {
      fx /= len; fz /= len;
      const sin = Math.sin(player.yaw), cos = Math.cos(player.yaw);
      tvx = (fx * cos + fz * sin) * spd;
      tvz = (-fx * sin + fz * cos) * spd;
    }
    const k = 1 - Math.exp(-dt * 5);
    state.vx = lerp(state.vx, tvx, k);
    state.vz = lerp(state.vz, tvz, k);

    if (Math.abs(state.vx) > 0.02 || Math.abs(state.vz) > 0.02) {
      const nx = player.pos.x + state.vx * dt;
      const nz = player.pos.z + state.vz * dt;
      if (flyableAt(nx, nz)) { player.pos.x = nx; player.pos.z = nz; }
      else if (flyableAt(nx, player.pos.z)) { player.pos.x = nx; state.vz *= 0.4; }
      else if (flyableAt(player.pos.x, nz)) { player.pos.z = nz; state.vx *= 0.4; }
      else { state.vx *= 0.2; state.vz *= 0.2; }
    }

    // ── 고도 ────────────────────────────────────────────
    if (state.mode === 'rise') {
      state.wish = FLY.cruise;
      state.alt = Math.min(FLY.cruise, state.alt + FLY.rise * dt);
      if (state.alt >= FLY.cruise - 0.05) { state.alt = FLY.cruise; state.mode = 'fly'; }
    } else if (state.mode === 'fly') {
      const climb = (state.up ? 1 : 0) - (state.down ? 1 : 0);
      const lookUp = (fz < -0.1 ? 1 : 0) * Math.sin(player.pitch) * FLY.lookClimb;
      state.wish = clamp(state.wish + climb * FLY.climbRate * dt + lookUp * dt, FLY.minAlt, FLY.maxAlt);
      state.alt += (state.wish - state.alt) * Math.min(1, dt * 3.2);
      state.alt = clamp(state.alt, FLY.minAlt - 0.05, FLY.maxAlt + 0.05);
    } else if (state.mode === 'land') {
      state.alt = Math.max(0, state.alt - FLY.land * dt);
      if (state.alt <= 0.02) { finishLanding(); return; }
    }

    player.alt = state.alt;

    // ── 자세(기울임) ────────────────────────────────────
    const fwdAmt = clamp(-fz, -1, 1) * (len > 0 ? 1 : 0);
    const sideAmt = clamp(fx, -1, 1) * (len > 0 ? 1 : 0);
    state.lean = lerp(state.lean, 0.06 + fwdAmt * 0.12, Math.min(1, dt * 4));
    state.bank = lerp(state.bank, -sideAmt * 0.26, Math.min(1, dt * 4));

    // ── 별빛 친구(탈것) 자세 ────────────────────────────
    const bobY = state.mode === 'fly' ? Math.sin(state.t * 1.7) * 0.05 : 0;
    const fdx = -Math.sin(player.yaw), fdz = -Math.cos(player.yaw);
    friend.setMountPose({
      x: player.pos.x + fdx * 0.42,
      y: state.alt + bobY,
      z: player.pos.z + fdz * 0.42,
      yaw: player.yaw,
      pitch: state.lean,
      roll: state.bank
    });

    // ── 은서 자세 ──────────────────────────────────────
    const rideY = state.alt + bobY + (avatar.rideY ? avatar.rideY(FLY.mountTop) : -0.05);
    player.applyCamera();
    flightPose.y = rideY;
  }

  // animate() 가 읽어 가는 은서 위치(고도)
  const flightPose = { y: 0 };

  return {
    FLY,
    state,
    enter, land, update, reset,
    set onStateChange(fn) { onStateChange = fn; },
    get on() { return isFlying(); },
    get flying() { return state.mode === 'fly' || state.mode === 'rise'; },
    get alt() { return state.alt; },
    get avatarY() { return flightPose.y; },
    pressUp(v) { state.up = !!v; },
    pressDown(v) { state.down = !!v; }
  };
}
