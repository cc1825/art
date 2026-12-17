"""5개 문 열림 전수 확인 (스윙 문 포함) + 루비 방 창문 제거(라이브)"""
import asyncio, os, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "https://cc1825.github.io/museum/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=150000)
        await pg.wait_for_timeout(2000)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.setMode('free'); }")
        await pg.wait_for_timeout(400)
        for sid in ['sapphire', 'ruby', 'emerald', 'amethyst', 'topaz']:
            await pg.evaluate("(sid) => __museum.openDoor(sid, false)", sid)
            await pg.wait_for_timeout(1700)
            d = await pg.evaluate("(sid) => ({ open: __museum.doors[sid].open, p: __museum.doors[sid].progress })", sid)
            print(sid, d, flush=True)
        # 사파이어(스윙 문) 열린 모습
        await pg.evaluate("""() => { const slot = __museum.layout.slots.find(s => s.id === 'sapphire');
            __museum.teleportLocal('sapphire', slot.room.doorX, 4.2, 0); __museum.player.yaw += Math.PI; __museum.player.pitch = 0.04; }""")
        await pg.wait_for_timeout(2000)
        await pg.screenshot(path="/workspace/downloads/fb_12_sapphire_door_open.png")
        # 루비 방: 창문 제거 확인
        await pg.evaluate("""() => { __museum.teleportLocal('ruby', 3.0, 5.0, 0); __museum.player.yaw += Math.PI * 0.5; __museum.player.pitch = 0.10; }""")
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path="/workspace/downloads/fb_13_ruby_live.png")
        print("errs", errs[:5], flush=True)
        await b.close()

asyncio.run(main())
