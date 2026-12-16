"""라이브(깃허브 페이지) 에서 실제 화면 확인 — 은서 3인칭 · 비행"""
import asyncio, os
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
BASE = "https://cc1825.github.io/museum/index.html"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        ctx = await b.new_context(viewport={"width": 1280, "height": 800})
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 8.5, 0)")
        for _ in range(60):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("() => __museum.stats().zones['sapphire'] === 'loaded'"):
                break
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path="/workspace/downloads/live_candy_third.png")
        await pg.evaluate("() => __museum.fly()")
        for _ in range(60):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => __museum.flight.state.mode === 'fly'"):
                break
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path="/workspace/downloads/live_candy_fly.png")
        print("live errors", errs[:3], "alt", await pg.evaluate("() => +__museum.alt.toFixed(2)"))
        await b.close()

asyncio.run(main())
