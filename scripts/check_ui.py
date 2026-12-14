#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UI 文件规范审计：扫描阶段 B 生成的 html / css，核对 UI-BASELINE 静态禁止项。

用法：在目标项目根目录执行
  python scripts/check_ui.py            # 扫描项目根，精确排除 设计包目录 及依赖/隐藏目录
  python scripts/check_ui.py path1 ...  # 路径相对调用者 cwd，可显式审计 demo/

无参数时扫描当前目录。从设计包目录执行时，请显式传入 demo。

退出码：0 通过，1 存在违规，2 路径无效、类型不支持或没有命中文件（未执行，不算通过）。
检查项（与技能生成基线 / UI-BASELINE 禁止清单对应）：
  1 手写色值（#hex / rgb() / rgba() / hsl()）      2 px 字号（font-size / font 简写）
  3 裸 z-index 数值（须用层级变量）                 4 过渡布局属性（width/height/top/left/right/bottom/margin/padding）
  5 过渡超过 300ms                                 6 禁用态用 opacity
  7 原生 <select>（面板不可自绘，须用触发器 + listbox 模式）  8 原生弹窗函数（alert / confirm / prompt）
  9 原生日期/时间/颜色 picker（面板不可自绘）      10 overflow: scroll 常驻轨道（须 auto）
  11 贴边装饰线（未授权的伪元素竖条 / ≥2px 强调色或 ≥3px 侧边框；var() 宽度等运行时值
     由 check_render.js 第 13 项覆盖。豁免：html 文本含 data-decoration-lines="allowed"
     或 css 含 /* decoration-lines: allowed */——仅限访谈显式选择装饰线手法的项目）
  12 图标基类缺失（svg 用 class="ico" 但本文件未定义 .ico{width/height}——无固有尺寸的
     svg 进 flex 行会吃光空间把值挤成多行。尺寸来自外部样式表时加注释
     /* ico-size: external */ 豁免）

