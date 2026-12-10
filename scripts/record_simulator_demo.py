"""Record the offline simulator and export two MP4s and a GIF in demos/.

Install dependencies:
    python -m pip install --target demos/.deps playwright imageio-ffmpeg
    $env:PYTHONPATH = (Resolve-Path demos/.deps).Path
    python -m playwright install chromium

Run:
    python scripts/record_simulator_demo.py
    python scripts/record_simulator_demo.py --check
"""

import argparse
import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "demos"
sys.path.append(str(OUTPUT / ".deps"))

import imageio_ffmpeg
from playwright.sync_api import sync_playwright


FPS = 25
FRAME_MS = 1000 // FPS
FRAME_COUNT = 20 * FPS
FORMATS = {"landscape": (1280, 800), "vertical": (720, 960)}
KEYFRAMES = {0: "opening", 85: "loop", 105: "impact", 140: "evidence",
             318: "repair", 394: "reload", 428: "return", 460: "healthy"}

NGINX = ROOT / "simulators" / "nginx_502_troubleshooting.html"
MYSQL = ROOT / "simulators" / "mysql_mvcc_concurrency.html"
NGINX_ACTIONS = {
    2000: ('[data-preset="loop"]',),
    2200: ("#next",),
    4400: ("#next",),
    6600: ("#next",),
    8800: ("#next",),
    11000: ("#next",),
    12000: ('[data-preset="stale"]',),
    12160: ("#next",),
    13560: ("#next",),
    13960: ("#next",),
    14840: ("#next",),
    15440: ("#next",),
    16160: ("#next",),
}
MYSQL_ACTIONS = {
    2000: ("#two-links",),
    2200: ("#next",),
    4400: ("#next",),
    6600: ("#next", "#next", "#next", "#next", "#next"),
    8800: ("#next",),
    11000: ("#next",),
    12000: ("#mode-locks",),
    12240: ("#next",),
    12960: ("#next",),
    13680: ("#next",),
    14480: ("#next",),
    15480: ("#next",),
    16720: ("#next",),
}

CAPTURE_STYLE = """
* { scrollbar-width: none !important; }
*::-webkit-scrollbar { display: none !important; }
.demo-click { outline: 2px solid #b2853e !important; outline-offset: 2px; }
"""
NGINX_COMPACT = """
.mast { min-height: 36px; }
.hero h1 { margin-block: 2px; }
.controls, .stage { margin-bottom: 7px; }
.evidence { zoom: .93; }
"""
NGINX_LANDSCAPE = """
:root { font-size: 15px; }
.hero { padding-block: 8px 7px; }
.hero h1 { font-size: 35px; line-height: 1.12; }
.controls { padding: 6px; gap: 8px; }
.presets { gap: 5px; }
.preset { padding: 4px 6px; }
.preset strong { font-size: 12px; }
.preset small { font-size: 9px; }
.toolbar { gap: 4px; }
.toolbar button { padding: 3px 6px; }
.stage-header, .trace-footer { min-height: 31px; padding-block: 5px; }
.column { padding: 8px; }
.column-head { padding-bottom: 4px; margin-bottom: 5px; }
.terminal #output { min-height: 45px; }
.checks { gap: 3px; }
.checks li { padding: 2px 5px; line-height: 1.35; }
.conclusion { margin-top: 5px; padding: 4px 6px; }
.caption { margin-block: 5px 0; }
"""
NGINX_VERTICAL = """
:root { font-size: 15px; }
.layout { width: calc(100% - 36px); }
.hero { padding-block: 7px 6px; }
.hero h1 { font-size: 28px; line-height: 1.15; }
.controls { padding: 7px; }
.presets { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.preset { min-height: 39px; padding-block: 3px; }
.toolbar { margin-top: 6px; }
.stage-header, .trace-footer { padding: 5px 10px; min-height: 31px; }
.trace-footer { display: grid; grid-template-columns: auto 100px 1fr; gap: 9px; }
.trace-footer #trace-progress { width: 100%; }
.topology { min-width: 0; }
.topology .node-title { font-size: 21px; }
.topology .diagram-label, .topology .node-caption { font-size: 13px; }
.topology .badge-text, .topology .data-text { font-size: 13px; }
.topology .enamel-caption { font-size: 12px; }
.topology #packet text { font-size: 13px; }
.evidence { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.column { padding: 8px; }
.column-head { padding-bottom: 4px; margin-bottom: 5px; }
#checklist { grid-column: 1 / -1; }
.checks { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px; }
.checks li { padding: 3px 6px; line-height: 1.35; }
.conclusion { margin-top: 5px; padding: 4px 6px; }
.terminal #output { min-height: 44px; }
.caption { margin-block: 5px 0; }
"""
MYSQL_VERTICAL = """
.circuit { min-width: 0; }
.layout { width: calc(100% - 28px); }
.session .commands { max-height: 142px; }
"""

