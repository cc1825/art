"""라이브(cc1825.github.io/museum) 미니맵 입장 시선 방향 확인 — 12개 구역(앞방 5·뒷방 5·정원·로툰다).

로컬 `_verify_entry_yaw.py` 와 같은 기대값으로, 라이브 페이지에서 미니맵을 실제 클릭해
입장 직후 위치·yaw·pitch·카메라 전방이 방 안쪽인지 확인하고 짧게 W 를 눌러 안쪽 이동을 본다.
"""
import asyncio
import math
import os

from playwright.async_api import async_playwright

BASE = os.environ.get("BASE", "https://cc1825.github.io/museum/index.html")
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
ZONES = ["sapphire", "sapphire-b", "ruby", "ruby-b", "emerald", "emerald-b",
         "amethyst", "amethyst-b", "topaz", "topaz-b", "garden", "rotunda"]

EXPECT_JS = """(zoneId) => {
  const lay = __museum.layout;
  if (zoneId === 'rotunda') {
    return { kind: 'rotunda', rotY: 0, eyaw: (lay.player.yawDeg || 0) * Math.PI / 180,
             ex: lay.player.start[0], ez: lay.player.start[2], elz: null };
  }
  const sid = zoneId.replace(/-b$/, '');
  const s = lay.slots.find((x) => x.id === sid);
  const a = s.angleDeg * Math.PI / 180;
  const rotY = Math.atan2(-Math.cos(a), -Math.sin(a));
  const tx = Math.cos(a) * s.distance, tz = Math.sin(a) * s.distance;
  const r = s.room;
  const elz = zoneId.endsWith('-b') ? (r.depth / 2 - r.frontDepth - 3.0) : (r.depth / 2 - 3.0);
  const c = Math.cos(rotY), sn = Math.sin(rotY);
  return { kind: zoneId === 'garden' ? 'outdoor' : (zoneId.endsWith('-b') ? 'back' : 'front'),
           rotY, eyaw: rotY, elz, tx, tz, ex: tx + elz * sn, ez: tz + elz * c };
}"""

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

STATE_JS = """() => {
  const P = __museum.player, cam = __museum.camera;
  cam.updateMatrixWorld(true);
  const e = cam.matrixWorld.elements;
  const fwd = { x: -e[8], y: -e[9], z: -e[10] };
  return { zone: __museum.zone, x: P.pos.x, z: P.pos.z, yaw: P.yaw, pitch: P.pitch, fwd };
}"""


def local_of(st, exp):
    dx, dz = st["x"] - exp["tx"], st["z"] - exp["tz"]
    c, s = math.cos(exp["rotY"]), math.sin(exp["rotY"])
    return dx * c - dz * s, dx * s + dz * c


def ang_diff(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


async def main():
    fails = []
    n = 0

    def check(name, ok, detail=""):
        nonlocal n
        n += 1
        print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)
        if not ok:
            fails.append(name)

    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        c = await b.new_context(viewport={"width": 960, "height": 600})
        pg = await c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append("console: " + m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:200]))
        await pg.goto(BASE, wait_until="domcontentloaded")
        await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=180000)
        await pg.wait_for_timeout(1400)
        ver = await pg.evaluate("() => typeof __museum.minimap")
        check("라이브: __museum.minimap 노출(새 버전)", ver == "object", ver)
        await pg.evaluate("() => { __museum.setMode('free'); __museum.friend.setEnabled(false); }")
        await pg.wait_for_timeout(400)
        for view in ("third", "first"):
            await pg.evaluate("(v) => __museum.setView(v)", view)
            await pg.wait_for_timeout(300)
            for zi in ZONES:
                exp = await pg.evaluate(EXPECT_JS, zi)
                pt = await pg.evaluate(CLICK_JS, zi)
                await pg.mouse.click(pt["x"], pt["y"])
                await pg.wait_for_timeout(600)
                try:
                    await pg.wait_for_function("(z) => (__museum.stats().zones || {})[z] === 'loaded'", arg=zi, timeout=9000)
                except Exception:
                    pass
                await pg.wait_for_timeout(300)
                st = await pg.evaluate(STATE_JS)
                ok_zone = st["zone"] == zi
                if exp["kind"] == "rotunda":
                    ok_pos = math.hypot(st["x"] - exp["ex"], st["z"] - exp["ez"]) < 0.3
                    f = st["fwd"]
                    ok_dir = f["z"] < -0.99 and abs(f["x"]) < 0.02
                else:
                    lx, lz = local_of(st, exp)
                    ok_pos = abs(lx) < 0.1 and abs(lz - exp["elz"]) < 0.3
                    f = st["fwd"]
                    c_, s_ = math.cos(exp["rotY"]), math.sin(exp["rotY"])
                    lfx = f["x"] * c_ - f["z"] * s_
                    lfz = f["x"] * s_ + f["z"] * c_
                    ok_dir = lfz < -0.995 and abs(lfx) < 0.06
                check(f"[{view}] {zi}: 입장 위치·방 안쪽 시선·pitch 0",
                      ok_zone and ok_pos and ok_dir and abs(st["pitch"]) < 0.01 and ang_diff(st["yaw"], exp["eyaw"]) < 0.02,
                      f"zone={st['zone']} yaw={st['yaw']:.3f}/{exp['eyaw']:.3f} pitch={st['pitch']:.3f}")
                if view == "third":
                    before = local_of(st, exp) if exp["kind"] != "rotunda" else (st["x"], st["z"])
                    await pg.keyboard.down("KeyW")
                    # 라이브 + 소프트웨어 렌더러는 프레임이 느려(dt 0.05 상한) 실제로 0.8m 걸을 때까지 누른다
                    for _ in range(24):
                        await pg.wait_for_timeout(250)
                        st2 = await pg.evaluate(STATE_JS)
                        cur = local_of(st2, exp) if exp["kind"] != "rotunda" else (st2["x"], st2["z"])
                        if cur[1] <= before[1] - 0.8:
                            break
                    await pg.keyboard.up("KeyW")
                    await pg.wait_for_timeout(250)
                    st2 = await pg.evaluate(STATE_JS)
                    after = local_of(st2, exp) if exp["kind"] != "rotunda" else (st2["x"], st2["z"])
                    dz = after[1] - before[1]
                    check(f"[{view}] {zi}: W 전진 → 방 안쪽(로컬 z 감소)·구역 유지",
                          dz < -0.3 and st2["zone"] == zi, f"ΔlocalZ={dz:+.2f}m zone={st2['zone']}")
        print("console errors:", len(errs), errs[:5])
        check("콘솔 오류 0건", len(errs) == 0, f"{len(errs)}건")
        await b.close()
    print(f"\n결과: {n - len(fails)}/{n} PASS, FAIL {len(fails)}")
    raise SystemExit(1 if fails else 0)


asyncio.run(main())
