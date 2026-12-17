// progress.js — 방탈출 진행·보석·소원·스토리북 로컬 저장(localStorage) + Google 시트(Apps Script) 전송 hook
import { APPS_SCRIPT_URL } from './config.js';

const KEY = 'story-museum-v2';

function blank() {
  return {
    mode: 'escape',          // escape(방탈출) | free(자유 관람)
    solved: {},              // artId -> true
    thrown: {},              // hallKey -> 던진 보석 수
    fountainGems: [],        // [{ id, hall, color, ts }] 분수대에 던져 넣은 보석(물속 반짝임)
    wishes: [],              // [{ id, text, gems, ts, sent }]
    stories: [],             // [{ id, artId, title, memo, audio, stamp, ts, sent }]
    friendOn: true,
    livingOn: true
  };
}

function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return blank();
    const s = JSON.parse(raw);
    return Object.assign(blank(), s);
  } catch (e) { return blank(); }
}

export function createProgress(artworks) {
  let state = load();
  const listeners = new Set();

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); }
    catch (e) {
      // 오디오가 커서 용량을 넘으면 오디오를 뺀 사본으로 저장한다
      try {
        const slim = JSON.parse(JSON.stringify(state));
        (slim.stories || []).forEach((st) => { delete st.audio; });
        localStorage.setItem(KEY, JSON.stringify(slim));
      } catch (e2) { /* 저장 불가 */ }
    }
    listeners.forEach((fn) => { try { fn(state); } catch (e) { /* noop */ } });
  }

  function emit() { listeners.forEach((fn) => { try { fn(state); } catch (e) { /* noop */ } }); }

  function hallOf(artId) {
    const a = artworks[artId];
    return (a && a.hallKey) || 'sapphire';
  }

  const api = {
    get state() { return state; },
    onChange(fn) { listeners.add(fn); return () => listeners.delete(fn); },
    hallOf,
    isSolved(artId) { return !!state.solved[artId]; },
    totalSolved() { return Object.keys(state.solved).length; },
    gemsByHall() {
      const out = {};
      for (const id of Object.keys(state.solved)) {
        const h = hallOf(id);
        out[h] = (out[h] || 0) + 1;
      }
      return out;
    },
    totalGems() { return Object.keys(state.solved).length; },
    availableGems() {
      const byHall = api.gemsByHall();
      for (const h of Object.keys(state.thrown || {})) byHall[h] = Math.max(0, (byHall[h] || 0) - state.thrown[h]);
      return byHall;
    },
    availableGemsTotal() {
      return Object.values(api.availableGems()).reduce((a, b) => a + b, 0);
    },

    solve(artId) {
      if (state.solved[artId]) return false;
      state.solved[artId] = { ts: Date.now(), gem: hallOf(artId) };
      save();
      return true;
    },

    // 앞방 5점을 모두 풀면 그 관의 비밀 문이 열린다
    roomSolvedCount(hallKey, artIds) {
      return artIds.filter((id) => !!state.solved[id]).length;
    },
    isDoorOpen(slotId) {
      // 문은 진행 상태에서 파생: 방탈출 모드에서 앞방 5점을 다 풀면 열림. 열린 상태를 따로 저장한다.
      return !!(state.doors && state.doors[slotId]);
    },
    setDoorOpen(slotId, open) {
      state.doors = state.doors || {};
      state.doors[slotId] = !!open;
      save();
    },
    setMode(mode) {
      state.mode = mode === 'free' ? 'free' : 'escape';
      save();
    },
    setFriendOn(v) { state.friendOn = !!v; save(); },
    setLivingOn(v) { state.livingOn = !!v; save(); },

    // 분수대에 보석 던지기: 보유 보석 중 n개를 던진다. 던진 보석은 분수대 물속 오브젝트로 쌓인다.
    throwGems(n, hallKeys) {
      const avail = api.availableGems();
      const order = (hallKeys && hallKeys.length ? hallKeys : ['sapphire', 'ruby', 'emerald', 'amethyst', 'topaz']);
      let remain = n;
      const added = [];
      for (const h of order) {
        while (remain > 0 && (avail[h] || 0) > 0) {
          avail[h]--; remain--;
          state.thrown[h] = (state.thrown[h] || 0) + 1;
          const g = { id: 'g' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), hall: h, ts: Date.now() };
          state.fountainGems.push(g);
          added.push(g);
        }
        if (remain <= 0) break;
      }
      if (added.length) save();
      return added;
    },

    addWish(text, gems) {
      const w = { id: 'w' + Date.now().toString(36), text: String(text || '').trim(), gems: gems || 0, ts: Date.now(), sent: false };
      state.wishes.push(w);
      save();
      sendToSheet({ type: 'wish', ...w }).then((ok) => { if (ok) { w.sent = true; save(); } });
      return w;
    },

    addStory({ artId, title, memo, audio, transcript }) {
      const st = {
        id: 's' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5),
        artId: artId || null, title: String(title || '').trim() || '이야기',
        memo: String(memo || '').trim(), transcript: String(transcript || '').trim(), audio: audio || null,
        stamp: true, ts: Date.now(), sent: false
      };
      state.stories.unshift(st);
      save();
      sendToSheet({ type: 'story', id: st.id, artId: st.artId, title: st.title, memo: st.memo, transcript: st.transcript, stamp: true, ts: st.ts, hasAudio: !!audio, audio: audio || null })
        .then((ok) => { if (ok) { st.sent = true; save(); } });
      return st;
    },

    removeStory(id) {
      state.stories = state.stories.filter((s) => s.id !== id);
      save();
    },

    reset() { state = blank(); save(); emit(); }
  };
  return api;
}

// Apps Script(웹 앱)가 설정돼 있으면 POST 로 보낸다. CORS 프리플라이트를 피하려 text/plain 으로 보낸다.
export async function sendToSheet(payload) {
  if (!APPS_SCRIPT_URL) return false;
  try {
    const body = JSON.stringify({ ...payload, sentAt: new Date().toISOString(), app: 'story-museum' });
    await fetch(APPS_SCRIPT_URL, {
      method: 'POST', mode: 'no-cors',
      headers: { 'Content-Type': 'text/plain;charset=utf-8' },
      body
    });
    return true;
  } catch (e) { return false; }
}

export function appsScriptConfigured() { return !!APPS_SCRIPT_URL; }
