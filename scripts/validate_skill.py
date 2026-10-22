#!/usr/bin/env python3
"""Read-only checks for this skill package; no dependencies or external calls.

The frontmatter check intentionally supports this repository's simple scalar
layout rather than claiming to be a general-purpose YAML parser.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re
import sys
from urllib.parse import unquote


def validate(root: Path) -> tuple[list[str], int, int]:
    errors: list[str] = []
    links = 0
    markdown_files = 0
    required = (
        'SKILL.md', 'README.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md',
        'agents/openai.yaml', 'assets/project-brief.md',
        'references/content-to-stage.md', 'references/composition-grammar.md',
        'references/theme-and-motion.md', 'references/production-playbook.md',
        'references/presenter-and-rehearsal.md', 'references/output-adapters.md',
        'references/visual-patterns.md', 'references/lessons.md',
        'references/maintenance.md', 'references/ppt-master-license.txt',
    )
    for name in required:
        if not (root / name).is_file():
            errors.append(f'Missing required file: {name}')
    entry = root / 'SKILL.md'
    if not entry.is_file():
        return errors, links, markdown_files
    source = entry.read_text(encoding='utf-8')
    front = re.match(r'\A---\n(.*?)\n---(?:\n|$)', source, re.S)
    if not front:
        errors.append('SKILL.md must begin with YAML frontmatter')
    else:
        fields: dict[str, str] = {}
        metadata: dict[str, str] = {}
        current = None
        for line in front[1].splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            scalar = re.fullmatch(r'([a-z][a-z_-]*):\s*(.*?)\s*', line)
            child = re.fullmatch(r'  ([a-z][a-z_-]*):\s*(.*?)\s*', line)
            if scalar:
                current = scalar[1]
                if current in fields:
                    errors.append(f'Duplicate frontmatter field: {current}')
                fields[current] = scalar[2].strip('"\'')
            elif child and current == 'metadata':
                if child[1] in metadata:
                    errors.append(f'Duplicate metadata field: {child[1]}')
                metadata[child[1]] = child[2].strip('"\'')
            else:
                errors.append(f'Unsupported frontmatter form: {line}')
        if fields.get('name') != 'ppt-web-presentation':
            errors.append('Unexpected skill name')
        desc = fields.get('description', '')
        if not desc or len(desc) > 1024 or any(c in desc for c in '<>'):
            errors.append('Description is empty, too long, or contains angle brackets')
        if not re.fullmatch(r'\d+\.\d+\.\d+', metadata.get('version', '')):
            errors.append('metadata.version must be a three-part version')
        try:
            date.fromisoformat(metadata.get('updated', ''))
        except ValueError:
            errors.append('metadata.updated must be an ISO date')
        allowed = {'name', 'description', 'metadata', 'license', 'allowed-tools'}
        for unknown in fields.keys() - allowed:
            errors.append(f'Unexpected frontmatter field: {unknown}')

    for path in sorted(root.rglob('*')):
        if not path.is_file() or any(p in {'.git', '__pycache__'} for p in path.parts):
            continue
        rel = path.relative_to(root)
        if path.is_symlink():
            errors.append(f'Symlink is not part of the portable package: {rel}')
            continue
        if path.name == '.env' or path.suffix in {'.pem', '.key'}:
            errors.append(f'Unexpected private configuration file: {rel}')
        if path.suffix != '.md':
            continue
        markdown_files += 1
        text = path.read_text(encoding='utf-8')
        if re.search(r'/(?:Users|home)/[^/\s]+/', text):
            errors.append(f'Personal absolute path in {rel}')
        fence = None
        fence_len = 0
        table_cols = None
        for number, line in enumerate(text.splitlines(), 1):
            marker = re.match(r'^\s*(`{3,}|~{3,})(.*)$', line)
            if marker:
                if fence is None:
                    fence, fence_len = marker[1][0], len(marker[1])
                elif marker[1][0] == fence and len(marker[1]) >= fence_len and not marker[2].strip():
                    fence = None
                table_cols = None
                continue
            if fence:
                continue
            if re.fullmatch(r'\s*\[TODO:[^\n]*\]\s*', line):
                errors.append(f'Unfinished placeholder: {rel}:{number}')
            if line.startswith('|'):
                cols = len(re.split(r'(?<!\\)\|', line)) - 2
                if table_cols is not None and cols != table_cols:
                    errors.append(f'Inconsistent table columns: {rel}:{number}')
                table_cols = cols
            else:
                table_cols = None
            for match in re.finditer(r'\]\((<[^>]+>|[^\s)]+)(?:\s+"[^"]*")?\)', line):
                target = match[1].strip('<>')
                if re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:|#', target):
                    continue
                links += 1
                local = (path.parent / unquote(target.split('#')[0])).resolve()
                if not local.is_relative_to(root.resolve()):
                    errors.append(f'Reference escapes repository: {rel} -> {target}')
                elif not local.exists():
                    errors.append(f'Broken relative reference: {rel} -> {target}')
        if fence:
            errors.append(f'Unclosed code fence: {rel}')

    notice = root / 'references/ppt-master-license.txt'
    if notice.is_file():
        license_text = notice.read_text(encoding='utf-8')
        if 'Copyright (c) 2025-2026 Hugo He' not in license_text or 'MIT License' not in license_text:
            errors.append('Upstream copyright/license notice is missing')
    return errors, links, markdown_files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    errors, links, count = validate(args.root.resolve())
    for error in errors:
        print(f'ERROR: {error}', file=sys.stderr)
    if errors:
        return 1
    print(f'Skill package valid: {count} Markdown files, {links} local links; structural checks only.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
