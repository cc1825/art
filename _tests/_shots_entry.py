"""미니맵 입장 직후 화면 스크린샷 — 구역마다 새 브라우저(헤드리스 SwiftShader 컨텍스트 끊김 회피).

각 구역을 미니맵에서 실제 마우스로 클릭해 입장한 직후(전진 전)의 화면을
`downloads/museum_entry_<zone>.png` 로 저장한다.

사용법: ZONES=sapphire,ruby python3 _tests/_shots_entry.py
        (ZONES 생략 시 12개 전부 — 브라우저를 12번 띄워 오래 걸리니 나눠 실행 권장)
"""
import asyncio
import functools
import http.server
import os
import socket
import threading

from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.environ.get("SHOTS", "/workspace/downloads")
LP = ":".join([
    "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu",
    "/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu",
    "/workspace/.libs/deps/usr/lib/x86_64-linux-gnu",
    "/workspace/.libs/deps/lib/x86_64-linux-gnu",
    "/workspace/.libs/root/usr/lib/x86_64-linux-gnu",
    "/workspace/.libs/root/lib/x86_64-linux-gnu",
    "/workspace/.cache/chromedeps/usr/lib/x86_64-linux-gnu",
    "/workspace/.cache/chromedeps/lib",
    "/workspace/.libs/nss/usr/lib/x86_64-linux-gnu",
    "/workspace/.libs/nspr/lib/x86_64-linux-gnu",
])
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
ZONES = os.environ.get("ZONES", "sapphire,sapphire-b,ruby,ruby-b,emerald,emerald-b,amethyst,amethyst-b,topaz,topaz-b,garden,rotunda").split(",")

CLICK_JS = """(zoneId) => {
  const mm = __museum.minimap;
  const rect = document.querySelector('#minimap').getBoundingClientRect();
  const fit = mm._fit();
  let wx = 0, wz = 0;
  if (zoneId !== 'rotunda') {
    const z = __museum.zones().find((q) => q.id === zoneId);
    wx = z.center[0]; wz = z.center[1];
  }
  const [px, py] = fit.to(wx, wz);
  return { x: rect.left + px, y: rect.top + py };
}"""


def start_server():
    port = int(os.environ.get("PORT", "8781"))
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=0.4); s.close()
        return port, None
    except OSError:
        pass
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)

    class Quiet(http.server.ThreadingHTTPServer):
        def handle_error(self, *a):
            pass
    httpd = Quiet(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return port, httpd


async def shot(pg, path):
    for k in range(4):
        try:
            await pg.wait_for_timeout(500)
            await pg.screenshot(path=path, timeout=60000)
            return True
        except Exception as e:
            print("  retry", k, str(e)[:60], flush=True)
            await pg.wait_for_timeout(2000)
    return False


async def main():
    port, httpd = start_server()
    base = os.environ.get("BASE", f"http://127.0.0.1:{port}/index.html")
    async with async_playwright() as p:
        for zi in ZONES:
            b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
            c = await b.new_context(viewport={"width": 1280, "height": 800})
            pg = await c.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            await pg.goto(base, wait_until="domcontentloaded")
            await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => { __museum.setMode('free'); __museum.friend.setEnabled(false); }")
            await pg.wait_for_timeout(400)
            pt = await pg.evaluate(CLICK_JS, zi)
            await pg.mouse.click(pt["x"], pt["y"])
            await pg.wait_for_timeout(500)
            try:
                await pg.wait_for_function("(z) => (__museum.stats().zones || {})[z] === 'loaded'", arg=zi, timeout=12000)
            except Exception:
                pass
            await pg.wait_for_timeout(1400)
            st = await pg.evaluate("() => ({ zone: __museum.zone, yaw: +__museum.player.yaw.toFixed(3), view: __museum.player.view })")
            ok = await shot(pg, f"{SHOTS}/museum_entry_{zi}.png")
            print(zi, "shot", ok, st, "errs", errs[:2], flush=True)
            await c.close(); await b.close()
    if httpd:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
