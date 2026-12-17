"""미술관 피드백 반영 검증 — 스크린샷 + 상태 체크
실행: python3 _tests/_verify_feedback.py   (http://127.0.0.1:8781 서버 필요)
"""
import asyncio, os, json, sys
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SHOTS = "/workspace/downloads"
results = []

def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)

async def new_page(p, w, h, touch=False):
    b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
    c = await b.new_context(viewport={"width": w, "height": h}, is_mobile=touch, has_touch=touch, device_scale_factor=2 if touch else 1)
    pg = await c.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(f"[{m.type}] {m.text[:240]}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:300]}"))
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
    await pg.wait_for_timeout(1500)
    return b, pg, errs

async def shot(pg, name):
    for i in range(3):
        try:
            await pg.wait_for_timeout(600)
            await pg.screenshot(path=f"{SHOTS}/{name}", timeout=60000)
            return True
        except Exception as e:
            print("  retry shot", name, str(e)[:70], flush=True)
            await pg.wait_for_timeout(1500)
    return False

async def main():
    async with async_playwright() as p:
        all_errs = []

        # ── 1) 로툰다: 벤치 없음 + 맵 칩 + 층고 ──
        b, pg, errs = await new_page(p, 390, 844, touch=True)
        info = await pg.evaluate("""() => ({
            seats: __museum.deps.seats.map(s => s.zoneId),
            badge: [document.querySelector('#zone-badge b').textContent, document.querySelector('#zone-badge span').textContent],
            rotundaH: __museum.layout.rotunda.wallHeight,
            heights: __museum.layout.slots.filter(s=>s.id!=='garden').map(s => s.room.height),
            storyBtn: !!document.querySelector('#btn-story .hc-art'),
            wishBtn: !!document.querySelector('#btn-wish .hc-art')
        })""")
        check("로툰다 벤치 없음", not any(z == 'rotunda' for z in info['seats']), str(info['seats']))
        check("맵 칩 = 전체 맵 ON + 현위치", info['badge'] == ['전체 맵 ON', '중앙 로툰다'], str(info['badge']))
        check("층고 상향 (로툰다·10실)", info['rotundaH'] >= 14 and min(info['heights']) >= 10, f"rot {info['rotundaH']} / {info['heights']}")
        check("하단 HUD 그래픽(스탬프·보석)", info['storyBtn'] and info['wishBtn'], str(info['storyBtn']) + str(info['wishBtn']))
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.player.pitch = 0.02; }")
        await shot(pg, "fb_01_rotunda_mobile.png")
        all_errs += errs
        await b.close()

        # ── 2) 어두운 방(2-1) 벽: 금가루 점 제거 ──
        b, pg, errs = await new_page(p, 390, 844, touch=True)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.teleportLocal('ruby', 0, 9.0, 0); __museum.player.pitch = 0.06; }")
        await pg.wait_for_timeout(2500)
        await shot(pg, "fb_02_dark_room.png")
        all_errs += errs
        await b.close()

        # ── 3) 3-1 천장·간판·문틀 번쩍임 ──
        b, pg, errs = await new_page(p, 390, 844, touch=True)
        await pg.evaluate("""() => {
            __museum.friend.setEnabled(false);
            __museum.teleportLocal('emerald', -2.5, 8.5, 0);
            __museum.player.yaw = Math.PI;  // 문 쪽(정면) 보기
            __museum.player.pitch = 0.30;
        }""")
        await pg.wait_for_timeout(2200)
        await shot(pg, "fb_03_ceiling_sign.png")
        all_errs += errs
        await b.close()

        # ── 4) 3-1 미닫이 문 열림 ──
        b, pg, errs = await new_page(p, 390, 844, touch=True)
        await pg.evaluate("""() => {
            __museum.friend.setEnabled(false);
            __museum.setMode('free');
            __museum.teleportLocal('emerald', 0, 4.6, 0);
            __museum.player.yaw = Math.PI; __museum.player.pitch = 0.05;
        }""")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => __museum.openDoor('emerald', false)")
        await pg.wait_for_timeout(2600)
        door = await pg.evaluate("() => ({ open: __museum.doors.emerald.open, p: __museum.doors.emerald.progress })")
        check("3-1 문 열림 애니메이션 완료", door['open'] and door['p'] > 0.98, str(door))
        await shot(pg, "fb_04_sliding_door_open.png")
        all_errs += errs
        await b.close()

        # ── 5) 뒷방(3-2) 그림 로딩 ──
        b, pg, errs = await new_page(p, 390, 844, touch=True)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.setMode('free'); }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => __museum.openDoor('emerald', false)")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => __museum.teleportLocal('emerald-b', 0, 4.2, 0)")
        await pg.wait_for_timeout(7000)
        frames = await pg.evaluate("""() => __museum.deps.interactiveArt.filter(e => e.zoneId === 'emerald-b')
            .map(e => ({ art: e.artId, loaded: !!e.frame.userData.__loaded }))""")
        check("뒷방 그림 전부 로딩", all(f['loaded'] for f in frames) and len(frames) == 5, json.dumps(frames))
        await pg.evaluate("() => { __museum.player.pitch = 0.02; }")
        await shot(pg, "fb_05_backroom_loaded.png")
        all_errs += errs
        await b.close()

        # ── 6) 정원 분수대 + 걷는 비둘기 ──
        b, pg, errs = await new_page(p, 390, 844, touch=True)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.teleport('garden', 0, 4.2, 0); __museum.player.pitch = -0.02; }")
        await pg.wait_for_timeout(2000)
        doves = await pg.evaluate("() => ({ walkers: __museum.fountain.walkers.length, flying: __museum.fountain.flying })")
        check("분수대 둘레 비둘기", doves['walkers'] >= 4, str(doves))
        await shot(pg, "fb_06_garden_doves.png")
        all_errs += errs
        await b.close()

        # ── 7) 도슨트 이야기 라디오 + 벽면 움직이는 그림 ──
        b, pg, errs = await new_page(p, 1280, 800)
        await pg.evaluate("""() => {
            __museum.friend.setEnabled(false);
            __museum.setMode('free');
            __museum.teleportLocal('emerald', 0, 6.0, 0);
        }""")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => __museum.openArt('great-wave')")
        await pg.wait_for_timeout(1200)
        pick = await pg.evaluate("""() => ({
            has: !!document.querySelector('.story-pick'),
            items: [...document.querySelectorAll('.story-pick .sp-item')].map(el => el.textContent.replace(/\\s+/g,' ').trim().slice(0,90)),
        })""")
        check("도슨트에 '이 작품에 저장한 이야기' 라디오", pick['has'] and len(pick['items']) >= 2, json.dumps(pick['items'], ensure_ascii=False))
        await shot(pg, "fb_07_docent_stories.png")
        # 라디오 선택 → 벽 액자 영상
        await pg.evaluate("""() => {
            const inp = [...document.querySelectorAll('.story-pick input[type=radio]')].find(i => i.value === 'sheet-great-wave');
            inp.click();
        }""")
        await pg.wait_for_timeout(3000)
        liv = await pg.evaluate("""() => {
            const lf = __museum.livingFx;
            const items = [...lf.items.entries()].map(([k, v]) => ({ k, active: v.active, paused: v.video.paused, rs: v.video.readyState, src: v.src }));
            const fr = __museum.deps.interactiveArt.find(e => e.artId === 'great-wave');
            return { sel: lf.stats().selected, items, wallVideo: fr ? !!fr.frame.userData.livingActive : null };
        }""")
        ok_live = liv['sel'].get('great-wave') == 'sheet-great-wave' and any(i['active'] and not i['paused'] for i in liv['items']) and liv['wallVideo']
        check("선택한 이야기 영상이 벽 액자에서 재생", ok_live, json.dumps(liv, ensure_ascii=False)[:300])
        # 도슨트 닫고 벽면 확인
        await pg.evaluate("() => __museum.ui.close()")
        await pg.evaluate("""() => {
            const e = __museum.deps.interactiveArt.find(x => x.artId === 'great-wave');
            const cam = __museum.camera; const P = __museum.player;
            e.mesh.updateMatrixWorld(true);
            const wp = new (Object.getPrototypeOf(cam.position).constructor)(); e.mesh.getWorldPosition(wp);
            P.pos.x = wp.x; P.pos.z = wp.z + 4.2; P.faceTo(wp.x, wp.z); P.pitch = Math.atan2(wp.y - P.eye, 4.2) * 0.8; P.bob = 0; P.mode='free'; P.applyCamera();
        }""")
        await pg.wait_for_timeout(1500)
        await shot(pg, "fb_08_wall_living.png")
        all_errs += errs
        await b.close()

        # ── 8) 데스크톱 로툰다 ──
        b, pg, errs = await new_page(p, 1280, 800)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.player.pitch = 0.05; }")
        await pg.wait_for_timeout(800)
        await shot(pg, "fb_09_rotunda_desktop.png")
        all_errs += errs
        await b.close()

        print("\nCONSOLE ERRORS:", len(all_errs), flush=True)
        for e in all_errs[:10]:
            print("  ", e, flush=True)
        print("\nSUMMARY:", sum(1 for r in results if r[1]), "/", len(results), flush=True)

asyncio.run(main())
