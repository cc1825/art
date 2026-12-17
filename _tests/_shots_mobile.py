"""모바일 세로 화면 확인 컷 — 로툰다·파도와 산수의 방(정면)·꽃 온실. 콘솔 오류도 함께 본다.

사용법: BASE=... PREFIX=museum_layout_mobile python3 _tests/_shots_mobile.py
"""
import asyncio
import os

from PIL import Image, ImageStat
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
PREFIX = os.environ.get("PREFIX", "museum_layout_mobile")
OUT = os.environ.get("OUT", "/workspace/downloads")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

SHOTS = [
    (None, 0, 0, 0, 0.0, 'rotunda'),
    ('emerald', 0, 10.6, 0, 0.0, 'emerald_front'),
    ('emerald-b', 0, -1.0, 0, 0.0, 'emerald_back'),
    ('topaz', 0, 11.0, 0, 0.0, 'topaz_front'),
]


def flat(path):
    im = Image.open(path).convert('L').resize((80, 120))
    return ImageStat.Stat(im).stddev[0] < 6


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True)
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=180000)
        await pg.wait_for_timeout(1500)
        for (zone, x, z, yaw, pitch, tag) in SHOTS:
            await pg.evaluate("""([zone, x, z, yaw, pitch]) => {
                if (zone) __museum.teleportLocal(zone, x, z, yaw);
                else __museum.teleport('rotunda', x, z, yaw);
                __museum.player.pitch = pitch;
                __museum.player.applyCamera();
            }""", [zone, x, z, yaw, pitch])
            await pg.wait_for_timeout(2800)
            name = f"{OUT}/{PREFIX}_{tag}.png"
            for attempt in range(4):
                try:
                    await pg.screenshot(path=name, timeout=90000)
                    if not flat(name):
                        print('shot', name, flush=True)
                        break
                except Exception as e:
                    print('retry', attempt, str(e)[:60], flush=True)
                await pg.wait_for_timeout(2000)
        print('console errors', len(errs), errs[:5], flush=True)
        await b.close()


asyncio.run(main())
