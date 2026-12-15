// controls.js — 1인칭 이동, 충돌, 자동 웨이포인트 이동
import { pointInArea } from './geometry.js';

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;

const BOB_AMP = 0.025;        // 발걸음 흔들림 폭 (m)

export class Player {
  constructor(camera, layout, areas) {
    this.camera = camera;
    this.areas = areas;
    this.pos = { x: layout.player.start[0], z: layout.player.start[2] };
    this.yaw = (layout.player.yawDeg || 0) * Math.PI / 180;
    this.pitch = 0;
    this.eye = layout.player.eyeHeight || 1.65;
    this.seatedEye = layout.player.seatedEyeHeight || 1.14;
    this.mode = 'free';           // free | auto | seated
    this.vel = { x: 0, z: 0 };
    this.bob = 0;
    this.route = null;
    this.routeOnArrive = null;
    this.routeSpeed = 4.2;
    this.stuckTime = 0;
    this.seatedBase = null;
    this.onStandUp = null;        // 앉은 자리에서 자동으로 일어날 때 UI에 알린다
  }

  isWalkable(x, z) {
    for (const a of this.areas) if (pointInArea(a, x, z)) return true;
    return false;
  }

  currentArea() {
    let best = null;
    for (const a of this.areas) {
      if (pointInArea(a, this.pos.x, this.pos.z)) {
        if (!best || (a.kind === 'rect' && best.kind === 'circle')) best = a;
      }
    }
    return best;
  }

  zoneId() {
    const a = this.currentArea();
    return a ? a.zoneId : null;
  }

  /* 눈높이: 서 있을 때는 eyeHeight(1.65) ± 발걸음 흔들림, 앉았을 때는 seatedEyeHeight(1.14) 고정.
     bob 은 계속 커지는 누적값이므로 반드시 sin()으로 감싸 ±BOB_AMP 안에서만 움직인다. */
  eyeHeightNow() {
    if (this.mode === 'seated') return this.seatedEye;
    return this.eye + Math.sin(this.bob) * BOB_AMP;
  }

  applyCamera() {
    if (this.mode === 'seated' && this.seatedBase) {
      const p = this.seatedBase;
      this.camera.position.set(p.x, this.seatedEye, p.z);
      this.camera.rotation.set(this.pitch * 0.5, this.yaw, 0, 'YXZ');
      return;
    }
    this.camera.position.set(this.pos.x, this.eyeHeightNow(), this.pos.z);
    this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
  }

  look(dYaw, dPitch) {
    this.yaw -= dYaw;
    const lim = this.mode === 'seated' ? 0.55 : 1.15;
    this.pitch = clamp(this.pitch - dPitch, -lim, lim);
  }

  static wantsMove(input) {
    return !!(input && (input.forward || input.back || input.left || input.right));
  }

