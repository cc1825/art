"""은서 캐릭터 · 별빛 친구 비행 탑승 검증 (2026-12-16)
  ① 은서 3인칭 캐릭터 표시·걷기 애니메이션·벤치 앉기(자세)  ② 별빛 타기 탑승·공중 비행·날개/꼬리 애니메이션·높이·경계·하차
  ③ 그림 클릭 제자리 도슨트(3인칭·비행 중)  ④ HUD 비겹침(데스크톱·모바일) · 콘솔 에러 0
"""
import asyncio, os, sys
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
SHOTS = os.environ.get("SHOTS", "/workspace/downloads")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)


async def shot(pg, path):
    for _ in range(4):
        try:
            await pg.screenshot(path=path, timeout=60000)
            return
        except Exception:
            await pg.wait_for_timeout(1200)
    print("SHOT FAILED", path)


async def ready(pg):
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
    await pg.wait_for_timeout(1500)


async def wait_for(fn, pg, timeout_s=20):
    for _ in range(int(timeout_s * 2)):
        if await pg.evaluate(fn):
            return True
        await pg.wait_for_timeout(500)
    return False


AV_STATE = """() => {
  const A = __museum.avatar, P = __museum.player;
  const v = A.root.position.clone(); v.y += 1.0;
  v.project(__museum.camera);
  return {
    visible: A.root.visible, pos: [A.root.position.x, A.root.position.y, A.root.position.z].map(n=>+n.toFixed(3)),
    yaw: +A.root.rotation.y.toFixed(3), pose: A.pose.gait != null ? {hipL: +A.pose.hipL.toFixed(3), hipR: +A.pose.hipR.toFixed(3), headY: +A.pose.headY.toFixed(3), gait: +A.pose.gait.toFixed(3)} : null,
    screen: {x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight)},
    camDist: +A.root.position.distanceTo(__museum.camera.position).toFixed(2),
    pmode: P.mode, view: P.view, zone: __museum.zone
  };
}"""


