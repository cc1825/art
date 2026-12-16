import asyncio, os, sys
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = "http://127.0.0.1:8781/index.html"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
SHOTS = "/workspace/downloads"
BATCH = os.environ.get("BATCH", "A")
async def shot(pg, path):
    for k in range(4):
        try:
            await pg.wait_for_timeout(900); await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e:
            print("retry", str(e)[:60], flush=True); await pg.wait_for_timeout(2500)
    return False
async def boot(b, w=1280, h=800):
    c = await b.new_context(viewport={"width":w,"height":h})
    pg = await c.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text[:150]) if m.type=="error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
    await pg.wait_for_timeout(1200)
    return c, pg, errs
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        if BATCH == "A":
            c, pg, errs = await boot(b)
            await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 9.4, 0)")
            for _ in range(60):
                await pg.wait_for_timeout(400)
                if await pg.evaluate("() => __museum.stats().zones.sapphire") == 'loaded': break
            # 5개 퍼즐 풀기 → 문 열림
            for aid in ['mona-lisa','school-of-athens','primavera','birth-of-venus','girl-pearl']:
                await pg.evaluate("(id) => __museum.solvePuzzle(id)", aid)
            for _ in range(40):
                await pg.wait_for_timeout(300)
                if await pg.evaluate("() => __museum.doors.sapphire.progress >= 0.999"): break
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => { __museum.teleportLocal('sapphire', 0, 9.4, 0); __museum.player.pitch = 0.04; }")
            await pg.wait_for_timeout(900)
            await shot(pg, f"{SHOTS}/verify_door_open_sapphire.png")
            # 가든 분수대
            await pg.evaluate("() => __museum.teleport('garden', 0, 6.2, 0)")
            await pg.wait_for_timeout(1200)
            await pg.click("#btn-wish"); await pg.wait_for_timeout(500)
            await pg.click(".throw-btn[data-n='5']"); await pg.wait_for_timeout(1100)
            await shot(pg, f"{SHOTS}/verify_fountain_modal.png")
            await pg.fill("#wish-input", "은서가 미술관에서 매일 새로운 이야기를 만나게 해 주세요")
            await pg.click(".wish-btn"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => { __museum.player.pitch = 0.18; __museum.player.applyCamera(); }")
            await pg.wait_for_timeout(500)
            await shot(pg, f"{SHOTS}/verify_fountain_dove.png")
            print("A errs", errs[:3], flush=True)
            await c.close()
        elif BATCH == "B":
            c, pg, errs = await boot(b)
            await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 7.5, 0)")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => __museum.openArt('mona-lisa')")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const b = document.querySelector('.puzzle-card'); if (b) b.scrollIntoView({block:'center'}); }")
            await pg.wait_for_timeout(400)
            await shot(pg, f"{SHOTS}/verify_docent_puzzle.png")
            await pg.click(".rec-toggle"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const b = document.querySelector('.recorder'); if (b) b.scrollIntoView({block:'center'}); }")
            await pg.wait_for_timeout(400)
            await shot(pg, f"{SHOTS}/verify_docent_recorder.png")
            await pg.fill(".rec-title", "모나리자가 웃는 비밀")
            await pg.fill(".rec-memo", "모나리자는 바람이 불 때만 살짝 웃는대요.")
            await pg.click(".rec-save"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => __museum.ui.close()")
            await pg.click("#btn-story"); await pg.wait_for_timeout(1600)
            await shot(pg, f"{SHOTS}/verify_storybook.png")
            print("B errs", errs[:3], flush=True)
            await c.close()
        await b.close()
asyncio.run(main())
