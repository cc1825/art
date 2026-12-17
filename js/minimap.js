// minimap.js — 실제 평면도 기반 2D 미니맵 (앞방/뒷방 10실 · 현재 위치·시야 방향·원클릭 워프)
import { slotTransform, slotCorners, localToWorld, worldToLocal } from './geometry.js';

export class Minimap {
  constructor(canvas, layout, slots, onWarp, surroundings) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.layout = layout;
    this.slots = slots;
    this.onWarp = onWarp;
    this.surroundings = surroundings || null;
    this.zones = [];
    this.bounds = null;
    this._build();
    canvas.addEventListener('click', (e) => this._click(e));
    canvas.addEventListener('pointerdown', (e) => e.stopPropagation());
    window.addEventListener('resize', () => this._build());
  }

  _build() {
    const pts = [];
    const r = this.layout.rotunda.radius;
    for (let i = 0; i < 12; i++) {
      pts.push([Math.cos(i / 12 * Math.PI * 2) * (r + 1.5), Math.sin(i / 12 * Math.PI * 2) * (r + 1.5)]);
    }
    this.zones = [];
    for (const s of this.slots) {
      const tf = slotTransform(s);
      const W = s.room.width, D = s.room.depth;
      const corners = slotCorners(s);
      corners.forEach((p) => pts.push(p));
      const zStart = D / 2, zEnd = s.distance - 8.1;
      if (zEnd > zStart) {
        const c = Math.cos(tf.rotY), sn = Math.sin(tf.rotY);
        const zc = (zStart + zEnd) / 2;
        pts.push([tf.x + zc * sn, tf.z + zc * c]);
        pts.push([tf.x - 2.6 * c + zStart * sn, tf.z + 2.6 * sn + zStart * c]);
        pts.push([tf.x + 2.6 * c + zStart * sn, tf.z - 2.6 * sn + zStart * c]);
      }
      const split = s.room.frontDepth ? {
        fd: s.room.frontDepth, bd: s.room.backDepth, pz: D / 2 - s.room.frontDepth
      } : null;
      this.zones.push({ slot: s, tf, corners, W, D, split });
    }
    const xs = pts.map((p) => p[0]), zs = pts.map((p) => p[1]);
    this.bounds = { minX: Math.min(...xs), maxX: Math.max(...xs), minZ: Math.min(...zs), maxZ: Math.max(...zs) };
  }

  _fit() {
    const cw = this.canvas.clientWidth, ch = this.canvas.clientHeight;
    const pad = 12;
    const b = this.bounds;
    const sx = (cw - pad * 2) / (b.maxX - b.minX);
    const sz = (ch - pad * 2) / (b.maxZ - b.minZ);
    const s = Math.min(sx, sz);
    const ox = pad + ((cw - pad * 2) - (b.maxX - b.minX) * s) / 2;
    const oz = pad + ((ch - pad * 2) - (b.maxZ - b.minZ) * s) / 2;
    return { s, ox, oz, to: (x, z) => [ox + (x - b.minX) * s, oz + (z - b.minZ) * s] };
  }

  _subRectLocal(z, which) {
    const { slot, split, W, D } = z;
    if (!split) return [[-W / 2, -D / 2], [W / 2, -D / 2], [W / 2, D / 2], [-W / 2, D / 2]];
    if (which === 'front') return [[-W / 2, split.pz], [W / 2, split.pz], [W / 2, D / 2], [-W / 2, D / 2]];
    return [[-W / 2, -D / 2], [W / 2, -D / 2], [W / 2, split.pz], [-W / 2, split.pz]];
  }

  _polyWorld(z, localPts) {
    return localPts.map(([lx, lz]) => localToWorld(z.tf, lx, lz));
  }

  draw(player) {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const cw = this.canvas.clientWidth, ch = this.canvas.clientHeight;
    if (!cw || !ch) return;
    if (this.canvas.width !== Math.round(cw * dpr)) {
      this.canvas.width = Math.round(cw * dpr);
      this.canvas.height = Math.round(ch * dpr);
    }
    const x = this.ctx;
    x.setTransform(dpr, 0, 0, dpr, 0, 0);
    x.clearRect(0, 0, cw, ch);
    const { to, s: scale } = this._fit();
    const currentZone = player.zoneId();

    x.fillStyle = 'rgba(74,108,62,0.20)';
    x.fillRect(0, 0, cw, ch);
    if (this.surroundings && this.surroundings.trees) {
      x.fillStyle = 'rgba(58,92,48,0.55)';
      for (const [tx, tz] of this.surroundings.trees) {
        const p = to(tx, tz);
        if (p[0] < -4 || p[1] < -4 || p[0] > cw + 4 || p[1] > ch + 4) continue;
        x.beginPath(); x.arc(p[0], p[1], 1.5, 0, Math.PI * 2); x.fill();
      }
    }

    // 로툰다
    const R = this.layout.rotunda.radius;
    const [cx, cz] = to(0, 0);
    const rr = R * scale;
    x.beginPath(); x.arc(cx, cz, rr, 0, Math.PI * 2);
    x.fillStyle = currentZone === 'rotunda' ? 'rgba(255,232,180,0.95)' : 'rgba(233,226,212,0.85)';
    x.fill();
    x.strokeStyle = 'rgba(255,255,255,0.45)'; x.lineWidth = 1; x.stroke();

    for (const z of this.zones) {
      const s = z.slot;
      const c = Math.cos(z.tf.rotY), sn = Math.sin(z.tf.rotY);
      const zStart = z.D / 2, zEnd = s.distance - 8.1;
      if (zEnd > zStart) {
        const a = to(z.tf.x + zStart * sn, z.tf.z + zStart * c);
        const b = to(z.tf.x + zEnd * sn, z.tf.z + zEnd * c);
        x.beginPath(); x.moveTo(...a); x.lineTo(...b);
        x.lineWidth = 4.6 * scale * 0.9;
        x.strokeStyle = 'rgba(214,206,190,0.6)'; x.stroke();
      }
      // 방 전체(기본)
      const poly = z.corners.map(([px, pz]) => to(px, pz));
      x.beginPath();
      poly.forEach((p, i) => (i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])));
      x.closePath();
      x.fillStyle = this._hexA(s.color || '#cccccc', s.outdoor ? 0.78 : 0.86);
      x.fill();
      x.lineWidth = 1; x.strokeStyle = 'rgba(255,255,255,0.4)'; x.stroke();

      if (z.split) {
        // 앞방/뒷방 구분선 + 현재 방 하이라이트
        const curFront = currentZone === s.id, curBack = currentZone === s.id + '-b';
        if (curFront || curBack) {
          const loc = this._subRectLocal(z, curBack ? 'back' : 'front');
          const wp = this._polyWorld(z, loc).map(([px, pz]) => to(px, pz));
          x.beginPath();
          wp.forEach((p, i) => (i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])));
          x.closePath();
          x.fillStyle = 'rgba(255,226,160,0.92)'; x.fill();
          x.lineWidth = 1.8; x.strokeStyle = '#ffd479'; x.stroke();
        }
        const a1 = to(...localToWorld(z.tf, -z.W / 2, z.split.pz));
        const a2 = to(...localToWorld(z.tf, z.W / 2, z.split.pz));
        x.beginPath(); x.moveTo(...a1); x.lineTo(...a2);
        x.strokeStyle = 'rgba(30,30,36,0.5)'; x.lineWidth = 1; x.setLineDash([3, 2]); x.stroke(); x.setLineDash([]);
        // 비밀 문 표시 (1~4관은 한쪽 옆 문 1개, 5관 온실은 가벽 양옆 유리문 2개)
        const gaps = (s._doorGaps && s._doorGaps.length) ? s._doorGaps : [{ x: 0 }];
        x.fillStyle = '#ffe9a8';
        for (const g of gaps) {
          const dc = to(...localToWorld(z.tf, g.x, z.split.pz));
          x.beginPath(); x.arc(dc[0], dc[1], 1.8, 0, Math.PI * 2); x.fill();
        }
        // 라벨 대신 관의 보석: 방 가운데에 젬 색 보석을 그린다 (넘버링 없음)
        const gemCol = s.gemColor || s.color || '#dcd6c8';
        const cf = to(...localToWorld(z.tf, 0, z.split.pz + z.split.fd / 2));
        const cb = to(...localToWorld(z.tf, 0, z.split.pz - z.split.bd / 2));
        const gr = Math.max(3.2, Math.min(5.2, z.W * scale * 0.055));
        this._gem(cf[0], cf[1], gr, gemCol);
        this._gem(cb[0], cb[1], gr * 0.86, gemCol);
        if (z.W * scale > 30) {
          x.textAlign = 'center'; x.textBaseline = 'middle';
          x.font = '600 6.5px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
          x.fillStyle = 'rgba(20,22,26,0.66)';
          x.fillText(s.shortName || '', cf[0], cf[1] + gr + 7);
          const bs = (s.back && s.back.shortName) || '';
          if (bs) x.fillText(bs.length > 8 ? bs.slice(0, 8) : bs, cb[0], cb[1] + gr + 7);
        }
        continue;
      }

      // 정원 나무
      if (s.room.preset === 'garden' && s.room.trees) {
        x.fillStyle = 'rgba(38,64,32,0.75)';
        for (const [tx, tz] of s.room.trees) {
          const p = to(z.tf.x + tx * c + tz * sn, z.tf.z - tx * sn + tz * c);
          x.beginPath(); x.arc(p[0], p[1], 1.6, 0, Math.PI * 2); x.fill();
        }
      }
      const isCur = currentZone === s.id;
      if (isCur) {
        x.beginPath();
        poly.forEach((p, i) => (i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])));
        x.closePath(); x.fillStyle = 'rgba(255,226,160,0.92)'; x.fill();
        x.lineWidth = 2; x.strokeStyle = '#ffd479'; x.stroke();
      }
      const center = to(z.tf.x, z.tf.z);
      x.fillStyle = 'rgba(20,22,26,0.9)';
      x.font = '700 9px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
      x.textAlign = 'center'; x.textBaseline = 'middle';
      x.fillText(s.id === 'garden' ? '정원' : '', center[0], center[1] - 3);
    }

    x.fillStyle = 'rgba(30,32,36,0.85)';
    x.font = '700 9px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
    x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillText('로툰다', cx, cz);

    const [px, pz] = to(player.pos.x, player.pos.z);
    const yaw = player.yaw;
    x.save();
    x.translate(px, pz); x.rotate(-yaw);
    const cone = x.createRadialGradient(0, 0, 1, 0, 0, 26);
    cone.addColorStop(0, 'rgba(255,212,121,0.55)'); cone.addColorStop(1, 'rgba(255,212,121,0)');
    x.beginPath(); x.moveTo(0, 0); x.arc(0, 0, 26, -Math.PI / 2 - 0.55, -Math.PI / 2 + 0.55); x.closePath();
    x.fillStyle = cone; x.fill();
    x.beginPath(); x.moveTo(0, -5.4); x.lineTo(3.4, 3.6); x.lineTo(0, 1.8); x.lineTo(-3.4, 3.6); x.closePath();
    x.fillStyle = '#ffd479'; x.fill();
    x.strokeStyle = 'rgba(0,0,0,0.5)'; x.lineWidth = 1; x.stroke();
    x.restore();
  }

  // 보석 글리프 (넘버링 대신) — 관의 젬 색 다이아몬드
  _gem(x, y, r, hex) {
    const c = this.ctx;
    c.beginPath();
    c.moveTo(x, y - r); c.lineTo(x + r * 0.8, y); c.lineTo(x, y + r); c.lineTo(x - r * 0.8, y);
    c.closePath();
    c.fillStyle = hex; c.fill();
    c.strokeStyle = 'rgba(255,255,255,0.8)'; c.lineWidth = 0.9; c.stroke();
    c.beginPath();
    c.moveTo(x - r * 0.22, y - r * 0.55); c.lineTo(x + r * 0.12, y - r * 0.12); c.lineTo(x - r * 0.12, y + r * 0.12);
    c.closePath(); c.fillStyle = 'rgba(255,255,255,0.55)'; c.fill();
  }

  _hexA(hex, a) {
    const h = hex.replace('#', '');
    const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  }

  _click(e) {
    const rect = this.canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const { s, ox, oz, to } = this._fit();
    const b = this.bounds;
    const wx = b.minX + (mx - ox) / s, wz = b.minZ + (my - oz) / s;
    let bestZone = null, bestPt = null;
    // 정확히 어느 방(앞/뒷)인지 폴리곤으로 먼저 본다
    for (const z of this.zones) {
      const sub = z.split ? ['front', 'back'] : ['front'];
      for (const which of sub) {
        const loc = this._subRectLocal(z, which);
        const poly = this._polyWorld(z, loc).map(([px, pz]) => to(px, pz));
        if (this._inPoly(mx, my, poly)) {
          bestZone = which === 'back' ? z.slot.id + '-b' : z.slot.id;
          bestPt = { x: wx, z: wz };
          break;
        }
      }
      if (bestZone) break;
    }
    if (!bestZone) {
      let best = null, bestD = Infinity;
      for (const z of this.zones) {
        const c = to(z.tf.x, z.tf.z);
        const d = Math.hypot(c[0] - mx, c[1] - my);
        if (d < bestD) { bestD = d; best = z.slot; }
      }
      if (best) bestZone = best.id;
    }
    const [rx, rz] = to(0, 0);
    if (Math.hypot(rx - mx, rz - my) < this.layout.rotunda.radius * s) bestZone = 'rotunda';
    if (bestZone && this.onWarp) this.onWarp(bestZone, bestPt);
  }

  _inPoly(x, y, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [xi, yi] = poly[i], [xj, yj] = poly[j];
      if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) inside = !inside;
    }
    return inside;
  }
}
