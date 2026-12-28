import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

TESTS_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = TESTS_DIR.parent
COMPANION_ROOT = RESOURCE_DIR.parents[3]
DEFAULT_WEB_ROOT = COMPANION_ROOT.parent / "qa-practices-web"
import sys as _sys

sys_path = str(TESTS_DIR)
if sys_path not in _sys.path:
    _sys.path.insert(0, sys_path)
from evidence_output import CANONICAL as _CANONICAL
from evidence_output import compare_json_leaves, resolve_evidence_dir  # noqa: E402

# canonical evidence lives in evidence/; reproduction runs write to runs/<timestamp>/evidence
# unless --write-canonical explicitly requests the maintenance overwrite
WRITE_CANONICAL = "--write-canonical" in _sys.argv
COMPANION_EVIDENCE_DIR = resolve_evidence_dir(WRITE_CANONICAL)
COMPANION_VIDEO_OUTPUT = COMPANION_EVIDENCE_DIR / "retest-password-reset-seed-42.mp4"
COMPANION_KEYFRAMES_OUTPUT = COMPANION_EVIDENCE_DIR / "retest-password-reset-keyframes-seed-42.webp"
COMPANION_MANIFEST_OUTPUT = COMPANION_EVIDENCE_DIR / "retest-password-reset-seed-42.json"
BASE_URL = os.environ.get("QAP_BASE_URL", "https://qapractices.com")
PATH = "/playground/auth/password-reset/?seed=42"
VIEWPORT = {"width": 1024, "height": 1000}
CROP = {"x": 320, "y": 50, "width": 680, "height": 720}
TARGET_TOP = 80
FPS = 15
USERNAME = "reset_user"
INITIAL_PASSWORD = "qaplayground"
NEW_PASSWORD = "Newpass1!"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_web_root() -> Path | None:
    configured = os.environ.get("QAP_WEB_ROOT")
    if configured:
        root = Path(configured).expanduser().resolve()
        if not root.is_dir():
            raise SystemExit(f"QAP_WEB_ROOT does not exist: {root}")
        return root
    if DEFAULT_WEB_ROOT.is_dir():
        return DEFAULT_WEB_ROOT.resolve()
    return None


def web_output_paths(web_root: Path) -> tuple[Path, Path, Path]:
    image_dir = web_root / "src" / "assets" / "images" / "evidence" / "penetration-test-report-template"
    evidence_dir = web_root / "src" / "assets" / "evidence" / "penetration-test-report-template"
    return (
        image_dir / COMPANION_VIDEO_OUTPUT.name,
        image_dir / COMPANION_KEYFRAMES_OUTPUT.name,
        evidence_dir / COMPANION_MANIFEST_OUTPUT.name,
    )


def media_meta(path: Path) -> dict:
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_entries", "format=duration,size:stream=codec_name,width,height,avg_frame_rate,nb_frames",
        str(path),
    ], text=True))
    stream = data["streams"][0]
    meta = {
        "sizeBytes": int(data["format"]["size"]),
        "dimensions": f"{stream['width']}x{stream['height']}",
        "codec": stream["codec_name"],
        "sha256": sha256(path),
    }
    duration = data["format"].get("duration")
    if duration not in (None, "N/A"):
        meta["durationSeconds"] = round(float(duration), 2)
    if stream.get("avg_frame_rate") not in (None, "0/0"):
        meta["avgFrameRate"] = stream["avg_frame_rate"]
    if stream.get("nb_frames") not in (None, "N/A"):
        meta["frameCount"] = int(stream["nb_frames"])
    return meta


def capture_state(page) -> dict:
    return page.evaluate(
        """() => {
            const root = document.querySelector('#auth-reset-lab');
            const ack = document.querySelector('#auth-reset-request-ack');
            const firstMail = document.querySelector('[data-reset-mail]');
            const tokenError = document.querySelector('#auth-reset-token-error');
            const passwordError = document.querySelector('#auth-reset-password-error');
            const loginError = document.querySelector('#auth-reset-login-error');
            return {
                resetState: root?.getAttribute('data-reset-state'),
                sessionState: root?.getAttribute('data-session-state'),
                tokenResult: root?.getAttribute('data-token-result'),
                passwordVersion: root?.getAttribute('data-password-version'),
                tokenCount: root?.getAttribute('data-token-count'),
                mailCount: root?.getAttribute('data-mail-count'),
                requestResult: ack?.getAttribute('data-request-result') ?? null,
                firstMailToken: firstMail?.getAttribute('data-reset-mail') ?? null,
                firstMailStatus: firstMail?.getAttribute('data-row-token-status') ?? null,
                tokenErrorKind: tokenError?.getAttribute('data-error-kind') ?? null,
                passwordErrorKind: passwordError?.getAttribute('data-error-kind') ?? null,
                loginErrorKind: loginError?.getAttribute('data-error-kind') ?? null,
                passwordFormVisible: !!document.querySelector('#auth-reset-password-form'),
                completedVisible: !!document.querySelector('#auth-reset-completed'),
                sessionControlsVisible: !!document.querySelector('#auth-reset-sync'),
                resetQueryParam: new URL(window.location.href).searchParams.get('reset'),
            };
        }"""
    )