# MySQL uses Web Animations as well as JavaScript timers. Place its animations
# on the same capture clock so a slow screenshot cannot skip a scan or handoff.
MYSQL_ANIMATION_CLOCK = """
const nativeAnimate = Element.prototype.animate;
Element.prototype.animate = function (keyframes, timing) {
  const animation = nativeAnimate.call(this, keyframes, timing);
  const end = animation.effect.getComputedTiming().endTime;
  if (!Number.isFinite(end)) return animation;
  animation.pause();
  animation.currentTime = 0;
  let previous = performance.now();
  function tick(now) {
    if (animation.playState === 'idle' || animation.playState === 'finished') return;
    const position = animation.currentTime + (now - previous) * animation.playbackRate;
    previous = now;
    if (position >= end) {
      animation.finish();
      return;
    }
    animation.currentTime = position;
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return animation;
};
"""


def start_page(browser, simulator, width, height, vertical):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=2,
        color_scheme="light",
        reduced_motion="no-preference",
    )
    page = context.new_page()
    clock_start = datetime.now(timezone.utc)
    page.clock.install(time=clock_start)
    if simulator == MYSQL:
        page.add_init_script(MYSQL_ANIMATION_CLOCK)
    page.goto(simulator.as_uri() + "?theme=light", wait_until="load")
    style = CAPTURE_STYLE
    if simulator == NGINX:
        style += NGINX_COMPACT + (NGINX_VERTICAL if vertical else NGINX_LANDSCAPE)
    elif vertical:
        style += MYSQL_VERTICAL
    page.add_style_tag(content=style)
    page.evaluate("document.fonts.ready")
    page.clock.pause_at(clock_start + timedelta(minutes=1))
    set_speed(page, 3)
    return context, page


def set_speed(page, rate):
    page.locator("#speed").evaluate(
        """(select, rate) => {
            const value = String(rate);
            if (!select.querySelector(`option[value="${value}"]`))
                select.add(new Option(value + '×', value));
            select.value = value;
            select.dispatchEvent(new Event('change', {bubbles: true}));
        }""",
        rate,
    )


def click(page, selector):
    button = page.locator(selector)
    bounds = button.bounding_box(timeout=3000)
    if bounds is None or not button.is_enabled():
        raise RuntimeError(f"Storyboard control is unavailable: {selector}")
    x = bounds["x"] + bounds["width"] / 2
    y = bounds["y"] + bounds["height"] / 2
    page.mouse.click(x, y)
    button.evaluate(
        """element => {
            element.classList.add('demo-click');
            setTimeout(() => element.classList.remove('demo-click'), 220);
        }"""
    )


def advance_story(page, simulator, timestamp):
    actions = NGINX_ACTIONS if simulator == NGINX else MYSQL_ACTIONS
    if simulator == NGINX and timestamp == 12000:
        set_speed(page, 4.5)
    for selector in actions.get(timestamp, ()):
        if simulator == NGINX and page.evaluate("trace !== null"):
            raise RuntimeError(f"Previous trace was still running at {timestamp} ms")
        click(page, selector)

    if timestamp == 18000:
        if simulator == NGINX:
            expected = ("4 / 4 PASS", "200 OK")
            actual = tuple(page.locator(selector).text_content() for selector in ("#check-count", "#client-status"))
            if actual != expected or page.evaluate("trace !== null"):
                raise RuntimeError(f"Healthy end state not reached: {actual}")
        elif not page.evaluate("""document.querySelector('#step-status').dataset.tone === 'ok'
            && document.querySelector('#dependency').textContent === '当前无等待边'
            && document.querySelector('#progress').value === document.querySelector('#progress').max"""):
            raise RuntimeError("MySQL lock release did not reach the healthy end state")


def grab(session, image_format):
    options = {"format": image_format, "captureBeyondViewport": False}
    if image_format == "jpeg":
        options["quality"] = 97
    return base64.b64decode(session.send("Page.captureScreenshot", options)["data"])


