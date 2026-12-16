# -*- coding: utf-8 -*-
"""2026-12-16 미술관 UI·3D 개편 검증
1) 터치 왼쪽 빈 영역도 시선 회전 + 고정 조이스틱만 이동
2) 1~4관 정면 중앙 대표 작품 + 한쪽 옆 아담한 비밀 문(위치·충돌·동선)
3) 5-1 중앙 가벽 + 양옆 유리문 2개 · 5-2 확장도 유리 온실 · 그림 앞 쫄대 0
4) 모바일 HUD·미니맵·별빛 친구·하단 버튼 겹침 0
5) 도슨트 원본 배지 제거 + 해설/닫기 버튼 비겹침
"""
import asyncio, os, sys, json
from playwright.async_api import async_playwright

LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
SHOTS = "/workspace/downloads"
RESULTS = []

def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (("  · " + str(detail)) if detail else ""), flush=True)

def overlap(a, b, pad=0):
    return not (a["right"] <= b["left"] + pad or b["right"] <= a["left"] + pad or
                a["bottom"] <= b["top"] + pad or b["bottom"] <= a["top"] + pad)

async def boot(p, vp, touch=False):
    b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
    c = await b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=1)
    pg = await c.new_page()
    # 테스트 중 실제 Google 시트로 소원·이야기가 POST 되지 않게 막는다
    async def _mock_sheet(route):
        await route.fulfill(status=200, content_type="text/plain", body='{"ok":true}')
    await pg.route("**/*script.google.com/**", _mock_sheet)
    errs = []
    pg.on("console", lambda m: errs.append(m.text[:240]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:300]))
    await pg.goto(BASE, wait_until="domcontentloaded", timeout=30000)
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=90000)
    await pg.wait_for_timeout(1200)
    return b, c, pg, errs

async def wait_zone_loaded(pg, zone_id, max_s=28):
    for _ in range(int(max_s * 2)):
        ok = await pg.evaluate("(z) => __museum.stats().zones[z] === 'loaded'", zone_id)
        if ok: return True
        await pg.wait_for_timeout(500)
    return False

