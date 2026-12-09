#!/usr/bin/env python3
"""Exercise the real motion components in a headless Chromium browser."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import subprocess
import tempfile

from library import CATALOG, RUNTIME, example, read_json, build

SCENE_CHECKS = r"""
const specs = JSON.parse(document.getElementById('scenes').textContent);
const verdict = document.getElementById('verdict');
const stage = document.getElementById('stage');
const errors = [];
addEventListener('error', event => errors.push(event.message));
function requireCheck(condition, detail) { if (!condition) throw Error(detail); }
function signature(node) {
  return Array.from(node.querySelectorAll('*'), element => [
    element.tagName, element.getAttribute('style'), element.getAttribute('class'),
    element.getAttribute('d'), element.getAttribute('transform'),
    element.tagName === 'text' || !element.children.length ? element.textContent : ''
  ]);
}
function changed(a,b) { return JSON.stringify(a) !== JSON.stringify(b); }
const failures = [];
for (const spec of specs) {
  try {
    const effect = PptMotion.mount(stage,spec);
    const zero = signature(stage);
    requireCheck(zero.length > 0, 'empty at start');
    effect.seek(.57);
    const middle = signature(stage);
    requireCheck(changed(zero,middle), 'unchanged midpoint');
    effect.seek(1);
    const end = signature(stage);
    requireCheck(changed(zero,end) && changed(middle,end), 'unchanged final');
    if (spec.id === 'tile-flip') {
      const plates = Array.from(stage.querySelectorAll('.pm-plate'));
      requireCheck(plates.length === spec.columns*spec.rows, 'tile density');
      requireCheck(plates.every(p => /-?180deg/.test(p.style.transform)), 'unturned final tile');
      requireCheck(stage.querySelector('.pm-tile-type-left') && stage.querySelector('.pm-tile-type-right'), 'missing two-column incoming titles');
      effect.seek(.57);
      const quarter = plates.filter(p => !/\((-?0|-?180)deg\)/.test(p.style.transform));
      requireCheck(quarter.length > 0 && quarter.length < plates.length, 'missing independent phase offsets');
    }
    if (spec.id === 'chart-reveal') {
      requireCheck(Array.from(stage.querySelectorAll('.pm-bar')).every((b,i)=>b.style.width === spec.values[i]+'%'), 'bar data drift');
    }
    if (spec.id === 'draw-link-and-frame') {
      requireCheck(Array.from(stage.querySelectorAll('path')).every(p=>p.style.strokeDashoffset === '0'), 'undrawn completed connector');
    }
    if (spec.id === 'material-focus') {
      const close = stage.querySelector('.pm-close');
      let requested = false;
      stage.addEventListener('ppt-motion-request', () => { requested = true; }, {once:true});
      close.click();
      requireCheck(requested, 'close has no restore event');
    }
    effect.seek(.57);
    requireCheck(!changed(signature(stage),middle), 'midpoint changes after reverse');
    effect.seek(0);
    requireCheck(!changed(signature(stage),zero), 'start changes after reverse');
    effect.destroy();
    requireCheck(!stage.children.length && !stage.classList.contains('pm-stage'), 'destroy leaves stale elements');
  } catch (error) { failures.push(spec.id + ': ' + error.message); }
}
verdict.textContent = failures.concat(errors).join('\n') || 'PASS ' + specs.length + ' motion packages';
"""

DEMO_CHECKS = """
const verdict = document.createElement('pre');
document.body.append(verdict);
verdict.id = 'verdict';
const slider = document.getElementById('progress');
const output = document.getElementById('position');
const stage = document.getElementById('stage');
const play = document.getElementById('play');
const state = [];
for (const value of [49,100,0]) {
  slider.value = value;
  slider.dispatchEvent(new Event('input'));
  state.push(stage.dataset.progress + ':' + output.textContent);
}
play.click();
if (document.documentElement.scrollWidth > innerWidth) verdict.textContent = 'FAIL width overflow';
else if (state.join(',') !== '0.49:49%,1:100%,0:0%') verdict.textContent = 'FAIL ' + state.join(',');
else if (output.textContent !== '100%') verdict.textContent = 'FAIL motion preference';
else verdict.textContent = 'PASS offline controls, reduced motion, narrow viewport';
"""


def chromium_result(browser: str, page: Path, profile: Path):
    result = subprocess.run([
        browser, "--headless", "--disable-gpu", "--no-sandbox", "--no-first-run",
        "--disable-background-networking", "--no-proxy-server",
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost",
        "--window-size=390,844", "--force-prefers-reduced-motion",
        f"--user-data-dir={profile}", "--dump-dom", page.as_uri(),
    ], capture_output=True,text=True,timeout=45)
    verdict = re.search(r'<pre id="verdict">(.*?)</pre>', result.stdout,re.S)
    if result.returncode or not verdict:
        raise RuntimeError(result.stderr[-2000:] or "Chromium did not report a verdict")
    reply = html.unescape(verdict[1])
    if not reply.startswith("PASS "):
        raise RuntimeError(reply)
    print(reply)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="google-chrome")
    args = parser.parse_args()
    entries = [e for e in read_json(CATALOG) if e["kind"] == "motion"]
    scenes = json.dumps([read_json(example(e)) for e in entries],ensure_ascii=False).replace("<","\\u003c")
    css = (RUNTIME/"stage.css").read_text()
    runtime = (RUNTIME/"runtime.js").read_text()
    with tempfile.TemporaryDirectory(prefix="ppt-motion-test-") as directory:
        work = Path(directory).resolve()
        harness = work/"all.html"
        harness.write_text(f"""<!doctype html><meta charset="utf-8"><title>Motion tests</title>
<style>{css}#stage{{width:340px}}</style><div id="stage"></div><pre id="verdict"></pre>
<script id="scenes" type="application/json">{scenes}</script>
<script>{runtime}</script><script>{SCENE_CHECKS}</script>""")
        chromium_result(args.browser,harness,work/"profile-all")
        tile = work/"tile.html"
        build(entries[0],tile,None)
        original = tile.read_text()
        tile.write_text(original.replace("</html>",f"<script>{DEMO_CHECKS}</script></html>"))
        chromium_result(args.browser,tile,work/"profile-tile")


if __name__ == "__main__":
    main()
