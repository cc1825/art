"""v2 태블릿(1024×640, 터치) 검증 — 로드·별빛 친구·그림 탭 제자리 도슨트·퍼즐·벤치 탭 이동 착석·HUD 토글·스크린샷"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = "http://127.0.0.1:8781/index.html"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SHOTS = "/workspace/downloads"
results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)
async def shot(pg, path):
    for k in range(4):
        try:
            await pg.wait_for_timeout(600); await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e:
            print("retry shot", str(e)[:60], flush=True); await pg.wait_for_timeout(2500)
    return False
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width":1024,"height":640}, has_touch=True, is_mobile=True,
                                user_agent="Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(1500)
        touch_cls = await pg.evaluate("() => document.body.classList.contains('touch')")
        check("태블릿 터치 모드 감지", touch_cls)
        fr = await pg.evaluate("() => ({vis: __museum.friend.root.visible, screen: __museum.friend.screenPos, vw: innerWidth, vh: innerHeight})")
        check("태블릿 별빛 친구 표시 (오른쪽 위, 화면 안)", fr['vis'] and fr['screen']['x'] > fr['vw']*0.5 and fr['screen']['x'] < fr['vw'] and fr['screen']['y'] < fr['vh']*0.5, str(fr['screen']))

        # HUD 토글 버튼 (터치 탭)
        await pg.evaluate("() => __museum.friend.setEnabled(false); __museum.ui.updateHud(); __museum.friend.setEnabled(__museum.progress.state.friendOn !== false)")
        for sel in ['#btn-mode','#btn-friend','#btn-living','#btn-story','#btn-wish']:
            vis = await pg.evaluate("(s) => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.right <= innerWidth + 1 && r.left >= -1 && r.bottom <= innerHeight + 1; }", sel)
            check(f"태블릿 버튼 화면 안 ({sel})", vis)
        await pg.tap("#btn-friend"); await pg.wait_for_timeout(300)
        off = await pg.evaluate("() => ({on: __museum.friend.enabled, txt: document.querySelector('#btn-friend').textContent})")
        check("태블릿 별빛 친구 OFF 탭", (not off['on']) and 'OFF' in off['txt'], str(off))
        await pg.tap("#btn-friend"); await pg.wait_for_timeout(200)

        # 앞방으로 이동 후 그림 탭 → 제자리 도슨트
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 9.4, 0)")
        for _ in range(60):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => __museum.stats().zones.sapphire") == 'loaded': break
        await pg.wait_for_timeout(600)
        await shot(pg, f"{SHOTS}/verify_tablet_1-1.png")
        aim = await pg.evaluate("""() => {
          const e = __museum.deps.interactiveArt.find(x => x.artId === 'school-of-athens');
          const P = __museum.player, cam = __museum.camera;
          e.mesh.updateMatrixWorld(true);
          const wp = cam.position.clone(); e.mesh.getWorldPosition(wp);
          const me = e.mesh.matrixWorld.elements; let nx = me[8], nz = me[10];
          const len = Math.hypot(nx, nz) || 1; const dist = 3.2;
          const px = wp.x + nx/len*dist, pz = wp.z + nz/len*dist;
          if (P.isWalkable(px, pz)) { P.pos.x = px; P.pos.z = pz; }
          P.faceTo(wp.x, wp.z); P.pitch = Math.atan2(wp.y - P.eye, dist) * 0.9; P.bob = 0; P.mode = 'free'; P.applyCamera();
          cam.updateMatrixWorld(true);
          const v = wp.clone().project(cam);
          return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight), pos: {...P.pos}, yaw: P.yaw, pitch: P.pitch };
        }""")
        before = await pg.evaluate("() => ({pos: {...__museum.player.pos}, yaw: __museum.player.yaw, pitch: __museum.player.pitch})")
        await pg.touchscreen.tap(aim['x'], aim['y'])
        await pg.wait_for_timeout(900)
        after = await pg.evaluate("() => ({pos: {...__museum.player.pos}, yaw: __museum.player.yaw, pitch: __museum.player.pitch, modal: !document.querySelector('#modal').classList.contains('hidden'), title: document.querySelector('.docent .info h2')?.textContent || '', puzzle: !!document.querySelector('.puzzle-card'), speak: !!document.querySelector('.speak-btn'), rec: !!document.querySelector('.rec-toggle')})")
        dp = ((after['pos']['x']-before['pos']['x'])**2 + (after['pos']['z']-before['pos']['z'])**2) ** 0.5
        check("태블릿 그림 탭 → 도슨트 열림 (퍼즐·녹음·읽어주기 포함)", after['modal'] and after['title'] == '아테네 학당' and after['puzzle'] and after['speak'] and after['rec'], after['title'])
        check("태블릿 그림 탭 → 카메라 제자리·점프 없음", dp < 0.001 and abs(after['yaw']-before['yaw']) < 1e-6 and abs(after['pitch']-before['pitch']) < 1e-6, f"move {dp:.4f}")
        await shot(pg, f"{SHOTS}/verify_tablet_docent.png")
        # 퍼즐 탭 → 보석
        await pg.tap(".pz-opt[data-idx='1']")
        await pg.wait_for_timeout(700)
        g = await pg.evaluate("() => ({gem: document.querySelector('#gem-count').textContent, solved: __museum.progress.isSolved('school-of-athens')})")
        check("태블릿 퍼즐 정답 탭 → 보석 +1", g['gem'] == '1' and g['solved'], str(g))
        await pg.evaluate("() => __museum.ui.close()")
        await pg.wait_for_timeout(300)

        # 벤치 탭 → 현재 자리에서 걸어가 앉기
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 7.6, 0)")
        await pg.wait_for_timeout(300)
        seat = await pg.evaluate("""() => {
          const s = __museum.deps.seats.find(x => x.zoneId === 'sapphire');
          const P = __museum.player; P.faceTo(s.seatPos.x, s.seatPos.z); P.pitch = -0.15; P.applyCamera(); __museum.camera.updateMatrixWorld(true);
          const wp = s.hit.getWorldPosition(new (s.hit.position.constructor)()); const v = wp.clone().project(__museum.camera);
          return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight), seat: {x: s.seatPos.x, z: s.seatPos.z}, pos: {...P.pos} };
        }""")
        await pg.touchscreen.tap(seat['x'], seat['y'])
        await pg.wait_for_timeout(400)
        mid = await pg.evaluate("() => ({mode: __museum.mode, pos: {...__museum.player.pos}})")
        check("태블릿 벤치 탭 → auto 이동 시작 (제자리에서 바로)", mid['mode'] == 'auto', str(mid['mode']))
        for _ in range(60):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => __museum.mode") == 'seated': break
        sit = await pg.evaluate("() => ({mode: __museum.mode, pos: {...__museum.player.pos}, eye: __museum.eyeY, sit: !document.querySelector('#sit-card').classList.contains('hidden')})")
        check("태블릿 벤치 탭 → 이동 후 착석", sit['mode'] == 'seated' and sit['sit'] and abs(sit['eye']-1.14) < 0.01 and abs(sit['pos']['z']-seat['seat']['z']) < 0.05, str(sit))
        check("태블릿 콘솔 에러 0건", len(errs) == 0, "; ".join(errs[:3]))
        print("RESULTS", sum(1 for _,ok,_ in results if ok), "/", len(results))
        await c.close(); await b.close()
asyncio.run(main())
