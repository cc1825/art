// textures.js — 절차적 재질 텍스처 + 이미지 텍스처 지연 로더
import * as THREE from '../vendor/three.module.js';

function canvas2d(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return { c, x: c.getContext('2d') };
}
function rand(seed) {
  let s = seed || 12345;
  return () => (s = (s * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
}
function tex(c, rx = 1, ry = 1) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(rx, ry);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

export const TEX = {
  marble(base = '#ded6c6', vein = '#b9a98c', size = 512) {
    const { c, x } = canvas2d(size, size);
    x.fillStyle = base; x.fillRect(0, 0, size, size);
    const r = rand(7);
    for (let i = 0; i < 26; i++) {
      const g = x.createRadialGradient(r() * size, r() * size, 4, r() * size, r() * size, size * 0.4);
      g.addColorStop(0, 'rgba(255,255,255,0.10)');
      g.addColorStop(1, 'rgba(255,255,255,0)');
      x.fillStyle = g; x.fillRect(0, 0, size, size);
    }
    x.strokeStyle = vein; x.globalAlpha = 0.35;
    for (let i = 0; i < 40; i++) {
      x.lineWidth = 0.6 + r() * 1.8;
      x.beginPath();
      let px = r() * size, py = r() * size;
      x.moveTo(px, py);
      for (let k = 0; k < 4; k++) {
        px += (r() - 0.5) * 180; py += (r() - 0.5) * 180;
        x.quadraticCurveTo(px + (r() - 0.5) * 40, py + (r() - 0.5) * 40, px, py);
      }
      x.stroke();
    }
    x.globalAlpha = 1;
    return tex(c);
  },

  tiles(a = '#a9764f', b = '#8f5f3d', n = 4, grout = 'rgba(60,40,28,0.55)') {
    const S = 512, { c, x } = canvas2d(S, S);
    const r = rand(21), step = S / n;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      x.fillStyle = r() > 0.5 ? a : b;
      x.globalAlpha = 0.9 + r() * 0.1;
      x.fillRect(i * step, j * step, step, step);
    }
    x.globalAlpha = 1;
    for (let i = 0; i < n * 40; i++) {
      x.fillStyle = `rgba(0,0,0,${0.02 + r() * 0.05})`;
      x.fillRect(r() * S, r() * S, 18, 2);
    }
    x.strokeStyle = grout; x.lineWidth = 3;
    for (let i = 0; i <= n; i++) {
      x.beginPath(); x.moveTo(i * step, 0); x.lineTo(i * step, S); x.stroke();
      x.beginPath(); x.moveTo(0, i * step); x.lineTo(S, i * step); x.stroke();
    }
    return tex(c);
  },

  parquet(a = '#4a3524', b = '#3a291c') {
    const S = 512, { c, x } = canvas2d(S, S), r = rand(33);
    x.fillStyle = b; x.fillRect(0, 0, S, S);
    const rows = 6, h = (S - 2) / rows;
    for (let j = 0; j < rows; j++) {
      let start = -(j % 2) * 60;
      while (start < S) {
        const w = 90 + r() * 90;
        x.fillStyle = r() > 0.5 ? a : b;
        x.fillRect(start, j * h + 1, w - 2, h - 2);
        x.strokeStyle = 'rgba(0,0,0,0.35)'; x.lineWidth = 1.2;
        x.strokeRect(start, j * h + 1, w - 2, h - 2);
        x.strokeStyle = 'rgba(255,220,170,0.05)';
        for (let k = 0; k < 6; k++) {
          x.beginPath();
          x.moveTo(start + 3, j * h + 4 + k * (h / 6));
          x.lineTo(start + w - 4, j * h + 4 + k * (h / 6) + (r() - 0.5) * 3);
          x.stroke();
        }
        start += w;
      }
    }
    return tex(c);
  },

  concrete(a = '#b7b5b1', b = '#a8a6a2') {
    const S = 512, { c, x } = canvas2d(S, S), r = rand(51);
    x.fillStyle = a; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 9000; i++) {
      x.fillStyle = r() > 0.5 ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)';
      x.fillRect(r() * S, r() * S, 2, 2);
    }
    for (let i = 0; i < 26; i++) {
      x.fillStyle = b; x.globalAlpha = 0.06 + r() * 0.08;
      x.beginPath(); x.ellipse(r() * S, r() * S, 30 + r() * 90, 20 + r() * 60, r() * 3, 0, 7); x.fill();
    }
    x.globalAlpha = 1;
    return tex(c);
  },

  slate(base = '#4d5259') {
    const S = 512, { c, x } = canvas2d(S, S), r = rand(77);
    x.fillStyle = base; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 5000; i++) {
      const v = r();
      x.fillStyle = v > 0.5 ? 'rgba(255,255,255,0.045)' : 'rgba(0,0,0,0.10)';
      x.fillRect(r() * S, r() * S, 1 + r() * 3, 1 + r() * 2);
    }
    return tex(c);
  },

  hanji(base = '#d6c4a3') {
    const S = 512, { c, x } = canvas2d(S, S), r = rand(91);
    x.fillStyle = base; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 260; i++) {
      x.strokeStyle = r() > 0.5 ? 'rgba(255,255,255,0.09)' : 'rgba(120,95,55,0.10)';
      x.lineWidth = 0.7 + r();
      x.beginPath();
      const sy = r() * S;
      x.moveTo(0, sy);
      x.bezierCurveTo(S * 0.3, sy + (r() - 0.5) * 12, S * 0.6, sy + (r() - 0.5) * 12, S, sy + (r() - 0.5) * 8);
      x.stroke();
    }
    return tex(c);
  },

  plaster(base = '#e9e1d2') {
    const S = 256, { c, x } = canvas2d(S, S), r = rand(101);
    x.fillStyle = base; x.fillRect(0, 0, S, S);
    // 어두운 벽(밤빛 방 등)에서는 밝은 티가 티가 '반짝이는 금가루'처럼 보이지 않도록 강도를 낮춘다
    const hx = String(base).replace('#', '');
    const n = parseInt(hx.length === 3 ? hx.split('').map((q) => q + q).join('') : hx, 16) || 0;
    const lum = (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
    const lightA = 0.02 + 0.09 * Math.min(1, lum * 1.4);
    const darkA = 0.02 + 0.02 * (1 - lum);
    for (let i = 0; i < 2200; i++) {
      x.fillStyle = r() > 0.5 ? `rgba(255,255,255,${lightA.toFixed(3)})` : `rgba(0,0,0,${darkA.toFixed(3)})`;
      x.fillRect(r() * S, r() * S, 2, 2);
    }
    return tex(c);
  },

  grass(a = '#6f8f4e', b = '#5d7d42') {
    const S = 512, { c, x } = canvas2d(S, S), r = rand(123);
    x.fillStyle = a; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 2200; i++) {
      x.fillStyle = r() > 0.5 ? b : '#7ea259';
      x.globalAlpha = 0.5;
      x.beginPath(); x.ellipse(r() * S, r() * S, 8 + r() * 22, 5 + r() * 14, r() * 3, 0, 7); x.fill();
    }
    x.globalAlpha = 0.75;
    for (let i = 0; i < 3000; i++) {
      x.strokeStyle = r() > 0.5 ? 'rgba(140,175,95,0.5)' : 'rgba(70,100,50,0.45)';
      x.lineWidth = 1;
      const px = r() * S, py = r() * S;
      x.beginPath(); x.moveTo(px, py); x.lineTo(px + (r() - 0.5) * 4, py - 3 - r() * 5); x.stroke();
    }
    x.globalAlpha = 1;
    return tex(c);
  },

  gravel(a = '#cfc2a4', b = '#b8a98a') {
    const S = 512, { c, x } = canvas2d(S, S), r = rand(141);
    x.fillStyle = a; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 5200; i++) {
      x.fillStyle = r() > 0.5 ? b : '#ded2b6';
      x.globalAlpha = 0.5 + r() * 0.5;
      x.beginPath(); x.ellipse(r() * S, r() * S, 1.2 + r() * 3.2, 1 + r() * 2.4, r() * 3, 0, 7); x.fill();
    }
    x.globalAlpha = 1;
    return tex(c);
  },

  hedge(base = '#4e6b3a') {
    const S = 256, { c, x } = canvas2d(S, S), r = rand(161);
    x.fillStyle = base; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 1800; i++) {
      x.fillStyle = r() > 0.5 ? 'rgba(120,160,90,0.55)' : 'rgba(40,60,30,0.5)';
      x.beginPath(); x.ellipse(r() * S, r() * S, 2 + r() * 5, 1.5 + r() * 3.5, r() * 3, 0, 7); x.fill();
    }
    return tex(c);
  },

  sky(top = '#6fa8dc', mid = '#cfe3f2', bottom = '#eef2e6') {
    const { c, x } = canvas2d(8, 256);
    const g = x.createLinearGradient(0, 0, 0, 256);
    g.addColorStop(0, top); g.addColorStop(0.55, mid); g.addColorStop(1, bottom);
    x.fillStyle = g; x.fillRect(0, 0, 8, 256);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  },

  landscape() {
    const W = 512, H = 384, { c, x } = canvas2d(W, H), r = rand(181);
    const sky = x.createLinearGradient(0, 0, 0, H * 0.7);
    sky.addColorStop(0, '#b8d4e8'); sky.addColorStop(0.6, '#e6e0c8'); sky.addColorStop(1, '#f3e6bd');
    x.fillStyle = sky; x.fillRect(0, 0, W, H);
    x.fillStyle = 'rgba(255,250,220,0.85)';
    x.beginPath(); x.arc(W * 0.72, H * 0.3, 34, 0, 7); x.fill();
    for (let layer = 0; layer < 3; layer++) {
      x.fillStyle = ['#9db38c', '#7f9a72', '#5f7a57'][layer];
      x.beginPath();
      x.moveTo(0, H * (0.62 + layer * 0.06));
      for (let px = 0; px <= W; px += 24) {
        x.lineTo(px, H * (0.62 + layer * 0.06) - Math.sin(px * 0.01 + layer) * 22 - r() * 10);
      }
      x.lineTo(W, H); x.lineTo(0, H); x.closePath(); x.fill();
    }
    for (let i = 0; i < 24; i++) {
      const px = r() * W, py = H * (0.72 + r() * 0.2);
      x.fillStyle = '#3f5a3a';
      x.beginPath(); x.ellipse(px, py, 6 + r() * 8, 12 + r() * 16, 0, 0, 7); x.fill();
    }
    x.fillStyle = 'rgba(255,255,255,0.10)'; x.fillRect(0, 0, W, H);
    return tex(c);
  },

  water() {
    const S = 256, { c, x } = canvas2d(S, S);
    const g = x.createRadialGradient(S / 2, S / 2, 10, S / 2, S / 2, S / 2);
    g.addColorStop(0, '#9fc6d4'); g.addColorStop(0.7, '#6c9fb4'); g.addColorStop(1, '#4b7a90');
    x.fillStyle = g; x.fillRect(0, 0, S, S);
    return tex(c);
  },

  // 작품 라벨/플레이스홀더 카드 (GPU 메모리를 아끼려 256×330 로 작게 만든다)
  labelCard(title, artist, bg = '#2f3338', note = '') {
    const W = 176, H = 228, k = W / 480, { c, x } = canvas2d(W, H);
    x.fillStyle = bg; x.fillRect(0, 0, W, H);
    const hx = String(bg).replace('#', '');
    const n = parseInt(hx.length === 3 ? hx.split('').map((q) => q + q).join('') : hx, 16) || 0;
    const lum = (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
    const ink = lum > 0.55 ? 'rgba(32,30,26,0.92)' : 'rgba(255,255,255,0.94)';
    const ink2 = lum > 0.55 ? 'rgba(32,30,26,0.60)' : 'rgba(255,255,255,0.62)';
    const ink3 = lum > 0.55 ? 'rgba(32,30,26,0.38)' : 'rgba(255,255,255,0.4)';
    const g = x.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, lum > 0.55 ? 'rgba(255,255,255,0.16)' : 'rgba(255,255,255,0.10)');
    g.addColorStop(1, 'rgba(0,0,0,0.14)');
    x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.strokeStyle = lum > 0.55 ? 'rgba(0,0,0,0.16)' : 'rgba(255,255,255,0.16)';
    x.lineWidth = 1.5;
    x.strokeRect(22 * k, 22 * k, W - 44 * k, H - 44 * k);
    x.fillStyle = ink;
    x.textAlign = 'center';
    x.font = `600 ${Math.round(30 * k)}px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif`;
    const words = String(title).split(' ');
    let line = '', lines = [];
    for (const w of words) {
      const t2 = line ? line + ' ' + w : w;
      if (x.measureText(t2).width > W - 96 * k) { lines.push(line); line = w; } else line = t2;
    }
    if (line) lines.push(line);
    lines.slice(0, 4).forEach((ln, i) => x.fillText(ln, W / 2, H / 2 - 26 * k + i * 38 * k));
    x.fillStyle = ink2;
    x.font = `400 ${Math.round(20 * k)}px "Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif`;
    x.fillText(String(artist || ''), W / 2, H / 2 + 116 * k);
    if (note) {
      x.fillStyle = ink3;
      x.font = `400 ${Math.round(16 * k)}px system-ui,sans-serif`;
      x.fillText(note, W / 2, H - 56 * k);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  }
};