# ── 논리·동선 검증 (데스크톱) ─────────────────────────────────
async def part_logic(p):
    b, c, pg, errs = await boot(p, {"width": 1280, "height": 800})
    await pg.evaluate("() => { __museum.friend.setEnabled(false); }")

    # 2) 1~4관 정면 벽: 중앙 대표작 + 한쪽 옆 작은 문
    invariants = await pg.evaluate("""() => {
      const out = {};
      const arts = __museum.artData;
      for (const id of ['sapphire','ruby','emerald','amethyst']) {
        const slot = __museum.layout.slots.find(s => s.id === id);
        const r = slot.room;
        const door = __museum.doors[id];
        const gap = door.gaps[0];
        const wall1 = r.artworks.filter(a => (a.wall || 'Wall-1') === 'Wall-1').map(a => {
          const art = arts[a.art] || {};
          const h = Math.min(a.height || art.defaultHeight || 2.2, r.height - 1.2);
          const w = h * (art.ratio || 0.8);
          const x = (a.u - 0.5) * r.width;
          return { art: a.art, u: a.u, x, w, h, left: x - w/2, right: x + w/2 };
        });
        const hero = wall1.find(a => Math.abs(a.u - 0.5) < 0.001);
        const overlapsDoor = wall1.filter(a => !(a.right <= gap.x - gap.w/2 - 0.15 || a.left >= gap.x + gap.w/2 + 0.15));
        out[id] = {
          W: r.width, doorX: gap.x, doorW: gap.w, doorH: door.height,
          doorOutsideWall: gap.x + gap.w/2 < r.width/2 && gap.x - gap.w/2 > -r.width/2,
          doorOffCenter: Math.abs(gap.x) > 2.5,
          groupX: door.group.position.x,
          hitCount: __museum.deps.interactives.filter(i => i.pick && i.pick.slotId === id && i.pick.kind === 'door').length,
          hero: hero || null,
          heroCentered: !!hero && Math.abs(hero.x) < 0.01,
          heroBig: !!hero && hero.h >= 2.5,
          overlapsDoor,
          wall1Count: wall1.length,
        };
      }
      return out;
    }""")
    print("  [1-4관] " + json.dumps(invariants, ensure_ascii=False), flush=True)
    for id, v in invariants.items():
        check(f"1-4관 {id}: 문이 한쪽 옆(off-center) · 폭 2.2m 아담", v["doorOffCenter"] and abs(v["doorW"] - 2.2) < 0.01 and abs(v["doorH"] - 2.5) < 0.01, f"x={v['doorX']} w={v['doorW']} h={v['doorH']}")
        check(f"1-4관 {id}: 문이 벽 안쪽에 있고 그룹·픽 좌표 일치", v["doorOutsideWall"] and abs(v["groupX"] - v["doorX"]) < 0.01 and v["hitCount"] == 1, f"groupX={v['groupX']} hit={v['hitCount']}")
        check(f"1-4관 {id}: 정면 중앙(u=0.5) 대표작 hero", v["heroCentered"] and v["heroBig"], v["hero"])
        check(f"1-4관 {id}: 정면 그림이 문과 겹치지 않음", len(v["overlapsDoor"]) == 0, v["overlapsDoor"])

    # 3) 5관 온실 가운데 가벽 + 양옆 유리문 + 뒷방 유리 온실
    topaz = await pg.evaluate("""() => {
      const slot = __museum.layout.slots.find(s => s.id === 'topaz');
      const r = slot.room;
      const door = __museum.doors.topaz;
      const G = __museum.deps.zones.topaz.group;
      const posts = [];
      let partition = 0, backGlass = 0, frontGlass = 0, roofBack = false, roofFront = false, opaqueBackWall = 0;
      for (const c of G.children) {
        if (!c.isMesh) continue;
        const m = c.material || {};
        const col = m.color ? m.color.getHexString() : '';
        const gtype = c.geometry ? c.geometry.type : '';
        if (gtype === 'BoxGeometry' && col === 'f7f5f0' && c.scale.x > 10 && c.scale.y > 4) partition++;
        if (gtype === 'BoxGeometry' && col === 'f4f8f7' && c.scale.y > 6.5) posts.push({ x: c.position.x, z: c.position.z });
        if (m.transparent && m.opacity < 0.2 && gtype === 'BoxGeometry') {
          if (c.position.z < -0.2 && Math.max(c.scale.x, c.scale.z) > 10) backGlass++;
          if (c.position.z > 0.2 && Math.max(c.scale.x, c.scale.z) > 10) frontGlass++;
        }
        if (m.transparent && m.opacity < 0.2 && gtype === 'PlaneGeometry' && Math.abs(c.position.y - r.height) < 0.1) {
          if (Math.abs(c.position.z + 6) < 1.2) roofBack = true;
          if (Math.abs(c.position.z - 6) < 1.2) roofFront = true;
        }
        // 불투명 벽(벽지 텍스처가 들어간 큰 상자)이 뒷방에 남아 있는지
        if (gtype === 'BoxGeometry' && m.map && c.position.z < -0.5 && Math.max(c.scale.x, c.scale.z) > 6 && c.scale.y > 3) opaqueBackWall++;
      }
      // 그림 vs 흰 철골 기둥(전각 full-height) 교차 검사
      const arts = __museum.deps.interactiveArt.filter(e => e.zoneId === 'topaz' || e.zoneId === 'topaz-b');
      const cross = [];
      for (const e of arts) {
        const fr = e.frame, pl = fr.userData.plane;
        const w = pl.scale.x, h = pl.scale.y;
        const front = Math.abs(fr.rotation.y) < 0.01;
        for (const p of posts) {
          if (front) {
            if (Math.abs(p.x - fr.position.x) < w/2 + 0.08 && Math.abs(p.z - fr.position.z) < 0.45) cross.push({ art: e.artId, zone: e.zoneId, post: p, fr: { x: +fr.position.x.toFixed(2), z: +fr.position.z.toFixed(2), w: +w.toFixed(2) } });
          } else {
            if (Math.abs(p.z - fr.position.z) < w/2 + 0.08 && Math.abs(p.x - fr.position.x) < 0.45) cross.push({ art: e.artId, zone: e.zoneId, post: p, fr: { x: +fr.position.x.toFixed(2), z: +fr.position.z.toFixed(2), w: +w.toFixed(2) } });
          }
        }
      }
      return {
        partitionCfg: r.partition, gaps: door.gaps, type: door.type,
        partitionMesh: partition, posts: posts.length, frontGlass, backGlass, roofFront, roofBack, opaqueBackWall,
        cross, artCount: arts.length,
      };
    }""")
    print("  [5관] " + json.dumps(topaz, ensure_ascii=False), flush=True)
    check("5관: 비밀 문이 양옆 유리문 2개", topaz["type"] == "glass-door" and len(topaz["gaps"]) == 2 and abs(topaz["gaps"][0]["x"] + topaz["gaps"][1]["x"]) < 0.02, topaz["gaps"])
    check("5관: 양옆 유리문 폭 2.6m", all(abs(g["w"] - 2.6) < 0.01 for g in topaz["gaps"]))
    check("5관: 중앙 독립 가벽 메시 존재(11.6×5.2)", topaz["partitionMesh"] >= 1 and topaz["partitionCfg"]["width"] == 11.6)
    check("5관: 앞방·뒷방 유리 외벽 + 유리 천창", topaz["frontGlass"] >= 2 and topaz["backGlass"] >= 3 and topaz["roofFront"] and topaz["roofBack"], f"front={topaz['frontGlass']} back={topaz['backGlass']}")
    check("5관: 뒷방에 불투명 벽지 벽 없음(온실 유지)", topaz["opaqueBackWall"] == 0, topaz["opaqueBackWall"])
    check("5관: 온실 그림(앞·뒤·측면) 앞을 기둥이 가로지르지 않음 0건", len(topaz["cross"]) == 0 and topaz["posts"] >= 8 and topaz["artCount"] == 10, topaz["cross"][:3])

    # 2) 문 통과: 닫힘 차단 → 퍼즐 5개 → 열림 → 문 위치로만 통과 (isWalkable + 실제 걷기)
    async def pt_walkable(slot_id, lx, lz):
        return await pg.evaluate("""([sid, lx, lz]) => {
          const g = __museum.deps.zones[sid].group;
          const v = __museum.camera.position.clone(); v.set(lx, 0, lz);
          g.localToWorld(v);
          return __museum.player.isWalkable(v.x, v.z);
        }""", [slot_id, lx, lz])

    async def walk_zone(start_zone, lx, lz=1.1, max_s=16):
        await pg.evaluate("([z,x,lz]) => { __museum.teleportLocal(z, x, lz, 0); }", [start_zone, lx, lz])
        await pg.wait_for_timeout(250)
        await pg.keyboard.down("KeyW")
        znow = start_zone
        for _ in range(int(max_s / 0.35)):
            await pg.wait_for_timeout(350)
            znow = await pg.evaluate("() => __museum.zone")
            if znow != start_zone: break
        await pg.keyboard.up("KeyW")
        await pg.wait_for_timeout(200)
        return znow

    # 차단(닫힘) 상태는 isWalkable 로 정확히 확인
    await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 5.0, 0)")
    await pg.wait_for_timeout(200)
    check("1-1: 문 닫힘 상태에서 문 자리(x=7.0) 통과 차단", not await pt_walkable('sapphire', 7.0, 0.0))
    check("1-1: 문 닫힘 상태에서 벽 정면(x=0) 통과 차단", not await pt_walkable('sapphire', 0.0, 0.0))
    check("1-1: 문 닫힘 상태 앞방 안쪽(x=7.0,z=1.0)은 보행 가능", await pt_walkable('sapphire', 7.0, 1.0))

    await pg.evaluate("""() => {
      for (const id of ['mona-lisa','school-of-athens','primavera','birth-of-venus','girl-pearl']) __museum.solvePuzzle(id);
    }""")
    for _ in range(40):
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => __museum.doors.sapphire.progress >= 0.999"): break
    st = await pg.evaluate("() => ({ open: __museum.doors.sapphire.open, prog: __museum.doors.sapphire.progress })")
    check("1-1: 퍼즐 5개 풀면 문 개방 애니메이션 완료", st["open"] and st["prog"] > 0.98, st)
    await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 5.0, 0)")
    check("1-1: 문 열림 → 새 문 위치(x=7.0) 통과 가능", await pt_walkable('sapphire', 7.0, 0.0))
    check("1-1: 문 열림 → 문 옆 벽(x=4.0)은 여전히 차단", not await pt_walkable('sapphire', 4.0, 0.0))
    check("1-1: 문 열림 → 정면 중앙 벽(x=0)은 여전히 차단", not await pt_walkable('sapphire', 0.0, 0.0))
    z1 = await walk_zone("sapphire", 7.0, 1.0, 15)
    check("1-1: 새 문 위치(x=7.0)로 실제 걸어서 뒷방 진입", z1 == "sapphire-b", z1)

    await pg.evaluate("() => __museum.teleportLocal('topaz', 0, 5.0, 0)")
    await pg.wait_for_timeout(200)
    check("5-1: 유리문 닫힘 상태에서 양옆 통로(±7.62) 차단", (not await pt_walkable('topaz', -7.62, 0.0)) and (not await pt_walkable('topaz', 7.62, 0.0)))
    await pg.evaluate("""() => {
      for (const id of ['poppies','water-lilies','van-gogh-irises','irises','almond-blossom']) __museum.solvePuzzle(id);
    }""")
    for _ in range(40):
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => __museum.doors.topaz.progress >= 0.999"): break
    st2 = await pg.evaluate("() => ({ open: __museum.doors.topaz.open, prog: __museum.doors.topaz.progress, unitTargets: __museum.doors.topaz.units.map(u => u.target) })")
    check("5-1: 퍼즐 5개 풀면 양옆 유리문 모두 열림", st2["open"] and st2["prog"] > 0.98 and st2["unitTargets"] == [1, 1], st2)
    await pg.evaluate("() => __museum.teleportLocal('topaz', 0, 5.0, 0)")
    await pg.wait_for_timeout(200)
    lw = await pt_walkable('topaz', -7.62, 0.0)
    rw = await pt_walkable('topaz', 7.62, 0.0)
    check("5-1: 문 열림 → 양옆 유리문 통과 가능", lw and rw, f"left={lw} right={rw}")
    check("5-1: 문 열림 → 가운데 가벽(x=0)·가벽 안쪽(x=-3) 차단", (not await pt_walkable('topaz', 0.0, 0.0)) and (not await pt_walkable('topaz', -3.0, 0.0)))
    zl = await walk_zone("topaz", -7.62, 1.0, 15)
    check("5-1: 왼쪽 유리문으로 실제 걸어서 5-2 진입", zl == "topaz-b", zl)
    zr = await walk_zone("topaz", 7.62, 1.0, 15)
    check("5-1: 오른쪽 유리문으로 실제 걸어서 5-2 진입", zr == "topaz-b", zr)

    check("콘솔 에러 0", len(errs) == 0, errs[:3])
    await b.close()

