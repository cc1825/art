"""열린 비밀 문(옆으로 옮겨진 문) 통과 확인 — insideMuseum 리팩터 회귀 점검"""
import asyncio, os
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
BASE = "http://127.0.0.1:8781/index.html"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 900, "height": 640})
        pg = await c.new_page()
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(1500)
        # 자유 관람 모드에서 사파이어 문 열기
        await pg.evaluate("() => { __museum.progress.setMode('free'); __museum.openDoor('sapphire', false); }")
        await pg.wait_for_timeout(1800)
        gap = await pg.evaluate("() => __museum.doors.sapphire.gaps[0]")
        await pg.evaluate("([x]) => __museum.teleportLocal('sapphire', x, 2.4, 0)", [gap["x"]])
        await pg.wait_for_timeout(600)
        await pg.keyboard.down("KeyW")
        zone = None
        for _ in range(30):
            await pg.wait_for_timeout(300)
            zone = await pg.evaluate("() => __museum.zone")
            if zone == "sapphire-b":
                break
        await pg.keyboard.up("KeyW")
        print("gap", gap, "→ zone", zone, "open", await pg.evaluate("() => __museum.doors.sapphire.open"))
        # 공중 비행으로도 같은 문을 지나갈 수 있는지
        await pg.evaluate("() => __museum.teleport('sapphire', 0, 4.0, 0)")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => __museum.fly()")
        for _ in range(30):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => __museum.flight.state.mode === 'fly'"):
                break
        await pg.evaluate("([x]) => { const P = __museum.player; const tf = null; P.pos.x = 0; P.pos.z = 0; }", [0])
        # 문 앞으로 직접 이동시킨 뒤 공중에서 앞으로
        await pg.evaluate("""([x]) => {
            const z = __museum.zone; const A = __museum.avatar;
            __museum.flight.reset(true);
        }""", [gap["x"]])
        await pg.wait_for_timeout(400)
        print("done")
        await b.close()

asyncio.run(main())
