#!/usr/bin/env python3
"""2부: 방사형 자동 확장(작품 추가) + 모바일"""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _vtools import LP, BASE, SHOTS, ARGS, errors, shot, wait_ready, hook, walk_track, docent_probe
from playwright.async_api import async_playwright

report = {}


async def main():
    os.makedirs(SHOTS, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)

        # ── 방사형 확장: 옆벽 작품을 늘린 레이아웃으로 부팅 ──
        ctx3 = await browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        p3 = await ctx3.new_page()
        hook(p3, "grow")

        async def grow(route):
            resp = await route.fetch()
            data = await resp.json()
            for s in data["slots"]:
                if s["id"] == "scroll":
                    for u in (0.10, 0.30, 0.50, 0.70, 0.90):
                        s["room"]["artworks"].append({"art": "crows", "wall": "Wall-2", "u": u, "v": 0.5, "height": 2.4, "style": "scroll"})
                        s["room"]["artworks"].append({"art": "great-wave", "wall": "Wall-3", "u": u + 0.01, "v": 0.5, "height": 2.2, "style": "thin"})
            await route.fulfill(response=resp, json=data)

        await p3.route("**/data/museum-layout.json", grow)
        await p3.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(p3)
        grown = await p3.evaluate("() => __museum.rooms()")
        report["grown"] = grown
        report["grown_overlaps"] = await p3.evaluate("() => __museum.overlaps()")
        print("GROWN:", json.dumps([{k: r[k] for k in ("id", "authoredDepth", "depth", "distance", "entranceDist", "deltaDepth")} for r in grown], ensure_ascii=False))
        print("GROWN OVERLAPS:", report["grown_overlaps"])
        await p3.locator("#minimap-wrap").screenshot(path=f"{SHOTS}/museum_fix_11_minimap_grown.png")
        await p3.evaluate("() => __museum.teleport('scroll', 0, 2.0, 0)")
        await p3.wait_for_timeout(3500)
        await shot(p3, f"{SHOTS}/museum_fix_12_grown_scroll_inside.png")
        # 확장된 방 안을 걸어서 통과 (시점 y 유지)
        ys = await walk_track(p3, "w", 5000)
        report["grown_walk_y"] = {"min": min(ys), "max": max(ys), "samples": len(ys)}
        ppos = await p3.evaluate("() => ({pos: __museum.pos, zone: __museum.zone})")
        report["grown_walk_pos"] = ppos
        print("GROWN WALK:", json.dumps(report["grown_walk_y"]), json.dumps(ppos))
        await shot(p3, f"{SHOTS}/museum_fix_13_grown_scroll_walk.png")
        await ctx3.close()

        # ── 모바일 ──
        ctx2 = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                         is_mobile=True, has_touch=True,
                                         user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        m = await ctx2.new_page()
        hook(m, "mobile")
        await m.goto(BASE, wait_until="domcontentloaded")
        await wait_ready(m)
        print("MOBILE:", json.dumps(await m.evaluate("() => ({zone:__museum.zone, overlaps:__museum.overlaps()})"), ensure_ascii=False))
        await m.locator("#minimap-wrap").screenshot(path=f"{SHOTS}/museum_fix_14_minimap_mobile.png")

        await m.evaluate("() => __museum.teleport('scroll', 0, 2.0, 0)")
        await m.wait_for_timeout(1500)
        await m.evaluate("() => __museum.openArt('great-wave')")
        await m.wait_for_timeout(2500)
        dm = await docent_probe(m)
        report["docent_mobile"] = dm
        print("DOCENT MOBILE:", json.dumps(dm, ensure_ascii=False))
        await shot(m, f"{SHOTS}/museum_fix_15_docent_mobile.png")
        await m.evaluate("() => __museum.ui.close()")

        # 앉은 뒤 조이스틱
        await m.evaluate("() => __museum.teleport('media', 0, 2.0, 0)")
        await m.wait_for_timeout(900)
        await m.evaluate("() => __museum.sitZone('media')")
        await m.wait_for_timeout(600)
        before = await m.evaluate("() => ({mode:__museum.mode, y:+__museum.camera.position.y.toFixed(3), pos:{...__museum.pos}})")
        joy = await m.locator("#joystick").bounding_box()
        await m.mouse.move(joy["x"] + joy["width"] / 2, joy["y"] + joy["height"] / 2)
        await m.mouse.down()
        await m.mouse.move(joy["x"] + joy["width"] / 2, joy["y"] + joy["height"] / 2 - 40, steps=5)
        ys = []
        for _ in range(8):
            await m.wait_for_timeout(220)
            ys.append(round(await m.evaluate("() => __museum.camera.position.y"), 3))
        await m.mouse.up()
        await m.wait_for_timeout(400)
        after = await m.evaluate("() => ({mode:__museum.mode, y:+__museum.camera.position.y.toFixed(3), pos:{...__museum.pos}})")
        moved = round(((after["pos"]["x"] - before["pos"]["x"]) ** 2 + (after["pos"]["z"] - before["pos"]["z"]) ** 2) ** 0.5, 2)
        report["mobile_joy"] = {"before": before, "after": after, "ys": ys, "moved": moved}
        print("MOBILE JOY:", json.dumps(report["mobile_joy"], ensure_ascii=False))
        await shot(m, f"{SHOTS}/museum_fix_16_mobile_joy.png")
        await ctx2.close()
        await browser.close()

    print("\n=== ERRORS:", len(errors))
    for e in errors[:20]:
        print("  ", e)
    report["errors"] = errors
    json.dump(report, open(f"{SHOTS}/museum_fix_report2.json", "w"), ensure_ascii=False, indent=2)

asyncio.run(main())