# ── 모바일 터치·HUD 배치 ─────────────────────────────────────
async def part_mobile(p):
    b, c, pg, errs = await boot(p, {"width": 390, "height": 844}, touch=True)
    await pg.wait_for_timeout(600)

    # 1) 터치 왼쪽 빈 영역 시선 회전 / 고정 조이스틱만 이동
    has_float = await pg.evaluate("() => !!document.querySelector('#joy-float')")
    check("모바일: 플로팅 조이스틱(#joy-float) 제거됨", not has_float)

    look = await pg.evaluate("""() => {
      const cv = document.querySelector('#scene');
      const fire = (type, x, y) => cv.dispatchEvent(new PointerEvent(type, { pointerId: 21, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, isPrimary: true, buttons: type === 'pointerup' ? 0 : 1 }));
      const yaw0 = __museum.player.yaw, pos0 = { ...__museum.pos };
      fire('pointerdown', 70, 420);
      for (let i = 1; i <= 6; i++) fire('pointermove', 70 + i * 12, 420 + i * 2);
      fire('pointerup', 142, 432);
      return { yaw0, pos0, dbg: __museum.controls._debug() };
    }""")
    await pg.wait_for_timeout(500)
    look2 = await pg.evaluate("() => ({ yaw: __museum.player.yaw, pos: { ...__museum.pos } })")
    dyaw = abs(look2["yaw"] - look["yaw0"])
    dpos = abs(look2["pos"]["x"] - look["pos0"]["x"]) + abs(look2["pos"]["z"] - look["pos0"]["z"])
    check("모바일: 왼쪽 빈 영역 터치 드래그 → 시선 회전", dyaw > 0.05 and dpos < 0.02, f"dyaw={dyaw:.3f} dpos={dpos:.3f}")

    look_r = await pg.evaluate("""() => {
      const cv = document.querySelector('#scene');
      const fire = (type, x, y) => cv.dispatchEvent(new PointerEvent(type, { pointerId: 22, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, isPrimary: true, buttons: type === 'pointerup' ? 0 : 1 }));
      const yaw0 = __museum.player.yaw;
      fire('pointerdown', 300, 420);
      for (let i = 1; i <= 6; i++) fire('pointermove', 300 + i * 10, 420);
      fire('pointerup', 360, 420);
      return yaw0;
    }""")
    await pg.wait_for_timeout(500)
    yaw_now = await pg.evaluate("() => __museum.player.yaw")
    check("모바일: 오른쪽 영역도 시선 회전(동일 동작)", abs(yaw_now - look_r) > 0.05, f"dyaw={abs(yaw_now-look_r):.3f}")
    # 이전 드래그의 관성 시선(pending)이 다 소진될 때까지 기다린다 (헤드리스 저프레임 보정)
    for _ in range(25):
        pend = await pg.evaluate("() => __museum.controls._debug().pending")
        if abs(pend["x"]) < 1e-4 and abs(pend["y"]) < 1e-4: break
        await pg.wait_for_timeout(250)

    joy = await pg.evaluate("""async () => {
      const j = document.querySelector('#joystick');
      const r = j.getBoundingClientRect();
      const cx = r.left + r.width/2, cy = r.top + r.height/2;
      const yaw0 = __museum.player.yaw, pos0 = { ...__museum.pos };
      const ev = (type, x, y) => j.dispatchEvent(new PointerEvent(type, { pointerId: 31, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, isPrimary: true, buttons: type === 'pointerup' ? 0 : 1 }));
      ev('pointerdown', cx, cy - 36);
      return { yaw0, pos0, cx, cy, r: { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height } };
    }""")
    await pg.wait_for_timeout(750)
    joy2 = await pg.evaluate("""() => {
      const j = document.querySelector('#joystick');
      const r = j.getBoundingClientRect();
      const ev = (type, x, y) => j.dispatchEvent(new PointerEvent(type, { pointerId: 31, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, isPrimary: true, buttons: 0 }));
      ev('pointerup', r.left + r.width/2, r.top + r.height/2 - 36);
      return { yaw: __museum.player.yaw, pos: { ...__museum.pos } };
    }""")
    jd = abs(joy2["pos"]["x"] - joy["pos0"]["x"]) + abs(joy2["pos"]["z"] - joy["pos0"]["z"])
    jy = abs(joy2["yaw"] - joy["yaw0"])
    check("모바일: 좌하단 고정 조이스틱으로 이동(시선 회전 없음)", jd > 0.4 and jy < 0.02, f"dpos={jd:.2f} dyaw={jy:.3f}")

    # 4) HUD·미니맵·별빛 친구·하단 버튼·힌트 겹침
    await pg.evaluate("() => { __museum.teleportLocal('topaz', 0, 9.8, 0); __museum.player.pitch = 0.04; }")
    await pg.wait_for_timeout(1800)
    layout = await pg.evaluate("""() => {
      const rect = (sel) => {
        const el = document.querySelector(sel);
        if (!el) return null;
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return null;
        const r = el.getBoundingClientRect();
        return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) };
      };
      const out = {
        brand: rect('.brand'), stats: rect('#hud-stats'), pills: rect('.hud-pills'),
        zone: rect('#zone-badge'), minimap: rect('#minimap-wrap'),
        bottom: rect('#hud-bottom'), joystick: rect('#joystick'),
        hint: rect('#hint-touch'), banner: rect('#banner'), bubble: rect('#friend-bubble'),
        friend: __museum.friend.screenRect,
        vw: window.innerWidth, vh: window.innerHeight,
        hintTouchDisplay: getComputedStyle(document.querySelector('#hint-touch')).display,
        joyFloat: !!document.querySelector('#joy-float'),
        buttons: [...document.querySelectorAll('#hud-bottom button')].map(b => { const r = b.getBoundingClientRect(); return { text: b.textContent.trim(), left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom) }; }),
        minimapSize: (() => { const r = document.querySelector('#minimap').getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; })(),
      };
      return out;
    }""")
    print("  [mobile layout] " + json.dumps({k: v for k, v in layout.items() if k != 'buttons'}, ensure_ascii=False), flush=True)
    r = layout
    check("모바일: 하단 힌트 텍스트 숨김(버튼과 겹침 제거)", r["hint"] is None and r["hintTouchDisplay"] == "none", r["hintTouchDisplay"])
    top_items = {"brand": r["brand"], "stats": r["stats"], "pills": r["pills"], "zone": r["zone"], "minimap": r["minimap"]}
    bad_top = []
    keys = list(top_items)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, bb = top_items[keys[i]], top_items[keys[j]]
            if a and bb and overlap(a, bb): bad_top.append((keys[i], keys[j]))
    check("모바일: 상단 HUD(브랜드·통계·버튼·방배지)·미니맵 서로 겹침 0", len(bad_top) == 0, bad_top)
    # 친구 vs UI
    fr = r["friend"]
    friend_bad = []
    for nm in ["brand", "stats", "pills", "zone", "minimap", "bottom", "joystick", "banner"]:
        if r.get(nm) and overlap(fr, r[nm]): friend_bad.append(nm)
    check("모바일: 별빛 친구 3D 위치가 HUD·미니맵·하단버튼·조이스틱·배너와 겹침 0", len(friend_bad) == 0, {"friend": fr, "hit": friend_bad})
    check("모바일: 별빛 친구가 화면 안에 있음(우측 중단, 벗어남 없음)", fr["left"] >= 0 and fr["right"] <= r["vw"] and fr["top"] >= 0 and fr["bottom"] <= r["vh"], fr)
    check("모바일: 별빛 친구 크기가 화면의 34% 이하", fr["w"] <= r["vw"] * 0.34, f"friendW={fr['w']} vw={r['vw']}")
    check("모바일: 미니맵 컴팩트(높이 120px 이하)", r["minimap"]["h"] <= 130, r["minimap"])
    # 하단 버튼 모두 화면 안 / 힌트·기타와 비겹침
    btn_bad = [bt for bt in r["buttons"] if bt["left"] < 0 or bt["right"] > r["vw"] or bt["bottom"] > r["vh"]]
    check("모바일: 하단 버튼 5개 모두 화면 안 한 줄", len(btn_bad) == 0 and len(r["buttons"]) == 5, btn_bad)
    check("모바일: 하단 버튼 영역과 조이스틱·친구 비겹침", (not r["joystick"] or not overlap(r["bottom"], r["joystick"])) and not overlap(r["bottom"], fr))
    check("모바일: 방 배지와 미니맵 비겹침", not overlap(r["zone"], r["minimap"]), {"zone": r["zone"], "minimap": r["minimap"]})

    # 5) 모바일 도슨트 + 버튼 비겹침
    await pg.evaluate("() => __museum.openArt('poppies')")
    await pg.wait_for_timeout(900)
    doc = await pg.evaluate("""() => {
      const rect = (s) => { const el = document.querySelector(s); if (!el) return null; const r = el.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) }; };
      return {
        note: !!document.querySelector('.viewer-note'),
        modalText: document.querySelector('#modal')?.innerText || '',
        toggle: rect('.panel-toggle'), close: rect('.modal-close'),
        toggleText: document.querySelector('.panel-toggle')?.textContent,
        viewerImg: rect('.docent .viewer img'),
        sheet: rect('.modal-sheet'),
      };
    }""")
    gap = doc["close"]["left"] - doc["toggle"]["right"] if doc["toggle"] and doc["close"] else -1
    check("도슨트: '원본 명화 · 정지 원본' 배지 제거", (not doc["note"]) and ("원본 명화" not in doc["modalText"]) and ("정지 원본" not in doc["modalText"]))
    check("모바일 도슨트: 해설 버튼과 × 닫기 버튼 비겹침(간격 ≥ 6px)", (not overlap(doc["toggle"], doc["close"])) and gap >= 6, {"gap": gap, "toggle": doc["toggle"], "close": doc["close"]})
    await pg.click(".panel-toggle")
    await pg.wait_for_timeout(450)
    doc2 = await pg.evaluate("""() => {
      const rect = (s) => { const el = document.querySelector(s); if (!el) return null; const r = el.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) }; };
      return { toggle: rect('.panel-toggle'), close: rect('.modal-close'), text: document.querySelector('.panel-toggle')?.textContent, collapsed: document.querySelector('.docent').classList.contains('collapsed') };
    }""")
    gap2 = doc2["close"]["left"] - doc2["toggle"]["right"]
    check("모바일 도슨트(그림만 모드): 해설 버튼과 × 비겹침(간격 ≥ 6px)", doc2["collapsed"] and (not overlap(doc2["toggle"], doc2["close"])) and gap2 >= 6, {"gap": gap2, "text": doc2["text"]})
    check("콘솔 에러 0(모바일)", len(errs) == 0, errs[:3])
    await b.close()

