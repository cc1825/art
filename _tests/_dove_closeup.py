import asyncio, os, sys
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 700, "height": 700})
        pg = await c.new_page()
        await pg.goto("http://127.0.0.1:8781/index.html", wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.teleport('garden', 0, 4.0, 0); }")
        await pg.wait_for_timeout(1200)
        r = await pg.evaluate("""() => {
            const w = __museum.fountain.walkers[0];
            const wp = __museum.camera.position.clone();
            w.g.getWorldPosition(wp);
            const P = __museum.player;
            P.pos.x = wp.x + 0.9; P.pos.z = wp.z + 0.9; P.faceTo(wp.x, wp.z);
            P.pitch = -0.42; P.mode = 'free'; P.applyCamera();
            return { wp: [wp.x, wp.y, wp.z], pos: { x: P.pos.x, z: P.pos.z } };
        }""")
        print(r, flush=True)
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path="/workspace/downloads/dove_closeup.png")
        await b.close()

asyncio.run(main())