  update(dt, input) {
    if (this.mode === 'seated') {
      // 앉아 있어도 이동 입력이 들어오면 스스로 일어나서 그대로 걷는다
      if (Player.wantsMove(input)) this.standUp();
      else { this.applyCamera(); return; }
    }
    if (this.mode === 'auto') {
      this._updateAuto(dt);
      this.applyCamera();
      return;
    }
    const speed = (input && input.run ? 5.4 : 3.3);
    let fx = 0, fz = 0;
    if (input && input.forward) fz -= 1;
    if (input && input.back) fz += 1;
    if (input && input.left) fx -= 1;
    if (input && input.right) fx += 1;
    const len = Math.hypot(fx, fz);
    let targetVx = 0, targetVz = 0;
    if (len > 0) {
      fx /= len; fz /= len;
      // 카메라 기준 방향
      const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw);
      targetVx = (fx * cos + fz * sin) * speed;
      targetVz = (-fx * sin + fz * cos) * speed;
    }
    const k = 1 - Math.exp(-dt * 12);
    this.vel.x = lerp(this.vel.x, targetVx, k);
    this.vel.z = lerp(this.vel.z, targetVz, k);
    const moving = Math.hypot(this.vel.x, this.vel.z);
    if (moving > 0.05) this._move(this.vel.x * dt, this.vel.z * dt);
    this.bob += moving * dt * 3.2;
    this.applyCamera();
  }

  _move(dx, dz) {
    if (this.isWalkable(this.pos.x + dx, this.pos.z + dz)) {
      this.pos.x += dx; this.pos.z += dz;
      return true;
    }
    // 벽에 닿으면 축 단위로 미끄러진다
    if (Math.abs(dx) > 0.0001 && this.isWalkable(this.pos.x + dx, this.pos.z)) {
      this.pos.x += dx; return true;
    }
    if (Math.abs(dz) > 0.0001 && this.isWalkable(this.pos.x, this.pos.z + dz)) {
      this.pos.z += dz; return true;
    }
    return false;
  }

  walkTo(points, { speed = 4.4, onArrive = null } = {}) {
    // 앉은 채로 미니맵·작품을 누르면 먼저 일어선다
    if (this.mode === 'seated') this.standUp();
    this.route = points.map((p) => [p[0], p[1]]);
    this.routeSpeed = speed;
    this.routeOnArrive = onArrive;
    this.mode = 'auto';
    this.vel.x = this.vel.z = 0;
    this.stuckTime = 0;
  }

  _updateAuto(dt) {
    if (!this.route || !this.route.length) {
      this._finishRoute();
      return;
    }
    const [tx, tz] = this.route[0];
    let dx = tx - this.pos.x, dz = tz - this.pos.z;
    const dist = Math.hypot(dx, dz);
    if (dist < 0.55) {
      this.route.shift();
      if (!this.route.length) { this._finishRoute(); return; }
      return;
    }
    const step = Math.min(dist, this.routeSpeed * dt);
    dx = dx / dist * step;
    dz = dz / dist * step;
    const moved = this._move(dx, dz);
    if (!moved) {
      this.stuckTime += dt;
      if (this.stuckTime > 0.7) {
        // 막히면 경로를 비우고 종료 (안전장치)
        this.stuckTime = 0;
        this.route = null;
        this._finishRoute();
        return;
      }
    } else this.stuckTime = 0;
    // 걸어가는 방향으로 시선을 부드럽게 맞춘다
    const wantYaw = Math.atan2(-dx, -dz);
    const diff = ((wantYaw - this.yaw + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
    this.yaw += diff * Math.min(1, dt * 4.5);
    this.pitch = lerp(this.pitch, 0, Math.min(1, dt * 3));
    this.bob += step * 4;
  }

  _finishRoute() {
    this.mode = 'free';
    this.vel.x = this.vel.z = 0;
    const cb = this.routeOnArrive;
    this.routeOnArrive = null;
    if (cb) cb();
  }

  faceTo(x, z) {
    const wantYaw = Math.atan2(-(x - this.pos.x), -(z - this.pos.z));
    const diff = ((wantYaw - this.yaw + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
    this.yaw += diff;
  }

  sit(seat) {
    this.seatInfo = seat;
    this.seatedBase = { x: seat.seatPos.x, z: seat.seatPos.z };
    this.pos.x = seat.seatPos.x;
    this.pos.z = seat.seatPos.z;
    this.yaw = seat.facing;
    this.pitch = -0.05;
    this.bob = 0;
    this.vel.x = this.vel.z = 0;
    this.route = null;
    this.mode = 'seated';
    this.applyCamera();
  }

  standUp() {
    const wasSeated = this.mode === 'seated';
    const seat = this.seatInfo;
    this.mode = 'free';
    this.seatedBase = null;
    this.pitch = 0;
    this.bob = 0;
    this.vel.x = this.vel.z = 0;
    let moved = false;
    // 벤치 긴 축 방향으로 비켜난다 (앉은 사람 바로 앞/뒤는 벤치가 막고 있다)
    if (wasSeated && seat) {
      const ax = -Math.cos(seat.facing), az = Math.sin(seat.facing);
      const base = (seat.len || 3) / 2 + 0.9;
      for (const s of [1, -1]) {
        for (const d of [base, base + 0.7]) {
          const px = this.pos.x + ax * s * d, pz = this.pos.z + az * s * d;
          if (this.isWalkable(px, pz)) { this.pos.x = px; this.pos.z = pz; moved = true; break; }
        }
        if (moved) break;
      }
    }
    // 그래도 못 나오면 앞쪽으로 시도
    if (!moved) {
      for (const d of [1.6, 2.3, 3.0, 1.0]) {
        const fx = -Math.sin(this.yaw) * d, fz = -Math.cos(this.yaw) * d;
        if (this.isWalkable(this.pos.x + fx, this.pos.z + fz)) {
          this.pos.x += fx; this.pos.z += fz;
          break;
        }
      }
    }
    this.seatInfo = null;
    this.applyCamera();
    if (wasSeated && typeof this.onStandUp === 'function') this.onStandUp();
  }
}
