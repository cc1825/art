// geometry.js — 슬롯 로컬 좌표 ↔ 월드 좌표 변환과 충돌 영역 도우미
const D2R = Math.PI / 180;

export function slotTransform(slot) {
  const a = slot.angleDeg * D2R;
  // 로컬 +z 가 로툰다를 향하도록 회전
  return {
    angle: a,
    rotY: Math.atan2(-Math.cos(a), -Math.sin(a)),
    x: Math.cos(a) * slot.distance,
    z: Math.sin(a) * slot.distance
  };
}

export function localToWorld(tf, lx, lz) {
  const c = Math.cos(tf.rotY), s = Math.sin(tf.rotY);
  return [tf.x + lx * c + lz * s, tf.z - lx * s + lz * c];
}

export function worldToLocal(tf, wx, wz) {
  const dx = wx - tf.x, dz = wz - tf.z;
  const c = Math.cos(tf.rotY), s = Math.sin(tf.rotY);
  return [dx * c - dz * s, dx * s + dz * c];
}

export function pointInArea(area, x, z) {
  if (area.kind === 'circle') {
    const dx = x - area.c[0], dz = z - area.c[1];
    return dx * dx + dz * dz <= area.r * area.r;
  }
  const dx = x - area.c[0], dz = z - area.c[1];
  const c = Math.cos(area.rotY || 0), s = Math.sin(area.rotY || 0);
  const lx = dx * c - dz * s;
  const lz = dx * s + dz * c;
  return Math.abs(lx) <= area.halfW && Math.abs(lz) <= area.halfD;
}

export function areaDistance(area, x, z) {
  if (area.kind === 'circle') {
    return Math.max(0, Math.hypot(x - area.c[0], z - area.c[1]) - area.r);
  }
  const dx = x - area.c[0], dz = z - area.c[1];
  const c = Math.cos(area.rotY || 0), s = Math.sin(area.rotY || 0);
  const lx = Math.abs(dx * c - dz * s) - area.halfW;
  const lz = Math.abs(dx * s + dz * c) - area.halfD;
  return Math.max(0, Math.hypot(Math.max(0, lx), Math.max(0, lz)));
}