// ── 이미지 텍스처 지연 로더 ───────────────────────────────────────────
export class ImageLoader {
  constructor({ maxSize = 1024, concurrency = 3 } = {}) {
    this.maxSize = maxSize;
    this.concurrency = concurrency;
    this.running = 0;
    this.queue = [];
    this.cache = new Map();
    this.loadedCount = 0;
    this.failedCount = 0;
  }
  stats() { return { loaded: this.loadedCount, failed: this.failedCount, pending: this.queue.length + this.running }; }

  load(url, proxyUrl) {
    if (!url) return Promise.resolve(null);
    if (this.cache.has(url)) return this.cache.get(url);
    const p = new Promise((resolve) => {
      this.queue.push({ url, proxyUrl, resolve });
      this._pump();
    });
    // 실패한 요청을 영구 캐시하지 않는다 (한 번 실패하면 그 그림이 영원히 빈 액자로 남던 문제)
    p.then((res) => { if (!res) this.cache.delete(url); });
    this.cache.set(url, p);
    return p;
  }

  _pump() {
    while (this.running < this.concurrency && this.queue.length) {
      const job = this.queue.shift();
      this.running++;
      this._run(job).then((res) => {
        this.running--;
        if (res) this.loadedCount++; else this.failedCount++;
        job.resolve(res);
        this._pump();
      });
    }
  }

