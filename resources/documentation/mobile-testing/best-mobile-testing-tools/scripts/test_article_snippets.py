"""Guard against drift between article snippets and companion artifacts."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path


COMPANION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[5]
DEFAULT_ARTICLE_ROOT = REPO_ROOT.parent / "qa-practices-web" / "src" / "assets" / "content" / "documentation"
ARTICLE_ROOT = Path(os.environ.get("QAP_ARTICLE_ROOT", DEFAULT_ARTICLE_ROOT))


def normalized_bytes(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def companion_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if b"\r" in data:
        raise AssertionError(f"companion artifact is not LF-clean: {path}")
    return data


def fenced_block(article: bytes, language: str, marker: str) -> bytes:
    pattern = rf"```{re.escape(language)}\n(.*?)\n```"
    blocks = re.findall(pattern, article.decode("utf-8"), flags=re.DOTALL)
    matches = [block for block in blocks if marker in block]
    if len(matches) != 1:
        raise AssertionError(
            f"expected exactly one {language} block containing {marker!r}, got {len(matches)}"
        )
    return (matches[0] + "\n").encode("utf-8")


class ArticleSnippetTests(unittest.TestCase):
    def test_typescript_harness_is_verbatim_in_both_languages(self) -> None:
        if not ARTICLE_ROOT.exists():
            self.skipTest(f"article checkout not found at {ARTICLE_ROOT}")

        expected = companion_bytes(
            COMPANION_ROOT / "harness" / "appium" / "specs" / "native-demo.spec.ts"
        )
        for filename in ("best-mobile-testing-tools.md", "best-mobile-testing-tools.es.md"):
            with self.subTest(filename=filename):
                article = normalized_bytes(ARTICLE_ROOT / filename)
                actual = fenced_block(article, "typescript", "nativeDemo.incrementButton")
                self.assertEqual(expected, actual)

    def test_evidence_transcripts_are_verbatim_in_both_languages(self) -> None:
        if not ARTICLE_ROOT.exists():
            self.skipTest(f"article checkout not found at {ARTICLE_ROOT}")

        cases = (
            (
                COMPANION_ROOT / "data" / "frontrow-maestro-build-gate-excerpt.txt",
                "BUILD SUCCESSFUL in 14m 55s",
            ),
            (
                COMPANION_ROOT / "data" / "cost-model-light.txt",
                "Monthly mobile-test infrastructure estimate",
            ),
        )
        for filename in ("best-mobile-testing-tools.md", "best-mobile-testing-tools.es.md"):
            article = normalized_bytes(ARTICLE_ROOT / filename)
            for artifact, marker in cases:
                with self.subTest(filename=filename, artifact=artifact.name):
                    actual = fenced_block(article, "text", marker)
                    self.assertEqual(companion_bytes(artifact), actual)

    def test_build_gate_excerpt_is_verbatim_timestamp_strip(self) -> None:
        raw = companion_bytes(COMPANION_ROOT / "data" / "frontrow-maestro-build-gate-raw.txt").decode("utf-8")
        stripped = []
        for line in raw.splitlines():
            match = re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{7}Z (.*)", line)
            self.assertIsNotNone(match, msg=f"line does not carry a GitHub Actions timestamp: {line!r}")
            stripped.append(match.group(1))
        expected = "\n".join(stripped) + "\n"
        actual = companion_bytes(COMPANION_ROOT / "data" / "frontrow-maestro-build-gate-excerpt.txt").decode("utf-8")
        self.assertEqual(expected, actual)

    def test_typescript_harness_typechecks(self) -> None:
        harness = COMPANION_ROOT / "harness" / "appium"
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        if npm is None or not (harness / "node_modules").exists():
            self.skipTest("npm dependencies are not installed in harness/appium")

        result = subprocess.run(
            [npm, "run", "typecheck"],
            cwd=harness,
            text=True,
            capture_output=True,
            timeout=120,
            check=False,
        )
        self.assertEqual(
            0,
            result.returncode,
            msg=f"npm run typecheck failed\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
        )


if __name__ == "__main__":
    unittest.main()
