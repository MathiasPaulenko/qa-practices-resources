#!/usr/bin/env python3
"""Capture dated public evidence excerpts from vendor pages.

Requires the optional Playwright Python package and a Chromium install:
`pip install playwright` followed by `python -m playwright install chromium`.
The generated WebP files are verification snapshots, not a substitute for the
linked source pages. Re-run only when the scan is intentionally refreshed.
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "captures"
VIEWPORT = {"width": 1280, "height": 900}

TARGETS = [
    {
        "file": "tecnova-qa-performance-packages.webp",
        "url": "https://www.tecnova.cl/qa-factory/",
        "needle": "Prueba de Carga para",
        "crop": (60, 45, 1225, 690),
    },
    {
        "file": "innure-performance-audit-offer.webp",
        "url": "https://www.innure.es/rendimiento/",
        "needle": "Desde 5.000 €",
        "crop": (80, 60, 1185, 680),
        "mobile_file": "innure-performance-audit-offer-mobile.webp",
        "mobile_crop": (70, 0, 1120, 1240),
    },
    {
        "file": "innure-report-preview.webp",
        "url": "https://www.innure.es/rendimiento/",
        "needle": "TIEMPO DE RESPUESTA P90",
        "crop": (190, 165, 1035, 625),
    },
    {
        "file": "bairesqa-grafana-before-after.webp",
        "url": "https://bairesqa.com/stress/",
        "needle": "Ejecución con 40 usuarios concurrentes",
        "crop": (650, 95, 1250, 900),
        "mobile_file": "bairesqa-grafana-before-after-mobile.webp",
        "mobile_composite_boxes": [
            (525, 415, 1120, 575),
            (525, 1145, 1120, 1305),
        ],
    },
    {
        "file": "mtp-capacity-baseline.webp",
        "url": "https://mtpinternational.mx/en/performance-testing/",
        "needle": "Deliverable in 5 business days",
        "crop": (110, 98, 1170, 560),
    },
    {
        "file": "sqs-iso-17025.webp",
        "url": "https://www.sqs.es/pruebas-carga-rendimiento-q-load/",
        "needle": "Acreditación internacional ISO/IEC 17025",
        "crop": (120, 320, 1165, 850),
    },
    {
        "file": "qawerk-reusable-scripts.webp",
        "url": "https://qawerk.es/proceso/pruebas-de-rendimiento/",
        "needle": "scripts de pruebas de rendimiento reutilizables",
        "crop": (55, 240, 1230, 535),
    },
    {
        "file": "oteroqa-scale-report-claim.webp",
        "url": "https://oteroqa.com/pruebas-de-rendimiento/",
        "needle": "Simulamos hasta 10.000 usuarios en paralelo",
        "crop": (390, 78, 1225, 475),
    },
]

DISMISS_PATTERNS = [
    r"^Rechazar$",
    r"^Reject$",
    r"^ACEPTAR$",
    r"^Aceptar$",
    r"^Accept All$",
    r"^Accept$",
]


def dismiss_cookies(page) -> None:
    for pattern in DISMISS_PATTERNS:
        button = page.get_by_role("button", name=re.compile(pattern, re.I)).first
        try:
            if button.count() and button.is_visible():
                button.click(timeout=1200)
                page.wait_for_timeout(400)
        except Exception:
            pass


def first_visible(page, needle: str):
    locator = page.get_by_text(needle, exact=False)
    for index in range(locator.count()):
        candidate = locator.nth(index)
        if candidate.is_visible():
            return candidate
    raise RuntimeError(f"no visible text found: {needle}")


def wait_for_rendered_fonts(page) -> None:
    try:
        page.evaluate("document.fonts.ready.then(() => true)")
    except Exception:
        pass


def capture_target(page, target: dict[str, object]) -> tuple[str, tuple[int, int]]:
    page.goto(str(target["url"]), wait_until="domcontentloaded", timeout=45000)
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass
    wait_for_rendered_fonts(page)
    page.wait_for_timeout(1200)
    dismiss_cookies(page)
    visible = first_visible(page, str(target["needle"]))
    visible.scroll_into_view_if_needed(timeout=10000)
    wait_for_rendered_fonts(page)
    page.wait_for_timeout(1200)
    dismiss_cookies(page)
    png = page.screenshot(full_page=False, type="png")
    image = Image.open(BytesIO(png)).convert("RGB")
    scale = image.width / VIEWPORT["width"]
    left, top, right, bottom = target["crop"]
    box = tuple(int(value * scale) for value in (left, top, right, bottom))
    cropped = image.crop(box)
    output = OUT / str(target["file"])
    cropped.save(output, "WEBP", quality=88, method=6)
    if "mobile_file" in target:
        if "mobile_crop" in target:
            mobile = cropped.crop(target["mobile_crop"])
        else:
            parts = [cropped.crop(box) for box in target["mobile_composite_boxes"]]
            width = max(part.width for part in parts)
            height = sum(part.height for part in parts) + 10 * (len(parts) - 1)
            mobile = Image.new("RGB", (width, height), (255, 255, 255))
            y = 0
            for part in parts:
                mobile.paste(part, (0, y))
                y += part.height + 10
        mobile.save(OUT / str(target["mobile_file"]), "WEBP", quality=88, method=6)
    return output.name, cropped.size


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=2)
        try:
            for target in TARGETS:
                name, size = capture_target(page, target)
                print(f"captured {name} {size[0]}x{size[1]}")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