async def desktop(browser, errs):
    ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
    pg = await ctx.new_page()
    pg.on("console", lambda m: errs.append(f"[console {m.type}] {m.text[:200]}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:300]}"))
    await pg.goto(BASE, wait_until="domcontentloaded")
    await ready(pg)

    # ── ① 3인칭 은서 캐릭터 ────────────────────────────────
    a = await pg.evaluate(AV_STATE)
    check("① 은서 캐릭터 3인칭 표시", a["visible"] and a["view"] == "third", str(a))
    check("① 카메라–은서 거리 ≈ 2.4m(어깨 너머)", 2.0 <= a["camDist"] <= 3.0, f"{a['camDist']}m")
    check("① 은서가 화면 안(왼쪽 어깨 너머)", 0 < a["screen"]["x"] < 1280 and 200 < a["screen"]["y"] < 800, str(a["screen"]))
    await shot(pg, f"{SHOTS}/verify_candy_01_third_view.png")

    # 걷기 애니메이션: 다리·팔 각도가 프레임마다 바뀌고 실제로 이동한다
    await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 6.0, 0)")
    await pg.wait_for_timeout(600)
    p0 = await pg.evaluate("() => ({...__museum.pos})")
    hips, heads = [], []
    await pg.keyboard.down("KeyW")
    for _ in range(18):
        await pg.wait_for_timeout(180)
        st = await pg.evaluate(AV_STATE)
        hips.append(st["pose"]["hipL"])
        heads.append(st["pose"]["headY"])
    await pg.keyboard.up("KeyW")
    p1 = await pg.evaluate("() => ({...__museum.pos})")
    moved = ((p1["x"] - p0["x"]) ** 2 + (p1["z"] - p0["z"]) ** 2) ** 0.5
    check("① 걷기: 실제 이동", moved > 0.6, f"{moved:.2f}m")
    check("① 걷기: 다리 스윙 애니메이션", max(hips) - min(hips) > 0.25, f"hipL {min(hips):.2f}~{max(hips):.2f}")
    await shot(pg, f"{SHOTS}/verify_candy_02_walk.png")

    # 서 있을 때 숨쉬기·고개 돌리기 (여러 프레임 샘플)
    await pg.wait_for_timeout(800)
    heads2, breaths = [], []
    for _ in range(8):
        await pg.wait_for_timeout(700)
        v = await pg.evaluate("() => [__museum.avatar.pose.headY, __museum.avatar.torso.scale.y]")
        heads2.append(v[0]); breaths.append(v[1])
    check("① 정지 시 고개 돌리기·숨쉬기 모션", (max(heads2) - min(heads2)) > 0.004 or (max(breaths) - min(breaths)) > 0.001,
          f"headY {min(heads2):.3f}~{max(heads2):.3f} · scaleY {min(breaths):.4f}~{max(breaths):.4f}")

    # 벤치 클릭 → 걸어가 앉기 + 은서 앉은 자세
    seat = await pg.evaluate("""() => {
        const s = __museum.deps.seats.find(x => x.zoneId === 'sapphire');
        const P = __museum.player;
        __museum.teleportLocal('sapphire', 0, s.seatPos.z + 0.1 + 6, 180);
        return { x: s.seatPos.x, z: s.seatPos.z, y: s.seatPos.y, label: s.label };
    }""")
    await pg.wait_for_timeout(500)
    pick = await pg.evaluate("""() => {
        const s = __museum.deps.seats.find(x => x.zoneId === 'sapphire');
        s.hit.updateMatrixWorld(true);
        const v = new (Object.getPrototypeOf(__museum.camera.position).constructor)();
        s.hit.getWorldPosition(v); v.project(__museum.camera);
        return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight), vis: Math.abs(v.z) < 1 };
    }""")
    if pick["vis"]:
        await pg.mouse.click(pick["x"], pick["y"])
    else:
        await pg.evaluate("() => __museum.sitZone('sapphire')")
    sat = await wait_for("() => __museum.mode === 'seated'", pg, 25)
    for _ in range(40):                        # 앉은 자세가 다 자리 잡을 때까지
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => __museum.avatar.pose.hipL > 1.25"):
            break
    s2 = await pg.evaluate(AV_STATE)
    seatY = await pg.evaluate("() => +__museum.avatar.seatY(__museum.player.seatInfo.seatPos.y).toFixed(2)")
    check("① 벤치 클릭 → 걸어가 앉기", sat and s2["pmode"] == "seated", str(s2["pmode"]))
    check("① 앉은 자세(다리 굽힘·골반을 벤치 높이로)", s2["pose"]["hipL"] > 0.8 and abs(s2["pos"][1] - seatY) < 0.05,
          f"hipL {s2['pose']['hipL']:.2f} · y {s2['pos'][1]:.2f} (목표 {seatY})")
    await shot(pg, f"{SHOTS}/verify_candy_03_sit.png")
    await pg.evaluate("() => { __museum.player.standUp(); __museum.ui.hideSitCard(); }")
    await pg.wait_for_timeout(400)

    # 시점 토글
    await pg.click("#btn-view")
    await pg.wait_for_timeout(500)
    f1 = await pg.evaluate("() => ({view: __museum.view, vis: __museum.avatar.root.visible, eye: +__museum.camera.position.y.toFixed(2), btn: document.querySelector('#btn-view').textContent})")
    check("① 👁 1인칭 전환: 은서 숨김·눈높이 카메라", f1["view"] == "first" and not f1["vis"] and 1.55 < f1["eye"] < 1.75, str(f1))
    await pg.click("#btn-view")
    await pg.wait_for_timeout(500)
    f2 = await pg.evaluate("() => ({view: __museum.view, vis: __museum.avatar.root.visible, btn: document.querySelector('#btn-view').textContent})")
    check("① 👧 은서 시점 복귀", f2["view"] == "third" and f2["vis"], str(f2))

    # ── ③ 3인칭에서 그림 클릭 → 제자리 도슨트 ────────────────
    await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 6.5, 0)")
    await pg.wait_for_timeout(600)
    aim = await pg.evaluate("""() => {
        const e = __museum.deps.interactiveArt.find(x => x.artId === 'girl-pearl');
        const P = __museum.player, cam = __museum.camera;
        e.mesh.updateMatrixWorld(true);
        const wp = new (cam.position.constructor)(); e.mesh.getWorldPosition(wp);
        const me = e.mesh.matrixWorld.elements; let nx = me[8], nz = me[10];
        const len = Math.hypot(nx, nz) || 1; const dist = 4.0;
        const px = wp.x + nx/len*dist, pz = wp.z + nz/len*dist;
        if (P.isWalkable(px, pz)) { P.pos.x = px; P.pos.z = pz; }
        P.faceTo(wp.x, wp.z); P.pitch = 0; P.bob = 0; P.mode = 'free'; P.applyCamera();
        cam.updateMatrixWorld(true);
        const v = wp.clone().project(cam);
        return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight) };
    }""")
    before = await pg.evaluate("() => ({pos: {...__museum.player.pos}, yaw: __museum.player.yaw, pitch: __museum.player.pitch})")
    await pg.mouse.click(aim["x"], aim["y"])
    await pg.wait_for_timeout(900)
    after = await pg.evaluate("() => ({pos: {...__museum.player.pos}, yaw: __museum.player.yaw, pitch: __museum.player.pitch, open: !document.querySelector('#modal').classList.contains('hidden'), title: document.querySelector('.docent .info h2')?.textContent || ''})")
    dpos = ((after["pos"]["x"] - before["pos"]["x"]) ** 2 + (after["pos"]["z"] - before["pos"]["z"]) ** 2) ** 0.5
    check("③ 3인칭 그림 클릭 → 도슨트 열림", after["open"] and after["title"] == "진주 귀걸이를 한 소녀", after["title"])
    check("③ 그림 클릭 시 카메라·시선 제자리", dpos < 0.001 and abs(after["yaw"] - before["yaw"]) < 1e-6, f"move {dpos:.4f}m")
    await pg.evaluate("() => __museum.ui.close()")
    await pg.wait_for_timeout(300)

    # ── ② 별빛 타기 ────────────────────────────────────────
    await pg.evaluate("() => __museum.teleport('sapphire', 0, 6.0, 0)")
    await pg.wait_for_timeout(800)
    await pg.click("#btn-fly")
    await pg.wait_for_timeout(700)
    st0 = await pg.evaluate("() => ({mode: __museum.flight.state.mode, mounted: __museum.friend.mounted, btn: document.querySelector('#btn-fly').textContent, pad: document.querySelector('#fly-pad').className})")
    check("② 탑승 시작 → 별빛 친구가 탈것이 됨", st0["mode"] in ("rise", "fly") and st0["mounted"], str(st0))
    check("② 버튼 🪽 별빛 타기 → 🚶 내리기 · 높이 버튼 표시", st0["btn"] == "🚶 내리기" and "hidden" not in st0["pad"], str(st0))
    up = await wait_for("() => __museum.flight.state.mode === 'fly'", pg, 25)
    await pg.wait_for_timeout(600)
    st1 = await pg.evaluate("""() => ({mode: __museum.flight.state.mode, alt: +__museum.alt.toFixed(2), ay: +__museum.flight.avatarY.toFixed(2),
        mounted: __museum.friend.mounted, scale: +__museum.friend.model.scale.x.toFixed(2), camY: +__museum.camera.position.y.toFixed(2),
        bubbleHidden: document.querySelector('#friend-bubble').classList.contains('hidden') })""")
    check("② 공중 비행 고도 2.2~3.8m", up and 2.2 <= st1["alt"] <= 3.8, str(st1))
    check("② 은서가 탈것 등에 올라탐(고도에 맞춰 상승)", st1["mounted"] and st1["ay"] > 2.0 and st1["scale"] > 0.9, str(st1))
    await shot(pg, f"{SHOTS}/verify_candy_04_fly.png")

    # 날개 팔랑임 + 마디 꼬리 살랑임
    flaps, tails = [], []
    for _ in range(16):
        await pg.wait_for_timeout(350)
        w = await pg.evaluate("() => ({f: __museum.friend.wings.map(x => +x.flap.rotation.z.toFixed(3)), t: __museum.friend.tail.map(s => +s.rotation.y.toFixed(3))})")
        flaps.append(w["f"][0]); tails.append(w["t"][3])
    check("② 깃털 날개 팔랑임 애니메이션", max(flaps) - min(flaps) > 0.1, f"{min(flaps):.2f}~{max(flaps):.2f}")
    check("② 마디 꼬리 살랑임 애니메이션", max(tails) - min(tails) > 0.04, f"{min(tails):.2f}~{max(tails):.2f}")

    # 위/아래 상승·하강 (▲▼ 버튼)
    await pg.evaluate("() => __museum.flight.pressUp(true)")
    await pg.wait_for_timeout(2500)
    await pg.evaluate("() => __museum.flight.pressUp(false)")
    await pg.wait_for_timeout(600)
    hi = await pg.evaluate("() => +__museum.alt.toFixed(2)")
    await pg.evaluate("() => __museum.flight.pressDown(true)")
    await pg.wait_for_timeout(3000)
    await pg.evaluate("() => __museum.flight.pressDown(false)")
    await pg.wait_for_timeout(600)
    lo = await pg.evaluate("() => +__museum.alt.toFixed(2)")
    check("② ▲ 상승 · ▼ 하강 (2.2~3.8m 유지)", hi > 2.8 and lo < hi and lo >= 2.15, f"↑{hi} ↓{lo}")

    # 공중에서 이동 + 벽 경계 유지 (닫힌 비밀 문 너머로 못 감)
    await pg.evaluate("() => { __museum.player.pitch = 0; }")
    pz0 = await pg.evaluate("() => __museum.pos.z")
    await pg.keyboard.down("KeyW")
    await pg.wait_for_timeout(4000)
    await pg.keyboard.up("KeyW")
    await pg.wait_for_timeout(500)
    mv = await pg.evaluate("() => ({zone: __museum.zone, pos: {...__museum.pos}, alt: +__museum.alt.toFixed(2)})")
    check("② 공중에서 전시실을 날아다님", mv["zone"] == "sapphire" and abs(mv["pos"]["z"] - pz0) > 0.8, str(mv))
    check("② 닫힌 비밀 문 벽을 뚫고 나가지 않음", mv["zone"] == "sapphire", mv["zone"])
    await shot(pg, f"{SHOTS}/verify_candy_05_fly_room.png")

    # 비행 중 그림 클릭 → 그 자리에서 도슨트
    aim2 = await pg.evaluate("""() => {
        const e = __museum.deps.interactiveArt.find(x => x.zoneId === __museum.zone && !x.sculpture);
        if (!e) return null;
        e.mesh.updateMatrixWorld(true);
        const wp = new (__museum.camera.position.constructor)(); e.mesh.getWorldPosition(wp);
        const P = __museum.player; P.faceTo(wp.x, wp.z); P.pitch = 0; P.applyCamera();
        __museum.camera.updateMatrixWorld(true);
        const v = wp.clone().project(__museum.camera);
        return { x: Math.round((v.x*0.5+0.5)*innerWidth), y: Math.round((-v.y*0.5+0.5)*innerHeight), art: e.artId };
    }""")
    if aim2:
        await pg.evaluate("() => { __museum.flight.state.vx = 0; __museum.flight.state.vz = 0; }")
        pos_before = await pg.evaluate("() => ({...__museum.player.pos})")
        await pg.mouse.click(aim2["x"], aim2["y"])
        await pg.wait_for_timeout(800)
        d2 = await pg.evaluate("""() => ({open: !document.querySelector('#modal').classList.contains('hidden'),
            title: document.querySelector('.docent .info h2')?.textContent || '', fly: __museum.flight.on, pos: {...__museum.player.pos}})""")
        drift = ((d2["pos"]["x"]-pos_before["x"])**2 + (d2["pos"]["z"]-pos_before["z"])**2) ** 0.5
        check("③ 비행 중 그림 클릭 → 그 자리에서 도슨트", d2["open"] and d2["fly"] and drift < 0.5, str(d2) + f" drift {drift:.2f}m")
        await shot(pg, f"{SHOTS}/verify_candy_06_fly_docent.png")
        await pg.evaluate("() => __museum.ui.close()")
        await pg.wait_for_timeout(400)

    # ── 하차 ──────────────────────────────────────────────
    await pg.click("#btn-fly")
    landed = await wait_for("() => !__museum.flight.on", pg, 25)
    await pg.wait_for_timeout(900)
    l = await pg.evaluate("""() => ({on: __museum.flight.on, mode: __museum.flight.state.mode, alt: +__museum.alt.toFixed(2),
        mounted: __museum.friend.mounted, scale: +__museum.friend.model.scale.x.toFixed(2), pmode: __museum.mode,
        ay: +__museum.avatar.root.position.y.toFixed(2), btn: document.querySelector('#btn-fly').textContent,
        padHidden: document.querySelector('#fly-pad').classList.contains('hidden')})""")
    check("② 🚶 내리기 → 은서 바닥 착지·걷기 복귀", landed and l["pmode"] == "free" and abs(l["ay"]) < 0.05 and l["alt"] == 0, str(l))
    check("② 별빛 친구가 도슨트 자리로 복귀", not l["mounted"] and l["scale"] < 0.4 and l["padHidden"] and l["btn"] == "🪽 별빛 타기", str(l))
    await shot(pg, f"{SHOTS}/verify_candy_07_landed.png")

    # 비행 중 벤치 클릭 → 착지 후 걸어가 앉기
    await pg.evaluate("() => __museum.fly()")
    await wait_for("() => __museum.flight.state.mode === 'fly'", pg, 25)
    await pg.evaluate("() => __museum.sitZone('sapphire')")
    sat2 = await wait_for("() => __museum.mode === 'seated' && !__museum.flight.on", pg, 30)
    check("① 비행 중 벤치 → 착지 후 앉기", sat2, str(await pg.evaluate("() => ({m: __museum.mode, fly: __museum.flight.on})")))
    await pg.evaluate("() => { __museum.player.standUp(); __museum.ui.hideSitCard(); }")

    # ── ④ HUD 비겹침 (데스크톱) ─────────────────────────────
    hud = await pg.evaluate("""() => {
        const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; };
        const ov = (a, b) => !!a && !!b && !(a.r <= b.l + 1 || a.l >= b.r - 1 || a.b <= b.t + 1 || a.t >= b.b - 1);
        const pills = [...document.querySelectorAll('.hud-pills .pill, #btn-look')].filter(e => getComputedStyle(e).display !== 'none').map(e => { const b = e.getBoundingClientRect(); return { id: e.id, l: b.left, t: b.top, r: b.right, b: b.bottom }; });
        const stat = r('#hud-stats'), map = r('#minimap-wrap'), badge = r('#zone-badge'), bot = r('#hud-bottom');
        const overlaps = [];
        for (let i = 0; i < pills.length; i++) for (let j = i + 1; j < pills.length; j++) if (ov(pills[i], pills[j])) overlaps.push([pills[i].id, pills[j].id]);
        const out = pills.filter(p => p.l < 0 || p.r > innerWidth || p.t < 0).map(p => p.id);
        return { count: pills.length, overlaps, out, pillsInStat: stat && pills.some(p => ov(p, stat)),
                 pillMap: map && pills.some(p => ov(p, map)), badgeMap: ov(badge, map), badgeBot: ov(badge, bot),
                 widest: Math.max(...pills.map(p => p.r)) };
    }""")
    check("④ 데스크톱 HUD: 버튼 6개 화면 안 · 서로 겹침 없음", hud["count"] >= 6 and not hud["overlaps"] and not hud["out"], str(hud))
    check("④ 데스크톱 HUD: 미니맵·현위치 칩과 겹침 없음", not hud["pillMap"] and not hud["badgeMap"], str(hud))

    # 모바일 HUD 는 별도 컨텍스트에서
    await ctx.close()
    return True


