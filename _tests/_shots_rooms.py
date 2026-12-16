import asyncio, os, sys
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = "http://127.0.0.1:8781/index.html"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
SHOTS = "/workspace/downloads"
HALLS = os.environ.get("HALLS", "sapphire,ruby,emerald").split(",")
META = {
 "sapphire": ("1-1", "1-2"), "ruby": ("2-1", "2-2"), "emerald": ("3-1", "3-2"),
 "amethyst": ("4-1", "4-2"), "topaz": ("5-1", "5-2"),
}
async def shot(pg, path):
    for k in range(4):
        try:
            await pg.wait_for_timeout(700)
            await pg.screenshot(path=path, timeout=60000); return True
        except Exception as e:
            print("retry", k, str(e)[:60], flush=True); await pg.wait_for_timeout(2500)
    return False
async def main():
    async with async_playwright() as p:
        for hall in HALLS:
            # SwiftShader 헤드리스는 한 브라우저에서 스크린샷 4장째쯤 컨텍스트가 날아가므로 방(관)마다 새 브라우저를 쓴다
            b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
            c = await b.new_context(viewport={"width":1280,"height":800})
            pg = await c.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:150]) if m.type=="error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(BASE, wait_until="domcontentloaded")
            await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
            await pg.wait_for_timeout(1000)
            if hall == "garden":
                await pg.evaluate("() => { __museum.teleport('garden', 0, 7.0, 0); __museum.player.pitch = -0.05; }")
                await pg.wait_for_timeout(1800)
                await shot(pg, f"{SHOTS}/verify_room_garden.png")
                print("garden done", errs[:2], flush=True)
            else:
                # 앞방: 입구 쪽에서 방 전체(비밀 문 닫힌 모습) 바라보기
                await pg.evaluate("(h) => { __museum.friend.setEnabled(false); __museum.teleportLocal(h, 0, 9.6, 0); __museum.player.pitch = 0.04; }", hall)
                for _ in range(60):
                    await pg.wait_for_timeout(400)
                    if await pg.evaluate("(h) => __museum.stats().zones[h]", hall) == 'loaded': break
                await pg.wait_for_timeout(800)
                await shot(pg, f"{SHOTS}/verify_room_{META[hall][0]}_{hall}.png")
                # 뒷방: 문쪽에서 뒷방 전체
                await pg.evaluate("(h) => { __museum.teleportLocal(h + '-b', 0, -1.8, 0); __museum.player.pitch = 0.05; }", hall)
                for _ in range(60):
                    await pg.wait_for_timeout(400)
                    if await pg.evaluate("(h) => __museum.stats().zones[h + '-b']", hall) == 'loaded': break
                await pg.wait_for_timeout(800)
                await shot(pg, f"{SHOTS}/verify_room_{META[hall][1]}_{hall}-b.png")
                info = await pg.evaluate("() => ({loaded: __museum.stats().loaded, failed: __museum.stats().failed})")
                print(hall, "done", info, "errs", errs[:2], flush=True)
            await c.close(); await b.close()
asyncio.run(main())
