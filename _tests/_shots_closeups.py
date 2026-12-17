"""창문 겹침 제거·문틀 번쩍임 확인용 근접 컷"""
import asyncio, os
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 900, "height": 900})
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(1200)
        # 1) 루비 2-1: 창문이 그림과 겹치던 자리
        await pg.evaluate("""() => { __museum.friend.setEnabled(false); __museum.setMode('free');
            __museum.teleportLocal('ruby', 3.0, 5.0, 0); __museum.player.yaw += Math.PI * 0.5; __museum.player.pitch = 0.12; }""")
        await pg.wait_for_timeout(3000)
        await pg.screenshot(path="/workspace/downloads/fb_10_ruby_wall.png")
        # 2) 3-1 문틀 오른쪽 근접 (예전 번쩍임 자리)
        await pg.evaluate("""() => {
            const d = __museum.deps.doors.emerald;
            const slot = __museum.layout.slots.find(s => s.id === 'emerald');
            __museum.teleportLocal('emerald', slot.room.doorX + 1.1, 2.2, 0);
            __museum.player.yaw += Math.PI; __museum.player.pitch = 0.22;
        }""")
        await pg.wait_for_timeout(2200)
        await pg.screenshot(path="/workspace/downloads/fb_11_doorframe_close.png")
        print("errs", errs[:4], flush=True)
        await b.close()

asyncio.run(main())
