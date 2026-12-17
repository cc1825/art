"""미술관 피드백 반영 — 스크린샷 재촬영 (문·뒷방·비둘기·도슨트 이야기·벽면 영상·데스크톱)"""
import asyncio, os, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SHOTS = "/workspace/downloads"

async def new_page(p, w, h, touch=False):
    b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
    c = await b.new_context(viewport={"width": w, "height": h}, is_mobile=touch, has_touch=touch, device_scale_factor=2 if touch else 1)
    pg = await c.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(f"[{m.type}] {m.text[:200]}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:300]}"))
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
    await pg.wait_for_timeout(1400)
    return b, pg, errs

async def shot(pg, name):
    for i in range(3):
        try:
            await pg.wait_for_timeout(700)
            await pg.screenshot(path=f"{SHOTS}/{name}", timeout=60000)
            return True
        except Exception as e:
            print("  retry", name, str(e)[:60], flush=True)
            await pg.wait_for_timeout(1600)
    return False

async def main():
    which = os.environ.get("WHICH", "door,back,dove,docent").split(",")
    async with async_playwright() as p:
        if "door" in which:
            b, pg, errs = await new_page(p, 390, 844, True)
            await pg.evaluate("""() => { __museum.friend.setEnabled(false); __museum.setMode('free');
                __museum.teleportLocal('emerald', 0.4, 4.4, 0); __museum.player.yaw += Math.PI; __museum.player.pitch = 0.06; }""")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => __museum.openDoor('emerald', false)")
            await pg.wait_for_timeout(2600)
            await shot(pg, "fb_04_sliding_door_open.png")
            print("door errs", errs[:3], flush=True)
            await b.close()

        if "back" in which:
            b, pg, errs = await new_page(p, 390, 844, True)
            await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.setMode('free'); }")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => __museum.openDoor('emerald', false)")
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => __museum.teleportLocal('emerald-b', 0, -4.0, 0)")
            await pg.wait_for_timeout(2500)
            await pg.evaluate("() => __museum.lookAtArt('hunters-snow', 7.5)")
            await pg.evaluate("() => { __museum.player.pitch = 0.06; }")
            await pg.wait_for_timeout(6500)
            lo = await pg.evaluate("() => __museum.deps.interactiveArt.filter(e=>e.zoneId==='emerald-b').map(e=>e.frame.userData.__loaded)")
            print("back loaded", lo, "errs", errs[:3], flush=True)
            await shot(pg, "fb_05_backroom_loaded.png")
            await b.close()

        if "dove" in which:
            b, pg, errs = await new_page(p, 390, 844, True)
            await pg.evaluate("""() => { __museum.friend.setEnabled(false);
                __museum.teleport('garden', 2.6, 3.4, 0); __museum.player.pitch = -0.12; }""")
            await pg.wait_for_timeout(2500)
            await shot(pg, "fb_06_garden_doves.png")
            print("dove errs", errs[:3], flush=True)
            await b.close()

        if "docent" in which:
            b, pg, errs = await new_page(p, 1280, 860)
            await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.setMode('free'); }")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => __museum.lookAtArt('great-wave', 4.6)")
            await pg.wait_for_timeout(3000)
            await pg.evaluate("() => __museum.openArt('great-wave')")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("""() => { const el = document.querySelector('.docent .info'); if (el) el.scrollTop = el.scrollHeight; const b2 = document.querySelector('.docent .info-body'); if (b2) b2.scrollTop = b2.scrollHeight; }""")
            await pg.wait_for_timeout(500)
            await shot(pg, "fb_07_docent_stories.png")
            # 라디오 선택
            await pg.evaluate("""() => { const i = [...document.querySelectorAll('.story-pick input')].find(x => x.value === 'sheet-great-wave'); i.click(); }""")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => __museum.ui.close()")
            await pg.evaluate("() => { __museum.lookAtArt('great-wave', 8.2); __museum.player.pitch = 0.06; }")
            await pg.wait_for_timeout(1800)
            liv = await pg.evaluate("() => __museum.livingFx.stats()")
            print("living", json.dumps(liv, ensure_ascii=False), flush=True)
            await shot(pg, "fb_08_wall_living.png")
            print("docent errs", errs[:3], flush=True)
            await b.close()

        if "desktop" in which:
            b, pg, errs = await new_page(p, 1280, 800)
            await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.player.pitch = 0.04; }")
            await pg.wait_for_timeout(900)
            await shot(pg, "fb_09_rotunda_desktop.png")
            await b.close()

asyncio.run(main())
