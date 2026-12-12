#!/usr/bin/env python3
"""Verify explicit training scope, reference recording, and user review."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

import training


def command(*args, success=True):
    run = subprocess.run(
        [sys.executable, str(Path(training.__file__)), *map(str, args)],
        text=True, capture_output=True, check=False,
    )
    if (run.returncode == 0) != success:
        raise AssertionError(run.stdout + run.stderr)
    return run.stdout


with TemporaryDirectory(prefix="ppt-training-test-") as directory:
    root = Path(directory)
    record = root/"batch.json"
    preview = root/"draft.html"
    preview.write_text("<!doctype html><p>Local review example</p>", encoding="utf-8")
    command("start", record, "--date", "2026-12-12", success=False)
    assert not record.exists()
    scope = ["--leaf", "motion-transitions", "--leaf", "motion-stepwise"]
    command("start", record, "--date", "2026-12-12", *scope)
    batch = training.open_round(record)
    assert {item["leaf"]["id"] for item in batch["items"]} == {"motion-transitions", "motion-stepwise"}
    assert all(item["status"] == "queued" for item in batch["items"])
    command("start", record, "--date", "2026-12-12", *scope, success=False)
    leaf = "motion-transitions"
    options = ["--reference", "https://example.com/sample", "--license","test fixture",
               "--preview", str(preview)+"#case", "--verification", "offline playback checked"]
    decision = ["decide", record, leaf]
    submit = ["submit", record, leaf]
    command(*decision, "--decision", "accept", "--feedback", "Explicit example approval", success=False)
    command(*submit, "--candidate", "T14-A", *options)
    command(*submit, "--candidate", "T14-B", *options, success=False)
    command(*decision, "--decision", "revise", "--feedback", "Adjust start frame")
    command(*submit, "--candidate", "T14-A", *options, success=False)
    command(*submit, "--candidate", "T14-B", *options)
    command(*decision, "--decision", "accept", "--feedback", "Explicit example approval")
    assert "已通过 1" in command("report", record)
    item = training.item_for(training.open_round(record),leaf)
    assert [entry["action"] for entry in item["history"]] == ["submit","revise","submit","accept"]
    single = root/"single.json"
    command("start", single, "--date", "2026-12-12", "--leaf", leaf)
    assert len(training.open_round(single)["items"]) == 1
    with training.edit_round(single):
        command("submit", single, leaf, "--candidate", "LOCK", *options, success=False)
    assert training.item_for(training.open_round(single),leaf)["status"] == "queued"
    local_reference = "本对话用户提供的截图与反馈"
    options[1] = local_reference
    command("submit", single, leaf, "--candidate", "USER-01", *options)
    command("decide", single, leaf, "--decision", "reject", "--feedback", "用户认为此版本不能使用")
    item = training.item_for(training.open_round(single), leaf)
    assert item["status"] == "rejected"
    assert item["history"][0]["reference"] == local_reference
print("Verified explicit scope, user-provided reference, and review decisions.")
