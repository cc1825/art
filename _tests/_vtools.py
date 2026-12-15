"""미술관 검증 공통 도구"""
import os

LP = ":".join([
    "/workspace/.libs/deps/usr/lib/x86_64-linux-gnu", "/workspace/.libs/deps/lib/x86_64-linux-gnu",
    "/workspace/.libs/root/usr/lib/x86_64-linux-gnu", "/workspace/.libs/root/lib/x86_64-linux-gnu",
    "/workspace/.cache/chromedeps/usr/lib/x86_64-linux-gnu", "/workspace/.cache/chromedeps/lib",
    "/workspace/.libs/nss/usr/lib/x86_64-linux-gnu", "/workspace/.libs/nspr/usr/lib/x86_64-linux-gnu",
])
BASE = os.environ.get("BASE", "http://127.0.0.1:8781/index.html")
SHOTS = os.environ.get("SHOTS", "/workspace/downloads")
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
errors = []


async def shot(page, path):
    for _ in range(5):
        try:
            await page.screenshot(path=path, timeout=60000)
            return True
        except Exception:
            await page.wait_for_timeout(1500)
    print("SHOT FAILED:", path)


async def wait_ready(page):
    await page.wait_for_function("() => document.querySelector('#loading')?.classList.contains('done')", timeout=90000)
    await page.wait_for_timeout(1200)


def hook(page, tag):
    page.on("console", lambda m: errors.append(f"[{tag} console.{m.type}] {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"[{tag} pageerror] {e}"))


async def walk_track(page, key, ms, step=250):
    ys = []
    await page.keyboard.down(key)
    waited = 0
    while waited < ms:
        await page.wait_for_timeout(step)
        waited += step
        ys.append(round(await page.evaluate("() => __museum.camera.position.y"), 3))
    await page.keyboard.up(key)
    return ys


async def docent_probe(page):
    return await page.evaluate("""() => {
        const img = document.querySelector('.docent .viewer img');
        const v = document.querySelector('.docent .viewer');
        const info = document.querySelector('.docent .info');
        const sheet = document.querySelector('.modal-sheet');
        if (!img || !v || !info || !sheet) return { missing: true };
        const b = img.getBoundingClientRect(), vb = v.getBoundingClientRect();
        const ib = info.getBoundingClientRect(), sb = sheet.getBoundingClientRect();
        const over = [...v.querySelectorAll('*')].filter((el) => el !== img && el.textContent.trim() && !el.classList.contains('no-image'))
            .map((el) => ({ cls: String(el.className), txt: el.textContent.trim().slice(0, 20) }));
        const overlap = !(ib.left >= b.right - 1 || ib.right <= b.left + 1);
        return {
            natural: img.naturalWidth, imgW: Math.round(b.width), imgH: Math.round(b.height),
            viewerW: Math.round(vb.width), viewerH: Math.round(vb.height),
            infoW: Math.round(ib.width), sheetW: Math.round(sb.width),
            imgShare: +(b.width / sb.width).toFixed(3),
            textOverImage: over, infoOverlapsImage: overlap,
            collapsed: document.querySelector('.docent').classList.contains('collapsed')
        };
    }""")
