#!/usr/bin/env python3
"""Look up a presentation effect or method and build an offline preview."""
from __future__ import annotations

import argparse
import difflib
import html
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "library"
CATALOG = LIBRARY / "catalog.json"
DIRECTORY = LIBRARY / "目录.md"
RUNTIME = ROOT / "assets" / "motion"
CATEGORIES = ("转场动效", "开场与谢幕", "逐步呈现", "图表与时间", "材料与交互", "材质与版式", "内容编排", "验收与交付")
SCENE_KEYS = {"id", "before", "beforeNote", "after", "afterRight", "note", "labels", "values", "active", "columns", "rows", "object", "strips", "detail", "variant", "duration"}

DEMO_CSS = """
:root{color-scheme:light;font:16px/1.55 system-ui,sans-serif;background:#f9f5ed;color:#261c19}
body{margin:0}
main{max-width:960px;margin:auto;padding:clamp(14px,3vw,32px)}
h1{font-size:clamp(22px,4vw,38px);line-height:1.2;margin:0 0 .8rem}
p{margin:.4rem 0 .9rem}
.pm-stage{max-width:100%;outline:1px solid #dbc9b7}
.demo-controls{display:grid;grid-template-columns:auto 1fr auto;gap:.7rem;align-items:center;margin:1rem 0}
.demo-controls button{font:inherit;padding:.45rem .7rem;color:inherit;cursor:pointer}
.demo-controls input{width:100%;min-width:0;accent-color:#ab281e}
.demo-controls output{min-width:4em;text-align:right;font-variant-numeric:tabular-nums}
"""
DEMO_JS = """
(() => {
  const stage = document.getElementById('stage');
  const range = document.getElementById('progress');
  const play = document.getElementById('play');
  const output = document.getElementById('position');
  const spec = JSON.parse(document.getElementById('scene').textContent);
  const view = PptMotion.mount(stage,spec);
  let frame = 0;
  function seek(p) {
    const percent = Math.round(p * 100);
    range.value = percent;
    output.textContent = percent + '%';
    view.seek(p);
  }
  function pause() {
    cancelAnimationFrame(frame);
    frame = 0;
    play.textContent = '播放';
  }
  function userSeek(p) {
    pause();
    seek(p);
  }
  play.addEventListener('click',() => {
    if (frame) {
      pause();
      return;
    }
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      seek(Number(range.value) === 100 ? 0 : 1);
      return;
    }
    const initial = Number(range.value)/100;
    const startAt = initial === 1 ? 0 : initial;
    const clock = performance.now() - startAt * spec.duration;
    play.textContent = '暂停';
    const tick = now => {
      const p = Math.max(0,Math.min(1,(now-clock)/spec.duration));
      seek(p);
      if (p < 1) frame = requestAnimationFrame(tick);
      else pause();
    };
    frame = requestAnimationFrame(tick);
  });
  range.addEventListener('input',() => userSeek(Number(range.value)/100));
  stage.addEventListener('ppt-motion-request',event => userSeek(event.detail.progress));
  seek(0);
})();
"""


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalize(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", value).casefold() if c.isalnum())


def find_entry(entries: list[dict], query: str) -> dict:
    key = normalize(query)
    if not key:
        raise ValueError("请输入中文名、别名或调用 ID。")
    for field in ("id", "title"):
        exact = [entry for entry in entries if normalize(entry[field]) == key]
        if exact:
            return exact[0]
    matches = [entry for entry in entries if any(normalize(alias) == key for alias in entry["aliases"])]
    if not matches:
        matches = [entry for entry in entries if any(key in normalize(term) for term in (entry["title"], entry["id"], *entry["aliases"]))]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        names = {normalize(term): entry for entry in entries for term in (entry["title"], entry["id"], *entry["aliases"])}
        close = difflib.get_close_matches(key, names, n=4, cutoff=.35)
        matches = list({names[term]["id"]: names[term] for term in close}.values())
        if not matches:
            raise ValueError("目录找不到该名称。使用 list 查看全部条目。")
    options = "；".join(f'{entry["title"]} ({entry["id"]})' for entry in matches)
    raise ValueError(f"名称需要更具体。相关条目有 {options}")


def example(entry: dict) -> Path:
    return LIBRARY / entry["path"] / "example.json"


def validate_scene(scene: dict, entry: dict) -> None:
    if not isinstance(scene, dict) or scene.keys() - SCENE_KEYS or scene.get("id") != entry["id"]:
        raise ValueError("配置字段不受支持，或配置 ID 与所选包不一致。")
    if not isinstance(scene.get("duration", 1900), int) or not 200 <= scene.get("duration", 1900) <= 30_000:
        raise ValueError("duration 应为 200–30000 毫秒的整数。")
    for field in ("before", "beforeNote", "after", "afterRight", "note", "object", "detail"):
        if field in scene and (not isinstance(scene[field], str) or not scene[field].strip() or len(scene[field]) > 180):
            raise ValueError(f"{field} 应为 1–180 字的文本。")
    if "labels" in scene:
        labels = scene["labels"]
        if not isinstance(labels, list) or not 1 <= len(labels) <= 24 or any(not isinstance(x, str) or not x.strip() or len(x) > 120 for x in labels):
            raise ValueError("labels 应为 1–24 条非空文本，每条最多 120 字。")
    if "active" in scene and (type(scene["active"]) is not int or not 0 <= scene["active"] < len(scene.get("labels", []))):
        raise ValueError("active 应指向已有的 labels 索引，从 0 开始。")
    for field, limits in {"columns":(2,16), "rows":(2,10), "strips":(8,40)}.items():
        if field in scene and (type(scene[field]) is not int or not limits[0] <= scene[field] <= limits[1]):
            raise ValueError(f"{field} 超出可用范围 {limits}。")
    if "values" in scene:
        values = scene["values"]
        if not isinstance(values, list) or len(values) != len(scene.get("labels", [])) or any(type(v) not in {int,float} or not 0 <= v <= 100 for v in values):
            raise ValueError("values 应与 labels 等长，数值范围为 0–100。")
    fixed = {"material-focus":3, "arrows-to-ring":3, "draw-link-and-frame":4}
    if entry["id"] in fixed and len(scene.get("labels", [])) != fixed[entry["id"]]:
        raise ValueError(f'{entry["id"]} 需要 {fixed[entry["id"]]} 个标签。')
    ranges = {"slanted-index-expand":(2,6), "step-ladder":(2,4), "keywords-converge":(2,4),
              "paper-fan":(2,3), "liquid-glass":(2,3), "chapter-wheel":(3,8),
              "winding-timeline":(2,12), "vertical-track":(2,12), "chart-reveal":(1,6)}
    if entry["id"] in ranges:
        minimum, maximum = ranges[entry["id"]]
        if not minimum <= len(scene.get("labels", [])) <= maximum:
            raise ValueError(f'{entry["id"]} 需要 {minimum}–{maximum} 项。')
    if entry["id"] == "tile-flip":
        for field in ("before", "after", "afterRight", "beforeNote", "note"):
            if len(scene.get(field, "")) > 7:
                raise ValueError("方块翻面示例的每列文字最多 7 字。")


def chapter_directory(entries: list[dict]) -> str:
    motion = sum(entry["kind"] == "motion" for entry in entries)
    lines = ["# 网页展演动效与方法目录", "",
             f"共 {motion} 个可运行包，{len(entries) - motion} 项制作方法。用中文名、别名或调用 ID 选择。",
             "", "[构建及接入](README.md) · [作品与原方案的对应](来源与承接.md)", ""]
    for group in CATEGORIES:
        lines += [f"## {group}", "", "| 名称 | 调用 ID | 用途 |", "| --- | --- | --- |"]
        for entry in entries:
            if entry["category"] != group:
                continue
            path = entry["path"] + ("/README.md" if entry["kind"] == "motion" else "")
            lines.append(f'| [{entry["title"]}]({path}) | `{entry["id"]}` | {entry["summary"]} |')
        lines.append("")
    return "\n".join(lines)


def validate_catalog(entries: list[dict]) -> None:
    ids = set()
    titles = set()
    tracked = set()
    for entry in entries:
        key = entry["id"]
        title = normalize(entry["title"])
        if not re.fullmatch(r"[a-z][a-z0-9-]+", key) or key in ids or title in titles:
            raise ValueError(f"缺失或重复的 ID／标题 {key}。")
        if entry["category"] not in CATEGORIES or entry["kind"] not in {"motion","method"} or not entry["aliases"]:
            raise ValueError(f"缺失有效类别、类型或别名 {key}。")
        ids.add(key)
        titles.add(title)
        if entry["kind"] == "motion":
            path = LIBRARY / entry["path"]
            if path.parent.name != entry["category"] or path.name != key or not (path / "README.md").is_file():
                raise ValueError(f"动效包路径或说明有误 {key}。")
            scene = read_json(path / "example.json")
            validate_scene(scene,entry)
            tracked.add((path / "example.json").resolve())
        else:
            target = (LIBRARY / entry["path"].split("#",1)[0]).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                raise ValueError(f"方法引用不存在 {key}。")
    if tracked != {item.resolve() for item in LIBRARY.rglob("example.json")}:
        raise ValueError("有动效目录未登记。")
    if DIRECTORY.read_text(encoding="utf-8") != chapter_directory(entries):
        raise ValueError("目录与索引不一致。运行 scripts/library.py directory。")


def build(entry: dict, output: Path, config: Path | None) -> None:
    if entry["kind"] != "motion":
        raise ValueError("此条目是制作方法。用 show 打开参考。")
    original = read_json(example(entry))
    spec = dict(original)
    if config:
        custom = read_json(config)
        if not isinstance(custom, dict):
            raise ValueError("配置必须为 JSON 对象。")
        spec.update(custom)
    if "variant" in spec and spec["variant"] != original.get("variant"):
        raise ValueError("variant 由该包确定。切换版本请选择另一个包。")
    validate_scene(spec,entry)
    spec.update(title=entry["title"], duration=spec.get("duration",1900))
    payload = json.dumps(spec,ensure_ascii=False).replace("&","\\u0026").replace("<","\\u003c").replace(">","\\u003e")
    css = (RUNTIME / "stage.css").read_text(encoding="utf-8")
    js = (RUNTIME / "runtime.js").read_text(encoding="utf-8")
    name = html.escape(entry["title"])
    summary = html.escape(entry["summary"])
    page = f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name}</title><style>{css}{DEMO_CSS}</style>