def wait_ready(page) -> None:
    expect(page.locator("#playground-scenario-host")).to_have_attribute("data-client-ready", "true", timeout=15_000)
    if page.locator("#cookie-accept").count() > 0:
        page.locator("#cookie-accept").click()
    expect(page.locator("#auth-reset-lab")).to_be_visible(timeout=10_000)
    page.locator("#auth-reset-lab").evaluate(
        """(el, targetTop) => {
            const absoluteTop = el.getBoundingClientRect().top + window.scrollY;
            window.scrollTo(0, Math.max(0, absoluteTop - targetTop));
        }""",
        TARGET_TOP,
    )
    page.wait_for_timeout(300)


def type_text(page, selector: str, text: str) -> None:
    page.locator(selector).click()
    page.locator(selector).press_sequentially(text, delay=24)


def request_token(page) -> None:
    type_text(page, "#auth-reset-request-username", USERNAME)
    page.click("#auth-reset-request-submit")


def open_newest_token(page) -> None:
    expect(page.locator("#auth-reset-link")).to_be_visible()
    page.click("#auth-reset-link")
    expect(page.locator("#auth-reset-lab")).to_have_attribute("data-token-result", "valid")
    expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "ready")


def submit_new_password(page, password: str) -> None:
    page.fill("#auth-reset-new-password", "")
    type_text(page, "#auth-reset-new-password", password)
    page.click("#auth-reset-password-submit")


def login(page, password: str) -> None:
    page.fill("#auth-reset-login-username", "")
    type_text(page, "#auth-reset-login-username", USERNAME)
    page.fill("#auth-reset-login-password", "")
    type_text(page, "#auth-reset-login-password", password)
    page.click("#auth-reset-login-submit")


def run_capture(work_dir: Path) -> dict:
    raw_dir = work_dir / "raw-video"
    shot_dir = work_dir / "screenshots"
    raw_dir.mkdir(parents=True, exist_ok=True)
    shot_dir.mkdir(parents=True, exist_ok=True)
    events = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        recording_start = time.perf_counter()
        context = browser.new_context(
            viewport=VIEWPORT,
            record_video_dir=str(raw_dir),
            record_video_size=VIEWPORT,
            locale="en-US",
        )
        page = context.new_page()
        video = page.video
        page.goto(BASE_URL + PATH, wait_until="commit", timeout=20_000)
        wait_ready(page)

        sequence_start = time.perf_counter()

        def event(action: str, shot_name: str) -> None:
            page.screenshot(path=str(shot_dir / f"{shot_name}.png"), full_page=False)
            events.append({
                "tMs": round((time.perf_counter() - sequence_start) * 1000),
                "action": action,
                "observed": capture_state(page),
                "captureFrame": f"{shot_name}.png",
            })

        def request_fresh_token() -> str:
            page.fill("#auth-reset-request-username", "")
            type_text(page, "#auth-reset-request-username", USERNAME)
            page.click("#auth-reset-request-submit")
            expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "pending")
            return page.locator("[data-reset-mail]").first.get_attribute("data-reset-mail")

        def click_token(token: str) -> None:
            page.locator(f'[data-token-value="{token}"]').click()

        page.wait_for_timeout(350)
        event("clean-seed-42-state", "01-clean-state")

        login(page, INITIAL_PASSWORD)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-session-state", "active")
        page.wait_for_timeout(500)
        event("existing-session-active", "02-session-active")

        first_token = request_fresh_token()
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-token-count", "1")
        page.wait_for_timeout(550)
        event("first-token-issued", "03-first-token-issued")

        click_token(first_token)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-token-result", "valid")
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "ready")
        page.wait_for_timeout(550)
        event("first-token-valid", "04-first-token-valid")

        submit_new_password(page, NEW_PASSWORD)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "completed")
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-password-version", "2")
        page.wait_for_timeout(650)
        event("reset-completed", "05-reset-completed")

        page.click("#auth-reset-sync")
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-session-state", "invalidated")
        page.wait_for_timeout(650)
        event("session-invalidated-on-next-sync", "06-session-invalidated")

        click_token(first_token)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-token-result", "consumed")
        page.wait_for_timeout(650)
        event("first-token-replay-consumed", "07-replay-consumed")

        second_token = request_fresh_token()
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-token-count", "2")
        page.wait_for_timeout(550)
        event("second-token-issued", "08-second-token-issued")

        page.evaluate(
            """(tokenValue) => {
                const key = 'qap-auth-password-reset-store';
                const store = JSON.parse(localStorage.getItem(key));
                store.tokens = store.tokens.map((token) => token.value === tokenValue
                    ? { ...token, issuedAt: token.issuedAt - 121000, expiresAt: Date.now() - 1000 }
                    : token);
                localStorage.setItem(key, JSON.stringify(store));
            }""",
            second_token,
        )
        click_token(second_token)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-token-result", "expired")
        page.wait_for_timeout(800)
        event("second-token-expired", "09-second-token-expired")

        trim_seconds = max(0.0, sequence_start - recording_start - 0.15)
        browser_version = browser.version
        context.close()
        raw_video = Path(video.path())
        browser.close()

    return {
        "events": events,
        "rawVideo": raw_video,
        "shotDir": shot_dir,
        "trimSeconds": round(trim_seconds, 2),
        "browserVersion": browser_version,
        "playwrightVersion": package_version("playwright"),
    }


