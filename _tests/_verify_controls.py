"""미술관 GTA 스타일 컨트롤 검증
  A. 데스크톱(1280x800): 로드 · 드래그 시선 회전 · 휠 줌 · R 초기화 · 미니맵 이벤트 차단
     · 일반 클릭으로 작품/벤치 선택 · 도슨트 열림 · WASD/Shift 이동
  B. 태블릿(1024x640, touch): 왼쪽 절반 플로팅 조이스틱(이동·달리기) · 오른쪽 절반 시선 회전
     · 두 손가락 핀치 줌 · 탭으로 작품 선택
  C. 데스크톱 Pointer Lock (별도 페이지, 마지막에 실행):
     빈 곳 클릭 → 잠금 · 조준점 · 마우스 이동만으로 회전(movementX) · 중앙 조준점 클릭으로 작품 선택
     · ESC 해제
  D. 콘솔/페이지 에러 0건
"""
import asyncio, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
SHOTS = os.environ.get("SHOTS", "/workspace/downloads")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
errors, results = [], []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)


def hook(page, tag):
    page.on("crash", lambda _: print(f">>> PAGE CRASH [{tag}]", flush=True))
    page.on("console", lambda m: errors.append(f"[{tag} console.{m.type}] {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"[{tag} pageerror] {e}"))


async def boot(ctx):
    pg = await ctx.new_page()
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
    await pg.wait_for_timeout(1800)
    return pg


async def shot(page, path):
    for _ in range(4):
        try:
            await page.screenshot(path=path, timeout=90000)
            return True
        except Exception:
            await page.wait_for_timeout(1500)
    print("SHOT FAILED", path, flush=True)
    return False


STATE_JS = """() => ({
    fov: +__museum.fov.toFixed(2),
    fovTarget: +__museum.controls.fovTarget.toFixed(2),
    locked: __museum.locked,
    bodyLocked: document.body.classList.contains('locked'),
    yaw: +__museum.player.yaw.toFixed(4),
    x: +__museum.pos.x.toFixed(3),
    z: +__museum.pos.z.toFixed(3),
    mode: __museum.mode,
    btn: document.querySelector('#btn-look')?.textContent || '',
    modal: !document.querySelector('#modal').classList.contains('hidden'),
    docent: (document.querySelector('.docent .info h2')?.textContent) || '',
    sit: !document.querySelector('#sit-card').classList.contains('hidden'),
    crossVis: getComputedStyle(document.querySelector('#crosshair')).visibility,
    crossHot: document.querySelector('#crosshair').classList.contains('hot'),
    joyFloat: document.querySelector('#joy-float').classList.contains('on'),
    input: { f: __museum.controls.input.forward, b: __museum.controls.input.back,
             l: __museum.controls.input.left, r: __museum.controls.input.right,
             run: __museum.controls.input.run }
})"""

ART_SPOTS_JS = """(zone) => {
    const cam = __museum.camera;
    cam.updateMatrixWorld(true);
    const out = [];
    for (const e of __museum.deps.interactiveArt) {
        if (e.zoneId !== zone || e.sculpture) continue;
        const v = cam.position.clone();
        e.mesh.getWorldPosition(v);
        const p = v.clone().project(cam);
        if (p.z < -1 || p.z > 1) continue;
        const x = Math.round((p.x * 0.5 + 0.5) * innerWidth);
        const y = Math.round((-p.y * 0.5 + 0.5) * innerHeight);
        if (x < 80 || x > innerWidth - 80 || y < 100 || y > innerHeight - 140) continue;
        out.push({ artId: e.artId, title: (__museum.artData[e.artId] || {}).title || '', x, y });
    }
    return out;
}"""

AIM_JS = """([artId, yawOff]) => {
    const e = __museum.deps.interactiveArt.find(x => x.artId === artId && !x.sculpture);
    if (!e) return null;
    const cam = __museum.camera, P = __museum.player;
    e.mesh.updateMatrixWorld(true);
    const wp = cam.position.clone();
    e.mesh.getWorldPosition(wp);
    const me = e.mesh.matrixWorld.elements;
    let nx = me[8], nz = me[10];
    const len = Math.hypot(nx, nz) || 1;
    const dist = 3.0;
    const px = wp.x + nx / len * dist, pz = wp.z + nz / len * dist;
    if (P.isWalkable(px, pz)) { P.pos.x = px; P.pos.z = pz; }
    P.faceTo(wp.x, wp.z);
    if (yawOff) P.yaw += yawOff;
    P.pitch = Math.atan2(wp.y - P.eye, dist) * 0.9;   // 작품 중심이 화면 가운데 오도록
    P.bob = 0; P.mode = 'free';
    P.applyCamera();
    cam.updateMatrixWorld(true);
    return { title: (__museum.artData[artId] || {}).title || '' };
}"""


async def st(pg):
    return await pg.evaluate(STATE_JS)


def zone_js():
    return """() => __museum.layout.slots.find(s => s.id !== 'garden'
        && (s.room.artworks || []).some(a => a.wall === 'Wall-1')).id"""


# ───────────────────────────────── A. 데스크톱 기본 ─────────────────────────────────
async def desktop(b):
    c = await b.new_context(viewport={"width": 1280, "height": 800})
    pg = await boot(c)
    hook(pg, "desktop")
    s0 = await st(pg)
    check("데스크톱 로드 · 기본 FOV 60", abs(s0["fov"] - 60) < 0.6, f"fov={s0['fov']}")
    check("시작 시 시선 고정 아님", s0["locked"] is False and s0["bodyLocked"] is False)
    check("조준점 숨김(비고정)", s0["crossVis"] == "hidden", s0["crossVis"])
    check("상단 '시선 고정' 버튼 있음", "고정" in s0["btn"], s0["btn"])

    # 드래그 시선 회전 (잠금 없이)
    await pg.evaluate("() => __museum.teleport('rotunda', 0, 2.0, 0)")
    await pg.wait_for_timeout(900)
    yaw0 = (await st(pg))["yaw"]
    await pg.mouse.move(620, 430)
    await pg.mouse.down()
    for i in range(10):
        await pg.mouse.move(620 - 22 * (i + 1), 430)
        await pg.wait_for_timeout(45)
    await pg.mouse.up()
    await pg.wait_for_timeout(1200)
    s4 = await st(pg)
    check("드래그로 시선 회전", abs(s4["yaw"] - yaw0) > 0.08, f"Δyaw={s4['yaw'] - yaw0:+.3f}")
    check("드래그로는 시선 고정 안 됨", s4["locked"] is False)

    # 휠 줌
    await pg.mouse.move(640, 430)
    await pg.mouse.wheel(0, -700)
    await pg.wait_for_timeout(4000)
    s5 = await st(pg)
    check("휠 줌인 → FOV 축소", s5["fov"] < 45, f"fov={s5['fov']}")
    await shot(pg, f"{SHOTS}/ctrl_02_desktop_zoom.png")
    await pg.mouse.wheel(0, 700)
    await pg.wait_for_timeout(4000)
    s6 = await st(pg)
    check("휠 줌아웃 → FOV 확대", s6["fov"] > s5["fov"] + 5, f"fov {s5['fov']} → {s6['fov']}")
    await pg.keyboard.press("KeyR")
    await pg.wait_for_timeout(4000)
    s7 = await st(pg)
    check("R → 줌 초기화(60)", abs(s7["fov"] - 60) < 1.0, f"fov={s7['fov']}")

    # UI 패널 위 이벤트 차단
    mm = await pg.evaluate("""() => { const r = document.querySelector('#minimap').getBoundingClientRect();
        return {cx: r.left + r.width / 2, cy: r.top + r.height / 2, b: r.left + 6, t: r.top + 6}; }""")
    base = await st(pg)
    await pg.mouse.move(mm["cx"], mm["cy"])
    await pg.mouse.wheel(0, -600)
    await pg.wait_for_timeout(1500)
    s8 = await st(pg)
    check("미니맵 위 휠 → FOV 그대로", abs(s8["fov"] - base["fov"]) < 0.5, f"fov={s8['fov']}")
    await pg.mouse.move(mm["b"] + 4, mm["t"] + 4)
    await pg.mouse.down()
    for i in range(6):
        await pg.mouse.move(mm["b"] + 4 - 10 * (i + 1), mm["t"] + 4)
        await pg.wait_for_timeout(35)
    await pg.mouse.up()
    await pg.wait_for_timeout(900)
    s9 = await st(pg)
    check("미니맵 위 드래그 → 시선·잠금 변화 없음",
          abs(s9["yaw"] - base["yaw"]) < 0.02 and s9["locked"] is False,
          f"Δyaw={s9['yaw'] - base['yaw']:+.4f}")
    check("미니맵 포인터 이벤트 후에도 모달 없음", s9["modal"] is False)

    # 일반 클릭으로 작품 선택
    zone = await pg.evaluate(zone_js())
    await pg.evaluate("(z) => __museum.teleport(z, 0, 2.0, 0)", zone)
    await pg.wait_for_timeout(6000)
    spots = await pg.evaluate(ART_SPOTS_JS, zone)
    spots.sort(key=lambda o: abs(o["x"] - 640))
    check("방 안에서 작품이 화면에 보임", bool(spots), f"zone={zone} · {len(spots)}점")
    picked = None
    if spots:
        target = min(spots, key=lambda o: abs(o["x"] - 640))
        await pg.evaluate(AIM_JS, [target["artId"], 0])
        await pg.wait_for_timeout(1200)
        spots2 = await pg.evaluate(ART_SPOTS_JS, zone)
        picked = min(spots2, key=lambda o: abs(o["x"] - 640)) if spots2 else target
        await pg.mouse.move(picked["x"], picked["y"])
        await pg.mouse.down()
        await pg.mouse.up()
        await pg.wait_for_timeout(3000)
        s10 = await st(pg)
        check("일반 클릭 → 작품 도슨트", bool(s10["docent"]),
              f"'{s10['docent']}' (기대 '{picked['title']}')")
        check("작품 클릭은 시선 고정을 걸지 않음", s10["locked"] is False)
        p_before = (s10["x"], s10["z"])
        await pg.keyboard.down("KeyW")
        await pg.wait_for_timeout(1200)
        await pg.keyboard.up("KeyW")
        s11 = await st(pg)
        moved = ((s11["x"] - p_before[0]) ** 2 + (s11["z"] - p_before[1]) ** 2) ** 0.5
        check("도슨트 열린 동안 WASD 차단", moved < 0.05, f"이동 {moved:.3f}m")
        await shot(pg, f"{SHOTS}/ctrl_05_desktop_docent.png")
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(700)

    # 벤치(앉기) 클릭
    seat = await pg.evaluate("""() => {
        const s = __museum.deps.seats.find(x => x.zoneId !== 'rotunda');
        if (!s) return null;
        const tf = s.seatPos;
        __museum.player.pos.x = tf.x + 2.6; __museum.player.pos.z = tf.z + 2.6;
        __museum.player.faceTo(tf.x, tf.z); __museum.player.pitch = -0.1; __museum.player.applyCamera();
        __museum.camera.updateMatrixWorld(true);
        const v = __museum.camera.position.clone();
        s.hit.getWorldPosition(v);
        const p = v.clone().project(__museum.camera);
        return { zone: s.zoneId, x: Math.round((p.x * 0.5 + 0.5) * innerWidth), y: Math.round((-p.y * 0.5 + 0.5) * innerHeight) };
    }""")
    if seat and 0 < seat["x"] < 1280 and 0 < seat["y"] < 800:
        await pg.wait_for_timeout(800)
        await pg.mouse.move(seat["x"], seat["y"])
        await pg.mouse.down()
        await pg.mouse.up()
        await pg.wait_for_timeout(4000)
        s12 = await st(pg)
        check("벤치 클릭 → 앉기 카드", s12["sit"] is True, f"mode={s12['mode']} sit={s12['sit']}")
        await pg.evaluate("() => { const b = document.querySelector('#btn-stand'); if (b) b.click(); }")
        await pg.wait_for_timeout(600)

    # WASD + Shift
    await pg.evaluate("() => __museum.teleport('rotunda', 0, 2.0, 0)")
    await pg.wait_for_timeout(900)
    p0 = await st(pg)
    await pg.keyboard.down("KeyW")
    await pg.wait_for_timeout(1500)
    v_walk = await pg.evaluate("() => Math.hypot(__museum.player.vel.x, __museum.player.vel.z)")
    await pg.keyboard.down("ShiftLeft")
    await pg.wait_for_timeout(1500)
    v_run = await pg.evaluate("() => Math.hypot(__museum.player.vel.x, __museum.player.vel.z)")
    await pg.keyboard.up("KeyW")
    await pg.keyboard.up("ShiftLeft")
    await pg.wait_for_timeout(400)
    p1 = await st(pg)
    walk = ((p1["x"] - p0["x"]) ** 2 + (p1["z"] - p0["z"]) ** 2) ** 0.5
    check("WASD 이동", walk > 0.15, f"{walk:.2f}m")
    check("Shift 달리기가 더 빠름", v_run > v_walk * 1.3, f"걷기 {v_walk:.2f} m/s vs 달리기 {v_run:.2f} m/s")
    await shot(pg, f"{SHOTS}/ctrl_07_desktop_final.png")
    await c.close()


# ───────────────────────────────── B. 태블릿 터치 ─────────────────────────────────
async def tablet(b):
    c = await b.new_context(viewport={"width": 1024, "height": 640}, has_touch=True, is_mobile=False)
    pg = await boot(c)
    hook(pg, "tablet")
    client = await c.new_cdp_session(pg)
    check("태블릿 로드 (touch 클래스)", await pg.evaluate("() => document.body.classList.contains('touch')"))
    check("태블릿: 시선 고정 버튼 숨김",
          await pg.evaluate("() => getComputedStyle(document.querySelector('#btn-look')).display") == "none")

    async def touch(kind, pts):
        await client.send("Input.dispatchTouchEvent", {
            "type": kind,
            "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)],
        })

    p0 = await st(pg)
    await touch("touchStart", [(240, 460)])
    await pg.wait_for_timeout(200)
    s1 = await st(pg)
    check("왼쪽 터치 → 플로팅 조이스틱 표시", s1["joyFloat"], f"joyFloat={s1['joyFloat']}")
    check("왼쪽 터치 위치에 조이스틱이 뜸",
          await pg.evaluate("""() => { const r = document.querySelector('#joy-float').getBoundingClientRect();
              return Math.abs(r.left + 66 - 240) < 3 && Math.abs(r.top + 66 - 460) < 3; }"""))
    for k in range(1, 5):
        await touch("touchMove", [(240, 460 - 14 * k)])
        await pg.wait_for_timeout(80)
    await pg.wait_for_timeout(2200)
    s2 = await st(pg)
    check("조이스틱 위로 → 전진 입력", s2["input"]["f"] is True)
    moved = ((s2["x"] - p0["x"]) ** 2 + (s2["z"] - p0["z"]) ** 2) ** 0.5
    check("조이스틱으로 실제 이동", moved > 0.2, f"이동 {moved:.2f}m")
    await shot(pg, f"{SHOTS}/ctrl_03_tablet_joystick.png")
    await touch("touchMove", [(240, 460 - 54)])
    await pg.wait_for_timeout(500)
    s3 = await st(pg)
    check("끝까지 밀면 달리기", s3["input"]["run"] is True)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(700)
    s4 = await st(pg)
    check("손을 떼면 조이스틱 사라지고 정지", (not s4["joyFloat"]) and (not s4["input"]["f"]))

    # 좌하단 고정 조이스틱도 그대로 동작
    jr = await pg.evaluate("""() => { const r = document.querySelector('#joystick').getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }""")
    await touch("touchStart", [(jr["x"], jr["y"])])
    await pg.wait_for_timeout(250)
    for k in range(1, 4):
        await touch("touchMove", [(jr["x"], jr["y"] - 12 * k)])
        await pg.wait_for_timeout(90)
    await pg.wait_for_timeout(700)
    sj = await st(pg)
    check("좌하단 고정 조이스틱도 동작", sj["input"]["f"] is True and not sj["joyFloat"],
          f"forward={sj['input']['f']} joyFloat={sj['joyFloat']}")
    await touch("touchEnd", [])
    await pg.wait_for_timeout(400)

    # 오른쪽 절반 시선 회전
    yaw0 = (await st(pg))["yaw"]
    await touch("touchStart", [(820, 300)])
    for k in range(1, 7):
        await touch("touchMove", [(820 + 18 * k, 300)])
        await pg.wait_for_timeout(70)
    await pg.wait_for_timeout(1200)
    s5 = await st(pg)
    check("오른쪽 드래그 → 시선 회전", abs(s5["yaw"] - yaw0) > 0.08, f"Δyaw={s5['yaw'] - yaw0:+.3f}")
    await touch("touchEnd", [])
    await pg.wait_for_timeout(400)

    # 두 손가락 핀치
    fov0 = (await st(pg))["fov"]
    await touch("touchStart", [(700, 320), (860, 320)])
    await pg.wait_for_timeout(200)
    for k in range(1, 6):
        await touch("touchMove", [(700 - 16 * k, 320), (860 + 16 * k, 320)])
        await pg.wait_for_timeout(80)
    await pg.wait_for_timeout(2500)
    s6 = await st(pg)
    check("핀치 벌리기 → 줌인(FOV 축소)", s6["fov"] < fov0 - 3, f"fov {fov0} → {s6['fov']}")
    for k in range(1, 7):
        await touch("touchMove", [(700 - 80 + 26 * k, 320), (860 + 80 - 26 * k, 320)])
        await pg.wait_for_timeout(60)
    await pg.wait_for_timeout(2500)
    s7 = await st(pg)
    check("핀치 오므리기 → 줌아웃", s7["fov"] > s6["fov"] + 3, f"fov {s6['fov']} → {s7['fov']}")
    await touch("touchEnd", [])
    await pg.wait_for_timeout(500)
    await shot(pg, f"{SHOTS}/ctrl_04_tablet_zoom.png")
    await pg.evaluate("() => __museum.controls.resetZoom()")
    await pg.wait_for_timeout(500)

    # 탭으로 작품 선택 (오른쪽 절반 / 왼쪽 절반 짧은 탭)
    zone = await pg.evaluate(zone_js())
    await pg.evaluate("(z) => __museum.teleport(z, 0, 2.0, 0)", zone)
    await pg.wait_for_timeout(6000)
    spots = await pg.evaluate(ART_SPOTS_JS, zone)
    check("태블릿: 작품이 화면에 보임", bool(spots), f"{len(spots)}점")
    target = min(spots, key=lambda o: abs(o["x"] - 512)) if spots else None
    if target:
        await pg.evaluate(AIM_JS, [target["artId"], 0])
        await pg.wait_for_timeout(1200)
        spots2 = await pg.evaluate(ART_SPOTS_JS, zone)
        t = min(spots2, key=lambda o: abs(o["x"] - 512)) if spots2 else target
        check("탭할 작품이 오른쪽 절반에 있음", t["x"] >= 1024 * 0.48, f"x={t['x']} (경계 491.5)")
        await touch("touchStart", [(t["x"], t["y"])])
        await pg.wait_for_timeout(150)
        await touch("touchEnd", [])
        await pg.wait_for_timeout(3000)
        s8 = await st(pg)
        check("오른쪽 절반 탭 → 작품 도슨트", bool(s8["docent"]), f"'{s8['docent']}'")
        await shot(pg, f"{SHOTS}/ctrl_08_tablet_docent.png")
        await pg.evaluate("() => document.querySelector('.modal-close')?.click()")
        await pg.wait_for_timeout(1000)
        # 왼쪽 절반: 시점을 살짝 돌려 작품을 왼쪽으로
        await pg.evaluate(AIM_JS, [target["artId"], -0.32])
        await pg.wait_for_timeout(1200)
        spots3 = await pg.evaluate(ART_SPOTS_JS, zone)
        tl = min(spots3, key=lambda o: o["x"]) if spots3 else None
        if tl and tl["x"] < 470:
            await touch("touchStart", [(tl["x"], tl["y"])])
            await pg.wait_for_timeout(150)
            await touch("touchEnd", [])
            await pg.wait_for_timeout(3000)
            s9 = await st(pg)
            check("왼쪽 절반 짧은 탭 → 작품 도슨트", bool(s9["docent"]), f"'{s9['docent']}'")
        else:
            check("왼쪽 절반 짧은 탭 → 작품 도슨트", False, f"왼쪽 후보 없음 x={tl['x'] if tl else None}")
    await c.close()


# ───────────────────────────── C. 데스크톱 Pointer Lock ─────────────────────────────
async def pointer_lock(b):
    c = await b.new_context(viewport={"width": 1280, "height": 800})
    pg = await boot(c)
    hook(pg, "lock")
    client = await c.new_cdp_session(pg)

    # 빈 곳(천장) 클릭 → 잠금
    await pg.mouse.move(640, 150)
    await pg.mouse.down()
    await pg.mouse.up()
    await pg.wait_for_timeout(2000)
    s1 = await st(pg)
    check("빈 곳 클릭 → Pointer Lock", s1["locked"] and s1["bodyLocked"], f"locked={s1['locked']}")
    check("잠금 중 조준점 표시", s1["crossVis"] == "visible", s1["crossVis"])
    check("상단 버튼 문구 '시선 해제'", "해제" in s1["btn"], s1["btn"])

    # 마우스 이동만으로 시선 회전 (movementX)
    yaw0 = s1["yaw"]
    await pg.evaluate("""() => { for (let i = 0; i < 8; i++)
        document.dispatchEvent(new MouseEvent('mousemove', { movementX: 50, movementY: 0, bubbles: true })); }""")
    await pg.wait_for_timeout(6000)
    s2 = await st(pg)
    dyaw = s2["yaw"] - yaw0
    check("잠금 상태: 이동만으로 시선 회전", dyaw < -0.03, f"Δyaw={dyaw:+.3f} rad (전달량 0.88rad)")

    # 실제 마우스 이동 — CDP 는 잠금 상태에서 movementX 를 0 으로 보내므로 정보로만 기록
    yaw1 = s2["yaw"]
    try:
        await pg.mouse.move(760, 300, steps=2)
        await pg.wait_for_timeout(1200)
        s3 = await st(pg)
        print(f"INFO 실제 마우스 이동(CDP) Δyaw={s3['yaw'] - yaw1:+.4f} "
              f"(헤드리스는 잠금 중 movementX=0 → 0 이 정상. 실기기에서는 movementX 로 회전)", flush=True)
    except Exception as e:
        print(f"INFO 실제 마우스 이동 시 환경 예외 {type(e).__name__}", flush=True)

    # 잠금 상태에서도 휠 줌
    fz = (await st(pg))["fov"]
    await pg.mouse.wheel(0, -500)
    await pg.wait_for_timeout(3500)
    fz2 = (await st(pg))["fov"]
    check("잠금 상태에서도 휠 줌", fz2 < fz - 2, f"fov {fz} → {fz2}")
    # (키보드 입력은 잠금 상태에서 헤드리스 렌더러가 죽는 환경 제약이 있어 해제 후에 확인한다)

    # 잠금 상태 중앙 조준점 클릭 → 작품
    zone = await pg.evaluate(zone_js())
    await pg.evaluate("(z) => __museum.teleport(z, 0, 2.0, 0)", zone)
    await pg.wait_for_timeout(6000)
    spots = await pg.evaluate(ART_SPOTS_JS, zone)
    if spots:
        target = min(spots, key=lambda o: abs(o["x"] - 640))
        await pg.evaluate(AIM_JS, target["artId"])
        await pg.wait_for_timeout(1500)
        sh = await st(pg)
        check("조준점이 작품을 가리키면 강조", sh["crossHot"] is True, f"hot={sh['crossHot']}")
        print("INFO 잠금 클릭 대상", await pg.evaluate("() => __museum.pick(innerWidth/2, innerHeight/2)"),
              "mode", sh["mode"], flush=True)
        await shot(pg, f"{SHOTS}/ctrl_01_desktop_locked.png")
        await pg.evaluate("""() => {
            const cv = document.querySelector('#scene');
            const o = { pointerType: 'mouse', pointerId: 1, clientX: innerWidth / 2, clientY: innerHeight / 2,
                        button: 0, buttons: 1, bubbles: true, isPrimary: true };
            cv.dispatchEvent(new PointerEvent('pointerdown', o));
            cv.dispatchEvent(new PointerEvent('pointerup', o));
        }""")
        sd = await st(pg)
        for _ in range(24):
            await pg.wait_for_timeout(500)
            sd = await st(pg)
            if sd["docent"]:
                break
        check("잠금 상태 중앙 클릭 → 작품 도슨트", bool(sd["docent"]), f"'{sd['docent']}' mode={sd['mode']}")
        check("도슨트가 열리면 시선 고정 자동 해제", sd["locked"] is False, f"locked={sd['locked']}")
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(600)

    # ESC 로 해제 + 버튼으로 재진입
    await pg.evaluate("() => document.querySelector('#btn-look').click()")
    await pg.wait_for_timeout(2000)
    sl = await st(pg)
    check("상단 버튼으로 시선 고정", sl["locked"] is True)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(1500)
    s4 = await st(pg)
    check("ESC → 시선 고정 해제", (s4["locked"] is False) and (s4["bodyLocked"] is False))
    check("해제 후 조준점 숨김", s4["crossVis"] == "hidden", s4["crossVis"])
    check("버튼 문구 복귀", "고정" in s4["btn"], s4["btn"])
    # 줌 초기화 (해제 상태)
    await pg.keyboard.press("KeyR")
    await pg.wait_for_timeout(3000)
    s4b = await st(pg)
    check("R → 줌 초기화(60)", abs(s4b["fov"] - 60) < 1.0, f"fov={s4b['fov']}")

    # 해제 후 드래그는 여전히 동작
    yaw2 = s4["yaw"]
    await pg.mouse.move(600, 420)
    await pg.mouse.down()
    for i in range(8):
        await pg.mouse.move(600 - 20 * (i + 1), 420)
        await pg.wait_for_timeout(40)
    await pg.mouse.up()
    await pg.wait_for_timeout(1200)
    s5 = await st(pg)
    check("해제 후 드래그 회전 유지", abs(s5["yaw"] - yaw2) > 0.05, f"Δyaw={s5['yaw'] - yaw2:+.3f}")
    await c.close()


async def mobile(b):
    """390×844 폰: 왼손 조이스틱 + 오른손 시선 + 핀치가 그대로 동작하는지"""
    c = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pg = await boot(c)
    hook(pg, "mobile")
    client = await c.new_cdp_session(pg)
    check("폰 로드 (touch 클래스)", await pg.evaluate("() => document.body.classList.contains('touch')"))

    async def touch(kind, pts):
        await client.send("Input.dispatchTouchEvent", {"type": kind,
            "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})

    p0 = await st(pg)
    await touch("touchStart", [(110, 620)])
    await pg.wait_for_timeout(200)
    for k in range(1, 5):
        await touch("touchMove", [(110, 620 - 12 * k)])
        await pg.wait_for_timeout(80)
    await pg.wait_for_timeout(2200)
    s1 = await st(pg)
    moved = ((s1["x"] - p0["x"]) ** 2 + (s1["z"] - p0["z"]) ** 2) ** 0.5
    check("폰: 왼손 조이스틱 이동", s1["input"]["f"] and moved > 0.2, f"이동 {moved:.2f}m")
    await shot(pg, f"{SHOTS}/ctrl_09_mobile_joystick.png")
    await touch("touchEnd", [])
    await pg.wait_for_timeout(500)

    yaw0 = (await st(pg))["yaw"]
    await touch("touchStart", [(300, 420)])
    for k in range(1, 7):
        await touch("touchMove", [(300 + 14 * k, 420)])
        await pg.wait_for_timeout(70)
    await pg.wait_for_timeout(1200)
    s2 = await st(pg)
    check("폰: 오른손 시선 회전", abs(s2["yaw"] - yaw0) > 0.05, f"Δyaw={s2['yaw'] - yaw0:+.3f}")
    await touch("touchEnd", [])
    await pg.wait_for_timeout(300)

    fov0 = (await st(pg))["fov"]
    await touch("touchStart", [(140, 400), (250, 400)])
    await pg.wait_for_timeout(150)
    for k in range(1, 5):
        await touch("touchMove", [(140 - 12 * k, 400), (250 + 12 * k, 400)])
        await pg.wait_for_timeout(70)
    await pg.wait_for_timeout(2200)
    s3 = await st(pg)
    check("폰: 두 손가락 핀치 줌", s3["fov"] < fov0 - 3, f"fov {fov0} → {s3['fov']}")
    await touch("touchEnd", [])
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => __museum.controls.resetZoom()")
    await pg.wait_for_timeout(600)
    await shot(pg, f"{SHOTS}/ctrl_10_mobile.png")
    await c.close()


async def speech_check(b):
    """도슨트 🔊 읽어주기: 버튼 표시 · 토글 · 읽을 문장 구성 · 패널/작품 변경 시 cancel"""
    c = await b.new_context(viewport={"width": 1280, "height": 800})
    pg = await boot(c)
    hook(pg, "speech")
    await pg.evaluate("""() => {
        window.__speech = { said: [], cancelled: 0 };
        const ss = window.speechSynthesis;
        ss.speak = (u) => { window.__speech.said.push(u.text);
            // 실제 브라우저의 onend 를 흉내 내 문장 이어 읽기가 동작하게 한다
            setTimeout(() => { try { if (u.onend) u.onend(); } catch (e) {} }, 120); };
        ss.cancel = () => { window.__speech.cancelled++; };
    }""")
    check("speechSynthesis 지원", await pg.evaluate("() => 'speechSynthesis' in window"))
    await pg.evaluate("() => __museum.openArt('mona-lisa')")
    await pg.wait_for_timeout(1500)
    info = await pg.evaluate("""() => { const b = document.querySelector('.speak-btn');
        if (!b) return null;
        const r = b.getBoundingClientRect();
        return { text: b.textContent.trim(), pressed: b.getAttribute('aria-pressed'),
                 visible: r.width > 0 && r.height > 0, disabled: b.disabled }; }""")
    check("도슨트 패널에 🔊 읽어주기 버튼", bool(info) and info["visible"] and "읽어주기" in info["text"], str(info))

    # 1) 누르면 읽기 시작
    await pg.click(".speak-btn")
    await pg.wait_for_timeout(450)
    s1 = await pg.evaluate("""() => ({ label: (document.querySelector('.speak-btn') || {}).textContent || '',
        pressed: (document.querySelector('.speak-btn') || {}).getAttribute('aria-pressed') })""")
    check("한 번 누르면 읽기 시작 (🔊→⏹ 토글)", "멈추기" in s1["label"] and s1["pressed"] == "true", s1["label"])
    label_speak = s1["label"]

    # 2) 다시 누르면 정지
    await pg.click(".speak-btn")
    await pg.wait_for_timeout(400)
    s2 = await pg.evaluate("""() => ({ label: (document.querySelector('.speak-btn') || {}).textContent || '',
        pressed: (document.querySelector('.speak-btn') || {}).getAttribute('aria-pressed'),
        cancelled: window.__speech.cancelled })""")
    check("다시 누르면 멈춤 (⏹→🔊)", "읽어주기" in s2["label"] and s2["pressed"] == "false",
          f"{label_speak} → {s2['label']}")
    check("멈출 때 speechSynthesis.cancel()", s2["cancelled"] >= 1, f"cancel {s2['cancelled']}회")

    # 3) 끝까지 읽으면 자동으로 🔇 대기 상태로 돌아오고, 문장 구성이 맞는지
    await pg.click(".speak-btn")
    done = False
    for _ in range(60):
        await pg.wait_for_timeout(500)
        done = await pg.evaluate("() => ((document.querySelector('.speak-btn') || {}).textContent || '').includes('읽어주기')")
        if done:
            break
    said = await pg.evaluate("() => window.__speech.said.slice()")
    joined = " ".join(said)
    check("첫 문장이 제목", bool(said) and "모나리자" in said[0], str(said[:1]))
    check("작가·연대·소장 안내 읽음", "레오나르도" in joined and "루브르" in joined, joined[:80])
    check("어른용 해설 읽음", "왜 유명한가" in joined, "")
    check("은서용 질문·단서 읽음", "질문" in joined and "그림에서" in joined, "")
    check("문장 단위로 나눠 이어 읽음", len(said) >= 3, f"{len(said)}문장")
    check("다 읽으면 자동으로 대기 상태", done, "")
    await pg.screenshot(path=f"{SHOTS}/ctrl_11_docent_speak.png", timeout=90000)

    # 4) 다른 작품을 누르면 기존 발화 취소
    await pg.click(".speak-btn")
    await pg.wait_for_timeout(500)
    before = await pg.evaluate("() => window.__speech.cancelled")
    await pg.evaluate("() => __museum.openArt('school-of-athens')")
    await pg.wait_for_timeout(1200)
    s3 = await pg.evaluate("""() => ({ cancelled: window.__speech.cancelled,
        label: (document.querySelector('.speak-btn') || {}).textContent || '',
        title: (document.querySelector('.docent .info h2') || {}).textContent || '' })""")
    check("다른 작품을 누르면 발화 취소", s3["cancelled"] > before, f"cancel {before} → {s3['cancelled']}")
    check("새 작품 패널은 🔊 대기 상태", "읽어주기" in s3["label"], f"{s3['title']} · {s3['label']}")

    # 5) 도슨트를 닫으면 취소
    await pg.click(".speak-btn")
    await pg.wait_for_timeout(400)
    before2 = await pg.evaluate("() => window.__speech.cancelled")
    await pg.click(".modal-close")
    await pg.wait_for_timeout(700)
    s4 = await pg.evaluate("""() => ({ cancelled: window.__speech.cancelled,
        hidden: document.querySelector('#modal').classList.contains('hidden') })""")
    check("도슨트를 닫으면 발화 취소", s4["cancelled"] > before2 and s4["hidden"],
          f"cancel {before2} → {s4['cancelled']}")
    await c.close()


PHASES = {"desktop": desktop, "tablet": tablet, "mobile": mobile, "speech": speech_check, "lock": pointer_lock}


async def main():
    only = [a for a in sys.argv[1:] if a in PHASES] or list(PHASES)
    async with async_playwright() as p:
        b = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)
        for name in only:
            try:
                await PHASES[name](b)
            except Exception as e:
                check(f"{name} 단계 완료", False, f"{type(e).__name__}: {str(e)[:140]}")
                try:
                    await b.close()
                except Exception:
                    pass
                b = await p.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LP}, args=ARGS)
        try:
            await b.close()
        except Exception:
            pass
    json.dump({"phases": only, "results": results, "errors": errors},
              open(f"/tmp/ctrl_{'_'.join(only)}.json", "w"), ensure_ascii=False, indent=1)
    print("\n== 요약 ==")
    bad = [r for r in results if not r[1]]
    print(f"{len(results) - len(bad)}/{len(results)} 통과")
    for n, ok, d in bad:
        print("  FAIL:", n, d)
    print("errors", len(errors))
    for e in errors[:10]:
        print("  ", e)

asyncio.run(main())
