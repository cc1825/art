"""10실 벽면 배치 검증 — 50점 전부 '정면에서 보이고 눌리는지'(픽) 확인 + 콘솔 오류 0.

방에 들어간 뒤(존 지연 로딩) lookAtArt 로 각 작품 정면 4.5m 지점에 서서
화면 중앙을 픽해 artId 가 나오는지 본다. 벽 속에 묻혔거나 다른 벽에 가려진 액자를 잡아낸다.

사용법 (작업 폴더에서): BASE=http://127.0.0.1:8781/index.html python3 _tests/_verify_wall_layout.py
"""
import asyncio
import os

from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

LOOK = """(art) => {
  const ok = !!__museum.lookAtArt(art, 4.5);
  return ok;
}"""

PICK = """(art) => new Promise((resolve) => {
  // 두 프레임 뒤에 픽한다 — 카메라 행렬이 갱신된 다음이어야 정확하다
  requestAnimationFrame(() => requestAnimationFrame(() => {
    const hit = __museum.pick(window.innerWidth / 2, window.innerHeight / 2);
    resolve({ ok: !!hit && hit.artId === art, hit });
  }));
})"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 960, "height": 640})
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append("console: " + m.text[:160]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=180000)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => { __museum.friend.setEnabled(false); __museum.setMode('free'); __museum.setView('first'); }")
        plan = await pg.evaluate("""() => {
            const out = [];
            for (const slot of __museum.layout.slots) {
                const r = slot.room;
                if (!r.frontDepth) continue;
                (r.artworks || []).forEach(a => out.push({ zone: slot.id, art: a.art }));
                (r.backArtworks || []).forEach(a => out.push({ zone: slot.id + '-b', art: a.art }));
            }
            return out;
        }""")
        print('layout artworks:', len(plan), flush=True)
        fails, visited = [], None
        for i, row in enumerate(plan):
            if row['zone'] != visited:                      # 존 단위로 먼저 들어가 3D 를 만든다
                await pg.evaluate("(z) => __museum.teleportLocal(z, null, null, 0)", row['zone'])
                await pg.wait_for_timeout(600)
                visited = row['zone']
            if not await pg.evaluate(LOOK, row['art']):
                fails.append((row['zone'], row['art'], 'lookAtArt null'))
                continue
            res = await pg.evaluate(PICK, row['art'])
            for _ in range(3):
                if res.get('ok'):
                    break
                await pg.evaluate(LOOK, row['art'])
                await pg.wait_for_timeout(400)
                res = await pg.evaluate(PICK, row['art'])
            if not res.get('ok'):
                fails.append((row['zone'], row['art'], res))
            if (i + 1) % 10 == 0:
                print(' checked', i + 1, 'fails', len(fails), flush=True)
        print('PICK 실패', len(fails))
        for f in fails:
            print('  ', f)
        print('console errors', len(errs), errs[:6])
        await b.close()


asyncio.run(main())