def capture(browser, simulator, name, size, work, ffmpeg, check):
    width, height = size
    context, page = start_page(browser, simulator, width, height, name == "vertical")
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    session = context.new_cdp_session(page)
    keyframes = work / name
    keyframes.mkdir()
    video = work / f"simulator_demo_{name}.mp4"
    print(f"{name}: {width}x{height}, 2× capture", flush=True)
    try:
        if check:
            frames = set(KEYFRAMES) | {450} | {ms // FRAME_MS for ms in NGINX_ACTIONS | MYSQL_ACTIONS}
            previous = 0
            for frame in sorted(frames):
                if frame > previous:
                    page.clock.run_for((frame - previous) * FRAME_MS)
                advance_story(page, simulator, frame * FRAME_MS)
                if frame in KEYFRAMES:
                    (keyframes / f"{frame:03d}_{KEYFRAMES[frame]}.png").write_bytes(grab(session, "png"))
                previous = frame
        else:
            encode = [
                ffmpeg, "-hide_banner", "-loglevel", "error",
                "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "pipe:0",
                "-vf", f"scale={width}:{height}:flags=lanczos:in_range=pc:out_range=tv:"
                       "in_color_matrix=bt601:out_color_matrix=bt709,setsar=1,format=yuv420p,"
                       "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                "-color_range", "tv", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-movflags", "+faststart", str(video),
            ]
            with subprocess.Popen(encode, stdin=subprocess.PIPE) as encoder:
                try:
                    for frame in range(FRAME_COUNT):
                        timestamp = frame * FRAME_MS
                        if frame:
                            page.clock.run_for(FRAME_MS)
                        advance_story(page, simulator, timestamp)
                        if frame == 0 or 2000 <= timestamp <= 18000:
                            picture = grab(session, "jpeg")
                        encoder.stdin.write(picture)
                        if frame % (FPS * 5) == 0:
                            print(f"  {frame // FPS:02d}/20 s", flush=True)
                finally:
                    encoder.stdin.close()
                if encoder.wait() != 0:
                    raise RuntimeError(f"FFmpeg could not encode {video.name}")
        if page_errors:
            raise RuntimeError("Simulator JavaScript errors: " + "; ".join(page_errors))
        return video
    finally:
        context.close()


def export_gif(ffmpeg, source, destination):
    subprocess.run(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(source),
            "-filter_complex_threads", "1", "-filter_complex",
            "fps=10,scale=640:-2:flags=lanczos,split[a][b];"
            "[a]palettegen=max_colors=128:stats_mode=diff[p];"
            "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
            "-loop", "0", str(destination),
        ],
        check=True,
    )


def publish_artifact(source, destination):
    # A same-volume move out of TemporaryDirectory can preserve its private
    # Windows ACL. Stage the bytes beside the destination to inherit its ACL.
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".publish-", delete=False) as output:
        staged = Path(output.name)
    try:
        shutil.copyfile(source, staged)
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)


def launch_browser(playwright, executable):
    if executable is None and sys.platform == "win32":
        # Reuse a locally installed headless Chromium when available.
        import os
        cache = Path(os.environ["LOCALAPPDATA"]) / "ms-playwright"
        installed = sorted(cache.glob("chromium_headless_shell-*/chrome-*/chrome-headless-shell.exe"))
        if installed:
            executable = installed[-1]
    return playwright.chromium.launch(executable_path=executable, args=["--hide-scrollbars"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Save and verify storyboard keyframes before recording.")
    parser.add_argument("--chromium", type=Path, help="Use a specific Chromium executable.")
    args = parser.parse_args()
    simulator = NGINX if NGINX.is_file() else MYSQL
    if not simulator.is_file():
        parser.error("Neither requested simulator HTML file exists.")
    OUTPUT.mkdir(exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"Recording {simulator.name}", flush=True)
    with tempfile.TemporaryDirectory(prefix=".capture-", dir=OUTPUT) as directory:
        work = Path(directory)
        with sync_playwright() as playwright:
            browser = launch_browser(playwright, args.chromium)
            try:
                videos = [
                    capture(browser, simulator, name, size, work, ffmpeg, args.check)
                    for name, size in FORMATS.items()
                ]
            finally:
                browser.close()
        if args.check:
            for name in FORMATS:
                for image in (work / name).glob("*.png"):
                    publish_artifact(image, OUTPUT / f".{name}_{image.name}")
            return
        gif = work / "simulator_demo_preview.gif"
        export_gif(ffmpeg, videos[0], gif)
        for artifact in [*videos, gif]:
            destination = OUTPUT / artifact.name
            publish_artifact(artifact, destination)
            print(f"{destination} ({destination.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
