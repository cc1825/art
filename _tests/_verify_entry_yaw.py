"""미니맵 입장 시선 방향 전수 검증 — 12개 구역(앞방 5 · 뒷방 5 · 정원 · 로툰다).

미니맵 캔버스에서 각 구역 중심을 실제 마우스로 클릭해 입장한 뒤:
  · 위치가 그 구역 '입구 안쪽' 중심 축인지 (로컬 z = 입구벽/경계벽에서 3m 안쪽)
  · 카메라 전방이 방 안쪽(로컬 -z)을 정확히 향하는지 (오차 < 1°)
  · pitch 가 0 인지, 입구 간판(문 위)이 아니라 안쪽을 보는지
  · W(전진)를 누르면 로컬 z 가 줄어들며 방 안쪽으로 걸어 들어가고 방을 벗어나지 않는지
  · 은서 3인칭·1인칭 시점 모두 확인, 주요 방 스크린샷 downloads/museum_entry_<zone>.png
  · 콘솔 오류 0

사용법: python3 _tests/_verify_entry_yaw.py  (로컬 서버를 스크립트가 직접 띄운다)
"""
import asyncio
import functools
import http.server
import math
import os
import socket
import sys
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
    "/workspace/.libs/nspr/usr/lib/x86_64-linux-gnu",
])
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

ZONES = [
    "sapphire", "sapphire-b",
    "ruby", "ruby-b",
    "emerald", "emerald-b",
    "amethyst", "amethyst-b",
    "topaz", "topaz-b",
    "garden", "rotunda",
]

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)


def start_server():
    port = int(os.environ.get("PORT", "8781"))
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=0.4)
        s.close()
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


EXPECT_JS = """(zoneId) => {
  const lay = __museum.layout;
  if (zoneId === 'rotunda') {
    return { kind: 'rotunda', rotY: 0, eyaw: (lay.player.yawDeg || 0) * Math.PI / 180,
             ex: lay.player.start[0], ez: lay.player.start[2], elz: null, ent: null, D: null };
  }
  const sid = zoneId.replace(/-b$/, '');
  const s = lay.slots.find((x) => x.id === sid);
  const a = s.angleDeg * Math.PI / 180;
  const rotY = Math.atan2(-Math.cos(a), -Math.sin(a));
  const tx = Math.cos(a) * s.distance, tz = Math.sin(a) * s.distance;
  const r = s.room;
  const elz = zoneId.endsWith('-b') ? (r.depth / 2 - r.frontDepth - 3.0) : (r.depth / 2 - 3.0);
  const c = Math.cos(rotY), sn = Math.sin(rotY);
  return {
    kind: zoneId === 'garden' ? 'outdoor' : (zoneId.endsWith('-b') ? 'back' : 'front'),
    rotY, eyaw: rotY, elz, D: r.depth, fd: r.frontDepth || null, W: r.width,
    tx, tz, ex: tx + elz * sn, ez: tz + elz * c
  };
}"""

CLICK_JS = """(zoneId) => {
  const mm = __museum.minimap;
  const rect = document.querySelector('#minimap').getBoundingClientRect();
  const fit = mm._fit();
  let wx = 0, wz = 0;
  if (zoneId !== 'rotunda') {
    const z = __museum.zones().find((q) => q.id === zoneId);
    if (!z) return null;
    wx = z.center[0]; wz = z.center[1];
  }
  const [px, py] = fit.to(wx, wz);
  return { x: rect.left + px, y: rect.top + py };
}"""

STATE_JS = """() => {
  const P = __museum.player, cam = __museum.camera;
  cam.updateMatrixWorld(true);
  const e = cam.matrixWorld.elements;
  // three.js 카메라 전방 = -Z 축(매트릭스 3번째 열의 음수)
  const fwd = { x: -e[8], y: -e[9], z: -e[10] };
  return {
    zone: __museum.zone, x: P.pos.x, z: P.pos.z, yaw: P.yaw, pitch: P.pitch,
    view: P.view, mode: P.mode, fwd,
    loaded: __museum.stats().zones || {}
  };
}"""