async def mobile(browser, errs):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                    device_scale_factor=2, user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    pg = await ctx.new_page()
    pg.on("console", lambda m: errs.append(f"[mobile console {m.type}] {m.text[:200]}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"[mobile pageerror] {str(e)[:300]}"))
    await pg.goto(BASE, wait_until="domcontentloaded")
    await ready(pg)
    await pg.wait_for_timeout(1200)
    hud = await pg.evaluate("""() => {
        const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; };
        const ov = (a, b) => !!a && !!b && !(a.r <= b.l + 1 || a.l >= b.r - 1 || a.b <= b.t + 1 || a.t >= b.b - 1);
        const pills = [...document.querySelectorAll('.hud-pills .pill, #btn-look')].filter(e => getComputedStyle(e).display !== 'none').map(e => { const b = e.getBoundingClientRect(); return { id: e.id, l: b.left, t: b.top, r: b.right, b: b.bottom }; });
        const stat = r('#hud-stats'), map = r('#minimap-wrap'), badge = r('#zone-badge'), bot = r('#hud-bottom'), joy = r('#joystick');
        const overlaps = [];
        for (let i = 0; i < pills.length; i++) for (let j = i + 1; j < pills.length; j++) if (ov(pills[i], pills[j])) overlaps.push([pills[i].id, pills[j].id]);
        return { w: innerWidth, h: innerHeight, count: pills.length, overlaps,
                 out: pills.filter(p => p.l < -1 || p.r > innerWidth + 1).map(p => p.id),
                 rows: [...new Set(pills.map(p => Math.round(p.t)))],
                 pillMap: map && pills.some(p => ov(p, map)), badgeMap: ov(badge, map), badgeBot: ov(badge, bot),
                 pills: pills.map(p => ({ id: p.id, l: Math.round(p.l), r: Math.round(p.r), t: Math.round(p.t), b: Math.round(p.b) })),
                 mapTop: map && Math.round(map.t), botTop: bot && Math.round(bot.t) };
    }""")
    check("④ 모바일 HUD: 버튼 화면 안 · 겹침 없음",
          hud["count"] >= 5 and not hud["overlaps"] and not hud["out"]
          and [p["id"] for p in hud["pills"]] == ["btn-view", "btn-fly", "btn-mode", "btn-friend", "btn-living"],
          str({k: hud[k] for k in ["count", "overlaps", "out", "rows", "mapTop"]}))
    check("④ 모바일 HUD: 미니맵·현위치 칩과 겹침 없음", not hud["pillMap"] and not hud["badgeMap"], str(hud["pills"]))
    await shot(pg, f"{SHOTS}/verify_candy_08_mobile_view.png")

    # 모바일: 은서 표시 + 별빛 타기 (탭)
    m = await pg.evaluate("() => ({view: __museum.view, vis: __museum.avatar.root.visible, zone: __museum.zone})")
    check("④ 모바일 3인칭 은서 표시", m["vis"] and m["view"] == "third", str(m))
    await pg.tap("#btn-fly")
    await pg.wait_for_timeout(600)
    up = await wait_for("() => __museum.flight.state.mode === 'fly'", pg, 25)
    await pg.wait_for_timeout(400)
    f = await pg.evaluate("""() => {
        const r = (s) => { const e = document.querySelector(s); const b = e.getBoundingClientRect(); return { l: Math.round(b.left), t: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom) }; };
        const ov = (a, b) => !(a.r <= b.l + 1 || a.l >= b.r - 1 || a.b <= b.t + 1 || a.t >= b.b - 1);
        const pad = r('#fly-pad'), bot = r('#hud-bottom'), joy = r('#joystick');
        return { alt: +__museum.alt.toFixed(2), padHidden: document.querySelector('#fly-pad').classList.contains('hidden'),
                 pad, bot, joy, padBot: ov(pad, bot), padJoy: ov(pad, joy), inScreen: pad.r <= innerWidth && pad.t >= 0 };
    }""")
    check("④ 모바일 비행: 고도 상승 · ▲▼ 버튼이 하단 버튼·조이스틱과 겹치지 않음",
          up and f["alt"] > 2.0 and not f["padHidden"] and f["inScreen"] and not f["padBot"] and not f["padJoy"], str(f))
    await shot(pg, f"{SHOTS}/verify_candy_09_mobile_fly.png")
    await pg.tap("#btn-fly")
    await wait_for("() => !__museum.flight.on", pg, 25)
    await ctx.close()


async def main():
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
        await desktop(b, errs)
        await mobile(b, errs)
        await b.close()
    check("콘솔 에러 0건", len(errs) == 0, str(errs[:4]))
    ok = sum(1 for r in results if r[1])
    print(f"\n=== {ok}/{len(results)} 통과 ===")
    sys.exit(0 if ok == len(results) else 1)

asyncio.run(main())
