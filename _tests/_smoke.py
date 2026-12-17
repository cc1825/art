"""수정 후 로컬 스모크 테스트 — 콘솔 오류·핵심 상태 확인"""
import asyncio, os, json, sys
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(f"[{m.type}] {m.text[:300]}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:400]}"))
        await pg.goto(BASE, wait_until="domcontentloaded")
        try:
            await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=90000)
        except Exception as e:
            print("LOAD TIMEOUT", str(e)[:200])
        await pg.wait_for_timeout(2500)
        st = await pg.evaluate("""() => ({
            stats: __museum.stats(),
            zone: __museum.zone,
            badgeB: document.querySelector('#zone-badge b')?.textContent,
            badgeS: document.querySelector('#zone-badge span')?.textContent,
            storyBtn: document.querySelector('#btn-story .hc-count')?.textContent,
            wishBtn: document.querySelector('#btn-wish .hc-count')?.textContent,
            living: __museum.livingFx ? __museum.livingFx.stats() : null,
            zones: __museum.zones().map(z => ({id:z.id, name:z.name}))
        })""")
        print(json.dumps(st, ensure_ascii=False, indent=1)[:2500], flush=True)
        await pg.screenshot(path="/workspace/downloads/smoke_mobile_rotunda.png")
        print("errors:", json.dumps(errs[:12], ensure_ascii=False, indent=1))
        await b.close()

asyncio.run(main())