def local_of(st, exp):
    """world (x,z) → 해당 슬롯 로컬 좌표"""
    if exp["kind"] == "rotunda":
        return st["x"], st["z"]
    dx, dz = st["x"] - exp["tx"], st["z"] - exp["tz"]
    c, s = math.cos(exp["rotY"]) , math.sin(exp["rotY"])
    return dx * c - dz * s, dx * s + dz * c


def ang_diff(a, b):
    d = (a - b + math.pi) % (2 * math.pi) - math.pi
    return abs(d)


async def settle_loaded(pg, zone_id, timeout=9000):
    try:
        await pg.wait_for_function(
            "(z) => { const zs = __museum.stats().zones || {}; return zs[z] === 'loaded'; }",
            arg=zone_id, timeout=timeout)
    except Exception:
        pass


async def main():
    port, httpd = start_server()
    base = os.environ.get("BASE", f"http://127.0.0.1:{port}/index.html")
    print("server:", base, flush=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 960, "height": 600})
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
        await pg.goto(base, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=180000)
        await pg.wait_for_timeout(1400)

        # 자유 관람 모드: 잠긴 뒷방도 미니맵으로 바로 이동 가능
        await pg.evaluate("() => { __museum.setMode('free'); __museum.friend.setEnabled(false); }")
        await pg.wait_for_timeout(500)
        print("mode:", await pg.evaluate("() => __museum.mode"), flush=True)

        for view in ("third", "first"):
            await pg.evaluate("(v) => __museum.setView(v)", view)
            await pg.wait_for_timeout(400)
            print(f"\n===== {view} view =====", flush=True)
            for zi in ZONES:
                exp = await pg.evaluate(EXPECT_JS, zi)
                pt = await pg.evaluate(CLICK_JS, zi)
                check(f"[{view}] {zi}: 미니맵 좌표 계산", pt is not None, str(pt))
                await pg.mouse.click(pt["x"], pt["y"])
                await pg.wait_for_timeout(500)
                await settle_loaded(pg, zi)
                await pg.wait_for_timeout(400)
                st = await pg.evaluate(STATE_JS)

                # 1) 올바른 구역에 입장
                check(f"[{view}] {zi}: 구역 진입", st["zone"] == zi, f"zone={st['zone']}")

                # 2) 입구 안쪽 자리인지
                if exp["kind"] == "rotunda":
                    d = math.hypot(st["x"] - exp["ex"], st["z"] - exp["ez"])
                    check(f"[{view}] rotunda: 시작 지점(홀 남쪽) 입장", d < 0.3, f"d={d:.2f}m")
                else:
                    lx, lz = local_of(st, exp)
                    dpos = math.hypot(lx - 0, lz - exp["elz"])
                    check(f"[{view}] {zi}: 입구 안쪽 중심축 위치", dpos < 0.3 and abs(lx) < 0.1,
                          f"local=({lx:.2f},{lz:.2f}) 기대 z={exp['elz']:.2f}")

                # 3) 시선 방향: 카메라 전방이 로컬 -z (= yaw 기대값)
                check(f"[{view}] {zi}: yaw 기대값과 일치", ang_diff(st["yaw"], exp["eyaw"]) < 0.02,
                      f"yaw={st['yaw']:.3f} 기대={exp['eyaw']:.3f}")
                check(f"[{view}] {zi}: pitch 0", abs(st["pitch"]) < 0.01, f"pitch={st['pitch']:.4f}")
                f = st["fwd"]
                if exp["kind"] == "rotunda":
                    # 로툰다 정면은 월드 -z (시작 시점과 동일)
                    check(f"[{view}] rotunda: 카메라 전방 = 홀 안쪽(-z)", f["z"] < -0.99 and abs(f["x"]) < 0.02,
                          f"fwd=({f['x']:.3f},{f['z']:.3f})")
                else:
                    c_, s_ = math.cos(exp["rotY"]), math.sin(exp["rotY"])
                    lfx = f["x"] * c_ - f["z"] * s_
                    lfz = f["x"] * s_ + f["z"] * c_
                    check(f"[{view}] {zi}: 카메라 전방 = 방 안쪽(로컬 -z)", lfz < -0.995 and abs(lfx) < 0.06,
                          f"localFwd=({lfx:.3f},{lfz:.3f})")

                # 4) 입구 간판(문 위, 로컬 +z 쪽)이 아니라 안쪽을 본다
                if exp["kind"] in ("front", "back", "outdoor"):
                    # 입구 방향(+z) 성분이 음수여야 등 뒤에 있다
                    c_, s_ = math.cos(exp["rotY"]), math.sin(exp["rotY"])
                    lfx = f["x"] * c_ - f["z"] * s_
                    lfz = f["x"] * s_ + f["z"] * c_
                    check(f"[{view}] {zi}: 등 뒤 = 입구(+z)", lfz < -0.99, f"fwd·local+z={lfz:.3f}")

                # 5) 3인칭: 입장 직후 스크린샷 → 전진 입력으로 방 안쪽으로 실제 이동
                if view == "third":
                    await pg.screenshot(path=f"{SHOTS}/museum_entry_{zi}.png", timeout=60000)
                    before_l = local_of(st, exp) if exp["kind"] != "rotunda" else (st["x"], st["z"])
                    await pg.keyboard.down("KeyW")
                    # 소프트웨어 렌더러는 프레임이 느려(dt 0.05 상한) 실제로 1.5m 걸을 때까지 누른다
                    st2 = None
                    for _ in range(28):
                        await pg.wait_for_timeout(250)
                        st2 = await pg.evaluate(STATE_JS)
                        cur = local_of(st2, exp) if exp["kind"] != "rotunda" else (st2["x"], st2["z"])
                        if cur[1] <= before_l[1] - 1.5:
                            break
                    await pg.keyboard.up("KeyW")
                    await pg.wait_for_timeout(300)
                    st2 = await pg.evaluate(STATE_JS)
                    if exp["kind"] == "rotunda":
                        # 로툰다: -z 쪽(홀 안쪽)으로 이동
                        moved = st2["z"] - before_l[1]
                        check(f"[{view}] rotunda: 전진 → 홀 안쪽(-z)으로 이동",
                              moved < -1.2 and st2["zone"] == "rotunda" and abs(st2["x"]) < 0.35,
                              f"Δz={moved:+.2f}m x={st2['x']:+.2f} zone={st2['zone']}")
                    else:
                        after_l = local_of(st2, exp)
                        dz = after_l[1] - before_l[1]
                        check(f"[{view}] {zi}: 전진 → 방 안쪽으로 이동(로컬 z 감소)",
                              dz < -1.2 and abs(after_l[0]) < 0.35 and st2["zone"] == zi,
                              f"ΔlocalZ={dz:+.2f}m (z {before_l[1]:.2f}→{after_l[1]:.2f}) localX={after_l[0]:+.2f} zone={st2['zone']}")
                    # 이동 뒤에도 시선은 방 안쪽 그대로
                    check(f"[{view}] {zi}: 이동 뒤에도 방 안쪽 시선 유지",
                          ang_diff(st2["yaw"], exp["eyaw"]) < 0.06, f"yaw={st2['yaw']:.3f}")

        print("\nconsole errors:", len(errs))
        for e in errs[:10]:
            print("  ", e)
        check("콘솔 오류 0건", len(errs) == 0, f"{len(errs)}건")

        await b.close()

    fails = [r for r in results if not r[1]]
    print(f"\n결과: {len(results) - len(fails)}/{len(results)} PASS, FAIL {len(fails)}")
    for n, _, d in fails:
        print("  FAIL:", n, d)
    if httpd:
        httpd.shutdown()
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    asyncio.run(main())
