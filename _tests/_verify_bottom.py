"""미술관 하단 스탬프·젬 버튼 그래픽 개편 + 기존 3동작 검증
   실행: BASE=http://127.0.0.1:8781/index.html python3 _tests/_verify_bottom.py
        BASE=https://cc1825.github.io/museum/index.html python3 _tests/_verify_bottom.py
"""
import asyncio, os, json, sys
from playwright.async_api import async_playwright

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
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
SHOTS = os.environ.get("SHOTS", "/workspace/downloads")
TAG = os.environ.get("TAG", "local")
results = []

def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)

async def shot(pg, name, clip=None):
    path = f"{SHOTS}/{name}"
    for i in range(4):
        try:
            await pg.wait_for_timeout(500)
            await pg.screenshot(path=path, clip=clip, timeout=50000)
            return path
        except Exception as e:
            print("  retry shot", name, str(e)[:60], flush=True)
            await pg.wait_for_timeout(1200)
    return None

async def new_page(p, w, h, touch=False):
    b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
    c = await b.new_context(viewport={"width": w, "height": h}, is_mobile=touch, has_touch=touch, device_scale_factor=2 if touch else 1)
    pg = await c.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(f"[{m.type}] {m.text[:200]}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"[pageerror] {str(e)[:240]}"))
    await pg.goto(BASE, wait_until="domcontentloaded")
    await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=150000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { if (__museum.friend) __museum.friend.setEnabled(false); }")
    await pg.wait_for_timeout(250)
    return b, pg, errs

BAR_JS = """() => {
  const r = (el) => { const b = el.getBoundingClientRect(); return { x:Math.round(b.x), y:Math.round(b.y), w:Math.round(b.width), h:Math.round(b.height), r:Math.round(b.right), b:Math.round(b.bottom) }; };
  const st = document.querySelector('#btn-story'), wi = document.querySelector('#btn-wish');
  const btns = [...document.querySelectorAll('#hud-bottom > button')];
  return {
    vw: innerWidth, vh: innerHeight,
    story: r(st), wish: r(wi), bar: r(document.querySelector('#hud-bottom')),
    storyArt: Math.round(st.querySelector('.hc-art').getBoundingClientRect().width),
    wishArt: Math.round(wi.querySelector('.hc-art').getBoundingClientRect().width),
    storyLabel: st.querySelector('.hc-label').textContent, wishLabel: wi.querySelector('.hc-label').textContent,
    storyCount: st.querySelector('.hc-count').textContent, wishCount: wi.querySelector('.hc-count').textContent,
    stampPaths: st.querySelectorAll('.sb-stamp').length,
    gemPolys: wi.querySelectorAll('.hc-art path').length,
    overflow: document.querySelector('#hud-bottom').getBoundingClientRect().right > innerWidth + 0.5,
    btnsIn: btns.map(el => { const b = el.getBoundingClientRect(); return b.left >= -0.5 && b.right <= innerWidth + 0.5 && b.bottom <= innerHeight + 0.5; }),
    // 이웃 버튼끼리 겹침 없음
    noOverlap: btns.every((el, i) => i === 0 || btns[i-1].getBoundingClientRect().right <= el.getBoundingClientRect().left + 0.5),
  };
}"""

FIND_PIXEL_JS = """([kind, artId, step]) => {
  const w = innerWidth, h = innerHeight;
  for (let y = 70; y < h - 90; y += step) for (let x = 40; x < w - 40; x += step) {
    const p = __museum.pick(x, y);
    if (p && p.kind === kind && (!artId || p.artId === artId)) return { x, y, dist: p.dist };
  }
  return null;
}"""

AIM_FOUNTAIN_JS = """() => {
  const cam = __museum.camera, V = cam.position.constructor;
  const fx = __museum.fountain.group; fx.updateMatrixWorld(true);
  const wp = new V(); fx.getWorldPosition(wp);
  const P = __museum.player;
  const dx = P.pos.x - wp.x, dz = P.pos.z - wp.z, d = Math.hypot(dx, dz) || 1;
  P.pos.x = wp.x + dx / d * 4.6; P.pos.z = wp.z + dz / d * 4.6;
  P.faceTo(wp.x, wp.z); P.pitch = -0.12; P.mode = 'free'; P.route = null; P.bob = 0; P.applyCamera();
  return { zone: P.zoneId(), fx: [wp.x, wp.y, wp.z], pos: [P.pos.x, P.pos.z] };
}"""

async def part_bottom(p, name, w, h, touch, shot_full=True):
    b, pg, errs = await new_page(p, w, h, touch)
    info = await pg.evaluate(BAR_JS)
    min_art = 44 if w > 768 else (30 if w <= 430 else 36)
    check(f"{name}: 하단 스탬프·젬 버튼 크기(아트 {info['storyArt']}px/{info['wishArt']}px)", info['storyArt'] >= min_art and info['wishArt'] >= min_art, f"storyArt={info['storyArt']} wishArt={info['wishArt']}")
    check(f"{name}: 두 버튼 라벨·배지 표시", info['storyLabel'] == '이야기 스탬프북' and info['wishLabel'] == '소원보석 수집북' and info['storyCount'].isdigit() and info['wishCount'].isdigit(), f"{info['storyLabel']}/{info['storyCount']} {info['wishLabel']}/{info['wishCount']}")
    check(f"{name}: SVG 그래픽 요소(도장 {info['stampPaths']}·보석 패스 {info['gemPolys']})", info['stampPaths'] == 4 and info['gemPolys'] >= 15, f"stamps={info['stampPaths']} gemPaths={info['gemPolys']}")
    check(f"{name}: 하단 버튼 화면 안·겹침 없음", not info['overflow'] and all(info['btnsIn']) and info['noOverlap'], f"bar right={info['bar']['r']} vw={info['vw']}")
    clip = {"x": max(0, info['bar']['x'] - 8), "y": max(0, info['bar']['y'] - 12), "width": min(w, info['bar']['w'] + 16), "height": info['bar']['h'] + 24}
    await shot(pg, f"museum_{TAG}_{name}_hud.png", clip)
    if shot_full:
        await shot(pg, f"museum_{TAG}_{name}_full.png")

    # 스탬프북 버튼 클릭 → 스탬프 다이어리 모달
    if touch: await pg.locator('#btn-story').tap()
    else: await pg.locator('#btn-story').click()
    await pg.wait_for_timeout(500)
    sb = await pg.evaluate("() => ({ open: !document.querySelector('#modal').classList.contains('hidden'), bk: !!document.querySelector('.storybook'), title: document.querySelector('.storybook h2')?.textContent || '' })")
    check(f"{name}: 이야기 스탬프북 버튼 → 스탬프북 모달", sb['open'] and sb['bk'] and '이야기 스탬프북' in sb['title'], json.dumps(sb, ensure_ascii=False))
    await pg.evaluate("() => __museum.ui.close()")
    await pg.wait_for_timeout(250)

    # 소원보석 수집북 버튼 클릭 → 정원으로 이동하지 않고 보석 수집북 모달이 열린다 (2026-12-19 개편)
    if touch: await pg.locator('#btn-wish').tap()
    else: await pg.locator('#btn-wish').click()
    await pg.wait_for_timeout(700)
    gw = await pg.evaluate("""() => ({ zone: __museum.zone,
        modal: !document.querySelector('#modal').classList.contains('hidden'),
        gembook: !!document.querySelector('.gembook'),
        title: document.querySelector('.gembook h2')?.textContent || '' })""")
    check(f"{name}: 소원보석 수집북 버튼 → 정원 미이동·보석 수집북 모달", gw['zone'] == 'rotunda' and gw['modal'] and gw['gembook'] and '소원보석 수집북' in gw['title'], json.dumps(gw, ensure_ascii=False))
    await pg.evaluate("() => __museum.ui.close()")
    await pg.wait_for_timeout(200)

    # 정원에서 분수대를 직접 클릭/탭 → 소원 분수대 팝업
    await pg.wait_for_timeout(1500)
    aim = await pg.evaluate(AIM_FOUNTAIN_JS)
    await pg.wait_for_timeout(700)
    px = await pg.evaluate(FIND_PIXEL_JS, ["fountain", None, 24 if w > 700 else 14])
    check(f"{name}: 정원 분수대가 레이캐스트로 잡힘", bool(px) and aim['zone'] == 'garden', f"{px} zone={aim['zone']}")
    if px:
        if touch: await pg.touchscreen.tap(px['x'], px['y'])
        else: await pg.mouse.click(px['x'], px['y'])
        await pg.wait_for_timeout(700)
        fm = await pg.evaluate("""() => ({ open: !document.querySelector('#modal').classList.contains('hidden'),
            fountain: !!document.querySelector('.fountain'), title: document.querySelector('.fountain h2')?.textContent || '' })""")
        check(f"{name}: 분수대 직접 클릭 → 소원 분수대 팝업", fm['open'] and fm['fountain'] and '소원 분수대' in fm['title'], json.dumps(fm, ensure_ascii=False))
        await shot(pg, f"museum_{TAG}_{name}_fountain.png")
        await pg.evaluate("() => __museum.ui.close()")
        await pg.wait_for_timeout(200)

    # 분수대 둘레 비둘기가 실제로 걷는지
    doves = await pg.evaluate("""() => ({ n: __museum.fountain.walkers.length,
        p0: __museum.fountain.walkers.map(w => [w.g.position.x, w.g.position.z]) })""")
    await pg.wait_for_timeout(900)
    doves2 = await pg.evaluate("() => __museum.fountain.walkers.map(w => [w.g.position.x, w.g.position.z])")
    moved = sum(1 for a, c in zip(doves['p0'], doves2) if ((a[0]-c[0])**2 + (a[1]-c[1])**2) ** 0.5 > 0.03)
    check(f"{name}: 분수대 주변 비둘기 걸어 다님", doves['n'] >= 5 and moved >= 4, f"walkers={doves['n']} moved={moved}")
    await pg.evaluate("""() => { const P = __museum.player; P.pitch = -0.05; P.applyCamera(); }""")
    await shot(pg, f"museum_{TAG}_{name}_garden_doves.png")
    check(f"{name}: 콘솔 에러 0", len(errs) == 0, str(errs[:2]))
    await b.close()
    return all(r[1] for r in results)

async def part_docent(p, name="desktop"):
    b, pg, errs = await new_page(p, 1280, 800, False)
    await pg.evaluate("() => { __museum.setMode('free'); __museum.teleportLocal('emerald', 0, 5.8, 0); }")
    await pg.wait_for_timeout(2500)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => __museum.lookAtArt('great-wave', 4.2)")
    await pg.wait_for_timeout(1200)
    px = await pg.evaluate(FIND_PIXEL_JS, ["art", "great-wave", 18])
    check(f"{name}: 벽에 걸린 《큰 파도》가 레이캐스트로 잡힘", bool(px), str(px))
    if px:
        await pg.mouse.click(px['x'], px['y'])
    await pg.wait_for_timeout(900)
    doc = await pg.evaluate("""() => {
      const m = document.querySelector('#modal'); const d = document.querySelector('.docent');
      const slot = document.querySelector('.story-slot'); const pz = document.querySelector('.puzzle-slot');
      const items = [...document.querySelectorAll('.story-pick .sp-item')].map(el => el.textContent.replace(/\\s+/g, ' ').trim().slice(0, 70));
      const rs = [...document.querySelectorAll('.story-pick input[type=radio]')].map(i => ({ v: i.value, checked: i.checked }));
      const below = slot && pz ? slot.getBoundingClientRect().top >= pz.getBoundingClientRect().top : false;
      return { open: !m.classList.contains('hidden'), docent: !!d, title: d?.querySelector('h2')?.textContent || '',
        pick: !!document.querySelector('.story-pick'), items, radios: rs, belowPuzzle: below };
    }""")
    check(f"{name}: 벽 그림 클릭 → 도슨트 열림", doc['open'] and doc['docent'] and '파도' in doc['title'], doc['title'])
    check(f"{name}: '이 작품에 저장한 이야기' 목록이 퍼즐 밑에 보임", doc['pick'] and doc['belowPuzzle'] and len(doc['items']) >= 2, json.dumps(doc['items'], ensure_ascii=False))
    check(f"{name}: 이야기 라디오 버튼(원래 그림 + 시트 이야기)", len(doc['radios']) >= 2 and any(r['v'] == 'sheet-great-wave' for r in doc['radios']), json.dumps(doc['radios'], ensure_ascii=False))
    await pg.evaluate("""() => { const sl = document.querySelector('.story-slot'); if (sl) sl.scrollIntoView({ block: 'center' }); }""")
    await pg.wait_for_timeout(400)
    await shot(pg, f"museum_{TAG}_{name}_docent_stories.png")

    # 라디오 선택 → 벽 액자에서 그 이야기의 움직이는 그림 재생
    await pg.evaluate("""() => { const i = [...document.querySelectorAll('.story-pick input[type=radio]')].find(x => x.value === 'sheet-great-wave'); if (i) i.click(); }""")
    await pg.wait_for_timeout(2800)
    liv = await pg.evaluate("""() => {
      const lf = __museum.livingFx;
      const items = [...lf.items.entries()].map(([k, v]) => ({ k, active: v.active, paused: v.video.paused, rs: v.video.readyState, src: v.src }));
      const fr = __museum.deps.interactiveArt.find(e => e.artId === 'great-wave');
      const ud = fr ? fr.frame.userData : {};
      return { sel: Object.fromEntries(lf.selected), items, activeKeys: items.filter(i => i.active).map(i => i.k),
        livingActive: !!ud.livingActive, livingStory: ud.livingStory || null,
        hasVideoMap: !!(ud.planeMat && ud.planeMat.map && ud.planeMat.map.isVideoTexture) };
    }""")
    ok_live = (liv['sel'].get('great-wave') == 'sheet-great-wave' and any(i['active'] and not i['paused'] for i in liv['items'])
               and liv['activeKeys'] == ['story:sheet-great-wave']
               and liv['livingActive'] and liv['hasVideoMap'] and 'great-wave' in str(liv['livingStory']))
    check(f"{name}: 라디오 선택한 이야기의 그림이 벽 액자에서 움직임", ok_live, json.dumps(liv, ensure_ascii=False)[:260])

    # 도슨트 닫고 벽면 화면 확인용
    await pg.evaluate("() => __museum.ui.close()")
    await pg.wait_for_timeout(1200)
    await shot(pg, f"museum_{TAG}_{name}_wall_living.png")

    # '원래 그림' 라디오 → 그 작품의 기본 그림(기본 움직이는 그림/정지 명화)으로 복귀
    await pg.evaluate("() => __museum.openArt('great-wave')")
    await pg.wait_for_timeout(700)
    await pg.evaluate("""() => { const i = [...document.querySelectorAll('.story-pick input[type=radio]')].find(x => x.value === ''); if (i) i.click(); }""")
    await pg.wait_for_timeout(1200)
    back = await pg.evaluate("""() => {
      const fr = __museum.deps.interactiveArt.find(e => e.artId === 'great-wave');
      const ud = fr ? fr.frame.userData : {};
      const lf = __museum.livingFx;
      const activeKeys = [...lf.items.entries()].filter(([k, v]) => v.active).map(([k]) => k);
      return { sel: lf.selected.get('great-wave') || null, activeKeys, livingActive: !!ud.livingActive,
        stillMap: !!(ud.__stillMap && ud.planeMat && ud.planeMat.map === ud.__stillMap) };
    }""")
    ok_back = back['sel'] is None and (back['activeKeys'] == ['art:great-wave'] or (not back['livingActive'] and back['stillMap']))
    check(f"{name}: '원래 그림' 선택 → 작품 기본 그림으로 복귀", ok_back, json.dumps(back))
    check(f"{name}: 도슨트 검증 콘솔 에러 0", len(errs) == 0, str(errs[:2]))
    await b.close()

async def main():
    async with async_playwright() as p:
        if os.environ.get("ONLY", "") != "docent":
            await part_bottom(p, "desktop", 1280, 800, False)
            await part_bottom(p, "tablet", 1024, 768, True, shot_full=False)
            await part_bottom(p, "mobile", 390, 844, True)
        if os.environ.get("ONLY", "") != "bottom":
            await part_docent(p, "desktop")
    ok = sum(1 for r in results if r[1]); tot = len(results)
    print(f"\nSUMMARY: {ok}/{tot}", flush=True)
    for n, o, d in results:
        if not o: print("  FAILED:", n, d, flush=True)
    sys.exit(0 if ok == tot else 1)

asyncio.run(main())
