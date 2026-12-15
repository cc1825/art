#!/usr/bin/env python3
"""1부: 데스크톱 — 시점·앉기·자동 일어서기·미니맵 겹침·도슨트 UI·온실 사방 정원"""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _vtools import LP, BASE, SHOTS, ARGS, errors, shot, wait_ready, hook, walk_track, docent_probe
from playwright.async_api import async_playwright

report = {}


async def main():
    os.makedirs(SHOTS, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)
        ctx = await browser.new_context(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        page = await ctx.new_page()
        hook(page, "desktop")
        await page.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(page)

        boot = await page.evaluate("""() => ({ zone: __museum.zone, rooms: __museum.rooms(),
            overlaps: __museum.overlaps(), trees: __museum.deps.surroundings.trees.length,
            info: __museum.info() })""")
        report["boot"] = {k: boot[k] for k in ("zone", "overlaps", "trees", "info")}
        report["rooms"] = boot["rooms"]
        print("OVERLAPS:", boot["overlaps"], "| TREES:", boot["trees"], "| INFO:", json.dumps(boot["info"]))
        print("ROOMS:", json.dumps([{k: r[k] for k in ("id", "width", "depth", "distance", "entranceDist", "extended")} for r in boot["rooms"]], ensure_ascii=False))
        trees = await page.evaluate("() => __museum.deps.surroundings.trees")
        json.dump(trees, open(f"{SHOTS}/trees.json", "w"))
        json.dump(await page.evaluate("() => __museum.layout.slots.map(s => ({id:s.id, angleDeg:s.angleDeg, distance:s.distance, w:s.room.width, d:s.room.depth, layout:s.layout}))"),
                  open(f"{SHOTS}/rooms_resolved.json", "w"), ensure_ascii=False, indent=1)

        # 1) 걷는 동안 시점 높이
        await page.evaluate("() => __museum.teleport('rotunda', 0, 6.0, 0)")
        await page.wait_for_timeout(600)
        ys = await walk_track(page, "w", 5000) + await walk_track(page, "s", 2000) + await walk_track(page, "a", 1500) + await walk_track(page, "d", 1500)
        report["walk_y"] = {"samples": len(ys), "min": min(ys), "max": max(ys), "first": ys[:3], "last": ys[-3:]}
        print("WALK Y:", json.dumps(report["walk_y"]))
        await shot(page, f"{SHOTS}/museum_fix_01_walk_desktop.png")

        # 2) 벤치 앉기
        await page.evaluate("() => __museum.teleport('dialogue', 0, 2.0, 0)")
        await page.wait_for_timeout(800)
        await page.evaluate("() => __museum.sitZone('dialogue')")
        await page.wait_for_timeout(700)
        sit = await page.evaluate("""() => ({mode: __museum.mode, y: +__museum.camera.position.y.toFixed(3),
            card: !document.querySelector('#sit-card').classList.contains('hidden')})""")
        report["sit"] = sit
        print("SIT:", json.dumps(sit, ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_fix_02_seated_desktop.png")

        # 3) 앉은 채 WASD → 자동 일어서기 + 이동
        p0 = await page.evaluate("() => ({...__museum.pos})")
        ys2 = await walk_track(page, "w", 2500)
        await page.wait_for_timeout(300)
        p1 = await page.evaluate("() => ({...__museum.pos})")
        st = await page.evaluate("""() => ({mode: __museum.mode, y: +__museum.camera.position.y.toFixed(3),
            card: !document.querySelector('#sit-card').classList.contains('hidden')})""")
        st["moved"] = round(((p1["x"] - p0["x"]) ** 2 + (p1["z"] - p0["z"]) ** 2) ** 0.5, 2)
        st["y_after_first_second"] = ys2[3:]
        report["stand_walk"] = st
        print("STAND+WALK:", json.dumps(st, ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_fix_03_stand_desktop.png")

        # 4) 앉은 채 미니맵 워프 → 자동 일어서기 + 다른 방 도착
        await page.evaluate("() => __museum.sitZone('dialogue')")
        await page.wait_for_timeout(500)
        seated2 = await page.evaluate("() => ({mode: __museum.mode, y: +__museum.camera.position.y.toFixed(3)})")
        await page.evaluate("() => { __museum.goToZone('velvet', true); __museum.player.routeSpeed = 60; }")
        cur = None
        for _ in range(80):
            await page.wait_for_timeout(500)
            cur = await page.evaluate("() => ({mode: __museum.mode, zone: __museum.zone, y: +__museum.camera.position.y.toFixed(2)})")
            if cur["mode"] == "free" and cur["zone"] == "velvet":
                break
        report["sit_warp"] = {"seated": seated2, "arrived": cur}
        print("SIT→WARP:", json.dumps(report["sit_warp"], ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_fix_04_warp_velvet_desktop.png")

        # 5) 도슨트 — 큰 화면 레이아웃
        await page.evaluate("() => __museum.teleport('dialogue', 0, -2.0, 0)")
        await page.wait_for_timeout(1200)
        await page.evaluate("() => __museum.openArt('primavera')")
        await page.wait_for_function("() => !document.querySelector('#modal').classList.contains('hidden')", timeout=30000)
        await page.wait_for_timeout(2200)
        d1 = await docent_probe(page)
        report["docent_open"] = d1
        print("DOCENT:", json.dumps(d1, ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_fix_05_docent_desktop.png")
        await page.click(".tabs button[data-tab='adult']")
        await page.wait_for_timeout(700)
        await shot(page, f"{SHOTS}/museum_fix_06_docent_adult_desktop.png")
        await page.click(".panel-toggle")
        await page.wait_for_timeout(900)
        d2 = await docent_probe(page)
        report["docent_collapsed"] = d2
        print("DOCENT COLLAPSED:", json.dumps(d2, ensure_ascii=False))
        await shot(page, f"{SHOTS}/museum_fix_07_docent_collapsed_desktop.png")
        await page.click(".panel-toggle")
        await page.wait_for_timeout(600)
        await page.click(".modal-close")
        await page.wait_for_timeout(400)

        report["canvas_1600"] = await page.evaluate("""() => { const c = document.getElementById('scene');
            const gl = c.getContext('webgl2') || c.getContext('webgl'); return { lost: gl ? gl.isContextLost() : 'nogl' }; }""")
        await ctx.close()
        await browser.close()

    print("\n=== ERRORS:", len(errors))
    for e in errors[:20]:
        print("  ", e)
    report["errors"] = errors
    json.dump(report, open(f"{SHOTS}/museum_fix_report1.json", "w"), ensure_ascii=False, indent=2)

asyncio.run(main())
