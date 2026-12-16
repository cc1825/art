"""앉은 자세 스크린샷: 벤치에 앉은 은서를 3/4 앞에서 (테스트 전용 카메라)"""
import asyncio, os
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
BASE = "http://127.0.0.1:8781/index.html"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        ctx = await b.new_context(viewport={"width": 1280, "height": 800})
        pg = await ctx.new_page()
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(2200)
        await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 4.0, 0)")
        for _ in range(60):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("() => __museum.stats().zones['sapphire'] === 'loaded'"):
                break
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => __museum.sitZone('sapphire')")
        for _ in range(60):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => __museum.mode === 'seated'"):
                break
        await pg.wait_for_timeout(2500)
        # 앉은 은서를 앞-옆에서
        await pg.evaluate("""() => {
            const cam = __museum.camera, P = __museum.player, A = __museum.avatar;
            P.applyCamera = () => {};
            const ry = A.root.rotation.y;
            const a = ry + 0.85;                      // 정면에서 49° 옆
            const fx = -Math.sin(a), fz = -Math.cos(a);
            const p = A.root.position;
            const dist = 2.2, h = 1.15;
            const yaw = Math.atan2(fx, fz);
            cam.position.set(p.x + fx * dist, h, p.z + fz * dist);
            cam.rotation.set(-Math.atan2(h - 0.75, dist), yaw, 0, 'YXZ');
            cam.updateMatrixWorld(true);
        }""")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path="/workspace/downloads/candy_03_sit_bench.png")
        print("alt", await pg.evaluate("() => +__museum.avatar.root.position.y.toFixed(2)"),
              "hipL", await pg.evaluate("() => +__museum.avatar.pose.hipL.toFixed(2)"))
        await b.close()

asyncio.run(main())
