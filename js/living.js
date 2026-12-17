// living.js — living/ 폴더의 움직이는 그림(mp4)을 벽면 3D 액자에서만 비디오 텍스처로 재생한다.
// 도슨트 패널은 언제나 원본 정지 명화(art.image)를 보여 준다. 움직이는 그림 ↔ 원본 정지 토글.
//
// 두 가지 쓰임:
//   1) 작품 기본 영상 — manifest.files 에 "작품ID" 가 있으면 living/{작품ID}.mp4 가 벽 액자에서 저절로 돈다.
//   2) 이야기별 영상 — manifest.stories 의 { art, id, title, memo, video } 를 도슨트의
//      '이 작품에 저장한 이야기' 목록에 라디오로 보여 주고, 고른 이야기의 영상이 벽 액자에서 재생된다.
// 존재 여부는 manifest 목록으로만 확인한다 (없는 파일을 404로 찌르지 않아 콘솔이 깨끗하다).
import * as THREE from '../vendor/three.module.js';

export class LivingManager {
  constructor({ frameByArt, renderer }) {
    this.frameByArt = frameByArt;
    this.renderer = renderer;
    this.manifestPromise = null;
    this.fileSet = new Set();
    this.stories = [];            // [{ id, art, title, memo, video, source }]
    this.items = new Map();       // key(artId 또는 storyId) -> { video, tex, frames, active, src }
    this.defaultKeys = new Map(); // artId -> manifest 파일 키
    this.selected = new Map();    // artId -> 선택한 이야기 id (null = 원본/기본 영상)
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
        const stories = (Array.isArray(j) ? [] : (j.stories || []));
        this.stories = stories.filter((s) => s && s.art).map((s) => ({
          id: String(s.id || s.art),
          art: String(s.art),
          title: String(s.title || '이야기'),
          memo: String(s.memo || ''),
          transcript: String(s.transcript || ''),
          video: s.video ? String(s.video) : null,
          audio: s.audio ? String(s.audio) : null,
          source: String(s.source || ''),
          ts: s.ts || null
        }));
        for (const id of this.fileSet) if (!this.defaultKeys.has(id)) this.defaultKeys.set(id, id);
        return this.fileSet;
      })
      .catch(() => this.fileSet);
    return this.manifestPromise;
  }

  exists(artId) {
    return this.loadManifest().then(() => this.fileSet.has(artId));
  }

  storiesFor(artId) {
    return this.stories.filter((s) => s.art === artId);
  }

  has(artId) { return this.items.has(this._key(artId, this.selected.get(artId))); }

  _key(artId, storyId) {
    return storyId ? `story:${storyId}` : `art:${artId}`;
  }

  _framesFor(artId) {
    return this.frameByArt[artId] || [];
  }

  _videoItem(key, src, frames) {
    if (this.items.has(key)) {
      const it = this.items.get(key);
      it.frames = frames;
      return it;
    }
    const video = document.createElement('video');
    video.src = src;
    video.muted = true; video.loop = true; video.playsInline = true;
    video.crossOrigin = 'anonymous';
    video.preload = 'auto';
    video.setAttribute('playsinline', '');
    const tex = new THREE.VideoTexture(video);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    const item = { video, tex, frames, active: false, src, __stillMap: null };
    this.items.set(key, item);
    return item;
  }

  // 작품 기본 영상 (manifest.files)
  async ensure(artId) {
    await this.loadManifest();
    if (this.selected.get(artId)) return this.applySelection(artId);
    if (!this.fileSet.has(artId)) return null;
    const frames = this._framesFor(artId);
    if (!frames.length) return null;
    const item = this._videoItem(this._key(artId, null), `living/${encodeURIComponent(artId)}.mp4`, frames);
    this._apply(item, this.enabled);
    return item;
  }

  // 도슨트의 라디오에서 이야기를 고를 때 — storyId 가 null 이면 원래(기본 영상/원본)
  async selectStory(artId, storyId) {
    await this.loadManifest();
    this.selected.set(artId, storyId || null);
    return this.applySelection(artId);
  }

  async applySelection(artId) {
    const frames = this._framesFor(artId);
    const storyId = this.selected.get(artId) || null;
    // 선택이 바뀌면 같은 작품의 다른 영상은 멈춘다
    for (const [key, it] of this.items) {
      if (key === this._key(artId, storyId)) continue;
      if ((it.frames || []).some((f) => frames.includes(f))) this._apply(it, false);
    }
    const still = () => {
      for (const f of frames) {
        const ud = f.userData;
        if (ud.__stillMap) { ud.planeMat.map = ud.__stillMap; ud.planeMat.color.set('#ffffff'); ud.planeMat.needsUpdate = true; }
        ud.livingActive = false;
      }
    };
    if (storyId) {
      const story = this.stories.find((s) => s.id === storyId && s.art === artId);
      if (story && story.video) {
        const item = this._videoItem(this._key(artId, storyId), story.video, frames);
        this._apply(item, this.enabled);
        return item;
      }
      // 영상이 없는 이야기(직접 녹음한 이야기) → 작품 기본 영상이 있으면 그걸로, 없으면 원본 정지
      if (!this.fileSet.has(artId)) { still(); return null; }
    }
    if (!this.fileSet.has(artId)) { still(); return null; }
    const item = this._videoItem(this._key(artId, null), `living/${encodeURIComponent(artId)}.mp4`, frames);
    this._apply(item, this.enabled);
    return item;
  }

  _apply(item, on) {
    if (!item) return;
    for (const f of item.frames) {
      const ud = f.userData;
      if (on) {
        if (!ud.__stillMap && ud.planeMat.map) ud.__stillMap = ud.planeMat.map;
        if (ud.planeMat.map !== item.tex) { ud.planeMat.map = item.tex; ud.planeMat.color.set('#ffffff'); ud.planeMat.needsUpdate = true; }
        ud.livingActive = true;
        ud.livingStory = item.src;
      } else {
        if (ud.livingStory && ud.livingStory !== item.src) continue;
        if (ud.__stillMap) { ud.planeMat.map = ud.__stillMap; ud.planeMat.color.set('#ffffff'); ud.planeMat.needsUpdate = true; }
        ud.livingActive = false;
        ud.livingStory = null;
      }
    }
    item.active = on;
    if (on) {
      try { item.video.currentTime = item.video.currentTime || 0; } catch (e) { /* noop */ }
      item.video.play().catch(() => { });
    } else {
      try { item.video.pause(); } catch (e) { /* noop */ }
    }
  }

  setEnabled(on) {
    this.enabled = !!on;
    if (this.enabled) {
      for (const artId of new Set([...this.defaultKeys.keys(), ...this.selected.keys()])) {
        this.applySelection(artId).catch(() => { });
      }
    } else {
      for (const it of this.items.values()) this._apply(it, false);
    }
    if (this.onChange) this.onChange(this);
  }

  tick() {
    for (const it of this.items.values()) {
      if (it.active && it.video.readyState >= 2) it.tex.needsUpdate = true;
    }
  }

  get activeCount() {
    let n = 0;
    for (const it of this.items.values()) if (it.active) n++;
    return n;
  }

  stats() {
    return {
      available: [...this.items.keys()], active: this.activeCount, enabled: this.enabled,
      stories: this.stories.length,
      selected: Object.fromEntries(this.selected)
    };
  }
}
