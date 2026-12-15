#!/usr/bin/env python3
"""라이브(https://cc1825.github.io/art/) 확인"""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _vtools import LP, BASE, SHOTS, ARGS, errors, shot, wait_ready, hook, walk_track, docent_probe
from playwright.async_api import async_playwright

report = {}


async def main():
    print("BASE:", BASE)
    async with async_playwright() as p:
        browser = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)
        ctx = await browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        page = await ctx.new_page()
        hook(page, "live")
        await page.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(page)
        report["boot"] = await page.evaluate("""() => ({ zone: __museum.zone, overlaps: __museum.overlaps(),
            rooms: __museum.rooms().map(r => ({id: r.id, depth: r.depth, distance: r.distance, entranceDist: r.entranceDist})),
            trees: __museum.deps.surroundings.trees.length, info: __museum.info() })""")
        print("LIVE BOOT:", json.dumps(report["boot"], ensure_ascii=False)[:400])
        await shot(page, f"{SHOTS}/museum_live_01_boot.png")

        await page.evaluate("() => __museum.teleport('rotunda', 0, 6.0, 0)")
        await page.wait_for_timeout(600)
        ys = await walk_track(page, "w", 4000) + await walk_track(page, "s", 1500)
        report["walk_y"] = {"min": min(ys), "max": max(ys), "samples": len(ys)}
        print("LIVE WALK Y:", json.dumps(report["walk_y"]))

        await page.evaluate("() => __museum.teleport('dialogue', 0, 2.0, 0)")
        await page.wait_for_timeout(800)
        await page.evaluate("() => __museum.sitZone('dialogue')")
        await page.wait_for_timeout(600)
        sit = await page.evaluate("() => ({mode:__museum.mode, y:+__museum.camera.position.y.toFixed(3)})")
        p0 = await page.evaluate("() => ({...__museum.pos})")
        await page.keyboard.down("w"); await page.wait_for_timeout(2000); await page.keyboard.up("w")
        await page.wait_for_timeout(300)
        p1 = await page.evaluate("() => ({...__museum.pos})")
        after = await page.evaluate("() => ({mode:__museum.mode, y:+__museum.camera.position.y.toFixed(3)})")
        after["moved"] = round(((p1["x"] - p0["x"]) ** 2 + (p1["z"] - p0["z"]) ** 2) ** 0.5, 2)
        report["sit_stand"] = {"sit": sit, "after": after}
        print("LIVE SIT/STAND:", json.dumps(report["sit_stand"], ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_live_02_stand.png")

        await page.evaluate("() => __museum.openArt('primavera')")
        await page.wait_for_timeout(2500)
        report["docent"] = await docent_probe(page)
        print("LIVE DOCENT:", json.dumps(report["docent"], ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_live_03_docent.png")
        await page.evaluate("() => __museum.ui.close()")

        await page.evaluate("() => __museum.teleport('pavilion', 0, 1.0, 90)")
        await page.wait_for_timeout(2500)
        await shot(page, f"{SHOTS}/museum_live_04_pavilion.png")
        await page.locator("#minimap-wrap").screenshot(path=f"{SHOTS}/museum_live_05_minimap.png")
        await ctx.close()
        await browser.close()

    print("=== LIVE ERRORS:", len(errors))
    for e in errors[:10]:
        print("  ", e)
    report["errors"] = errors
    json.dump(report, open(f"{SHOTS}/museum_live_report.json", "w"), ensure_ascii=False, indent=2)

asyncio.run(main())
