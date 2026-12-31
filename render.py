import os, subprocess, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
HTML = ROOT / "tes-render-hp.html"
FRAMES = ROOT / "frames"
OUT = ROOT / "hasil-render.mp4"
FPS = int(os.environ.get("RENDER_FPS", "30"))
WIDTH = int(os.environ.get("RENDER_WIDTH", "720"))
HEIGHT = int(os.environ.get("RENDER_HEIGHT", "1280"))

if not HTML.exists():
    raise SystemExit("File tes-render-hp.html tidak ditemukan di folder utama repository.")
FRAMES.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=[
        "--no-sandbox", "--enable-webgl", "--ignore-gpu-blocklist", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"
    ])
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
    page.on("pageerror", lambda exc: print(f"KESALAHAN JAVASCRIPT: {exc}"))
    page.goto(HTML.as_uri(), wait_until="load", timeout=120000)
    page.wait_for_function("window.siap === 1 && typeof window.tampil === 'function' && Number.isFinite(window.JUMLAH)", timeout=120000)
    total = page.evaluate("window.JUMLAH")
    if not isinstance(total, (int, float)) or total < 1:
        raise SystemExit(f"Jumlah frame tidak valid: {total}")
    total = int(total)
    print(f"Jumlah frame: {total}; FPS: {FPS}; output: {WIDTH}x{HEIGHT}")
    page.add_style_tag(content=f"html,body{{margin:0!important;padding:0!important;background:#000!important;overflow:hidden!important}} canvas#c{{display:block!important;width:{WIDTH}px!important;height:{HEIGHT}px!important;max-height:none!important;border-radius:0!important}} h2,p,button,#st,video,a,#e{{display:none!important}}")
    canvas = page.locator("canvas#c")
    for i in range(total):
        page.evaluate("(frame) => window.tampil(frame)", i)
        canvas.screenshot(path=str(FRAMES / f"frame-{i:06d}.png"), animations="disabled")
        if (i + 1) % 30 == 0 or i + 1 == total:
            print(f"Progress: {i+1}/{total} frame")
    browser.close()

subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(FRAMES / "frame-%06d.png"),
    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)
], check=True)
print(f"SELESAI: {OUT}")
