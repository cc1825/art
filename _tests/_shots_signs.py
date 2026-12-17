"""문·입구 간판 확인 컷 (넘버링·'비밀' 문구가 남아 있지 않은지)."""
import asyncio, os
from PIL import Image, ImageStat
from playwright.async_api import async_playwright
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE","http://127.0.0.1:8781/index.html")
OUT = "/workspace/downloads"
ARGS = ["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
SHOTS = [
    ('emerald', 0, 10.6, 180, 0.10, 'sign_emerald_entrance'),   # 방 안에서 입구 간판 보기
    ('emerald', 4.0, 3.4, 0, 0.05, 'sign_emerald_door'),        # 비밀 문 간판
    ('topaz', 0, 5.0, 0, 0.05, 'sign_topaz_partition'),         # 가벽 전시 간판
]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ,"LD_LIBRARY_PATH":LP})
        c = await b.new_context(viewport={"width": 1100, "height": 760})
        pg = await c.new_page()
        errs=[]
        pg.on("console", lambda m: errs.append(m.text[:160]) if m.type=="error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=180000)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("""() => { for (const id of ['hud-top','hud-bottom','minimap-wrap','hint','hint-touch','banner','friend-bubble','zone-badge'])
            { const el=document.getElementById(id); if(el) el.style.display='none'; }
            __museum.friend.setEnabled(false); __museum.setMode('free'); __museum.setView('first'); }""")
        for (zone,x,z,yaw,pitch,tag) in SHOTS:
            await pg.evaluate("""([zone,x,z,yaw,pitch]) => { __museum.teleportLocal(zone,x,z,yaw);
                __museum.player.pitch = pitch; __museum.player.applyCamera(); }""", [zone,x,z,yaw,pitch])
            await pg.wait_for_timeout(2600)
            name=f"{OUT}/museum_layout_{tag}.png"
            for a in range(4):
                try:
                    await pg.screenshot(path=name, timeout=90000)
                    if ImageStat.Stat(Image.open(name).convert('L').resize((80,60))).stddev[0] > 6:
                        print('shot', name, flush=True); break
                except Exception as e:
                    print('retry', a, str(e)[:60], flush=True)
                await pg.wait_for_timeout(2000)
        print('console errors', len(errs), errs[:4], flush=True)
        await b.close()
asyncio.run(main())
