// ui.js — 도슨트 모달 · 코스 · 포털 · 벤치 카드 · 토스트/배너
// 도슨트의 "읽어주기"는 MP3 대신 브라우저 음성(speechSynthesis, ko-KR)으로 문장을 이어 읽는다.
export function createUI({ layout, artworks, goToArt, goToZone }) {
  const $ = (s) => document.querySelector(s);
  const modal = $('#modal');
  const body = modal.querySelector('.modal-body');
  const sheet = modal.querySelector('.modal-sheet');
  const banner = $('#banner');
  const toastEl = $('#toast');
  const sitCard = $('#sit-card');
  let toastTimer = null;
  let bannerTimer = null;
  const speech = createSpeech();

  function open(html, opts = {}) {
    releasePointerLock();
    speech.stop();            // 다른 작품·다른 패널로 넘어가면 이전 발화는 즉시 정리
    body.innerHTML = html;
    sheet.classList.toggle('doc', !!opts.doc);
    modal.classList.remove('hidden');
    body.scrollTop = 0;
    if (opts.doc) {
      // 큰 화면에서 그림만 가득 보고 싶을 때를 위해 접기 버튼을 붙인다
      const root = body.querySelector('.docent');
      const btn = body.querySelector('.panel-toggle');
      if (root && btn) {
        btn.addEventListener('click', () => {
          const collapsed = root.classList.toggle('collapsed');
          btn.textContent = collapsed ? '⟨ 해설' : '그림만 ⟩';
          btn.setAttribute('aria-expanded', String(!collapsed));
        });
      }
    }
  }
  function close() { speech.stop(); modal.classList.add('hidden'); sheet.classList.remove('doc'); body.innerHTML = ''; }

  modal.querySelector('.modal-backdrop').addEventListener('click', close);
  modal.querySelector('.modal-close').addEventListener('click', close);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') close();
  });

  function showBanner(title, sub) {
    banner.querySelector('b').textContent = title;
    banner.querySelector('span').textContent = sub || '';
    banner.classList.remove('hidden');
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => banner.classList.add('hidden'), 5200);
  }

  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2600);
  }

  function showDocent(art, zoneName) {
    if (!art) return;
    const kid = art.kid || { q: '', play: '' };
    const img = art.image
      ? `<img src="${art.image}" alt="${escapeAttr(art.title)}" draggable="false">`
      : `<div class="no-image">${escapeHtml(art.title)}<br><span>3D 오브제로 전시 중</span></div>`;
    open(`
      <div class="docent">
        <button class="panel-toggle" type="button" aria-expanded="true">그림만 ⟩</button>
        <div class="viewer" tabindex="0">
          ${img}
        </div>
        <aside class="info">
          <div class="info-head">
            <div class="kicker">${escapeHtml(zoneName || '')}</div>
            <h2>${escapeHtml(art.title)}</h2>
            <div class="sub">${escapeHtml(art.titleEn || '')}</div>
            <div class="info-actions">
              <button class="speak-btn" type="button" aria-pressed="false">🔊 읽어주기</button>
            </div>
            <div class="meta">
              <span>${escapeHtml(art.artist || '')}</span>
              <span>${escapeHtml(art.year || '')}</span>
              <span>${escapeHtml(art.museum || '')}</span>
              ${art.medium ? `<span>${escapeHtml(art.medium)}</span>` : ''}
            </div>
          </div>
          <div class="info-body">
            <div class="tabs">
              <button type="button" data-tab="kid" class="on">🧸 은서랑 이야기 질문<br><i style="font-style:normal;opacity:.7">30초 놀이</i></button>
              <button type="button" data-tab="adult">🏛 어른용 미술사 해설</button>
            </div>
            <div class="tab-body" data-body="kid">
              <p class="q">${escapeHtml(kid.q || '')}</p>
              <div class="play">${escapeHtml(kid.play || '')}</div>
              <div class="kid-note">정답은 없어요. 그림을 보며 나눈 이야기가 오늘의 감상이 됩니다.</div>
            </div>
            <div class="tab-body" data-body="adult" style="display:none">
              <p style="margin:0">${escapeHtml(art.adult || '')}</p>
            </div>
          </div>
          <div class="info-foot">${art.image ? '그림을 누르면 확대 · 드래그로 이동' : '3D 오브제로 전시 중'}</div>
        </aside>
      </div>
    `, { doc: true });

    // 🔊 읽어주기 — 한 번 누르면 읽고, 다시 누르면 멈춘다
    const spk = body.querySelector('.speak-btn');
    if (spk) {
      speech.bind(spk);
      spk.addEventListener('click', () => {
        if (speech.on) { speech.stop(); return; }
        const ok = speech.speak(docentText(art, zoneName));
        if (!ok) {
          spk.disabled = true;
          spk.textContent = '🔇 이 브라우저에서는 읽어주기를 쓸 수 없어요';
        }
      });
    }

    const tabs = body.querySelectorAll('.tabs button');
    tabs.forEach((b) => b.addEventListener('click', () => {
      tabs.forEach((x) => x.classList.remove('on'));
      b.classList.add('on');
      const which = b.dataset.tab;
      body.querySelectorAll('.tab-body').forEach((el) => {
        el.style.display = el.dataset.body === which ? '' : 'none';
      });
    }));

    // 이미지 확대 / 이동
    const viewer = body.querySelector('.viewer');
    const im = viewer.querySelector('img');
    if (im) {
      let zoomed = false, dragging = false, sx = 0, sy = 0, tx = 0, ty = 0, ox = 0, oy = 0;
      im.addEventListener('click', (e) => {
        if (dragging) return;
        zoomed = !zoomed;
        tx = ty = 0;
        im.style.transform = zoomed ? 'scale(1.9)' : 'none';
        im.style.cursor = zoomed ? 'grab' : 'zoom-in';
      });
      im.addEventListener('pointerdown', (e) => {
        if (!zoomed) return;
        dragging = false;
        sx = e.clientX; sy = e.clientY; ox = tx; oy = ty;
        im.setPointerCapture(e.pointerId);
        im.style.cursor = 'grabbing';
      });
      im.addEventListener('pointermove', (e) => {
        if (!zoomed || !im.hasPointerCapture(e.pointerId)) return;
        const dx = e.clientX - sx, dy = e.clientY - sy;
        if (Math.abs(dx) + Math.abs(dy) > 6) dragging = true;
        tx = ox + dx; ty = oy + dy;
        im.style.transform = `scale(1.9) translate(${tx / 1.9}px, ${ty / 1.9}px)`;
      });
      im.addEventListener('pointerup', () => {
        im.style.cursor = zoomed ? 'grab' : 'zoom-in';
        setTimeout(() => { dragging = false; }, 60);
      });
      im.addEventListener('error', () => {
        im.replaceWith(Object.assign(document.createElement('div'), {
          className: 'no-image',
          innerHTML: `${escapeHtml(art.title)}<br><span>이미지를 불러오지 못했습니다</span>`
        }));
      });
    }
  }

  function showCourses() {
    const courses = (layout.rotunda.kiosk.courses || []);
    open(`
      <div class="courses">
        <h2>🧭 관람 코스</h2>
        <p class="lead">코스를 고르거나, 아래 작품 이름을 눌러 그 자리로 걸어가세요.</p>
        ${courses.map((c) => `
          <div class="course" data-course="${c.id}">
            <div class="ct"><b>${c.icon} ${escapeHtml(c.title)}</b><i>약 ${c.minutes}분</i></div>
            <div class="cs">${escapeHtml(c.subtitle)}</div>
            <div class="stops">
              ${c.stops.map((s, i) => `<span data-zone="${s.zone}" data-art="${s.art}">${i + 1}. ${escapeHtml(s.note)}</span>`).join('')}
            </div>
          </div>
        `).join('')}
      </div>
    `);
    body.querySelectorAll('.stops span').forEach((el) => {
      el.addEventListener('click', () => {
        close();
        goToArt(el.dataset.zone, el.dataset.art);
      });
    });
    body.querySelectorAll('.course').forEach((el) => {
      el.addEventListener('click', (e) => {
        if (e.target.closest('.stops span')) return;
        const c = courses.find((x) => x.id === el.dataset.course);
        if (c && c.stops.length) {
          close();
          toast(`${c.icon} ${c.title} · ${c.stops.length}곳을 안내합니다`);
          goToArt(c.stops[0].zone, c.stops[0].art);
        }
      });
    });
  }

  function showPortal(portal, zoneName) {
    open(`
      <div class="simple">
        <div class="kicker" style="font-size:10px;letter-spacing:.16em;color:var(--gold)">${escapeHtml(zoneName || '정원')} · 포털</div>
        <h2>${escapeHtml(portal.title)}</h2>
        <div class="tag">${escapeHtml(portal.tagline)}</div>
        <p>${escapeHtml(portal.note)}</p>
        <p style="opacity:.6;font-size:12px">은서가 그린 그림과 우리가 함께 만든 이야기 작품을 한 방에 모으는 개인전관입니다. 관장은 은서, 큐레이터는 엄마.</p>
        <div class="slot">🔗 연결 자리 — 개인전 페이지 주소가 준비되면 이 문에 그대로 연결됩니다.</div>
      </div>
    `);
  }

  function showHelp() {
    open(`
      <div class="simple">
        <h2>이용 안내</h2>
        <p style="margin-top:14px"><b style="color:var(--gold)">둘러보기 · 데스크톱</b></p>
        <ul class="help-list">
          <li><b>시선 고정</b><span>화면을 한 번 클릭하면 마우스를 누르지 않고 움직이기만 해도 둘러보입니다. ESC 로 해제.</span></li>
          <li><b>드래그</b><span>클릭해서 끌어도 둘러보기 (시선 고정 없이 쓰는 방식)</span></li>
          <li><b>확대</b><span>마우스 휠을 굴려 그림을 당겨 보기 · R 키나 더블클릭으로 초기화</span></li>
          <li><b>조준점</b><span>시선 고정 중 중앙 점이 작품·벤치·키오스크를 가리키면 금색으로 바뀝니다. 그때 클릭하세요.</span></li>
        </ul>
        <p><b style="color:var(--gold)">이동 · 모바일</b></p>
        <ul class="help-list">
          <li><b>이동</b><span>W A S D 또는 방향키, Shift 로 빨리 걷기</span></li>
          <li><b>조이스틱</b><span>화면 왼쪽 절반 아무 곳이나 누르면 그 자리에 조이스틱이 생깁니다. 끝까지 밀면 달리기.</span></li>
          <li><b>시선</b><span>오른쪽 절반을 드래그해 둘러보기 · 두 손가락을 벌리면 확대</span></li>
        </ul>
        <p><b style="color:var(--gold)">공간</b></p>
        <ul class="help-list">
          <li><b>바로 이동</b><span>오른쪽 위 평면도에서 방을 누르면 부드럽게 걸어갑니다</span></li>
          <li><b>작품</b><span>작품을 누르면 다가가서 도슨트가 열립니다 (은서용 질문 / 어른용 해설)</span></li>
          <li><b>읽어주기</b><span>도슨트의 🔊 읽어주기를 누르면 해설을 한국어 음성으로 들려줍니다 · 다시 누르면 멈춤</span></li>
          <li><b>벤치</b><span>벤치를 누르면 앉아서 방을 조망합니다</span></li>
          <li><b>불러오기</b><span>그림은 들어간 방의 것만 그때그때 불러옵니다</span></li>
        </ul>
        <div class="slot">외부 배포 전 프로토타입입니다 · 좌표는 data/museum-layout.json, 작품은 data/artworks.json 에서 바꿉니다.</div>
      </div>
    `);
  }

  function showSitCard(label, view) {
    releasePointerLock();
    sitCard.querySelector('b').textContent = label || '벤치';
    sitCard.querySelector('span').textContent = view || '';
    sitCard.classList.remove('hidden');
  }
  function hideSitCard() { sitCard.classList.add('hidden'); }

  const loadingEl = $('#loading');
  function setLoading(p, msg) {
    loadingEl.querySelector('.load-bar i').style.width = `${Math.round(p * 100)}%`;
    if (msg) loadingEl.querySelector('.load-msg').textContent = msg;
  }
  function hideLoading() {
    loadingEl.classList.add('done');
    setTimeout(() => { loadingEl.style.display = 'none'; }, 700);
  }

  return { showDocent, showCourses, showPortal, showHelp, showBanner, toast, showSitCard, hideSitCard, setLoading, hideLoading, close };
}

