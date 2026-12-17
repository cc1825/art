"""10실 벽면 배치 검증 컷 — 방마다 정면(Wall-1)·왼벽(Wall-3)·오른벽(Wall-2)을 1인칭으로 찍는다.

SwiftShader 헤드리스에서 WebGL 컨텍스트가 가끔 끊겨 빈 컷이 나오므로
  · 4장마다 페이지를 다시 불러오고
  · 캡처 결과가 거의 단색이면 다시 찍는다.

사용법 (작업 폴더에서):
  python3 -m http.server 8781 &
  BASE=http://127.0.0.1:8781/index.html PREFIX=museum_layout python3 _tests/_shots_walls.py
환경변수: ONLY=sapphire,emerald-b  TAGS=front,left  FOV=70  OUT=/workspace/downloads
"""
import asyncio
import os

from PIL import Image, ImageStat
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
PREFIX = os.environ.get("PREFIX", "museum_layout")
ONLY = os.environ.get("ONLY", "")
TAGS = set(x.strip() for x in os.environ.get("TAGS", "").split(',') if x.strip())
OUT = os.environ.get("OUT", "/workspace/downloads")
FOV = float(os.environ.get("FOV", "70"))
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

HIDE = """
() => {
  for (const id of ['hud-top','hud-bottom','minimap-wrap','hint','hint-touch','toast','banner',
                    'friend-bubble','crosshair','zone-badge','sit-card']) {
    const el = document.getElementById(id); if (el) el.style.display = 'none';
  }
  __museum.friend.setEnabled(false);
  __museum.setMode('free');
  __museum.setView('first');
  __museum.zoom(__FOV__);
}
""".replace('__FOV__', str(FOV))

SHOTS = []
for r in ['sapphire', 'ruby', 'emerald', 'amethyst', 'topaz']:
    SHOTS.append((r, 0, 11.0, 0, 0.02, 'front'))
    SHOTS.append((r, 2.4, 6.0, 90, 0.0, 'left'))
    SHOTS.append((r, -2.4, 6.0, -90, 0.0, 'right'))
    SHOTS.append((f'{r}-b', 0, -0.8, 0, 0.02, 'back'))
    SHOTS.append((f'{r}-b', 2.4, -6.0, 90, 0.0, 'backleft'))
    SHOTS.append((f'{r}-b', -2.4, -6.0, -90, 0.0, 'backright'))


def flat(path):
    """거의 단색(빈 컷)인지."""
    try:
        im = Image.open(path).convert('L').resize((80, 60))
        return ImageStat.Stat(im).stddev[0] < 6
    except Exception:
        return True


async def boot(pg):
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=180000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate(HIDE)


async def main():
    only = set(x.strip() for x in ONLY.split(',') if x.strip())
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 1100, "height": 760})
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
        await boot(pg)
        taken = 0
        for (zone, x, z, yaw, pitch, tag) in SHOTS:
            if only and not any(zone == o or zone.startswith(o) for o in only):
                continue
            if TAGS and tag not in TAGS:
                continue
            if taken and taken % 4 == 0:
                await boot(pg)                     # 컨텍스트 끊김 예방 — 주기적 재시작
            await pg.evaluate(
                """([zone, x, z, yaw, pitch]) => {
                    __museum.teleportLocal(zone, x, z, yaw);
                    __museum.player.pitch = pitch;
                    __museum.player.applyCamera();
                }""", [zone, x, z, yaw, pitch])
            # 그림 텍스처가 다 올 때까지 (빈 액자로 찍히지 않게)
            for _ in range(20):
                st = await pg.evaluate("() => __museum.stats()")
                if (st.get('pending') or 0) == 0:
                    break
                await pg.wait_for_timeout(400)
            await pg.wait_for_timeout(1200)
            name = f"{OUT}/{PREFIX}_{zone}_{tag}.png"
            for attempt in range(5):
                try:
                    await pg.screenshot(path=name, timeout=90000)
                    if not flat(name):
                        print("shot", name, flush=True)
                        break
                    print("retry", attempt, "blank", name, flush=True)
                except Exception as e:
                    print("retry", attempt, str(e)[:70], flush=True)
                await pg.wait_for_timeout(2000)
                if attempt == 2:
                    await boot(pg)
            taken += 1
        print("info", await pg.evaluate("() => __museum.info()"), flush=True)
        print("errors", len(errs), errs[:6], flush=True)
        await b.close()


asyncio.run(main())