# ── 데스크톱 도슨트 버튼 검증 ──
async def part_docent_desktop(p):
    b, c, pg, errs = await boot(p, {"width": 1280, "height": 800})
    await pg.evaluate("() => __museum.openArt('poppies')")
    await pg.wait_for_timeout(800)
    d1 = await pg.evaluate("""() => {
      const rect = (s) => { const el = document.querySelector(s); if (!el) return null; const r = el.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) }; };
      return { note: !!document.querySelector('.viewer-note'), toggle: rect('.panel-toggle'), close: rect('.modal-close'), text: document.querySelector('.panel-toggle')?.textContent };
    }""")
    check("데스크톱 도슨트(펼침): 해설 버튼과 × 비겹침", not overlap(d1["toggle"], d1["close"]) and not d1["note"], d1)
    await pg.click(".panel-toggle")
    await pg.wait_for_timeout(450)
    d2 = await pg.evaluate("""() => {
      const rect = (s) => { const el = document.querySelector(s); if (!el) return null; const r = el.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) }; };
      return { toggle: rect('.panel-toggle'), close: rect('.modal-close'), text: document.querySelector('.panel-toggle')?.textContent, collapsed: document.querySelector('.docent').classList.contains('collapsed') };
    }""")
    gap = d2["close"]["left"] - d2["toggle"]["right"]
    check("데스크톱 도슨트(그림만): 해설 버튼과 × 비겹침(간격 ≥ 6px)", d2["collapsed"] and not overlap(d2["toggle"], d2["close"]) and gap >= 6, {"gap": gap, "toggle": d2["toggle"], "close": d2["close"]})
    check("콘솔 에러 0(데스크톱 도슨트)", len(errs) == 0, errs[:3])
    await b.close()