def crop_filter() -> str:
    return f"crop={CROP['width']}:{CROP['height']}:{CROP['x']}:{CROP['y']}"


def compose_video(raw_video: Path, trim_seconds: float) -> None:
    font = "C\\:/Windows/Fonts/segoeui.ttf"
    filter_graph = (
        f"[0:v]fps={FPS},{crop_filter()},"
        f"pad={CROP['width']}:{CROP['height'] + 28}:0:28:color=0x0f172a,"
        f"drawtext=fontfile='{font}':text='Password-reset retest closure - seed 42':x=12:y=6:fontsize=16:fontcolor=white,"
        "format=yuv420p[v]"
    )
    subprocess.run([
        "ffmpeg", "-y",
        "-ss", str(trim_seconds), "-i", str(raw_video),
        "-filter_complex", filter_graph,
        "-map", "[v]",
        "-c:v", "libx264",
        "-profile:v", "baseline",
        "-level", "3.1",
        "-preset", "medium",
        "-crf", "28",
        "-movflags", "+faststart",
        str(COMPANION_VIDEO_OUTPUT),
    ], check=True)


def compose_keyframes(shot_dir: Path) -> None:
    selected = [
        ("02-session-active.png", "1 session active"),
        ("03-first-token-issued.png", "2 token issued"),
        ("05-reset-completed.png", "3 reset completed"),
        ("06-session-invalidated.png", "4 invalidated"),
        ("07-replay-consumed.png", "5 replay consumed"),
        ("09-second-token-expired.png", "6 expired token"),
    ]
    font = "C\\:/Windows/Fonts/segoeui.ttf"
    parts = []
    for index, (_, label) in enumerate(selected):
        parts.append(
            f"[{index}:v]{crop_filter()},scale=340:360,"
            f"pad=340:388:0:28:color=0x0f172a,"
            f"drawtext=fontfile='{font}':text='{label}':x=8:y=6:fontsize=14:fontcolor=white[f{index}]"
        )
    filter_graph = ";".join(parts) + ";[f0][f1][f2]hstack=inputs=3[top];[f3][f4][f5]hstack=inputs=3[bottom];[top][bottom]vstack=inputs=2[out]"
    command = ["ffmpeg", "-y"]
    for filename, _ in selected:
        command.extend(["-i", str(shot_dir / filename)])
    command.extend([
        "-filter_complex", filter_graph,
        "-map", "[out]",
        "-frames:v", "1",
        "-c:v", "libwebp",
        "-quality", "82",
        str(COMPANION_KEYFRAMES_OUTPUT),
    ])
    subprocess.run(command, check=True)


