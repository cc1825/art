"""라이브(깃허브 페이지) 확인 — 콘솔 오류·이야기 라디오·벽면 영상·간판"""
import asyncio, os, json
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "https://cc1825.github.io/museum/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(f"[{m.type}] {m.text[:200]}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:300]}"))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=150000)
        await pg.wait_for_timeout(2500)
        info = await pg.evaluate("""() => ({
            puzzles: Object.values(__museum.artData).slice(0,3).map(a => a.puzzle.q.slice(0, 30)),
            badge: [document.querySelector('#zone-badge b').textContent, document.querySelector('#zone-badge span').textContent],
            gemCount: document.querySelector('#btn-wish .hc-count').textContent,
            livingStories: __museum && __museum.livingFx ? __museum.livingFx.stories.length : null,
            rotundaSeats: __museum.deps.seats.filter(s => s.zoneId === 'rotunda').length
        })""")
        print(json.dumps(info, ensure_ascii=False, indent=1), flush=True)
        # 이야기 라디오 + 벽면 영상 (라이브)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.setMode('free'); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { __museum.lookAtArt('great-wave', 7.0); __museum.player.pitch = 0.08; }")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => __museum.openArt('great-wave')")
        await pg.wait_for_timeout(1500)
        pick = await pg.evaluate("""() => ({ items: [...document.querySelectorAll('.story-pick .sp-item')].length,
             texts: [...document.querySelectorAll('.story-pick .sp-body b')].map(b => b.textContent) })""")
        print("story pick", json.dumps(pick, ensure_ascii=False), flush=True)
        await pg.evaluate("""() => { const i = [...document.querySelectorAll('.story-pick input')].find(x => x.value === 'sheet-great-wave'); i.click(); }""")
        await pg.wait_for_timeout(2500)
        live = await pg.evaluate("() => __museum.livingFx.stats()")
        print("living", json.dumps(live, ensure_ascii=False), flush=True)
        await pg.screenshot(path="/workspace/downloads/live_docent_mobile.png")
        await pg.evaluate("() => __museum.ui.close()")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path="/workspace/downloads/live_wall_mobile.png")
        print("ERRORS", errs[:8], flush=True)
        await b.close()

asyncio.run(main())
