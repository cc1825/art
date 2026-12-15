import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _vtools import LP, BASE, SHOTS, ARGS, errors, shot, wait_ready, hook
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(env={**os.environ,"LD_LIBRARY_PATH":LP},args=ARGS)
        c=await b.new_context(viewport={"width":1280,"height":800})
        pg=await c.new_page()
        hook(pg,"g")
        await pg.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(pg)
        await pg.evaluate("() => __museum.teleport('garden', 0, 9.0, 180)")
        await pg.wait_for_timeout(4000)
        await shot(pg, f"{SHOTS}/museum_fix_09_garden_desktop.png")
        await pg.locator("#minimap-wrap").screenshot(path=f"{SHOTS}/museum_fix_10_minimap_desktop.png")
        # 온실을 정원 쪽에서 바라보기
        await pg.evaluate("() => __museum.teleport('garden', 0, 22.0, 200)")
        await pg.wait_for_timeout(2500)
        await shot(pg, f"{SHOTS}/museum_fix_17_garden_to_pavilion.png")
        print("errors", len(errors))
        await b.close()
asyncio.run(main())