  async _run({ url, proxyUrl }) {
    // 일시적인 네트워크 실패(모바일에서 흔함)에 대비해 3번까지 다시 시도한다
    const attempts = 3;
    for (let i = 0; i < attempts; i++) {
      try {
        const img = await this._fetchImage(url).catch(() => (proxyUrl ? this._fetchImage(proxyUrl) : Promise.reject(new Error('no proxy'))));
        const tex = await this._toTexture(img);
        if (tex) return tex;
      } catch (e) { /* 다음 시도 */ }
      if (i < attempts - 1) await new Promise((r) => setTimeout(r, 400 * (i + 1)));
    }
    return null;
  }

  _fetchImage(url) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.decoding = 'async';
      let timer = null;
      img.onload = () => {
        // decoding='async' 는 onload 뒤에도 디코딩이 남아 있을 수 있어, 완전히 디코딩된 뒤에 넘긴다
        const done = () => resolve(img);
        if (img.decode) img.decode().then(done, done);
        else done();
      };
      img.onerror = () => reject(new Error('img error'));
      img.src = url;
      clearTimeout(timer);
      timer = setTimeout(() => reject(new Error('timeout')), 20000);
    });
  }

  async _toTexture(img) {
    const max = this.maxSize;
    const scale = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
    const w = Math.max(1, Math.round(img.naturalWidth * scale));
    const h = Math.max(1, Math.round(img.naturalHeight * scale));
    const { c, x } = canvas2d(w, h);
    x.drawImage(img, 0, 0, w, h);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.minFilter = THREE.LinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = false;
    t.anisotropy = 1;
    t.needsUpdate = true;
    return { texture: t, aspect: img.naturalWidth / img.naturalHeight, width: w, height: h };
  }
}
