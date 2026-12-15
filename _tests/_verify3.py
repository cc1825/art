#!/usr/bin/env python3
"""3부: 온실 파빌리온 사방 + 정원 + 미니맵 (1280×800)"""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _vtools import LP, BASE, SHOTS, ARGS, errors, shot, wait_ready, hook
from playwright.async_api import async_playwright

report = {}


async def main():
    os.makedirs(SHOTS, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)
        ctx = await browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        page = await ctx.new_page()
        hook(page, "pavilion")
        await page.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(page)
        await page.evaluate("() => __museum.teleport('pavilion', 0, 1.0, 0)")
        await page.wait_for_timeout(2500)
        for i, yaw in enumerate([0, 90, 180, 270]):
            await page.evaluate(f"() => __museum.teleport('pavilion', 0, 1.0, {yaw})")
            await page.wait_for_timeout(2000)
            await shot(page, f"{SHOTS}/museum_fix_08_pavilion_{i}_{yaw}.png")
        report["pavilion_zone"] = await page.evaluate("() => __museum.zone")
        await page.evaluate("() => __museum.teleport('pavilion', -4.0, -2.0, 250)")
        await page.wait_for_timeout(2000)
        await shot(page, f"{SHOTS}/museum_fix_08_pavilion_corner.png")

        await page.evaluate("() => __museum.teleport('garden', 0, 8.0, 180)")
        await page.wait_for_timeout(2000)
        await shot(page, f"{SHOTS}/museum_fix_09_garden_desktop.png")
        await page.locator("#minimap-wrap").screenshot(path=f"{SHOTS}/museum_fix_10_minimap_desktop.png")
        report["canvas"] = await page.evaluate("""() => { const c = document.getElementById('scene');
            const gl = c.getContext('webgl2') || c.getContext('webgl'); return { lost: gl ? gl.isContextLost() : 'nogl' }; }""")
        report["info"] = await page.evaluate("() => __museum.info()")
        await ctx.close()
        await browser.close()

    print("canvas:", report["canvas"], "| info:", json.dumps(report["info"]))
    print("=== ERRORS:", len(errors))
    for e in errors[:20]:
        print("  ", e)
    report["errors"] = errors
    json.dump(report, open(f"{SHOTS}/museum_fix_report3.json", "w"), ensure_ascii=False, indent=2)

asyncio.run(main())
