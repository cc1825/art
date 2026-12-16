"""living/{작품ID}.mp4 움직이는 그림 검증 (자체 완결)
- 임시로 ffmpeg 테스트 mp4(living/mona-lisa.mp4)와 manifest 를 만들고
- 벽면 액자만 VideoTexture 로 바뀌는지, 토글(ON→OFF→ON)이 되는지, 도슨트는 원본 정지 img 인지 확인한 뒤
- manifest 와 mp4 를 원래대로 되돌린다.
실행: python3 _tests/_verify_living.py   (http://127.0.0.1:8781 서버가 떠 있어야 함)
"""
import asyncio, os, sys, shutil, subprocess, json
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LP = "/workspace/work/_pwlibs/libs/usr/lib/x86_64-linux-gnu:/workspace/work/_pwlibs/libs/lib/x86_64-linux-gnu"
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f" · {detail}" if detail else ""), flush=True)

async def main():
    living = os.path.join(ROOT, "living")
    os.makedirs(living, exist_ok=True)
    mp4 = os.path.join(living, "mona-lisa.mp4")
    man = os.path.join(living, "manifest.json")
    bak = man + ".verify_bak"
    shutil.copyfile(man, bak)
    try:
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=12:duration=2",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4, "-loglevel", "error"], check=True)
        json.dump({"_note": "verify temp", "files": ["mona-lisa"]}, open(man, "w"))
        async with async_playwright() as p:
            b = await p.chromium.launch(args=ARGS, env={**os.environ, "LD_LIBRARY_PATH": LP})
            c = await b.new_context(viewport={"width": 1280, "height": 800})
            pg = await c.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
            await pg.goto(BASE, wait_until="domcontentloaded")
            await pg.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=120000)
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => __museum.teleportLocal('sapphire', 0, 6.5, 0)")
            for _ in range(60):
                await pg.wait_for_timeout(400)
                if await pg.evaluate("() => __museum.stats().zones.sapphire") == 'loaded': break
            for _ in range(40):
                await pg.wait_for_timeout(400)
                if await pg.evaluate("() => __museum.livingFx.stats().active > 0"): break
            on = await pg.evaluate("""() => {
              const f = __museum.deps.interactiveArt.find(e=>e.artId==='mona-lisa').frame;
              const it = __museum.livingFx.items.get('mona-lisa');
              return { stats: __museum.livingFx.stats(), mapIsVideo: !!(f.userData.planeMat.map && f.userData.planeMat.map.isVideoTexture),
                       active: !!f.userData.livingActive, video: it ? { ready: it.video.readyState, paused: it.video.paused } : null };
            }""")
            check("living mp4 있으면 벽면 액자가 VideoTexture 로 재생", on['mapIsVideo'] and on['active'] and on['stats']['active'] >= 1 and on['video'] and not on['video']['paused'], str(on))
            await pg.click("#btn-living"); await pg.wait_for_timeout(500)
            off = await pg.evaluate("""() => { const f = __museum.deps.interactiveArt.find(e=>e.artId==='mona-lisa').frame;
              return { stats: __museum.livingFx.stats(), mapIsVideo: !!(f.userData.planeMat.map && f.userData.planeMat.map.isVideoTexture), still: f.userData.planeMat.map === f.userData.__stillMap, btn: document.querySelector('#btn-living').textContent }; }""")
            check("움직이는 그림 OFF → 원본 정지로 복귀", (not off['mapIsVideo']) and off['still'] and off['stats']['active'] == 0 and 'OFF' in off['btn'], str(off))
            await pg.click("#btn-living"); await pg.wait_for_timeout(500)
            check("움직이는 그림 다시 ON", await pg.evaluate("() => __museum.livingFx.stats().active") >= 1)
            await pg.evaluate("() => __museum.openArt('mona-lisa')")
            await pg.wait_for_timeout(400)
            doc = await pg.evaluate("() => { const im = document.querySelector('.docent .viewer img'); return { src: im ? im.getAttribute('src') : null, videoInDocent: !!document.querySelector('.docent video') }; }")
            check("도슨트 패널은 항상 원본 정지 명화(img/023.jpg)", doc['src'] == 'img/023.jpg' and not doc['videoInDocent'], str(doc))
            check("콘솔 에러 0건", len(errs) == 0, "; ".join(errs[:3]))
            await c.close(); await b.close()
        print("RESULTS", sum(1 for _, ok, _ in results if ok), "/", len(results))
        return all(ok for _, ok, _ in results)
    finally:
        if os.path.exists(bak):
            shutil.move(bak, man)
        if os.path.exists(mp4):
            os.remove(mp4)

if __name__ == "__main__":
    ok = asyncio.run(main())
    sys.exit(0 if ok else 1)