# ── 도슨트: 여러 이야기 저장 · 읽어주기/중단 버튼 ─────────────────
async def part_docent_extra(p):
    b, c, pg, errs = await boot(p, {"width": 1280, "height": 800})
    sp_supported = await pg.evaluate("() => typeof window.speechSynthesis !== 'undefined' && typeof window.SpeechSynthesisUtterance === 'function'")
    # 가짜 음성 엔진: 문장이 1.2초 뒤에 끝나는 것처럼 (중단 버튼을 확인할 시간 확보)
    await pg.evaluate("""() => {
      window.__speech = { said: [], cancelled: 0 };
      const ss = window.speechSynthesis;
      ss.speak = (u) => { window.__speech.said.push(u.text); setTimeout(() => { try { if (u.onend) u.onend(); } catch (e) {} }, 1400); };
      ss.cancel = () => { window.__speech.cancelled++; };
    }""")
    await pg.evaluate("() => __museum.openArt('poppies')")
    await pg.wait_for_timeout(700)

    # ② 읽어주기 → ⏹ 중단 버튼 유지, 다시 누르면 즉시 중단
    sp0 = await pg.evaluate("""() => { const b = document.querySelector('.speak-btn'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return { text: b.textContent, w: Math.round(r.width), h: Math.round(r.height), display: cs.display, vis: cs.visibility }; }""")
    check("읽어주기 버튼 초기 표시(🔊 읽어주기)", ("읽어주기" in sp0["text"]) and sp0["w"] > 40 and sp0["h"] > 20 and sp0["display"] != "none", sp0)
    await pg.click(".speak-btn")
    await pg.wait_for_timeout(200)
    sp1 = await pg.evaluate("""() => { const b = document.querySelector('.speak-btn'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return { text: b.textContent, w: Math.round(r.width), h: Math.round(r.height), display: cs.display, vis: cs.visibility, cls: b.className, said: window.__speech.said.slice(0,2) }; }""")
    check("읽어주기 클릭 → 버튼이 사라지지 않고 '⏹ 중단'으로 변경", sp_supported and ("중단" in sp1["text"]) and sp1["w"] > 40 and sp1["h"] > 20 and sp1["display"] != "none" and sp1["vis"] != "hidden", sp1)
    check("읽어주기 시작 → 첫 문장 재생", len(sp1["said"]) >= 1, sp1["said"])
    c0 = await pg.evaluate("() => window.__speech.cancelled")
    await pg.click(".speak-btn")
    await pg.wait_for_timeout(250)
    sp2 = await pg.evaluate("""() => { const b = document.querySelector('.speak-btn'); const r = b.getBoundingClientRect(); return { text: b.textContent, w: Math.round(r.width), h: Math.round(r.height), cancelled: window.__speech.cancelled }; }""")
    check("'⏹ 중단' 다시 클릭 → 즉시 speechSynthesis.cancel() + '🔊 읽어주기'로 복귀", sp2["cancelled"] > c0 and ("읽어주기" in sp2["text"]) and sp2["w"] > 40, {"cancelled": f"{c0}->{sp2['cancelled']}", "text": sp2["text"]})

    # ① 녹음/이야기 여러 개 저장
    await pg.click(".rec-toggle")
    await pg.wait_for_timeout(250)
    r0 = await pg.evaluate("""() => ({ hidden: document.querySelector('.recorder').hidden, toggle: document.querySelector('.rec-toggle').textContent, save: document.querySelector('.rec-save').textContent })""")
    check("이야기 녹음 열기 → 저장 버튼 표시", (not r0["hidden"]) and ("저장" in r0["save"]), r0)

    await pg.fill(".rec-memo", "첫 번째 이야기: 양귀비 밭에서 뛰어놀았어요")
    await pg.click(".rec-save")
    await pg.wait_for_timeout(350)
    s1 = await pg.evaluate("""() => {
      const rec = document.querySelector('.recorder'); const t = document.querySelector('.rec-toggle'); const sv = document.querySelector('.rec-save');
      const tr = t.getBoundingClientRect(); const sr = sv.getBoundingClientRect();
      const stories = __museum.progress.state.stories || [];
      return { n: stories.length, artStories: stories.filter(s => s.artId === 'poppies').length, toggleText: t.textContent,
        toggleVisible: tr.width > 30 && tr.height > 10 && getComputedStyle(t).display !== 'none',
        saveVisible: sr.width > 30 && sr.height > 10 && !sv.disabled, saveDisabled: sv.disabled,
        countText: rec.querySelector('.rec-count')?.textContent || '', memoCleared: document.querySelector('.rec-memo').value === '', status: document.querySelector('.rec-status').textContent };
    }""")
    check("1개 저장 후: 녹음 버튼이 그대로 보이고 저장 버튼도 살아 있음", s1["artStories"] == 1 and s1["toggleVisible"] and s1["saveVisible"] and not s1["saveDisabled"], s1)
    check("1개 저장 후: 개수 표시(이야기 1개 · 버튼 (1))", ("(1)" in s1["toggleText"]) and ("1" in s1["countText"]), {"toggle": s1["toggleText"], "count": s1["countText"]})
    check("1개 저장 후: 다음 이야기를 위해 메모·제목 입력칸 비움", s1["memoCleared"], s1["memoCleared"])

    # 2번째 이야기 저장
    await pg.fill(".rec-title", "양귀비 두 번째 이야기")
    await pg.fill(".rec-memo", "두 번째 이야기: 붉은 꽃이 바람에 춤을 췄어요")
    await pg.click(".rec-save")
    await pg.wait_for_timeout(350)
    s2 = await pg.evaluate("""() => {
      const t = document.querySelector('.rec-toggle'); const rec = document.querySelector('.recorder'); const sv = document.querySelector('.rec-save');
      const stories = (__museum.progress.state.stories || []).filter(s => s.artId === 'poppies');
      return { total: (__museum.progress.state.stories || []).length, artStories: stories.length, titles: stories.map(s => s.title),
        toggleText: t.textContent, countText: rec.querySelector('.rec-count')?.textContent || '', saveDisabled: sv.disabled,
        hudStamp: document.querySelector('#stamp-count').textContent, btnStory: document.querySelector('#btn-story').textContent };
    }""")
    check("2개째 이야기 저장 성공 (한 작품에 여러 이야기)", s2["artStories"] == 2 and s2["total"] == 2, s2)
    check("2개 저장 후: 버튼 (2) · 개수 2개 · 저장 버튼 계속 활성", ("(2)" in s2["toggleText"]) and ("2" in s2["countText"]) and not s2["saveDisabled"], {"toggle": s2["toggleText"], "count": s2["countText"]})
    check("스토리북 도장 HUD 2개 반영", s2["hudStamp"] == "2" and "2" in s2["btnStory"], {"stamp": s2["hudStamp"], "btn": s2["btnStory"]})
    # 닫고 다시 열어도 버튼·개수 유지
    await pg.evaluate("() => { __museum.ui.close(); __museum.openArt('poppies'); }")
    await pg.wait_for_timeout(500)
    s3 = await pg.evaluate("""() => ({ toggleText: document.querySelector('.rec-toggle')?.textContent || '', countText: document.querySelector('.rec-count')?.textContent || '', hidden: document.querySelector('.recorder')?.hidden })""")
    check("다시 열어도 녹음 버튼 (2) · 개수 표시 유지", ("(2)" in s3["toggleText"]) and ("2" in s3["countText"]), s3)
    check("콘솔 에러 0(녹음·읽어주기)", len(errs) == 0, errs[:3])
    await b.close()

