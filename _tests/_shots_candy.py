"""최종 스크린샷 (컷마다 새 브라우저 — 헤드리스 SwiftShader 는 한 브라우저에서 스크린샷이 몇 장을 넘으면
   WebGL 컨텍스트가 끊겨 화면이 비므로 컷별로 새로 띄운다. 실제 GPU 에서는 해당 없음)"""
import asyncio, os
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
S = os.environ.get("SHOTS", "/workspace/downloads")
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


async def capture(browser, name, steps, mobile=False, w=1280, h=800):
    ctx = await browser.new_context(viewport={"width": w, "height": h}, is_mobile=mobile, has_touch=mobile,
                                    device_scale_factor=2 if mobile else 1,
                                    user_agent=MOBILE_UA if mobile else None)
    pg = await ctx.new_page()
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
    await pg.wait_for_timeout(2200)
    for step in steps:
        kind = step[0]
        if kind == "js":
            await pg.evaluate(step[1])
        elif kind == "wait":
            await pg.wait_for_timeout(step[1])
        elif kind == "key":
            await pg.keyboard.down(step[1])
        elif kind == "tap":
            await pg.tap(step[1])
        elif kind == "zone":
            for _ in range(80):
                if await pg.evaluate("(z) => __museum.stats().zones[z] === 'loaded'", step[1]):
                    break
                await pg.wait_for_timeout(500)
        elif kind == "fly":
            for _ in range(60):
                await pg.wait_for_timeout(400)
                if await pg.evaluate("() => __museum.flight.state.mode === 'fly'"):
                    break
        elif kind == "sit":
            for _ in range(60):
                await pg.wait_for_timeout(400)
                if await pg.evaluate("() => __museum.mode === 'seated'"):
                    break
    await pg.screenshot(path=f"{S}/{name}.png", timeout=90000)
    print("shot", name, flush=True)
    await ctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        # ① 중앙 로툰다 · 은서 3인칭
        await capture(b, "candy_01_third_rotunda", [
            ("js", "() => __museum.teleport('rotunda', 0, 3.2, 0)"), ("wait", 2500)])
        # ② 방 안 걷기 (사파이어 앞방)
        await capture(b, "candy_02_walk_room", [
            ("js", "() => __museum.teleportLocal('sapphire', 0, 8.5, 0)"), ("zone", "sapphire"), ("wait", 1800),
            ("key", "KeyW"), ("wait", 1400)])
        # ③ 벤치에 앉기 (앉은 자세는 _shots_sit.py 로 3/4 앞에서 한 장 더)
        await capture(b, "candy_03_sit_bench", [
            ("js", "() => __museum.teleportLocal('sapphire', 0, 8.5, 0)"), ("zone", "sapphire"), ("wait", 1500),
            ("js", "() => __museum.sitZone('sapphire')"), ("sit", 0), ("wait", 1500)])
        # ④ 실내 비행
        await capture(b, "candy_04_fly_room", [
            ("js", "() => __museum.teleportLocal('sapphire', 0, 4.0, 0)"), ("zone", "sapphire"), ("wait", 1800),
            ("js", "() => __museum.fly()"), ("fly", 0), ("wait", 1500)])
        # ⑤ 정원 위 비행
        await capture(b, "candy_05_fly_garden", [
            ("js", "() => __museum.teleport('garden', 0, 8.0, 0)"), ("wait", 2200),
            ("js", "() => __museum.fly()"), ("fly", 0), ("wait", 1500)])
        # ⑥ 더 높이
        await capture(b, "candy_06_fly_garden_high", [
            ("js", "() => __museum.teleport('garden', 0, 8.0, 0)"), ("wait", 2200),
            ("js", "() => __museum.fly()"), ("fly", 0),
            ("js", "() => __museum.flight.pressUp(true)"), ("wait", 3000),
            ("js", "() => __museum.flight.pressUp(false)"), ("wait", 900)])
        # ⑦ 모바일 3인칭
        await capture(b, "candy_07_mobile_view", [
            ("js", "() => __museum.teleportLocal('sapphire', 0, 8.0, 0)"), ("zone", "sapphire"), ("wait", 2000)],
            mobile=True, w=390, h=844)
        # ⑧ 모바일 비행
        await capture(b, "candy_08_mobile_fly", [
            ("js", "() => __museum.teleportLocal('sapphire', 0, 6.0, 0)"), ("zone", "sapphire"), ("wait", 1600),
            ("tap", "#btn-fly"), ("fly", 0), ("wait", 1400)],
            mobile=True, w=390, h=844)
        await b.close()

asyncio.run(main())
