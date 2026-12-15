// geometry.js — 슬롯 로컬 좌표 ↔ 월드 좌표 변환, 방사형 자동 확장, 충돌 영역 도우미
const D2R = Math.PI / 180;
const round2 = (v) => Math.round(v * 100) / 100;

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

/* ── 방 평면(폴리곤) ──────────────────────────────────────── */
// 방 하나의 월드 좌표 네 모서리. 미니맵·겹침 검사가 같은 값을 쓰도록 한 곳에서 만든다.
export function slotCorners(slot) {
  const tf = slotTransform(slot);
  const W = slot.room.width, D = slot.room.depth;
  return [[-W / 2, -D / 2], [W / 2, -D / 2], [W / 2, D / 2], [-W / 2, D / 2]]
    .map(([lx, lz]) => localToWorld(tf, lx, lz));
}

// 분리축 정리(SAT)로 두 볼록 사각형의 겹침 여부
export function polygonsOverlap(p1, p2) {
  for (const poly of [p1, p2]) {
    for (let i = 0; i < poly.length; i++) {
      const [x1, y1] = poly[i];
      const [x2, y2] = poly[(i + 1) % poly.length];
      let ax = -(y2 - y1), ay = (x2 - x1);
      const len = Math.hypot(ax, ay);
      if (!len) continue;
      ax /= len; ay /= len;
      let minA = Infinity, maxA = -Infinity, minB = Infinity, maxB = -Infinity;
      for (const [x, y] of p1) { const d = ax * x + ay * y; if (d < minA) minA = d; if (d > maxA) maxA = d; }
      for (const [x, y] of p2) { const d = ax * x + ay * y; if (d < minB) minB = d; if (d > maxB) maxB = d; }
      if (maxA < minB || maxB < minA) return false;
    }
  }
  return true;
}

// 레이아웃 전체에서 서로 겹치는 방 쌍 (검증용)
export function overlappingPairs(layout) {
  const slots = layout.slots;
  const bad = [];
  for (let i = 0; i < slots.length; i++) {
    for (let j = i + 1; j < slots.length; j++) {
      if (polygonsOverlap(slotCorners(slots[i]), slotCorners(slots[j]))) {
        bad.push([slots[i].id, slots[j].id]);
      }
    }
  }
  return bad;
}

/* ── 방사형 자동 확장 ──────────────────────────────────────────
   방의 로툰다 쪽 입구(+z)는 그대로 두고, 벽에 걸 작품이 늘어나면 방이 바깥쪽(-z)으로 길어진다.
   · Wall-2 / Wall-3 (옆벽, 길이 = depth)에 걸린 작품 간격이 minWallGap 보다 좁아지면 depth 를 늘린다.
   · Wall-1 / Wall-4 (앞뒤벽, 길이 = width)도 같은 규칙으로 width 를 늘린다.
   · depth 가 늘어난 만큼 방 중심(slot.distance)을 바깥으로 밀어 입구 거리(entranceDist)를 고정한다.
   · 방 안 가구·나무·조각은 입구 기준 위치를 유지하도록 늘어난 길이의 절반만큼 함께 바깥으로 옮긴다.
*/
export const DEFAULT_LAYOUT_RULES = { autoGrow: true, minWallGap: 0.9, maxDepth: 60, maxWidth: 48 };

function frameSpan(entry, arts) {
  const art = arts[entry.art] || {};
  const h = entry.height || art.defaultHeight || 2.2;
  const ratio = art.ratio || 0.8;
  return { u: entry.u == null ? 0.5 : entry.u, w: h * ratio };
}

// 벽 하나에 작품이 다 들어가려면 벽 길이가 얼마나 되어야 하는가
export function requiredWallLength(entries, arts, current, minGap) {
  if (!entries || entries.length < 2) return current;
  const items = entries.map((e) => frameSpan(e, arts)).sort((a, b) => a.u - b.u);
  let need = current;
  for (let i = 1; i < items.length; i++) {
    const du = items[i].u - items[i - 1].u;
    if (du <= 0.002) continue;         // 같은 자리에 겹쳐 걸린 경우는 계산에서 뺀다
    const span = (items[i].w + items[i - 1].w) / 2 + minGap;
    need = Math.max(need, span / du);
  }
  return need;
}

function shiftRoomContent(room, shift) {
  const move = (item) => {
    if (item && item.pos) item.pos[1] = round2(item.pos[1] + shift);
  };
  ['benches', 'tables', 'plinths', 'sculptures', 'flowerBeds', 'partitions'].forEach((key) => {
    (room[key] || []).forEach(move);
  });
  if (!room.portal || !room.portal.pos) return;
  room.portal.pos[1] = round2(room.portal.pos[1] + shift);
  (room.trees || []).forEach((t) => { t[1] = round2(t[1] + shift); });
}

export function prepareLayout(layout, arts = {}) {
  const out = JSON.parse(JSON.stringify(layout));
  const rules = Object.assign({}, DEFAULT_LAYOUT_RULES, (out.meta && out.meta.layoutRules) || {});
  out.meta = Object.assign({}, out.meta, { layoutRules: rules });

  for (const slot of out.slots) {
    const room = slot.room;
    const authored = { width: room.width, depth: room.depth, distance: slot.distance };
    let W = authored.width, D = authored.depth;

    if (rules.autoGrow) {
      const byWall = { 1: [], 2: [], 3: [], 4: [] };
      for (const a of room.artworks || []) {
        const n = Number(String(a.wall || 'Wall-1').replace(/[^0-9]/g, '')) || 1;
        if (byWall[n]) byWall[n].push(a);
      }
      W = Math.max(W,
        requiredWallLength(byWall[1], arts, W, rules.minWallGap),
        requiredWallLength(byWall[4], arts, W, rules.minWallGap));
      D = Math.max(D,
        requiredWallLength(byWall[2], arts, D, rules.minWallGap),
        requiredWallLength(byWall[3], arts, D, rules.minWallGap));
      W = Math.min(W, rules.maxWidth);
      D = Math.min(D, rules.maxDepth);
    }

    const deltaW = W - authored.width;
    const deltaD = D - authored.depth;
    const shift = deltaD / 2;                 // 늘어난 길이의 절반만큼 중심이 바깥으로 밀린다

    room.width = round2(W);
    room.depth = round2(D);
    slot.distance = round2(authored.distance + shift);
    if (shift > 0.001) shiftRoomContent(room, shift);

    slot.layout = {
      authoredWidth: authored.width,
      authoredDepth: authored.depth,
      authoredDistance: authored.distance,
      width: room.width,
      depth: room.depth,
      distance: slot.distance,
      // 로툰다 중심에서 방 입구(+z 벽)까지 — 확장해도 이 값은 그대로다
      entranceDist: round2(slot.distance - room.depth / 2),
      deltaWidth: round2(deltaW),
      deltaDepth: round2(deltaD),
      extended: deltaD > 0.01 || deltaW > 0.01
    };
  }
  return out;
}
