import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from _vtools import LP, BASE, SHOTS, ARGS, errors, wait_ready, hook
from playwright.async_api import async_playwright


async def shot_until_bright(pg, path, tries=6):
    for i in range(tries):
        await pg.wait_for_timeout(1400)
        await pg.screenshot(path=path, timeout=60000)
        im = Image.open(path).convert('RGB')
        px = [im.getpixel((640, 300)), im.getpixel((640, 600)), im.getpixel((200, 400))]
        if sum(sum(p) for p in px) > 220:
            return px
    return None


async def main():
    print("BASE:", BASE)
    async with async_playwright() as p:
        b = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)
        c = await b.new_context(viewport={"width": 1280, "height": 800})
        pg = await c.new_page()
        hook(pg, "live")
        await pg.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(pg)
        await pg.evaluate("() => __museum.teleport('pavilion', 0, 1.0, 90)")
        print("pavilion px:", await shot_until_bright(pg, f"{SHOTS}/museum_live_04_pavilion.png"))
        await pg.evaluate("() => __museum.teleport('pavilion', 0, 1.0, 270)")
        print("pavilion270 px:", await shot_until_bright(pg, f"{SHOTS}/museum_live_04b_pavilion270.png"))
        await pg.evaluate("() => __museum.teleport('garden', 0, 9.0, 180)")
        print("garden px:", await shot_until_bright(pg, f"{SHOTS}/museum_live_06_garden.png"))
        await pg.locator("#minimap-wrap").screenshot(path=f"{SHOTS}/museum_live_05_minimap.png")
        print("errors", len(errors))
        await b.close()
asyncio.run(main())
