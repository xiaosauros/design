#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结构校验：设计包目录内的  文档、DESIGN.md 九章顺序（兼容旧版第十章）、demo 必做区块。

用法：python scripts/check_structure.py（亦可从任意目录使用脚本路径调用）
退出码：0 通过，1 存在问题。
经验统一存放 docs/lesson/，目录及 INDEX.md 仅首条真实经验时创建，不属于必需设计结构。
"""
import re
import os
import sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

DESIGN_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = DESIGN_DIR
DEMO_DIR = DESIGN_DIR / 'demo'

REQUIRED = ['设计原则', '快速开始', '核心 Token 速查', '模块路由', '全局硬性约束',
            '常见限制', '必备验证项', '命名与目录', '问题记录']
MODULES = ['01-color.md', '02-typography.md', '03-space-shape-motion.md',
           '04-components.md', '05-rules.md', '06-export.md', 'tokens.css']
ROOT_FILES = ['UI-BASELINE.md', 'AGENTS.md']
DEMO_INDEX = DEMO_DIR / 'index.html'
SCRIPTS = ['check_structure.py', 'check_variables.py', 'check_tokens.py', 'check_ui.py', 'check_render.js']
# demo 固定结构：9 个组件页 + 每页必含区块关键词（references/demo.md §1/§3）
# 条件块（命令面板 / 签名动效）不参与核对；侧栏 / 底栏按 DESIGN.md §1「载体」声明增删
DEMO_PAGES = {
    'buttons.html': ['变体', '尺寸', '状态矩阵', '图标按钮'],
    'icons.html': ['图标', '尺寸对照', '着色'],
    'forms.html': ['输入框', '文本域', '分段控件', '下拉', '开关', '步进器', '日期时间', '上传'],
    'forms-scenes.html': ['简单表单', '复杂表单'],
    'navigation.html': ['顶部导航', '标签页', '分页', '面包屑', '步骤条'],
    'data.html': ['徽章', '表格', '空状态', '骨架屏', '头像', '标签', '时间线', '代码块'],
    'overlays.html': ['菜单', '下拉面板', '模态', 'Tooltip', '气泡确认', '抽屉', '预览'],
    'feedback.html': ['Toast', '进度', '提示条', 'Spinner'],
    'layouts.html': ['页面骨架', '表单布局', '设置页', '列表-详情', '居中窄面板', '折叠面板', '卡片', '栅格'],
}
ICON_FILE = DESIGN_DIR / 'icons.svg'
# 固定生成范围：只核 id 是否齐全，不核 path（图形按项目风格现画）
REQUIRED_ICONS = [
    'search', 'close', 'menu', 'more',
    'chevron-up', 'chevron-down', 'chevron-left', 'chevron-right',
    'expand', 'collapse', 'maximize', 'minimize',
    'sidebar-close', 'sidebar-open',
    'plus', 'minus', 'check', 'edit', 'trash', 'copy', 'refresh',
    'download', 'upload', 'external',
    'file', 'image', 'user', 'settings', 'calendar', 'clock', 'filter', 'home',
    'eye', 'eye-off',
    'info', 'warn', 'success', 'error',
    'inbox', 'search-off', 'lock', 'wifi-off',
    'reply', 'folder', 'stop',
]
# 篇幅约束只管生成文档；HTML 按模块拆分，不卡行数
DOC_SOFT_LINES = 300
DOC_HARD_LINES = 500


def doc_line_targets():
    # 仅递归检查 设计包目录内的  内已有 Markdown，不扫描项目其他目录。
    return sorted(p for p in DESIGN_DIR.rglob('*.md') if p.is_file())


def check_doc_lines(problems, notices):
    for t in doc_line_targets():
        with open(t, encoding='utf-8', errors='ignore') as fh:
            n = sum(1 for _ in fh)
        if n > DOC_HARD_LINES:
            problems.append(f'{t}: {n} 行，超过硬上限 {DOC_HARD_LINES} 行——必须按主题拆分')
        elif n > DOC_SOFT_LINES:
            notices.append(f'{t}: {n} 行，超过建议值 {DOC_SOFT_LINES} 行——优先按主题拆分')


class HTMLLinks(HTMLParser):
    """只读实际标签，忽略注释和 pre/code 内的示意链接。"""

    def __init__(self):
        super().__init__()
        self.code_depth = 0
        self.references = []
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        if tag in ('pre', 'code'):
            self.code_depth += 1
        if self.code_depth:
            return
        for name, value in attrs:
            if name in ('href', 'src', 'xlink:href') and value:
                self.references.append((value, self.getpos()[0]))
                if tag == 'a' and name == 'href':
                    self.anchors.append(value)

    def handle_endtag(self, tag):
        if tag in ('pre', 'code') and self.code_depth:
            self.code_depth -= 1


def local_target(source, reference):
    url = urlsplit(reference.strip())
    if url.scheme or url.netloc or not url.path:
        return None
    path = unquote(url.path)
    if path.startswith('/'):
        return (PROJECT_ROOT / path.lstrip('/')).resolve()
    return (source.parent / path).resolve()


def check_demo_links(problems, need_marketing):
    required = list(DEMO_PAGES) + ['product.html']
    if need_marketing:
        required.append('marketing.html')
    if not (DEMO_DIR / 'product.html').is_file():
        problems.append(f'{DEMO_DIR / "product.html"}: 缺失（必须提供产品核心任务场景）')
    for path in sorted(DESIGN_DIR.rglob('*.html')):
        parser = HTMLLinks()
        parser.feed(path.read_text(encoding='utf-8', errors='ignore'))
        for reference, line in parser.references:
            target = local_target(path, reference)
            if target is not None and not target.exists():
                problems.append(f'{path}:{line}: 本地链接不存在 {reference}')
        if path == DEMO_INDEX:
            targets = {local_target(path, ref) for ref in parser.anchors}
            for name in required:
                if (DEMO_DIR / name).resolve() not in targets:
                    problems.append(f'{DEMO_INDEX}: 缺少指向 {name} 的链接')



def check_icon_previews(problems):
    preview_path = DEMO_DIR / 'icons.html'
    if not ICON_FILE.is_file() or not preview_path.is_file():
        return
    try:
        symbols = ET.parse(ICON_FILE).getroot().findall('.//{*}symbol')
        markup = preview_path.read_text(encoding='utf-8')
        previews = [
            (name, ET.fromstring(svg))
            for svg, name in re.findall(
                r'(<svg\b[^>]*class="ico-draw"[^>]*>(?:(?!</svg>).)*</svg>)\s*<code>([^<]+)</code>',
                markup, re.S,
            )
        ]
    except ET.ParseError as error:
        problems.append(f'图标 SVG 解析失败：{error}')
        return

    assets = {symbol.get('id'): symbol for symbol in symbols}
    examples = dict(previews)
    if None in assets or len(assets) != len(symbols):
        problems.append(f'{ICON_FILE}: 图标 ID 缺失或重复')
    if len(examples) != len(previews):
        problems.append(f'{preview_path}: 图标预览 ID 重复')
    for name in sorted(set(REQUIRED_ICONS) - assets.keys()):
        problems.append(f'{ICON_FILE}: 缺少图标 id="{name}"')
    for name in sorted(assets.keys() - examples.keys(), key=str):
        problems.append(f'{preview_path}: 缺少图标预览 {name}')
    for name in sorted(examples.keys() - assets.keys()):
        problems.append(f'{preview_path}: 图标预览 {name} 未在图标库登记')

    def geometry(element):
        return [(child.tag.split('}')[-1], child.attrib, geometry(child)) for child in element]

    visual_attrs = ('viewBox', 'fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin')
    tokens_path = DESIGN_DIR / 'tokens.css'
    if tokens_path.is_file():
        stroke = re.search(r'--ui-icon-stroke-width\s*:\s*(\d+(?:\.\d+)?)\s*;', tokens_path.read_text(encoding='utf-8'))
        if stroke is None:
            problems.append(f'{tokens_path}: 缺少无单位的图标线宽 Token')
        else:
            expected = {
                'viewBox': '0 0 24 24', 'fill': 'none', 'stroke': 'currentColor',
                'stroke-width': stroke.group(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round',
            }
            for symbol in symbols:
                if any(symbol.get(attr) != value for attr, value in expected.items()):
                    problems.append(f'{ICON_FILE.name}: {symbol.get("id")} 未使用统一细线图标绘制属性')
            allowed = {stroke.group(1), 'var(--ui-icon-stroke-width)'}
            for path in [ICON_FILE, *sorted(DEMO_DIR.glob('*.html'))]:
                text = path.read_text(encoding='utf-8')
                for found in re.findall(r'stroke-width="([^"]+)"', text):
                    if found not in allowed:
                        problems.append(f'{path.name}: 图标线宽 "{found}" 偏离细线 Token {stroke.group(1)}')
                for found in re.findall(r'stroke-width\s*:\s*([^;}]+)', text):
                    value = found.strip()
                    if value not in allowed:
                        problems.append(f'{path.name}: CSS 图标线宽 {value} 偏离细线 Token {stroke.group(1)}')
    for name in sorted(assets.keys() & examples.keys()):
        if (geometry(assets[name]) != geometry(examples[name]) or
                any(assets[name].get(attr) != examples[name].get(attr) for attr in visual_attrs)):
            problems.append(f'{preview_path}: {name} 的几何或绘制属性与图标库不一致')


def main():
    problems = []
    notices = []
    design = DESIGN_DIR / 'DESIGN.md'
    if not design.is_file():
        print(f'{design}: 缺失')
        return 1
    txt = design.read_text(encoding='utf-8')
    heads = re.findall(r'^## (\d+)\.\s+(.+)$', txt, re.M)
    titles = [h[1].strip() for h in heads]
    for i, req in enumerate(REQUIRED, 1):
        actual = titles[i - 1] if i <= len(titles) else '缺失'
        if actual != req:
            problems.append(f'§{i} 应为「{req}」，实际「{actual}」')
    # 兼容旧版第十章。
    legacy_history = (len(titles) == len(REQUIRED) + 1
                      and heads[-1][0] == '10' and titles[-1] == '版本记录')
    if len(titles) != len(REQUIRED) and not legacy_history:
        problems.append(f'二级章节数量 {len(titles)}，应为 {len(REQUIRED)}（可保留旧版 §10 版本记录）')
    for m in MODULES:
        if not (DESIGN_DIR / m).is_file():
            problems.append(f'缺少 {DESIGN_DIR / m}')
    if not ICON_FILE.is_file():
        problems.append(f'缺少 {ICON_FILE}')

    check_doc_lines(problems, notices)

    for f in ROOT_FILES:
        if not (DESIGN_DIR / f).is_file():
            problems.append(f'{DESIGN_DIR / f}: 缺失')
    for f in SCRIPTS:
        if not (DESIGN_DIR / 'scripts' / f).is_file():
            problems.append(f'{DESIGN_DIR / "scripts" / f}: 缺失')
    if not DEMO_INDEX.is_file():
        problems.append(f'{DEMO_INDEX}: 缺失')
    if not DEMO_DIR.is_dir():
        problems.append(f'{DEMO_DIR}: 目录缺失')
    else:
        surface_m = re.search(r'载体[*`]{0,2}[：:][*`\s]*(桌面|移动|自适应)', txt)
        surface = surface_m.group(1) if surface_m else '桌面'
        need_sidebar = surface in ('桌面', '自适应')
        need_tabbar = surface in ('移动', '自适应')
        for page, needles in DEMO_PAGES.items():
            path = DEMO_DIR / page
            if not os.path.isfile(path):
                problems.append(f'{path}: 缺失（固定页面集合见 demo.md §1）')
                continue
            with open(path, encoding='utf-8', errors='ignore') as fh:
                page_text = fh.read()
            extra = []
            if page == 'navigation.html':
                if need_sidebar:
                    extra.append('侧栏项')
                if need_tabbar:
                    extra.append('底栏')
            for needle in list(needles) + extra:
                if needle not in page_text:
                    problems.append(f'{path}: 缺少「{needle}」区块（固定结构见 demo.md §3）')
        # 条件页：DESIGN.md §1 声明站点形态为营销官网 / 混合 / 营销落地时，必含 marketing.html
        # 只认「站点形态：值」声明格式（值紧随冒号），避免说明文字等行内提及误触发
        need_marketing = bool(re.search(r'站点形态[*`]{0,2}[：:][*`\s]*(营销官网|混合|营销落地)', txt))
        check_demo_links(problems, need_marketing)
        if need_marketing:
            mk_path = DEMO_DIR / 'marketing.html'
            if not os.path.isfile(mk_path):
                problems.append(f'{mk_path}: 缺失（DESIGN.md §1 站点形态为营销 / 混合 / 营销落地，见 demo.md §3）')
            else:
                with open(mk_path, encoding='utf-8', errors='ignore') as fh:
                    mk_text = fh.read()
                for needle in ['Hero', '特性', '定价', 'CTA', '页脚']:
                    if needle not in mk_text:
                        problems.append(f'{mk_path}: 缺少「{needle}」区块（固定结构见 demo.md §3）')
        check_icon_previews(problems)

    print('STRUCTURE PROBLEMS:', len(problems))
    for p in problems:
        print(' -', p)
    if notices:
        print('LINE NOTICES:', len(notices))
        for n in notices:
            print(' -', n)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