def write_manifest(capture: dict, web_root: Path | None) -> dict:
    video_meta = media_meta(COMPANION_VIDEO_OUTPUT)
    keyframes_meta = media_meta(COMPANION_KEYFRAMES_OUTPUT)
    raw_meta = media_meta(capture["rawVideo"])
    manifest = {
        "schemaVersion": 1,
        "artifactType": "browser-session-capture",
        "capturedAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "captureMethod": (
            f"Python Playwright {capture['playwrightVersion']} Chromium {capture['browserVersion']} "
            f"against {BASE_URL}; one browser page, {VIEWPORT['width']}x{VIEWPORT['height']} viewport; "
            "raw recording cropped, trimmed and encoded with ffmpeg"
        ),
        "sourceScript": "resources/templates/security-testing/penetration-test-report-template/tests/capture_retest_closure_evidence.py",
        "flow": "existing session, seeded reset token, reset completion, session invalidation, consumed-token replay and aged-token expiry",
        "seed": "42",
        "url": BASE_URL + PATH,
        "fixture": {
            "username": USERNAME,
            "initialPassword": INITIAL_PASSWORD,
            "newPassword": NEW_PASSWORD,
            "expectedFirstToken": "rst_bcaebf52bd",
            "expectedSecondToken": "rst_4e2afa0f4d",
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True, stderr=subprocess.STDOUT).splitlines()[0],
        },
        "captureEdits": {
            "trimStartSeconds": capture["trimSeconds"],
            "trimReason": "Initial navigation, hydration, cookie consent and exact scroll positioning were removed; every reset, validation, replay and login state transition remains.",
            "crop": f"{CROP['width']}x{CROP['height']} from x={CROP['x']}, y={CROP['y']} of the {VIEWPORT['width']}x{VIEWPORT['height']} recording",
            "fps": FPS,
            "encoding": "h264 baseline, yuv420p, crf 28, +faststart",
            "labels": "A fixed evidence label was added in a 28px header; no application action or observed state was edited.",
            "expiryShortcut": "The second token was aged inside localStorage by 121 seconds instead of waiting out the 120-second TTL; the validation path and resulting expired oracle are the real application behavior.",
        },
        "sequence": capture["events"],
        "artifacts": [
            {"path": "/assets/images/evidence/penetration-test-report-template/retest-password-reset-seed-42.mp4", "type": "video/mp4", **video_meta},
            {"path": "/assets/images/evidence/penetration-test-report-template/retest-password-reset-keyframes-seed-42.webp", "type": "image/webp", **keyframes_meta},
        ],
        "rawCaptureDigests": [raw_meta],
    }
    payload = json.dumps(manifest, indent=2) + "\n"
    if web_root is not None and WRITE_CANONICAL:
        web_video, web_keyframes, web_manifest = web_output_paths(web_root)
        web_video.parent.mkdir(parents=True, exist_ok=True)
        web_manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(COMPANION_VIDEO_OUTPUT, web_video)
        shutil.copy2(COMPANION_KEYFRAMES_OUTPUT, web_keyframes)
        web_manifest.write_text(payload, encoding="utf-8")
    COMPANION_MANIFEST_OUTPUT.write_text(payload, encoding="utf-8")
    if not WRITE_CANONICAL:
        print()
        print(f"reproduction written under {COMPANION_EVIDENCE_DIR.relative_to(RESOURCE_DIR)} — canonical evidence untouched")
        print("comparison vs canonical evidence:")
        for artifact in (COMPANION_VIDEO_OUTPUT, COMPANION_KEYFRAMES_OUTPUT, COMPANION_MANIFEST_OUTPUT):
            canonical_file = _CANONICAL / artifact.name
            if not canonical_file.exists():
                print(f"  {artifact.name}: no canonical counterpart")
            elif artifact.suffix == ".json":
                compare_json_leaves(artifact, canonical_file, artifact.name)
            else:
                print(f"  {artifact.name}: media artifact re-captured (bytes differ per capture by design; canonical sha in the manifest)")
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
    return manifest


def main() -> None:
    web_root = resolve_web_root()
    COMPANION_EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="password-reset-capture-") as temp:
        capture = run_capture(Path(temp))
        compose_video(capture["rawVideo"], capture["trimSeconds"])
        compose_keyframes(capture["shotDir"])
        manifest = write_manifest(capture, web_root)
    print(json.dumps({
        "video": str(COMPANION_VIDEO_OUTPUT),
        "keyframes": str(COMPANION_KEYFRAMES_OUTPUT),
        "manifest": str(COMPANION_MANIFEST_OUTPUT),
        "webSynced": web_root is not None,
        "webRoot": str(web_root) if web_root is not None else None,
        "durationSeconds": manifest["artifacts"][0].get("durationSeconds"),
        "sizeBytes": manifest["artifacts"][0]["sizeBytes"],
        "dimensions": manifest["artifacts"][0]["dimensions"],
        "events": len(manifest["sequence"]),
    }, indent=2))


if __name__ == "__main__":
    main()
