// living.js — living/{작품ID}.mp4 가 있으면 벽면 3D 액자에서만 비디오 텍스처로 재생한다.
// 도슨트 패널은 언제나 원본 정지 명화(art.image)를 보여 준다. 움직이는 그림 ↔ 원본 정지 토글.
// 존재 여부는 living/manifest.json 목록으로 확인한다 (없는 파일을 404로 찌르지 않아 콘솔이 깨끗하다).
//   living/ 에 새 {작품ID}.mp4 를 넣을 때 manifest.json 의 files 배열에 "작품ID" 를 함께 적는다.
import * as THREE from '../vendor/three.module.js';

export class LivingManager {
  constructor({ frameByArt, renderer }) {
    this.frameByArt = frameByArt;
    this.renderer = renderer;
    this.manifestPromise = null;
    this.fileSet = new Set();
    this.items = new Map();       // artId -> { video, tex, frames, active }
    this.enabled = true;
    this.onChange = null;
  }

  loadManifest() {
    if (this.manifestPromise) return this.manifestPromise;
    this.manifestPromise = fetch('living/manifest.json', { cache: 'no-store' })
      .then((r) => (r.ok ? r.json() : { files: [] }))
      .then((j) => {
        const files = Array.isArray(j) ? j : (j.files || []);
        this.fileSet = new Set(files.map((f) => String(f).replace(/\.mp4$/i, '')));
        return this.fileSet;
      })
      .catch(() => this.fileSet);
    return this.manifestPromise;
  }

  exists(artId) {
    return this.loadManifest().then(() => this.fileSet.has(artId));
  }

  async ensure(artId) {
    if (this.items.has(artId)) {
      if (this.enabled) this._apply(artId, true);
      return this.items.get(artId);
    }
    const frames = this.frameByArt[artId] || [];
    if (!frames.length) return null;
    const ok = await this.exists(artId);
    if (!ok) return null;
    const video = document.createElement('video');
    video.src = `living/${encodeURIComponent(artId)}.mp4`;
    video.muted = true; video.loop = true; video.playsInline = true;
    video.crossOrigin = 'anonymous';
    video.preload = 'auto';
    const tex = new THREE.VideoTexture(video);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    const item = { video, tex, frames, active: false };
    this.items.set(artId, item);
    if (this.enabled) this._apply(artId, true);
    return item;
  }

  _apply(artId, on) {
    const item = this.items.get(artId);
    if (!item) return;
    for (const f of item.frames) {
      const ud = f.userData;
      if (on) {
        if (!ud.__stillMap && ud.planeMat.map) ud.__stillMap = ud.planeMat.map;
        ud.planeMat.map = item.tex;
        ud.planeMat.color.set('#ffffff');
        ud.planeMat.needsUpdate = true;
        ud.livingActive = true;
      } else {
        if (ud.__stillMap) { ud.planeMat.map = ud.__stillMap; ud.planeMat.color.set('#ffffff'); ud.planeMat.needsUpdate = true; }
        ud.livingActive = false;
      }
    }
    item.active = on;
    if (on) { item.video.play().catch(() => { }); } else { try { item.video.pause(); } catch (e) { /* noop */ } }
  }

  setEnabled(on) {
    this.enabled = !!on;
    for (const artId of this.items.keys()) this._apply(artId, this.enabled);
    if (this.onChange) this.onChange(this);
  }

  tick() {
    for (const it of this.items.values()) {
      if (it.active && it.video.readyState >= 2) it.tex.needsUpdate = true;
    }
  }

  has(artId) { return this.items.has(artId); }
  get activeCount() {
    let n = 0;
    for (const it of this.items.values()) if (it.active) n++;
    return n;
  }
  stats() {
    return { available: [...this.items.keys()], active: this.activeCount, enabled: this.enabled };
  }
}