<main><h1>{name}</h1><p>{summary}</p>
<div id="stage" role="group"></div>
<div class="demo-controls"><button id="play" type="button">播放</button><input id="progress" type="range" min="0" max="100" value="0" aria-label="转场进度"><output id="position" for="progress">0%</output></div></main>
<script type="application/json" id="scene">{payload}</script><script>{js}</script><script>{DEMO_JS}</script></html>
"""
    if not output.parent.is_dir():
        raise ValueError("输出目录不存在。")
    with output.open("x",encoding="utf-8") as handle:
        handle.write(page)
    print(output.resolve())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="command",required=True)
    all_entries = command.add_parser("list")
    all_entries.add_argument("--category",choices=CATEGORIES)
    show = command.add_parser("show")
    show.add_argument("name")
    render = command.add_parser("build")
    render.add_argument("name")
    render.add_argument("output",type=Path)
    render.add_argument("--config",type=Path)
    command.add_parser("directory")
    command.add_parser("check")
    args = parser.parse_args()
    entries = read_json(CATALOG)
    try:
        if args.command == "directory":
            DIRECTORY.write_text(chapter_directory(entries),encoding="utf-8")
        elif args.command == "check":
            validate_catalog(entries)
            print(f"目录有 {len(entries)} 项，目录、配置、路径和参考已核对。")
        elif args.command == "list":
            for entry in entries:
                if not args.category or args.category == entry["category"]:
                    print(f'{entry["category"]}\t{entry["id"]}\t{entry["title"]}')
        else:
            entry = find_entry(entries,args.name)
            if args.command == "show":
                suffix = "/README.md" if entry["kind"] == "motion" else ""
                print(entry["title"])
                print(entry["summary"])
                target, _, fragment = entry["path"].partition("#")
                path = str((LIBRARY / (target + suffix)).resolve())
                print(path + ("#" + fragment if fragment else ""))
                if entry["kind"] == "motion":
                    print(example(entry))
            else:
                build(entry,args.output,args.config)
    except (ValueError,OSError,KeyError) as exc:
        parser.exit(2,f"{exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
