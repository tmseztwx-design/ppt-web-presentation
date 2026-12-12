#!/usr/bin/env python3
"""Record user-directed exercises against explicitly selected catalog leaves."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

LIBRARY = Path(__file__).with_name("library.py")
SCHEMA = 1
STATUS = {"queued":"待训练", "review":"待审阅", "accepted":"已通过", "revise":"待修改", "rejected":"已淘汰"}
DECISIONS = {"accept":"accepted", "revise":"revise", "reject":"rejected"}


def taxonomy() -> list[dict]:
    output = subprocess.check_output([sys.executable,str(LIBRARY),"taxonomy","--json"],text=True)
    leaves = json.loads(output)
    ids = [leaf["id"] for leaf in leaves]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("目录没有提供唯一训练叶节点。")
    return leaves


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def open_round(path: Path) -> dict:
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("schema") != SCHEMA or not state.get("items"):
        raise ValueError("无法识别这份训练记录。")
    return state


def new_round(path: Path, selected_date: str, leaves: list[dict]) -> None:
    items = [{"leaf":leaf,"status":"queued","history":[]} for leaf in leaves]
    state = {"schema":SCHEMA,"date":date.fromisoformat(selected_date).isoformat(),"items":items}
    with path.open("x",encoding="utf-8") as handle:
        json.dump(state,handle,ensure_ascii=False,indent=2)
        handle.write("\n")


@contextmanager
def edit_round(path: Path):
    lock = path.with_name(path.name + ".lock")
    try:
        with lock.open("x", encoding="utf-8"):
            pass
    except FileExistsError:
        raise ValueError("同一训练轮次正在写入。请稍后重试。") from None
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def save(path: Path,state: dict) -> None:
    with NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(state,handle,ensure_ascii=False,indent=2)
        handle.write("\n")
    try:
        os.replace(temporary,path)
    finally:
        temporary.unlink(missing_ok=True)


def item_for(state: dict, leaf_id: str) -> dict:
    try:
        return next(item for item in state["items"] if item["leaf"]["id"] == leaf_id)
    except StopIteration:
        raise ValueError(f"本轮没有登记 {leaf_id}。") from None


def required(value: str) -> str:
    if not value.strip():
        raise ValueError("记录字段需填写具体内容。")
    return value.strip()


def submit(item: dict, candidate: str, reference: str, rights: str, preview: str, verification: str) -> None:
    if item["status"] not in {"queued","revise","rejected"}:
        raise ValueError("先为当前候选登记用户意见，再提交修订稿。")
    reference = required(reference)
    if reference.lower().startswith(("https:", "http:")):
        url = urlsplit(reference)
        if not url.hostname or url.username or url.password:
            raise ValueError("网页来源需填写不含凭据的地址。")
    location = Path(required(preview).partition("#")[0]).expanduser()
    if not location.is_file():
        raise ValueError(f"找不到本机预览 {location}。")
    name = required(candidate)
    if any(row.get("candidate") == name for row in item["history"]):
        raise ValueError("修订请换用新的候选版本编号。")
    item["history"].append({"action":"submit","at":timestamp(),"candidate":name,"reference":reference,
                            "license":required(rights),"preview":preview,"verification":required(verification)})
    item["status"] = "review"


def decide(item: dict, decision: str, feedback: str) -> None:
    if item["status"] != "review":
        raise ValueError("该项没有待审阅的候选。")
    candidate = item["history"][-1]["candidate"]
    item["history"].append({"action":decision,"at":timestamp(),"candidate":candidate,"user_feedback":required(feedback)})
    item["status"] = DECISIONS[decision]


def report(state: dict) -> None:
    counts = Counter(item["status"] for item in state["items"])
    print(state["date"],"｜",len(state["items"]),"项")
    print(" · ".join(f"{text} {counts[key]}" for key,text in STATUS.items()))
    for item in state["items"]:
        leaf = item["leaf"]
        title = " / ".join(v for v in (leaf["group"],leaf.get("style"),leaf["subcategory"]) if v)
        print(f"{leaf['id']}\t{title}\t{STATUS[item['status']]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    start = commands.add_parser("start")
    start.add_argument("record",type=Path)
    start.add_argument("--date",required=True)
    start.add_argument("--leaf", action="append", required=True, help="Repeat for each user-directed category.")
    summary = commands.add_parser("report")
    summary.add_argument("record",type=Path)
    addition = commands.add_parser("submit")
    addition.add_argument("record",type=Path)
    addition.add_argument("leaf")
    for flag in ("candidate","reference","license","preview","verification"):
        addition.add_argument("--"+flag,required=True)
    decision = commands.add_parser("decide")
    decision.add_argument("record",type=Path)
    decision.add_argument("leaf")
    decision.add_argument("--decision",choices=DECISIONS,required=True)
    decision.add_argument("--feedback",required=True)
    args = parser.parse_args()
    try:
        if args.command == "start":
            selected = set(args.leaf)
            leaves = [leaf for leaf in taxonomy() if leaf["id"] in selected]
            if len(leaves) != len(selected):
                raise ValueError("部分指定叶节点不存在。")
            with edit_round(args.record):
                new_round(args.record,args.date,leaves)
        elif args.command == "report":
            report(open_round(args.record))
        else:
            with edit_round(args.record):
                state = open_round(args.record)
                item = item_for(state,args.leaf)
                if args.command == "submit":
                    submit(item,args.candidate,args.reference,args.license,args.preview,args.verification)
                else:
                    decide(item,args.decision,args.feedback)
                save(args.record,state)
    except (KeyError,OSError,ValueError,subprocess.CalledProcessError) as error:
        parser.exit(2,f"{error}\n")


if __name__ == "__main__":
    main()
