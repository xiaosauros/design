#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验本设计包，以及显式传入的应用文件或目录中的变量引用。

用法：python scripts/check_variables.py [CSS、HTML、JS、JSX、TSX、Vue 文件或目录 ...]
附加路径相对调用目录。退出码：0 通过，1 存在问题，2 无效输入。
"""
import re
import os
import sys
from pathlib import Path

DESIGN_DIR = Path(__file__).resolve().parents[1]
TOKENS_CSS = DESIGN_DIR / 'tokens.css'
EXPORT = DESIGN_DIR / '06-export.md'
SKIP_DIRS = {'node_modules', 'dist', 'build'}
SUFFIXES = {'.css', '.html', '.js', '.jsx', '.ts', '.tsx', '.vue'}


def iter_sources(base):
    if base.is_file() and base.suffix.lower() in SUFFIXES:
        yield base
    if base.is_dir():
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith('.'))
            for name in sorted(files):
                path = Path(root) / name
                if not name.startswith('.') and path.suffix.lower() in SUFFIXES:
                    yield path


def main():
    sources = [p for p in (TOKENS_CSS, EXPORT) if os.path.isfile(p)]
    if not sources:
        print(f'{TOKENS_CSS} 与 {EXPORT}: 均缺失')
        return 1
    defined = set()
    for src in sources:
        defined.update(re.findall(r'(--[\w-]+)\s*:', open(src, encoding='utf-8').read()))

    used = {}
    targets = set(iter_sources(DESIGN_DIR / 'demo')) | {TOKENS_CSS}
    for argument in sys.argv[1:]:
        matches = set(iter_sources(Path(argument).resolve()))
        if not matches:
            print(f'{argument}: 无可校验的文件')
            return 2
        targets.update(matches)
    for path in sorted(targets):
        txt = path.read_text(encoding='utf-8')
        for name in re.findall(r'var\((--[\w-]+)', txt):
            used.setdefault(name, path)

    problems = [f'{path}: var({name}) 未在 {TOKENS_CSS}（或 {EXPORT}）定义'
                for name, path in sorted(used.items()) if name not in defined]

    print('DEFINED:', len(defined), 'USED:', len(used))
    print('VARIABLES PROBLEMS:', len(problems))
    for p in problems:
        print(' -', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
