#!/usr/bin/env python3
"""Find presentation styles, effects and methods, or build an offline preview."""
from __future__ import annotations

import argparse
import difflib
import html
import json
import os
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
STYLE_GROUP = "风格"
STYLE_OVERVIEW = "风格总览"
STYLES = {
    "新闻报刊": "press-editorial",
    "星河玻璃": "stellar-glass",
    "潮头叙事": "tidal-narrative",
    "品牌研究": "brand-research",
}
SHARED_STYLE = "通用署名页"
PAGE_TYPES = {"封面页": "cover", "目录页": "contents", "结束页": "ending"}
CONTENT_GROUPS = {
    "内容呈现动效": {
        "转场动效": "motion-transitions",
        "逐步呈现": "motion-stepwise",
        "材料与交互": "motion-material-interaction",
    },
    "内容视觉呈现": {
        "图表与时间": "visual-charts-timeline",
        "材质与版式": "visual-material-layout",
    },
    "内容编排": {
        "原稿与分镜": "arrangement-script",
        "论证与节奏": "arrangement-argument",
        "项目准备": "arrangement-brief",
    },
    "制作支持": {
        "验收与交付": "support-delivery",
    },
}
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
    if "/" in query:
        path = query.strip().removeprefix("./").removeprefix("library/").rstrip("/")
        path = path.removesuffix("/README.md").removesuffix("/example.json")
        for entry in entries:
            if path in (entry["path"], entry.get("legacy_path")):
                return entry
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


def entry_target(entry: dict) -> str:
    return entry["path"] + ("/README.md" if entry["kind"] == "motion" else "")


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


def taxonomy(entries: list[dict]) -> list[dict]:
    locations = [
        (f"style-{slug}-{page_id}", STYLE_GROUP, style, page)
        for style, slug in STYLES.items()
        for page, page_id in PAGE_TYPES.items()
    ]
    locations.append(("style-shared-pages-ending", STYLE_GROUP, SHARED_STYLE, "结束页"))
    locations.extend(
        (leaf_id, group, None, subcategory)
        for group, subcategories in CONTENT_GROUPS.items()
        for subcategory, leaf_id in subcategories.items()
    )
    return [
        {
            "id": leaf_id,
            "group": group,
            "style": style,
            "subcategory": subcategory,
            "entries": [
                entry["id"] for entry in entries
                if (entry["group"], entry.get("style"), entry["subcategory"]) == (group, style, subcategory)
            ],
        }
        for leaf_id, group, style, subcategory in locations
    ]


def directory_table(entries: list[dict]) -> list[str]:
    lines = ["| 名称 | 调用 ID | 用途 |", "| --- | --- | --- |"]
    for entry in entries:
        lines.append(f'| [{entry["title"]}]({entry_target(entry)}) | `{entry["id"]}` | {entry["summary"]} |')
    return lines + [""]


def chapter_directory(entries: list[dict]) -> str:
    motion = sum(entry["kind"] == "motion" for entry in entries)
    styles = sum(entry["kind"] == "style" for entry in entries)
    methods = len(entries) - motion - styles
    lines = ["# 网页展演案例库", "",
             f"共 {styles} 套风格、{motion} 个可运行包和 {methods} 项页型与制作方法。用中文名、别名或调用 ID 选择。",
             "", "[构建及接入](README.md) · [作品与原方案的对应](来源与承接.md)", ""]
    by_id = {entry["id"]: entry for entry in entries}
    leaves = taxonomy(entries)
    lines += ["## 风格", "", "先选适合演讲主题的视觉语言，再为封面、目录和结束安排各自的任务。", ""]
    for style in (*STYLES, SHARED_STYLE):
        lines += [f"### {style}", ""]
        if style in STYLES:
            profile = by_id[STYLES[style]]
            lines += [f'[{profile["title"]}]({entry_target(profile)})（`{profile["id"]}`）'
                      f'。{profile["summary"]}', ""]
        for leaf in leaves:
            if leaf["style"] == style:
                lines += [f'#### {leaf["subcategory"]}', ""]
                lines += directory_table([by_id[key] for key in leaf["entries"]])
    for group in CONTENT_GROUPS:
        lines += [f"## {group}", ""]
        for leaf in leaves:
            if leaf["group"] == group:
                lines += [f'### {leaf["subcategory"]}', ""]
                lines += directory_table([by_id[key] for key in leaf["entries"]])
    return "\n".join(lines)


def compatibility_files(entry: dict) -> dict[Path, bytes]:
    if "legacy_path" not in entry:
        return {}
    key = entry["id"]
    category = entry["category"]
    if (entry["kind"] != "motion" or not re.fullmatch(r"[a-z][a-z0-9-]+", key)
            or category not in CATEGORIES or entry["legacy_path"] != f"{category}/{key}"):
        raise ValueError(f"旧动效路径有误 {key}。")
    legacy = LIBRARY / entry["legacy_path"]
    target = os.path.relpath(LIBRARY / entry_target(entry), legacy)
    pointer = f'# {entry["title"]}\n\n[查看当前说明]({target})。调用 ID 为 `{entry["id"]}`。\n'
    return {
        legacy / "README.md": pointer.encode("utf-8"),
        legacy / "example.json": example(entry).read_bytes(),
    }


