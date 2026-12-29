"""Runs a script inside an installed Chrome (headless) and returns what it reported.

Standard library only. A page is copied with a test script appended; Chrome loads
it from disk, runs the page's own script, then the test script, and dumps the DOM, where the test
script left its result as JSON in `<pre id="smoke-result">`.
"""

import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

TIMEOUT_SECONDS = 60
_MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
_COMMANDS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
_RESULT = re.compile(r'<pre id="smoke-result">(.*?)</pre>', re.DOTALL)

PREAMBLE = """
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const out = {};
const publish = () => {
  const pre = document.createElement('pre');
  pre.id = 'smoke-result';
  pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
};
"""


def find_chrome() -> str | None:
    """The Chrome or Chromium to use: `CHROME`, a known command, or the macOS application."""
    wanted = os.environ.get("CHROME")
    if wanted:
        return wanted
    for command in _COMMANDS:
        found = shutil.which(command)
        if found:
            return found
    return _MAC_CHROME if Path(_MAC_CHROME).is_file() else None


def needs_chrome(tests: type[unittest.TestCase]) -> type[unittest.TestCase]:
    """Skip browser tests on a machine without Chrome, but never under CI: there they fail."""
    if find_chrome() or os.environ.get("CI"):
        return tests
    return unittest.skip("no Chrome on this machine")(tests)


def run_page(
    chrome: str | None,
    page: Path,
    script: str,
    first_script: str = "",
    width: int = 1400,
    height: int = 800,
) -> dict:
    """Load a page with `script` appended and return the object the script reported.

    Args:
        chrome: Path of the Chrome executable.
        page: A built page; it is copied next to itself, the original is untouched.
        script: Body of an async function that fills `out`; `wait(ms)` is available.
        first_script: Code that runs before anything of the page, the theme included.
        width: Window width in pixels.
        height: Window height in pixels.

    Returns:
        The reported object; an `error` key when the script threw.

    Raises:
        RuntimeError: Chrome failed, timed out, or the script never reported.
    """
    if not chrome:
        raise RuntimeError("No Chrome or Chromium found; set CHROME to its path")
    source = page.read_text(encoding="utf-8")
    if first_script:
        source = source.replace("<head>", f"<head><script>{first_script}</script>", 1)
    test = (
        f"<script>(async () => {{ {PREAMBLE} try {{ {script} }} catch (e) {{ out.error = String(e); }}"
        " publish(); })();</script>"
    )
    copy = page.with_name(f"smoke-{page.name}")
    copy.write_text(source.replace("</body>", f"{test}</body>"), encoding="utf-8")
    size = f"--window-size={width},{height}"
    done = _headless(chrome, copy, size, "--virtual-time-budget=8000", "--dump-dom")
    found = _RESULT.search(done.stdout)
    if not found:
        raise RuntimeError(f"Chrome gave no result (exit {done.returncode}): {done.stderr[-400:]}")
    return json.loads(html.unescape(found.group(1)))


def _headless(chrome: str, page: Path, *flags: str) -> subprocess.CompletedProcess[str]:
    """Run headless Chrome on a page from disk with an empty profile.

    Its exit code says nothing about the page: on a loaded machine Chrome can write the whole
    result and then exit with an error because closing took too long. Callers look for the result.
    """
    with tempfile.TemporaryDirectory(prefix="kings-flow-chrome-") as profile:
        command = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--disable-extensions",
            "--disable-background-networking",
            "--allow-file-access-from-files",
            f"--user-data-dir={profile}",
            *flags,
            page.as_uri(),
        ]
        if os.environ.get("CI"):
            command.insert(1, "--no-sandbox")
        try:
            return subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                check=False,
                stdin=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f"Chrome did not finish in {TIMEOUT_SECONDS} seconds") from error