function escapeHtml(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function escapeAttr(s) { return escapeHtml(s); }

// 도슨트·코스·도움말·앉기 카드가 열리면 3D 시선 고정은 풀어 준다 (커서가 돌아온다)
function releasePointerLock() {
  if (document.pointerLockElement) {
    try { document.exitPointerLock(); } catch (e) { /* noop */ }
  }
}

/* ── 읽어주기 (브라우저 음성, MP3 없이 끊김 없이) ──────────── */
// 긴 발화를 한 번에 보내면 브라우저가 중간에 끊는 경우가 있어 문장 단위로 이어 읽는다.
function createSpeech() {
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window
    && typeof window.SpeechSynthesisUtterance === 'function';
  let on = false;
  let chunks = [];
  let idx = 0;
  let btn = null;
  let token = 0;

  function label() {
    if (!btn) return;
    btn.textContent = on ? '⏹ 멈추기' : '🔊 읽어주기';
    btn.setAttribute('aria-pressed', String(on));
    btn.classList.toggle('on', on);
  }

  function pickVoice() {
    let voices = [];
    try { voices = window.speechSynthesis.getVoices() || []; } catch (e) { voices = []; }
    return voices.find((v) => /^ko([-_]|$)/i.test(v.lang || ''))
      || voices.find((v) => /korean|한국/i.test(v.name || ''))
      || null;
  }

  function stop() {
    const wasOn = on;
    on = false;
    chunks = [];
    idx = 0;
    token++;
    if (supported) { try { window.speechSynthesis.cancel(); } catch (e) { /* noop */ } }
    if (wasOn) label();
  }

  function next(myToken) {
    if (!on || myToken !== token || idx >= chunks.length) { stop(); return; }
    const u = new window.SpeechSynthesisUtterance(chunks[idx++]);
    u.lang = 'ko-KR';
    u.rate = 1;
    u.pitch = 1;
    const v = pickVoice();
    if (v) u.voice = v;
    u.onend = () => { if (on && myToken === token) next(myToken); };
    u.onerror = () => { if (on && myToken === token) next(myToken); };
    try { window.speechSynthesis.speak(u); } catch (e) { stop(); }
  }

  function speak(text) {
    if (!supported) return false;
    stop();
    chunks = splitSentences(text);
    if (!chunks.length) return false;
    on = true;
    idx = 0;
    const myToken = token;
    label();
    next(myToken);
    return true;
  }

  // iOS·크롬에서 음성 목록이 늦게 도착하는 경우가 있어 미리 한 번 불러 둔다
  if (supported) {
    try { window.speechSynthesis.getVoices(); } catch (e) { /* noop */ }
    window.speechSynthesis.onvoiceschanged = () => { try { window.speechSynthesis.getVoices(); } catch (e) { /* noop */ } };
  }
  // 탭을 떠나면 소리를 남기지 않는다
  window.addEventListener('pagehide', () => stop());

  return {
    get on() { return on; },
    bind(el) { btn = el; label(); },
    speak,
    stop,
    get supported() { return supported; },
  };
}

// 작품 → 읽을 문장 (제목·작가 → 해설 → 관찰 질문·단서 순서로 자연스럽게)
function docentText(art, zoneName) {
  const parts = [];
  if (art.title) parts.push(`${art.title}.`);
  const meta = [art.artist, art.year, art.museum].filter(Boolean).join(', ');
  if (meta) parts.push(`${meta}.`);
  if (zoneName) parts.push(`${zoneName}에 걸린 작품입니다.`);
  let adult = String(art.adult || '').replace(/\s+/g, ' ').trim();
  adult = adult.replace(/^왜 유명한가:\s*/, '왜 유명한가. ');
  if (adult) parts.push(adult);
  const kid = art.kid || {};
  if (kid.q) parts.push(`은서와 함께 볼 때는 이런 질문을 해 보세요. ${kid.q}`);
  if (kid.play) parts.push(kid.play);
  return parts.join(' ').replace(/\s+/g, ' ').trim();
}

function splitSentences(text) {
  const src = String(text || '').replace(/\s+/g, ' ').trim();
  const out = [];
  let buf = '';
  for (const ch of src) {
    buf += ch;
    if (ch === '.' || ch === '!' || ch === '?' || ch === '…' || ch === '。') {
      const t = buf.trim();
      if (t.length > 1) out.push(t);
      buf = '';
    }
  }
  const tail = buf.trim();
  if (tail.length > 1) out.push(tail);
  // 너무 짧은 조각은 앞 문장에 붙인다 ("1503–1519년경" 같은 숫자는 . 이 없어 문제 없음)
  const merged = [];
  for (const s of out) {
    if (s.length < 4 && merged.length) merged[merged.length - 1] += ' ' + s;
    else merged.push(s);
  }
  return merged;
}