def validate_catalog(entries: list[dict]) -> None:
    ids = set()
    titles = set()
    paths = set()
    tracked = set()
    leaves = taxonomy(entries)
    routes = {(leaf["group"], leaf["style"], leaf["subcategory"]) for leaf in leaves}
    routes.update((STYLE_GROUP, style, STYLE_OVERVIEW) for style in STYLES)
    for leaf in leaves:
        if not leaf["entries"]:
            raise ValueError(f'分类缺少条目 {leaf["id"]}。')
    for entry in entries:
        key = entry["id"]
        title = normalize(entry["title"])
        if not re.fullmatch(r"[a-z][a-z0-9-]+", key) or key in ids or not title or title in titles:
            raise ValueError(f"缺失或重复的 ID／标题 {key}。")
        category = entry["category"]
        group = entry["group"]
        style = entry.get("style")
        subcategory = entry["subcategory"]
        kind = entry["kind"]
        route = (group, style, subcategory)
        if route not in routes or category not in (*CATEGORIES, STYLE_OVERVIEW, *PAGE_TYPES) or not entry["aliases"]:
            raise ValueError(f"缺失有效类别、类型或别名 {key}。")
        if kind not in {"motion", "method", "style"} or (kind == "style") != (subcategory == STYLE_OVERVIEW):
            raise ValueError(f"类别与条目类型不符 {key}。")
        ids.add(key)
        titles.add(title)
        folder = Path(group, style, subcategory) if style else Path(group, subcategory)
        if kind == "style":
            if key != STYLES[style] or entry["path"] != str(folder.parent / "README.md"):
                raise ValueError(f"风格总览路径或 ID 有误 {key}。")
        if kind == "motion":
            if entry["path"] != str(folder / key):
                raise ValueError(f"动效包路径有误 {key}。")
            validate_scene(read_json(example(entry)), entry)
            tracked.add(example(entry).resolve())
        path = (LIBRARY / entry_target(entry).split("#", 1)[0]).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"说明或方法引用不存在 {key}。")
        if entry["path"] in paths:
            raise ValueError(f"有多个条目指向同一位置 {key}。")
        paths.add(entry["path"])
        for old_file, contents in compatibility_files(entry).items():
            if not old_file.is_file() or old_file.read_bytes() != contents:
                raise ValueError(f"旧路径转接未同步 {key}。运行 scripts/library.py directory。")
            if old_file.suffix == ".json":
                tracked.add(old_file.resolve())
    if any(style_id not in ids for style_id in STYLES.values()):
        raise ValueError("风格缺少总览。")
    if tracked != {item.resolve() for item in LIBRARY.rglob("example.json")}:
        raise ValueError("有动效目录未登记。")
    if DIRECTORY.read_text(encoding="utf-8") != chapter_directory(entries):
        raise ValueError("目录与索引不一致。运行 scripts/library.py directory。")


def build(entry: dict, output: Path, config: Path | None) -> None:
    if entry["kind"] != "motion":
        raise ValueError("此条目可用 show 打开参考。build 适用于可运行包。")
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
    all_entries.add_argument("--category", choices=CATEGORIES, help="按兼容类别筛选")
    all_entries.add_argument("--group", choices=(STYLE_GROUP, *CONTENT_GROUPS))
    all_entries.add_argument("--style", choices=(*STYLES, SHARED_STYLE))
    subcategories = tuple(name for group in CONTENT_GROUPS.values() for name in group)
    all_entries.add_argument("--subcategory", choices=(STYLE_OVERVIEW, *PAGE_TYPES, *subcategories))
    show = command.add_parser("show")
    show.add_argument("name")
    render = command.add_parser("build")
    render.add_argument("name")
    render.add_argument("output",type=Path)
    render.add_argument("--config",type=Path)
    outline = command.add_parser("taxonomy", help="列出目录叶分类与调用 ID")
    outline.add_argument("--json", action="store_true")
    command.add_parser("directory")
    command.add_parser("check")
    args = parser.parse_args()
    entries = read_json(CATALOG)
    try:
        if args.command == "directory":
            DIRECTORY.write_text(chapter_directory(entries), encoding="utf-8")
            for entry in entries:
                for path, contents in compatibility_files(entry).items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(contents)
        elif args.command == "check":
            validate_catalog(entries)
            print(f"目录有 {len(entries)} 项，目录、配置、路径和参考已核对。")
        elif args.command == "taxonomy":
            leaves = taxonomy(entries)
            if args.json:
                print(json.dumps(leaves, ensure_ascii=False, indent=2))
            else:
                for leaf in leaves:
                    label = "/".join(filter(None, (leaf["group"], leaf["style"], leaf["subcategory"])))
                    print(f'{leaf["id"]}\t{label}\t{", ".join(leaf["entries"])}')
        elif args.command == "list":
            filters = {field: getattr(args, field) for field in ("category", "group", "style", "subcategory")}
            active_filters = {field: value for field, value in filters.items() if value}
            for entry in entries:
                if all(entry.get(field) == value for field, value in active_filters.items()):
                    category = entry["category"]
                    if args.group or args.style or args.subcategory:
                        category = "/".join(filter(None, (entry["group"], entry.get("style"), entry["subcategory"])))
                    print(f'{category}\t{entry["id"]}\t{entry["title"]}')
        else:
            entry = find_entry(entries,args.name)
            if args.command == "show":
                print(entry["title"])
                print(entry["summary"])
                target, _, fragment = entry_target(entry).partition("#")
                path = str((LIBRARY / target).resolve())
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