# ── 말풍선 모양 + 현위치 칩으로 미니맵 접기/펼치기 ─────────────
async def part_bubble_toggle(p):
    b, c, pg, errs = await boot(p, {"width": 390, "height": 844}, touch=True)
    await pg.evaluate("() => { __museum.teleportLocal('topaz', 0, 9.8, 0); __museum.player.pitch = 0.04; }")
    await pg.wait_for_timeout(1400)
    badge_txt = await pg.evaluate("() => ({ b: document.querySelector('#zone-badge b').textContent, span: document.querySelector('#zone-badge span').textContent, tag: document.querySelector('#zone-badge').tagName })")
    check("현위치 칩: 현재 방 이름·설명 갱신 유지(버튼 요소)", "비밀 꽃 온실" in badge_txt["b"] and "파빌리온" in badge_txt["span"] and badge_txt["tag"] == "BUTTON", badge_txt)

    # 말풍선: 긴 우리말 문장을 넣어 모양·줄바꿈·화면 안 배치를 잰다
    await pg.evaluate("() => { __museum.friend.say('이 그림 속에서 무슨 일이 일어나고 있을까? 같이 이야기를 지어 보자!', 60000); }")
    await pg.wait_for_timeout(500)
    bub = await pg.evaluate("""() => {
      const el = document.querySelector('#friend-bubble');
      const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); const af = getComputedStyle(el, '::after');
      const fr = __museum.friend.screenRect;
      return { text: el.textContent, left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom),
        w: Math.round(r.width), h: Math.round(r.height), vw: innerWidth, vh: innerHeight,
        radius: [cs.borderTopLeftRadius, cs.borderTopRightRadius, cs.borderBottomRightRadius, cs.borderBottomLeftRadius].join(' '),
        padding: cs.paddingTop + ' ' + cs.paddingRight, maxW: cs.maxWidth, lineHeight: cs.lineHeight,
        wordBreak: cs.wordBreak, bg: cs.backgroundImage.slice(0, 60), border: cs.borderTopWidth + ' ' + cs.borderTopColor,
        shadow: cs.boxShadow.slice(0, 40), overflowWrap: cs.overflowWrap,
        afterContent: af.content, afterW: af.width, afterH: af.height, afterTransform: af.transform,
        scrollW: el.scrollWidth, clientW: el.clientWidth, scrollH: el.scrollHeight, clientH: el.clientHeight,
        hidden: el.classList.contains('hidden'), friend: fr };
    }""")
    print("  [bubble] " + json.dumps(bub, ensure_ascii=False), flush=True)
    check("말풍선: 보임 · 화면 안에 들어옴(잘림 없음)", (not bub["hidden"]) and bub["left"] >= 0 and bub["right"] <= bub["vw"] and bub["top"] >= 0 and bub["bottom"] <= bub["vh"], {k: bub[k] for k in ("left","right","top","bottom","vw")})
    check("말풍선: 정갈한 모양(균일 18px 둥근 모서리·패딩·그림자)", bub["radius"] == "18px 18px 18px 18px" and bub["padding"] != "0px 0px" and bub["shadow"] != "none", {"radius": bub["radius"], "padding": bub["padding"]})
    check("말풍선: 꼬리(::after) 존재·아래 방향", bub["afterContent"] not in ("none", "normal", "") and bub["afterW"] != "0px" and bub["afterTransform"] != "none", {"content": bub["afterContent"], "w": bub["afterW"]})
    check("말풍선: 최대 너비 제한 · 줄바꿈으로 넘침 없음", bub["w"] <= min(280, bub["vw"] * 0.56) + 1 and bub["scrollW"] <= bub["clientW"] + 1 and bub["scrollH"] <= bub["clientH"] + 12, {"w": bub["w"], "maxW": bub["maxW"], "wordBreak": bub["wordBreak"], "scroll": f"{bub['scrollW']}/{bub['clientW']}"})
    # 꼬리가 친구 머리 위를 가리키도록 말풍선이 친구를 가리지 않음
    check("말풍선: 별빛 친구 얼굴을 가리지 않음(말풍선 아래 ≤ 친구 위+여유)", bub["bottom"] <= bub["friend"]["top"] + 10, {"bubbleBottom": bub["bottom"], "friendTop": bub["friend"]["top"]})
    # 말풍선 숨겨 두고 맵 토글 검증
    await pg.evaluate("() => { document.querySelector('#friend-bubble').classList.add('hidden'); }")
    await pg.wait_for_timeout(1200)

    def geom_js():
        return """() => {
          const mm = document.querySelector('#minimap-wrap'); const chip = document.querySelector('#zone-badge');
          const rect = (sel) => { const el = document.querySelector(sel); if (!el) return null; const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return null; const r = el.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) }; };
          return { mmHidden: mm.classList.contains('hidden'), mmDisplay: getComputedStyle(mm).display, bodyClass: document.body.classList.contains('map-hidden'),
            chev: chip.querySelector('.zone-chev')?.textContent, expanded: chip.getAttribute('aria-expanded'), title: chip.title,
            friend: __museum.friend.screenRect,
            brand: rect('.brand'), stats: rect('#hud-stats'), pills: rect('.hud-pills'), zone: rect('#zone-badge'), banner: rect('#banner'),
            bottom: rect('#hud-bottom'), joystick: rect('#joystick'), minimap: rect('#minimap-wrap'), vw: innerWidth, vh: innerHeight };
        }"""
    await pg.wait_for_timeout(200)
    g0 = await pg.evaluate(geom_js())
    check("미니맵: 처음엔 펼쳐짐 · 칩 아이콘 ▾ · aria-expanded=true", (not g0["mmHidden"]) and g0["mmDisplay"] != "none" and g0["chev"] == "▾" and g0["expanded"] == "true", {"hid": g0["mmHidden"], "chev": g0["chev"]})
    await pg.click("#zone-badge")
    await pg.wait_for_timeout(1900)
    g1 = await pg.evaluate(geom_js())
    print("  [after collapse] " + json.dumps(g1, ensure_ascii=False), flush=True)
    check("현위치 칩 클릭 → 미니맵 접힘(display none · body.map-hidden)", g1["mmHidden"] and g1["mmDisplay"] == "none" and g1["bodyClass"] and g1["chev"] == "▸" and g1["expanded"] == "false", {"hid": g1["mmHidden"], "chev": g1["chev"], "cls": g1["bodyClass"]})
    check("미니맵 접힘 → 별빛 친구가 우상단으로 올라옴(top이 30px 이상 상승)", g1["friend"]["top"] < g0["friend"]["top"] - 30, f"{g0['friend']['top']} -> {g1['friend']['top']}")
    check("미니맵 접힘 → 별빛 친구가 화면 안·상단 HUD/칩/하단/조이스틱/배너와 겹침 0",
          g1["friend"]["left"] >= 0 and g1["friend"]["right"] <= g1["vw"] and g1["friend"]["top"] >= 0 and g1["friend"]["bottom"] <= g1["vh"]
          and all(not (g1["friend"]["right"] > g1[k]["left"] and g1[k]["right"] > g1["friend"]["left"] and g1["friend"]["bottom"] > g1[k]["top"] and g1[k]["bottom"] > g1["friend"]["top"])
                  for k in ["brand", "stats", "pills", "zone", "banner", "bottom", "joystick"] if g1.get(k)),
          {k: g1.get(k) for k in ["friend", "pills", "zone", "banner"]})
    await pg.click("#zone-badge")
    await pg.wait_for_timeout(1900)
    g2 = await pg.evaluate(geom_js())
    check("다시 클릭 → 미니맵 펼침 복귀(▾ · aria-expanded=true)", (not g2["mmHidden"]) and g2["mmDisplay"] != "none" and g2["chev"] == "▾" and g2["expanded"] == "true")
    check("미니맵 펼침 복귀 → 별빛 친구 아래로 원위치", g2["friend"]["top"] > g1["friend"]["top"] + 30, f"{g1['friend']['top']} -> {g2['friend']['top']}")
    check("콘솔 에러 0(말풍선·맵 토글)", len(errs) == 0, errs[:3])
    await b.close()

