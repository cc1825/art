# -*- coding: utf-8 -*-
"""2026-12-16 최종 검증 스크린샷 → /workspace/downloads/verify_2026-12-16_*.png"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
BASE = "http://127.0.0.1:8781/index.html"
OUT = "/workspace/downloads"

async def new_page(p, vp, touch=False):
    b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
    c = await b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=1)
    pg = await c.new_page()
    async def _mock_sheet(route): await route.fulfill(status=200, content_type="text/plain", body='{"ok":true}')
    await pg.route("**/*script.google.com/**", _mock_sheet)
    errs = []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:300]))
    await pg.goto(BASE, wait_until="domcontentloaded", timeout=30000)
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=90000)
    await pg.wait_for_timeout(700)
    return b, pg, errs

async def wait_zone(pg, zid, max_s=25):
    for _ in range(int(max_s * 2)):
        if await pg.evaluate("(z) => __museum.stats().zones[z] === 'loaded'", zid): break
        await pg.wait_for_timeout(400)
    await pg.wait_for_timeout(600)

async def shot(pg, name):
    await pg.screenshot(path=f"{OUT}/{name}", timeout=60000)
    print("SHOT", name, flush=True)

async def hide_banner(pg):
    await pg.evaluate("() => document.querySelector('#banner')?.classList.add('hidden')")

async def g1(p):
    b, pg, errs = await new_page(p, {"width": 1280, "height": 800})
    await pg.evaluate("() => __museum.friend.setEnabled(false)")
    for hall in ["sapphire", "ruby", "emerald"]:
        await pg.evaluate("(h) => { __museum.teleportLocal(h, 0, 10.2, 0); __museum.player.pitch = 0.03; }", hall)
        await wait_zone(pg, hall)
        await hide_banner(pg)
        await shot(pg, f"verify_2026-12-16_{hall}_front.png")
    if errs: print("ERR g1", errs[:2])
    await b.close()

async def g2(p):
    b, pg, errs = await new_page(p, {"width": 1280, "height": 800})
    await pg.evaluate("() => __museum.friend.setEnabled(false)")
    await pg.evaluate("() => { __museum.teleportLocal('amethyst', 0, 10.2, 0); __museum.player.pitch = 0.03; }")
    await wait_zone(pg, "amethyst"); await hide_banner(pg)
    await shot(pg, "verify_2026-12-16_amethyst_front.png")
    await pg.evaluate("() => { __museum.teleportLocal('topaz', 0, 9.8, 0); __museum.player.pitch = 0.04; }")
    await wait_zone(pg, "topaz"); await hide_banner(pg)
    await shot(pg, "verify_2026-12-16_5-1_greenhouse_front.png")
    await pg.evaluate("() => { __museum.teleportLocal('topaz', 0, 6.2, -85); __museum.player.pitch = 0.02; }")
    await hide_banner(pg); await pg.wait_for_timeout(700)
    await shot(pg, "verify_2026-12-16_5-1_greenhouse_side.png")
    if errs: print("ERR g2", errs[:2])
    await b.close()

async def g3(p):
    b, pg, errs = await new_page(p, {"width": 1280, "height": 800})
    await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.teleportLocal('topaz-b', 0, -2.0, 0); __museum.player.pitch = 0.04; }")
    await wait_zone(pg, "topaz-b"); await hide_banner(pg)
    await shot(pg, "verify_2026-12-16_5-2_greenhouse_back.png")
    await pg.evaluate("() => { __museum.teleportLocal('topaz-b', 0, -5.0, -85); __museum.player.pitch = 0.02; }")
    await hide_banner(pg); await pg.wait_for_timeout(700)
    await shot(pg, "verify_2026-12-16_5-2_greenhouse_side.png")
    await pg.evaluate("""() => {
      __museum.teleportLocal('topaz', 0, 9.8, 0); __museum.player.pitch = 0.04;
      for (const id of ['poppies','water-lilies','van-gogh-irises','irises','almond-blossom']) __museum.solvePuzzle(id);
    }""")
    for _ in range(45):
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => __museum.doors.topaz.progress >= 0.999"): break
    await hide_banner(pg); await pg.wait_for_timeout(500)
    await shot(pg, "verify_2026-12-16_5-1_doors_open.png")
    if errs: print("ERR g3", errs[:2])
    await b.close()

async def g4(p):
    b, pg, errs = await new_page(p, {"width": 1280, "height": 800})
    await pg.evaluate("() => __museum.openArt('poppies')")
    await pg.wait_for_timeout(900)
    await shot(pg, "verify_2026-12-16_desktop_docent_expanded.png")
    await pg.click(".panel-toggle")
    await pg.wait_for_timeout(1500)
    info = await pg.evaluate("""() => { const c=document.querySelector('.modal-close').getBoundingClientRect(); const t=document.querySelector('.panel-toggle').getBoundingClientRect(); return {gap: Math.round(c.left - t.right), t:[Math.round(t.left),Math.round(t.right)], c:[Math.round(c.left),Math.round(c.right)]}; }""")
    print("desktop collapsed buttons", info, flush=True)
    await shot(pg, "verify_2026-12-16_desktop_docent_collapsed.png")
    if errs: print("ERR g4", errs[:2])
    await b.close()

async def m1(p):
    b, pg, errs = await new_page(p, {"width": 390, "height": 844}, touch=True)
    await pg.evaluate("() => { __museum.teleportLocal('topaz', 0, 9.8, 0); __museum.player.pitch = 0.04; }")
    await wait_zone(pg, "topaz")
    await pg.wait_for_timeout(500)
    await shot(pg, "verify_2026-12-16_mobile_5-1_hud.png")
    await hide_banner(pg)
    await pg.evaluate("() => __museum.friend.say('이 그림 속에서 무슨 일이 일어나고 있을까? 같이 이야기를 지어 보자!', 60000)")
    await pg.wait_for_timeout(500)
    await shot(pg, "verify_2026-12-16_mobile_bubble.png")
    await pg.evaluate("() => { document.querySelector('#friend-bubble').classList.add('hidden'); }")
    await pg.click("#zone-badge")
    await pg.wait_for_timeout(1900)
    await shot(pg, "verify_2026-12-16_mobile_map_collapsed.png")
    if errs: print("ERR m1", errs[:2])
    await b.close()

async def m2(p):
    b, pg, errs = await new_page(p, {"width": 390, "height": 844}, touch=True)
    await pg.evaluate("() => __museum.openArt('poppies')")
    await pg.wait_for_timeout(900)
    await shot(pg, "verify_2026-12-16_mobile_docent_expanded.png")
    await pg.click(".panel-toggle")
    await pg.wait_for_timeout(700)
    await shot(pg, "verify_2026-12-16_mobile_docent_collapsed.png")
    await pg.click(".panel-toggle")
    await pg.wait_for_timeout(400)
    await pg.click(".rec-toggle")
    await pg.wait_for_timeout(300)
    await pg.fill(".rec-memo", "첫 번째 이야기: 양귀비 밭에서 뛰어놀았어요")
    await pg.click(".rec-save")
    await pg.wait_for_timeout(450)
    await pg.fill(".rec-memo", "두 번째 이야기: 붉은 꽃이 바람에 춤을 췄어요")
    await pg.click(".rec-save")
    await pg.wait_for_timeout(450)
    await pg.evaluate("() => document.querySelector('.recorder')?.scrollIntoView({ block: 'center' })")
    await pg.wait_for_timeout(300)
    await shot(pg, "verify_2026-12-16_mobile_recorder_multi.png")
    if errs: print("ERR m2", errs[:2])
    await b.close()

GROUPS = {"g1": g1, "g2": g2, "g3": g3, "g4": g4, "m1": m1, "m2": m2}

async def main():
    names = sys.argv[1:] or list(GROUPS)
    async with async_playwright() as p:
        for n in names:
            await GROUPS[n](p)
asyncio.run(main())