审计只报告、不修改；设计包目录 默认排除（生成锚点由 check_tokens.py 与 check_render.js 覆盖），
需要审计 Demo 时显式传 demo 路径。
"""
import os
import re
import sys
from pathlib import Path

DESIGN_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path.cwd()
DEMO_DIR = DESIGN_DIR / 'demo'
EXCLUDE_DIRS = {'node_modules'}
EXTS = ('.html', '.htm', '.css')

COLOR = re.compile(r'(?<!["\'])#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(')
FONT = re.compile(r'\bfont(?:-size)?\s*:\s*[^;}]*\d+px')
ZINDEX = re.compile(r'z-index\s*:\s*(?!var\()-?\d+')
LAYOUT_TRANS = re.compile(
    r'transition[^;{}]* (?<!border-)\b(width|height|top|left|right|bottom|margin|padding)\b')
TRANS_DUR = re.compile(r'transition[^;{}]*?(\d*\.?\d+)(ms|s)\b')
DISABLED_OPACITY = re.compile(r'[^{}]*disabled[^{}]*\{[^}]*opacity\s*:')
NATIVE_SELECT = re.compile(r'<select[\s>]')
NATIVE_DIALOG = re.compile(r'(?<![.\w])(alert|confirm|prompt)\s*\(')
NATIVE_PICKER = re.compile(
    r'<input\b[^>]*\btype\s*=\s*["\']?(datetime-local|date|time|color|week|month)["\']?(?=[\s>/])',
    re.I)
NATIVE_SCROLL = re.compile(r'overflow(?:-[xy])?\s*:\s*scroll\b')
# 11 贴边装饰线：竖条/色条是决策型手法，未显式选择不得出现（interview.md 装饰线纪律）。
#    静态启发：侧边框 ≥3px 任意色、≥2px 且色值含强调语义（brand/primary/accent/状态色）；
#    伪元素竖条（before/after 块内宽 1–6px + 非透明底 + left/right/inset 锚 0）。
EDGE_BORDER = re.compile(
    r'border-(?:left|right|inline-start|inline-end)\s*:\s*([0-9.]+)px\s+solid\s+([^;}]+)')
EDGE_EMPHASIS = re.compile(r'brand|primary|accent|focus|success|warn|danger', re.I)
PSEUDO_BLOCK = re.compile(r'::?(?:before|after)\s*\{([^}]*)\}')
PSEUDO_WIDTH = re.compile(r'\bwidth\s*:\s*([0-9.]+)px')
PSEUDO_ANCHOR = re.compile(r'(?<![\w-])(?:left|right|inset)\s*:\s*0(?:px)?(?![.\d])')
BG_NONE = re.compile(r'background(?:-color)?\s*:\s*(?:none|transparent)', re.I)
DECOR_ALLOW = re.compile(
    r'data-decoration-lines\s*=\s*["\']?allowed|/\*\s*decoration-lines:\s*allowed')
# 12 图标基类缺失：.ico 是页级必含基类（宽度/高度走 Token），缺了它无固有尺寸的 svg
#    会按 CSS 默认拉伸（数百像素）或吃光 flex 空间。class 匹配精确 token "ico"。
ICO_SVG = re.compile(r'<svg[^>]*class="(?:[^"]*\s)?ico(?:\s[^"]*)?"')
ICO_BASE = re.compile(r'\.ico\s*\{[^}]*\bwidth\s*:')
ICO_EXTERNAL = re.compile(r'/\*\s*ico-size:\s*external\s*\*/')


def walk_files(base, exclude_design=False):
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs
                         if d not in EXCLUDE_DIRS and not d.startswith('.')
                         and not (exclude_design and (Path(root) / d).resolve() == DESIGN_DIR))
        for f in sorted(files):
            if not f.startswith('.') and Path(f).suffix.lower() in EXTS:
                yield Path(root) / f


def iter_files(args):
    for a in args:
        # 显式参数相对调用者 cwd，允许主动审计 demo。
        path = Path(a).resolve()
        if path.is_file():
            if path.suffix.lower() not in EXTS:
                raise ValueError(f'不是支持的 UI 文件（html/htm/css）: {path}')
            yield path
        elif path.is_dir():
            yield from walk_files(path)
        else:
            raise FileNotFoundError(f'路径不存在: {path}')


def iter_default():
    # 只排除当前规范生成目录，不按 design/demo 目录名误伤业务代码。
    yield from walk_files(PROJECT_ROOT, exclude_design=True)


def check_file(path, problems):
    with open(path, encoding='utf-8', errors='ignore') as fh:
        text = fh.read()
    lines = text.splitlines()
    # 装饰线豁免仅限访谈显式选择装饰线手法的项目（见模块 docstring 第 11 项）
    decor_allowed = bool(DECOR_ALLOW.search(text))
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith(('/*', '*', '//', '<!--')):
            continue
        where = f'{path}:{i}'
        if COLOR.search(s):
            problems.append((where, '手写色值', s[:80]))
        if FONT.search(s):
            problems.append((where, 'px 字号', s[:80]))
        if ZINDEX.search(s):
            problems.append((where, '裸 z-index', s[:80]))
        if LAYOUT_TRANS.search(s):
            problems.append((where, '过渡布局属性', s[:80]))
        m = TRANS_DUR.search(s)
        if m:
            v = float(m.group(1)) / (1000 if m.group(2) == 'ms' else 1)
            if v > 0.3:
                problems.append((where, '过渡超 300ms', s[:80]))
        if NATIVE_SELECT.search(s):
            problems.append((where, '原生 <select>', s[:80]))
        if NATIVE_DIALOG.search(s):
            problems.append((where, '原生弹窗函数', s[:80]))
        if NATIVE_PICKER.search(s):
            problems.append((where, '原生日期/颜色 picker', s[:80]))
        if NATIVE_SCROLL.search(s):
            problems.append((where, 'overflow:scroll 常驻轨道', s[:80]))
    for m in DISABLED_OPACITY.finditer(text):
        line_no = text.count('\n', 0, m.start()) + 1
        problems.append((f'{path}:{line_no}', '禁用态用 opacity', 'disabled 规则块内声明 opacity'))
    if not decor_allowed:
        for m in EDGE_BORDER.finditer(text):
            w = float(m.group(1))
            color = m.group(2)
            if w < 2:
                continue
            c = color.lower()
            neutral = 'border' in c and not EDGE_EMPHASIS.search(c)
            if w < 3 and neutral:
                continue
            line_no = text.count('\n', 0, m.start()) + 1
            if lines[line_no - 1].strip().startswith(('/*', '*', '//')):
                continue
            problems.append((f'{path}:{line_no}', '贴边装饰线', lines[line_no - 1].strip()[:80]))
        for m in PSEUDO_BLOCK.finditer(text):
            block = m.group(1)
            if 'content' not in block or 'background' not in block:
                continue
            if BG_NONE.search(block):
                continue
            wm = PSEUDO_WIDTH.search(block)
            if not wm or not 0 < float(wm.group(1)) <= 6:
                continue
            if not PSEUDO_ANCHOR.search(block):
                continue
            line_no = text.count('\n', 0, m.start()) + 1
            first = block.strip().splitlines()[0].strip() if block.strip() else ''
            problems.append((f'{path}:{line_no}', '贴边装饰线', f'伪元素竖条 {first[:70]}'))
    if not ICO_EXTERNAL.search(text):
        m = ICO_SVG.search(text)
        if m and not ICO_BASE.search(text):
            line_no = text.count('\n', 0, m.start()) + 1
            problems.append((f'{path}:{line_no}', '图标基类缺失',
                             'svg 使用 class="ico" 但本文件未定义 .ico{width/height} 页级基类'
                             '（尺寸来自外部样式表时加注释 /* ico-size: external */ 豁免）'))


def main():
    problems = []
    try:
        files = list(iter_files(sys.argv[1:])) if len(sys.argv) > 1 else list(iter_default())
    except (OSError, ValueError) as error:
        print(f'UI AUDIT NOT_RUN: {error}')
        return 2
    if not files:
        print('UI AUDIT FILES: 0  STATUS: NOT_RUN')
        print('== 未命中可审计 UI 文件；不能据此判定通过 ==')
        return 2
    for f in files:
        check_file(f, problems)

    kinds = {}
    for _, kind, _ in problems:
        kinds[kind] = kinds.get(kind, 0) + 1
    print(f'UI AUDIT FILES: {len(files)}  VIOLATIONS: {len(problems)}')
    for where, kind, ev in problems:
        print(f' - [{kind}] {where}  {ev}')
    if kinds:
        print('BY KIND: ' + ', '.join(f'{k}×{v}' for k, v in sorted(kinds.items())))
    if problems:
        print('== UI 审计发现违规：逐条修复后整段重跑 ==')
    else:
        print('== UI 审计通过 ==')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