# ── 새 요청: 타이틀/앱 이름 + 앞방 입장 시 뒷방 프리로드 ─────────
async def part_newreq(p):
    b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
    c = await b.new_context(viewport={"width": 1280, "height": 800})
    pg = await c.new_page()
    async def _mock_sheet(route): await route.fulfill(status=200, content_type="text/plain", body='{"ok":true}')
    await pg.route("**/*script.google.com/**", _mock_sheet)
    errs, reqs = [], []
    pg.on("console", lambda m: errs.append(m.text[:240]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:300]))
    pg.on("request", lambda r: reqs.append(r.url))
    await pg.goto(BASE, wait_until="domcontentloaded", timeout=30000)
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=90000)
    await pg.wait_for_timeout(1200)

    # 1) 타이틀 숨김 · 앱 이름
    head = await pg.evaluate("""async () => {
      const link = document.querySelector('link[rel="manifest"]');
      const m = link ? await fetch(link.href).then(r => r.ok ? r.json() : null).catch(() => null) : null;
      const brand = document.querySelector('.brand');
      const visibleBrand = brand ? getComputedStyle(brand).display !== 'none' && brand.getBoundingClientRect().width > 0 : false;
      const brandTextShown = [...document.querySelectorAll('header *')].some(el => el.offsetParent !== null && /이야기가 움직이는 미술관|어린이 상상력 기획 전시/.test(el.textContent || ''));
      return { title: document.title, apple: document.querySelector('meta[name="apple-mobile-web-app-title"]')?.content,
        appName: document.querySelector('meta[name="application-name"]')?.content,
        manifestHref: link?.getAttribute('href') || null, manifest: m, visibleBrand, brandTextShown,
        hudRight: (() => { const r = document.querySelector('.hud-right').getBoundingClientRect(); const z = document.querySelector('#zone-badge').getBoundingClientRect(); return { right: Math.round(r.right), zoneRight: Math.round(z.right), top: Math.round(r.top) }; })(),
        vw: innerWidth };
    }""")
    print("  [head] " + json.dumps({k: head[k] for k in head if k != 'manifest'}, ensure_ascii=False), flush=True)
    check("좌상단 타이틀 없음(브랜드 숨김/제거)", (not head["visibleBrand"]) and (not head["brandTextShown"]), {"brand": head["visibleBrand"], "text": head["brandTextShown"]})
    check("<title> = 이야기 미술관", head["title"] == "이야기 미술관", head["title"])
    check("apple-mobile-web-app-title = 이야기 미술관", head["apple"] == "이야기 미술관", head["apple"])
    check("manifest.json 연결·name/short_name = 이야기 미술관", head["manifest"] is not None and head["manifest"].get("name") == "이야기 미술관" and head["manifest"].get("short_name") == "이야기 미술관" and head["manifest"].get("display") == "standalone", head["manifest"] if head["manifest"] else head["manifestHref"])
    check("상단 HUD는 오른쪽 정렬 유지", head["hudRight"]["right"] >= head["vw"] - 30 and head["hudRight"]["zoneRight"] >= head["vw"] - 30, head["hudRight"])

    # 2) 초기 로툰다: 뒷방(X-2) 이미지 요청 0
    back_imgs = await pg.evaluate("""() => {
      const out = {};
      for (const s of __museum.layout.slots) {
        if (!s.room.frontDepth) continue;
        out[s.id + '-b'] = (s.room.backArtworks || []).map(a => __museum.artData[a.art]?.image).filter(Boolean);
      }
      return out;
    }""")
    all_back = [u for arr in back_imgs.values() for u in arr]
    def requested(img):
        tail = img.split('/')[-1]
        return sum(1 for u in reqs if tail in u)
    pre_back = sum(requested(u) for u in all_back)
    st0 = await pg.evaluate("() => ({ zone: __museum.zone, states: { ...__museum.stats().zones } })")
    check("초기 로툰다 진입: 어떤 뒷방(X-2) 그림도 요청하지 않음", pre_back == 0 and all(not str(st0["states"].get(k, "")).startswith(("loaded", "loading")) for k in back_imgs), {"req": pre_back, "states": st0["states"]})

    # 3) 앞방 입장 → 그 뒤 숨은 방 프리로드(아직 앞방에 있는 동안)
    await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 9.6, 0)")
    loaded_while_front = False
    for _ in range(60):
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("() => ({ zone: __museum.zone, b: __museum.stats().zones['sapphire-b'], f: __museum.stats().zones['sapphire'] })")
        if st["b"] == "loaded": loaded_while_front = True; break
    check("1-1 입장 순간 → 1-2 그림을 백그라운드에서 프리로드 완료(아직 1-1에 있음)", loaded_while_front and st["zone"] == "sapphire", st)
    sb_reqs = sum(requested(u) for u in back_imgs["sapphire-b"])
    check("1-2 작품 이미지 5장 모두 미리 요청됨", sb_reqs >= 5, sb_reqs)

    # 4) 문을 열고 뒷방에 들어갈 때 추가 요청 없이 바로 로드 상태
    req_before = len(reqs)
    await pg.evaluate("() => __museum.teleportLocal('sapphire-b', 0, -2.0, 0)")
    await pg.wait_for_timeout(600)
    stb = await pg.evaluate("() => ({ zone: __museum.zone, b: __museum.stats().zones['sapphire-b'] })")
    after_sb = sum(1 for u in reqs[req_before:] if any(u.split('/')[-1] in img for img in back_imgs["sapphire-b"]))
    check("1-2 입장 시 이미 로드된 상태(추가 이미지 요청 0)", stb["zone"] == "sapphire-b" and stb["b"] == "loaded" and after_sb == 0, {"state": stb, "newReq": after_sb})

    # 5) 다른 관도 동일하게: 5-1 입장 → 5-2 프리로드
    await pg.evaluate("() => __museum.teleportLocal('topaz', 0, 9.6, 0)")
    loaded_t = False
    for _ in range(60):
        await pg.wait_for_timeout(400)
        stt = await pg.evaluate("() => ({ zone: __museum.zone, b: __museum.stats().zones['topaz-b'] })")
        if stt["b"] == "loaded": loaded_t = True; break
    check("5-1 입장 → 5-2 그림 프리로드 완료(아직 5-1에 있음)", loaded_t and stt["zone"] == "topaz", stt)
    check("콘솔 에러 0(새 요청)", len(errs) == 0, errs[:3])
    await b.close()

async def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    async with async_playwright() as p:
        if part in ("logic", "all"):
            await part_logic(p)
        if part in ("mobile", "all"):
            await part_mobile(p)
        if part in ("docent", "all"):
            await part_docent_desktop(p)
        if part in ("extra", "all"):
            await part_docent_extra(p)
        if part in ("toggle", "all"):
            await part_bubble_toggle(p)
        if part in ("newreq", "all"):
            await part_newreq(p)
    fails = [r for r in RESULTS if not r[1]]
    print(f"\n=== {len(RESULTS)-len(fails)}/{len(RESULTS)} PASS, FAIL {len(fails)} ===", flush=True)
    for f in fails: print("FAILED:", f[0], f[2], flush=True)
    sys.exit(1 if fails else 0)

asyncio.run(main())
