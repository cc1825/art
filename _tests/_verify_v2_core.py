"""이야기가 움직이는 미술관 v2 — 데스크톱 기능 검증 (1280×800)
  10실 50점 · 그림 클릭 제자리 도슨트(카메라 무이동) · 관찰 퍼즐/보석 · 비밀 문(잠김→개방→걷기) · 뒷방 지연 로딩
  · 벤치 클릭 직선 이동 착석 · 자유 관람 토글 · 분수대 보석/소원/비둘기 · 녹음/스토리북 도장 · 별빛 친구 · 🔊 읽어주기 · 콘솔 에러 0
"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = "http://127.0.0.1:8781/index.html"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width":1280,"height":800})
        pg = await c.new_page()
        errs = []; reqs = []
        pg.on("console", lambda m: errs.append(f"[console {m.type}] {m.text[:200]}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:300]}"))
        pg.on("request", lambda r: reqs.append(r.url))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(2000)

        info = await pg.evaluate("() => ({zones: __museum.zones().length, overlaps: __museum.overlaps(), arts: Object.keys(__museum.artData).length, mode: __museum.progress.state.mode, gem: document.querySelector('#gem-count').textContent})")
        check("10실+정원 zones", info['zones'] == 11, str(info['zones']))
        check("방 겹침 없음", info['overlaps'] == [], str(info['overlaps']))
        check("작품 50점", info['arts'] == 50, str(info['arts']))
        check("기본 방탈출 모드 · 보석 0", info['mode'] == 'escape' and info['gem'] == '0', str(info))

        # 1) 그림 클릭 → 제자리에서 도슨트 (카메라 무이동)
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 6.5, 0)")
        await pg.wait_for_timeout(600)
        # aim at an artwork on right wall (girl-pearl)
        aim = await pg.evaluate("""() => {
          const e = __museum.deps.interactiveArt.find(x => x.artId === 'girl-pearl');
          const P = __museum.player, cam = __museum.camera;
          e.mesh.updateMatrixWorld(true);
          const wp = cam.position.clone(); e.mesh.getWorldPosition(wp);
          const me = e.mesh.matrixWorld.elements; let nx = me[8], nz = me[10];
          const len = Math.hypot(nx, nz) || 1; const dist = 3.0;
          const px = wp.x + nx/len*dist, pz = wp.z + nz/len*dist;
          if (P.isWalkable(px, pz)) { P.pos.x = px; P.pos.z = pz; }
          P.faceTo(wp.x, wp.z); P.pitch = Math.atan2(wp.y - P.eye, dist) * 0.9; P.bob = 0; P.mode = 'free'; P.applyCamera();
          cam.updateMatrixWorld(true);
          const v = wp.clone().project(cam);
          return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight),
                   pos: {...P.pos}, yaw: P.yaw, pitch: P.pitch, title: __museum.artData['girl-pearl'].title };
        }""")
        print("aim", aim, flush=True)
        before = await pg.evaluate("() => ({pos: {...__museum.player.pos}, yaw: __museum.player.yaw, pitch: __museum.player.pitch})")
        await pg.mouse.click(aim['x'], aim['y'])
        await pg.wait_for_timeout(900)
        after = await pg.evaluate("() => ({pos: {...__museum.player.pos}, yaw: __museum.player.yaw, pitch: __museum.player.pitch, modal: !document.querySelector('#modal').classList.contains('hidden'), title: document.querySelector('.docent .info h2')?.textContent || '', zone: __museum.zone, mode: __museum.mode})")
        print("after click", after, flush=True)
        dpos = ((after['pos']['x']-before['pos']['x'])**2 + (after['pos']['z']-before['pos']['z'])**2) ** 0.5
        check("그림 클릭 → 도슨트 열림", after['modal'] and after['title'] == aim['title'], after['title'])
        check("그림 클릭 시 카메라 제자리 (이동 0)", dpos < 0.001, f"move {dpos:.4f}m")
        check("그림 클릭 시 yaw/pitch 점프 없음", abs(after['yaw']-before['yaw']) < 1e-6 and abs(after['pitch']-before['pitch']) < 1e-6, f"Δyaw {after['yaw']-before['yaw']:.4f} Δpitch {after['pitch']-before['pitch']:.4f}")

        # 2) 퍼즐 정답 클릭 → 보석 +1
        # girl-pearl answer index 1
        await pg.click(".pz-opt[data-idx='1']")
        await pg.wait_for_timeout(800)
        s = await pg.evaluate("() => ({gem: document.querySelector('#gem-count').textContent, solved: __museum.progress.isSolved('girl-pearl'), bubble: document.querySelector('#friend-bubble')?.textContent || '', bubbleShown: !document.querySelector('#friend-bubble').classList.contains('hidden')})")
        check("퍼즐 정답 → 보석 +1 · HUD 갱신", s['gem'] == '1' and s['solved'], str(s))
        check("퍼즐 성공 → 별빛 친구 축하 말풍선", s['bubbleShown'] and ('정답' in s['bubble'] or '보석' in s['bubble']), s['bubble'])

        # 3) 잠긴 문 차단: 앞방에서 문 앞으로 가서 W 로 밀면 못 넘어감
        await pg.evaluate("() => __museum.ui.close()")
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 1.5, 0)")
        await pg.wait_for_timeout(300)
        await pg.keyboard.down("KeyW"); await pg.wait_for_timeout(2200); await pg.keyboard.up("KeyW")
        await pg.wait_for_timeout(300)
        z1 = await pg.evaluate("() => { const tf = __museum.player; return {zone: __museum.zone, wz: __museum.pos.z, localZ: __museum.pos.z - (-29)}; }")
        check("잠긴 비밀 문은 통과 불가 (문 앞에서 막힘)", z1['zone'] == 'sapphire' and z1['localZ'] > 0.3, str(z1))

        # 4) 앞방 5점 모두 풀면 문 열림 (UI 로 4개 더)
        for aid in ['mona-lisa','school-of-athens','primavera','birth-of-venus']:
            ans = await pg.evaluate("(id) => __museum.artData[id].puzzle.answer", aid)
            await pg.evaluate("(id) => __museum.openArt(id)", aid)
            await pg.wait_for_timeout(350)
            await pg.click(f".pz-opt[data-idx='{ans}']")
            await pg.wait_for_timeout(450)
        for _ in range(30):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => __museum.doors.sapphire.progress >= 0.999"): break
        door = await pg.evaluate("() => { const d = __museum.doors.sapphire; return {open: d.open, p: d.progress, stored: __museum.progress.state.doors.sapphire, gem: document.querySelector('#gem-count').textContent}; }")
        check("5개 퍼즐 완료 → 문 개방 애니메이션 완료", door['open'] and door['p'] > 0.98 and door['stored'], str(door))
        check("보석 5개 누적", door['gem'] == '5', door['gem'])
        await pg.evaluate("() => __museum.ui.close()")

        # 5) 열린 문으로 걸어 들어가기 + 뒷방 지연 로딩
        back_before = await pg.evaluate("() => ({state: __museum.stats().zones['sapphire-b'] || null, loaded: __museum.stats().loaded, red: __museum.progress.state})")
        img_req_before = sum(1 for u in reqs if '171.jpg' in u or '034.jpg' in u)
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 1.2, 0)")
        await pg.wait_for_timeout(300)
        await pg.keyboard.down("KeyW")
        for _ in range(50):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => __museum.zone") == 'sapphire-b': break
        await pg.keyboard.up("KeyW")
        await pg.wait_for_timeout(400)
        zone_after = await pg.evaluate("() => ({zone: __museum.zone, pos: {...__museum.player.pos}})")
        check("열린 문으로 걸어서 뒷방 진입", zone_after['zone'] == 'sapphire-b', str(zone_after))
        for _ in range(50):
            st = await pg.evaluate("() => __museum.stats().zones['sapphire-b']")
            if st == 'loaded': break
            await pg.wait_for_timeout(400)
        img_req_after = sum(1 for u in reqs if '171.jpg' in u or '034.jpg' in u)
        st2 = await pg.evaluate("() => ({stats: __museum.stats(), zone: __museum.zone})")
        check("뒷방은 들어가기 전 로딩 안 됨", back_before['state'] is None, str(back_before['state']))
        check("뒷방 진입 시 지연 로딩 완료 (5점)", st2['stats']['zones'].get('sapphire-b') == 'loaded' and st2['stats']['failed'] == 0, str(st2['stats']['zones']))
        check("뒷방 이미지 요청은 진입 후에 발생", img_req_before == 0 and img_req_after >= 2, f"{img_req_before} → {img_req_after}")

        # 6) 벤치 클릭 → 현재 자리에서 직선 이동 후 착석 (앉은 눈높이는 1인칭 기준으로 확인)
        await pg.evaluate("() => __museum.teleportLocal('sapphire-b', 0, -2.0, 0)")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => __museum.setView('first')")
        await pg.wait_for_timeout(300)
        seat = await pg.evaluate("""() => {
          const s = __museum.deps.seats.find(x => x.zoneId === 'sapphire-b');
          const p = s.hit.getWorldPosition(new (s.hit.position.constructor)());
          const cam = __museum.camera; const v = p.clone().project(cam);
          return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight),
                   seat: {x: s.seatPos.x, z: s.seatPos.z}, pos: {...__museum.player.pos} };
        }""")
        print("seat", seat, flush=True)
        # face the bench by turning camera? aim via setting yaw toward seat (as if looking at it) — user would be looking at it already
        await pg.evaluate("""() => { const P = __museum.player; const s = __museum.deps.seats.find(x => x.zoneId === 'sapphire-b');
          P.faceTo(s.seatPos.x, s.seatPos.z); P.pitch = -0.2; P.applyCamera(); __museum.camera.updateMatrixWorld(true); }""")
        await pg.wait_for_timeout(200)
        proj = await pg.evaluate("""() => { const s = __museum.deps.seats.find(x => x.zoneId === 'sapphire-b');
          const p = s.hit.getWorldPosition(new (s.hit.position.constructor)()); const v = p.clone().project(__museum.camera);
          return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight), pos: {...__museum.player.pos} }; }""")
        p0 = proj['pos']
        await pg.mouse.click(proj['x'], proj['y'])
        await pg.wait_for_timeout(300)
        mid = await pg.evaluate("() => ({mode: __museum.mode, pos: {...__museum.player.pos}, sit: !document.querySelector('#sit-card').classList.contains('hidden')})")
        print("after bench click 0.3s", mid, flush=True)
        path = []
        for _ in range(60):
            await pg.wait_for_timeout(350)
            cur = await pg.evaluate("() => ({mode: __museum.mode, pos: {...__museum.player.pos}, zone: __museum.zone})")
            path.append((round(cur['pos']['x'],2), round(cur['pos']['z'],2), cur['mode']))
            if cur['mode'] == 'seated': break
        sit = await pg.evaluate("() => ({mode: __museum.mode, pos: {...__museum.player.pos}, eye: __museum.eyeY, sit: !document.querySelector('#sit-card').classList.contains('hidden'), label: document.querySelector('#sit-card b')?.textContent || ''})")
        print("path sample", path[:4], '...', path[-2:], flush=True)
        check("벤치 클릭 → 걸어가 앉음", sit['mode'] == 'seated' and sit['sit'] and abs(sit['eye'] - 1.14) < 0.01, str(sit))
        mid_move = [p for p in path if p[2] == 'auto']
        check("벤치까지 현재 자리에서 이동 (중간에 auto 이동)", len(mid_move) >= 1 and len(path) >= 2, f"auto samples {len(mid_move)} / total {len(path)}")
        check("벤치까지 현재 자리에서 이동 (좌표 도착)", abs(sit['pos']['x']-seat['seat']['x']) < 0.05 and abs(sit['pos']['z']-seat['seat']['z']) < 0.05, f"{p0} → {sit['pos']}")
        await pg.evaluate("() => { __museum.player.standUp(); __museum.ui.hideSitCard(); __museum.setView('third'); }")

        # 7) 자유 관람 모드 토글 + 문 클릭 바로 열기 (ruby)
        await pg.click("#btn-mode"); await pg.wait_for_timeout(300)
        mode = await pg.evaluate("() => ({mode: __museum.progress.state.mode, txt: document.querySelector('#btn-mode').textContent})")
        check("자유 관람 모드 토글", mode['mode'] == 'free' and '자유' in mode['txt'], str(mode))
        await pg.evaluate("() => __museum.teleportLocal('ruby', 0, 4.2, 0)")
        await pg.wait_for_timeout(500)
        dproj = await pg.evaluate("""() => { const P = __museum.player; const d = __museum.doors.ruby;
          const wp = d.hit.getWorldPosition(new (d.hit.position.constructor)()); P.faceTo(wp.x, wp.z); P.pitch = 0; P.applyCamera();
          __museum.camera.updateMatrixWorld(true); const v = wp.clone().project(__museum.camera);
          return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight) }; }""")
        await pg.mouse.click(dproj['x'], dproj['y'])
        await pg.wait_for_timeout(500)
        # maybe it walks to door then opens — wait
        for _ in range(30):
            o = await pg.evaluate("() => __museum.doors.ruby.open")
            if o: break
            await pg.wait_for_timeout(300)
        check("자유 관람에서 문 클릭 → 바로 열림", await pg.evaluate("() => __museum.doors.ruby.open"), "")
        await pg.click("#btn-mode"); await pg.wait_for_timeout(200)
        check("방탈출 모드로 되돌리기", await pg.evaluate("() => __museum.progress.state.mode") == 'escape')

        # 8) 분수대: 보석 5개 던지기 + 소원 → 비둘기
        await pg.evaluate("() => __museum.teleport('garden', 0, 6.0, 0)")
        await pg.wait_for_timeout(800)
        await pg.click("#btn-wish")
        await pg.wait_for_timeout(500)
        f0 = await pg.evaluate("() => ({modal: !document.querySelector('#modal').classList.contains('hidden'), chips: [...document.querySelectorAll('.gem-chip')].map(e=>e.textContent.trim()), throwBtn: !document.querySelector('.throw-btn[data-n=\"5\"]').disabled})")
        check("소원 분수대 창 열림 · 보석 5개 표시", f0['modal'] and f0['throwBtn'], str(f0['chips']))
        await pg.click(".throw-btn[data-n='5']")
        await pg.wait_for_timeout(1200)
        f1 = await pg.evaluate("() => ({gems: __museum.fountain.gemCount, thrown: __museum.progress.state.fountainGems.length, wishBtn: !document.querySelector('.wish-btn').disabled})")
        check("보석 5개 던지기 → 물속 보석 5개", f1['gems'] == 5 and f1['thrown'] == 5, str(f1))
        await pg.fill("#wish-input", "우리 가족이 매일 웃으며 지내게 해 주세요")
        await pg.click(".wish-btn")
        await pg.wait_for_timeout(450)
        wst = await pg.evaluate("() => ({wishes: __museum.progress.state.wishes.length, text: __museum.progress.state.wishes[0]?.text, flying: __museum.fountain.flying, doveVisible: __museum.fountain.dove.visible, modal: !document.querySelector('#modal').classList.contains('hidden')})")
        check("소원 빌기 → 저장 + 비둘기 날아오름", wst['wishes'] == 1 and wst['flying'] and wst['doveVisible'], str(wst))
        await pg.wait_for_timeout(900)
        dove = await pg.evaluate("() => ({y: __museum.fountain.dove.position.y, flying: __museum.fountain.flying})")
        check("비둘기 상승 비행", dove['y'] > 1.3, str(dove))

        # 9) 이야기 녹음 → 스토리북 도장
        await pg.evaluate("() => __museum.openArt('mona-lisa')")
        await pg.wait_for_timeout(600)
        await pg.click(".rec-toggle")
        await pg.wait_for_timeout(200)
        rec_vis = await pg.evaluate("() => !document.querySelector('.recorder').hidden")
        check("🎙️ 이야기 녹음 패널 열림", rec_vis)
        await pg.click(".rec-start")
        await pg.wait_for_timeout(1300)
        await pg.click(".rec-stop")
        await pg.wait_for_timeout(900)
        rec_info = await pg.evaluate("() => ({audioHidden: document.querySelector('.rec-audio').hidden, src: (document.querySelector('.rec-audio').src||'').slice(0,30), status: document.querySelector('.rec-status').textContent})")
        print("rec", rec_info, flush=True)
        await pg.fill(".rec-title", "모나리자 미소의 비밀")
        await pg.fill(".rec-memo", "모나리자는 바람이 불 때만 웃는대요")
        await pg.click(".rec-save")
        await pg.wait_for_timeout(500)
        story = await pg.evaluate("() => ({n: __museum.progress.state.stories.length, title: __museum.progress.state.stories[0]?.title, audio: !!__museum.progress.state.stories[0]?.audio, stamp: document.querySelector('#stamp-count').textContent, btn: document.querySelector('#btn-story').textContent, bubble: document.querySelector('#friend-bubble')?.textContent})")
        check("녹음 저장 → 스토리북 도장 · HUD 갱신", story['n'] == 1 and story['stamp'] == '1' and story['audio'], str(story))
        await pg.evaluate("() => __museum.ui.close()")
        await pg.click("#btn-story")
        await pg.wait_for_timeout(400)
        sb = await pg.evaluate("() => ({cards: document.querySelectorAll('.story-card').length, title: document.querySelector('.story-head b')?.textContent, audio: !!document.querySelector('.story-card audio')})")
        check("내 스토리북 모달에 이야기 표시", sb['cards'] == 1 and sb['title'] == '모나리자 미소의 비밀', str(sb))
        await pg.evaluate("() => __museum.ui.close()")

        # 9-2) 50점 이미지 전부 HTTP 200 · 두 번째 관부터 문 종류/개방 확인
        img_status = await pg.evaluate("""async () => {
          const arts = Object.values(__museum.artData);
          const res = await Promise.all(arts.map(a => fetch(a.image).then(r => r.status).catch(() => 0)));
          const seen = new Set(arts.map(a => a.image));
          return { total: arts.length, unique: seen.size, bad: res.filter(s => s !== 200).length,
                   puzzles: arts.filter(a => a.puzzle && a.puzzle.options && a.puzzle.answer >= 0 && a.puzzle.options[a.puzzle.answer]).length };
        }""")
        check("50점 이미지 전부 HTTP 200 (중복·누락 없음)", img_status['total'] == 50 and img_status['unique'] == 50 and img_status['bad'] == 0, str(img_status))
        check("50점 모두 관찰 퍼즐(정답 포함) 보유", img_status['puzzles'] == 50, str(img_status['puzzles']))
        dt = await pg.evaluate("() => Object.fromEntries(Object.entries(__museum.doors).map(([k,d])=>[k, d.type]))")
        check("관마다 다른 컨셉 비밀 문 5종", sorted(dt.values()) == sorted(['stone-arch','brass-velvet','hanji-slide','prism-color','glass-door']), str(dt))
        # 나머지 관(emerald/amethyst/topaz)도 5개 퍼즐 → 문 개방 확인
        for hall, ids in [('emerald', ['zhao-yuan','yan-clouds','crows','great-wave','impression-sunrise']),
                          ('amethyst', ['dance','broadway','composition7','three-musicians','joy-of-life']),
                          ('topaz', ['poppies','water-lilies','irises','almond-blossom','van-gogh-irises'])]:
            await pg.evaluate("() => __museum.ui.close()")
            for aid in ids:
                await pg.evaluate("(id) => __museum.solvePuzzle(id)", aid)
            for _ in range(30):
                await pg.wait_for_timeout(300)
                if await pg.evaluate("(h) => __museum.doors[h].progress >= 0.999", hall): break
            dd = await pg.evaluate("(h) => ({open: __museum.doors[h].open, p: __museum.doors[h].progress, type: __museum.doors[h].type})", hall)
            check(f"{hall} 5개 퍼즐 → 문 개방", dd['open'] and dd['p'] >= 0.999, str(dd))
        check("보석 총 20개 (4관 앞방)", await pg.evaluate("() => __museum.progress.totalGems()") == 20, str(await pg.evaluate("() => __museum.progress.totalGems()")))

        # 10) 별빛 친구 표시·토글
        fr = await pg.evaluate("() => ({enabled: __museum.friend.enabled, vis: __museum.friend.root.visible, screen: __museum.friend.screenPos, vw: innerWidth, vh: innerHeight})")
        print("friend", fr, flush=True)
        check("별빛 친구 표시 (시야 오른쪽 위)", fr['vis'] and fr['screen']['x'] > fr['vw']*0.55 and fr['screen']['y'] < fr['vh']*0.5 and fr['screen']['x'] < fr['vw'], str(fr['screen']))
        await pg.click("#btn-friend"); await pg.wait_for_timeout(300)
        off = await pg.evaluate("() => ({enabled: __museum.friend.enabled, vis: __museum.friend.root.visible, bubbleHidden: document.querySelector('#friend-bubble').classList.contains('hidden'), txt: document.querySelector('#btn-friend').textContent})")
        check("별빛 친구 OFF 토글", (not off['enabled']) and (not off['vis']) and off['bubbleHidden'], str(off))
        await pg.click("#btn-friend"); await pg.wait_for_timeout(200)

        # 11) 도슨트 읽어주기
        await pg.evaluate("""() => { window.__speech = { said: [], cancelled: 0 };
          const ss = window.speechSynthesis;
          ss.speak = (u) => { window.__speech.said.push(u.text); setTimeout(() => { try { if (u.onend) u.onend(); } catch(e){} }, 500); };
          ss.cancel = () => { window.__speech.cancelled++; }; }""")
        await pg.evaluate("() => __museum.openArt('primavera')")
        await pg.wait_for_timeout(500)
        await pg.click(".speak-btn"); await pg.wait_for_timeout(700)
        sp1 = await pg.evaluate("() => ({label: document.querySelector('.speak-btn').textContent, said: window.__speech.said.slice(0,2)})")
        check("🔊 읽어주기 시작", '멈추기' in sp1['label'] and len(sp1['said']) >= 1, str(sp1['said'][:1]))
        check("첫 문장이 제목", '봄' in sp1['said'][0], str(sp1['said'][:1]))
        # 끝까지 읽으면 자동으로 대기 상태로
        for _ in range(40):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => document.querySelector('.speak-btn').textContent.includes('읽어주기')"): break
        said = await pg.evaluate("() => window.__speech.said.slice()")
        joined = " ".join(said)
        check("작가·해설·질문 이어 읽기", '보티첼리' in joined and '왜 유명한가' in joined and '질문' in joined and len(said) >= 3, f"{len(said)}문장")
        # 다시 켰다가 다른 작품 누르면 cancel
        await pg.click(".speak-btn"); await pg.wait_for_timeout(500)
        c0 = await pg.evaluate("() => window.__speech.cancelled")
        await pg.evaluate("() => __museum.openArt('birth-of-venus')")
        await pg.wait_for_timeout(500)
        c1 = await pg.evaluate("() => window.__speech.cancelled")
        check("다른 작품 열면 읽어주기 취소", c1 > c0, f"cancel {c0}→{c1}")
        await pg.evaluate("() => __museum.ui.close()")

        # 12) 콘솔 에러 0
        check("콘솔 에러 0건", len(errs) == 0, "; ".join(errs[:5]))
        print("RESULTS", sum(1 for _,ok,_ in results if ok), "/", len(results))
        await c.close(); await b.close()
asyncio.run(main())
