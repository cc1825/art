"""뒷방 그림 로딩 진단 — 3-2 로 들어가 액자 텍스처 상태를 본다"""
import asyncio, os, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 390, "height": 844})
        pg = await c.new_page()
        errs, fails = [], []
        pg.on("console", lambda m: errs.append(f"[{m.type}] {m.text[:200]}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:300]}"))
        pg.on("requestfailed", lambda r: fails.append(f"{r.url} {r.failure}"))
        pg.on("response", lambda r: fails.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
        await pg.wait_for_timeout(1500)
        print("boot stats", await pg.evaluate("() => __museum.stats()"), flush=True)
        # 앞방으로
        await pg.evaluate("() => __museum.teleportLocal('emerald', 0, 9.6, 0)")
        await pg.wait_for_timeout(3000)
        print("front stats", await pg.evaluate("() => __museum.stats()"), flush=True)
        # 자유 관람 + 뒷방
        await pg.evaluate("() => __museum.setMode('free')")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => __museum.openDoor('emerald', false)")
        await pg.wait_for_timeout(1800)
        await pg.evaluate("() => __museum.teleportLocal('emerald-b', 0, 5.0, 0)")
        await pg.wait_for_timeout(6000)
        st = await pg.evaluate("""() => {
            const out = { zoneState: __museum.stats().zones, zone: __museum.zone };
            const fr = __museum.deps.interactiveArt.filter(e => e.zoneId === 'emerald-b');
            out.frames = fr.map(e => ({ art: e.artId, loaded: !!e.frame.userData.__loaded,
                mapIsPlaceholder: e.frame.userData.planeMat.map === e.frame.userData.placeholder,
                mapW: e.frame.userData.planeMat.map && e.frame.userData.planeMat.map.image && (e.frame.userData.planeMat.map.image.width||0) }));
            return out;
        }""")
        print(json.dumps(st, ensure_ascii=False, indent=1), flush=True)
        print("errors", errs[:10], flush=True)
        print("failed", fails[:10], flush=True)
        await pg.screenshot(path="/workspace/downloads/diag_backroom.png")
        await b.close()

asyncio.run(main())
