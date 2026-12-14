#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Token 类目完整性 + z-index 层级排序 + 面层容器形状 + UA 重置：
1. 设计包的 tokens.css 必须覆盖脚本 REQUIRED 中的全部基础类目；
2. z 层级命名可识别、取值满足 导航 < 下拉 < 遮罩 < 模态 < 通知；
3. demo/*.html 中面层容器（菜单/下拉/Toast/弹窗等）不得声明 full 圆角，
   除非项目在 DESIGN.md 显式声明「胶囊签名 / 胶囊体系 / pill-signature」；
4. tokens.css 必须含 UA 重置全局块（box-sizing / body margin / 标题 / 表单外观与字体 / 列表）；
5. 主题块遵循 DESIGN.md「主题范围：浅色 / 深色 / 双主题」，未声明时要求双主题。

用法：python scripts/check_tokens.py（亦可从任意目录使用脚本路径调用）
退出码：0 通过，1 存在问题。
"""
import re
import os
import sys
from pathlib import Path

DESIGN_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = DESIGN_DIR
DEMO_DIR = DESIGN_DIR / 'demo'
TOKENS = DESIGN_DIR / 'tokens.css'

# (类目名, 命名关键词, 最少数量) —— 关键词对 token 名做小写包含匹配
REQUIRED = [
    ('文本层级', ('text', 'label', 'fg'), 3),
    ('背景层级', ('bg', 'surface', 'background'), 2),
    ('边框', ('border',), 1),
    ('主色', ('primary', 'brand', 'accent'), 3),
    ('成功状态', ('success',), 2),
    ('警告状态', ('warn', 'warning'), 2),
    ('危险状态', ('danger', 'error'), 2),
    ('焦点环', ('focus',), 1),
    ('禁用态', ('disabled', 'dimmed'), 2),
    ('遮罩/浮层底', ('mask', 'overlay'), 2),
    ('间距档', ('space', 'gap'), 4),
    ('圆角档', ('radius',), 3),
    ('阴影档', ('shadow',), 2),
    ('z-index 层级', ('z-', 'zindex', 'layer-'), 3),
    ('动效时长', ('duration', 'dur'), 2),
    ('缓动', ('ease',), 1),
    ('控件尺寸', ('size',), 3),
    ('边框宽度', ('hair', 'border-w', 'stroke'), 1),
    ('滚动条', ('scrollbar',), 1),
]

# z 层级（自下而上）：命名的 Token 必须落入其中一层，取值必须逐层递增。
Z_TIERS = [
    ('导航层', ('nav', 'header', 'appbar', 'sticky', 'topbar', 'toolbar')),
    ('下拉层', ('dropdown', 'popover', 'menu', 'select', 'tooltip', 'combobox', 'listbox')),
    ('遮罩层', ('mask', 'overlay', 'scrim', 'backdrop')),
    ('模态层', ('modal', 'dialog', 'drawer', 'sheet')),
    ('通知层', ('toast', 'notification', 'snackbar')),
]
Z_NAME_RE = re.compile(r'-(?:z|zindex|z-index|layer)-')
ALL_Z_KEYWORDS = ' / '.join(k for _, kws in Z_TIERS for k in kws)


def check_z_order(defs, problems):
    """静态校验 z 层级：命名可识别、同值禁止、低层最大值 < 高层最小值。"""
    tiers = {}
    for name, raw in defs.items():
        if not Z_NAME_RE.search(name):
            continue
        try:
            value = int(raw.strip())
        except ValueError:
            problems.append(f'z 层级 {name}: 值不是整数（{raw.strip()}）')
            continue
        matched = None
        for tier_name, kws in Z_TIERS:  # 升序扫描，多关键词命中取最高层
            if any(kw in name.lower() for kw in kws):
                matched = tier_name
        if matched is None:
            problems.append(f'z 层级 {name}: 命名不含层级关键词（{ALL_Z_KEYWORDS}）')
            continue
        tiers.setdefault(matched, []).append((name, value))

    seen = {}
    for items in tiers.values():
        for name, v in items:
            if v in seen:
                problems.append(f'z 层级 {name} 与 {seen[v]} 同值 {v}，各层必须互不相同')
            else:
                seen[v] = name

    for i in range(len(Z_TIERS)):
        for j in range(i + 1, len(Z_TIERS)):
            lo, hi = Z_TIERS[i][0], Z_TIERS[j][0]
            if lo not in tiers or hi not in tiers:
                continue
            lo_max = max(v for _, v in tiers[lo])
            hi_min = min(v for _, v in tiers[hi])
            if hi_min <= lo_max:
                problems.append(
                    f'z 层级排序错误：{hi}（最小 {hi_min}）必须整体高于 {lo}（最大 {lo_max}）；'
                    f'挂遮罩的容器低于遮罩层时，浮层会被蒙版盖住'
                )


def check_overlay_full(problems):
    """面层容器不得用 full 圆角（胶囊签名体系除外，须在 DESIGN.md 显式声明）。"""
    design = DESIGN_DIR / 'DESIGN.md'
    declared = False
    if os.path.isfile(design):
        txt = open(design, encoding='utf-8').read()
        declared = any(m in txt for m in ('胶囊签名', '胶囊体系', 'pill-signature'))
    if declared:
        return

    overlay_words = ('menu', 'dropdown', 'popover', 'palette', 'toast', 'snackbar',
                     'notification', 'combobox', 'listbox', 'modal', 'dialog',
                     'drawer', 'sheet', 'tooltip', 'select-panel')
    inner_suffixes = ('-item', '-option', '-title', '-entry', '-row', '-btn',
                      '-trigger', '-input', '-list', '-head', '-foot')
    demo_dir = DEMO_DIR
    if not os.path.isdir(demo_dir):
        return
    for fname in sorted(os.listdir(demo_dir)):
        if not fname.endswith('.html'):
            continue
        html = open(os.path.join(demo_dir, fname), encoding='utf-8', errors='ignore').read()
        for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', html):
            if 'full' not in body and '999' not in body and 'pill' not in body.lower():
                continue
            m = re.search(r'border(?:-radius)?\s*:\s*([^;]*)', body)
            if not m:
                continue
            value = m.group(1)
            is_full = bool(re.search(r'full|pill', value)) or '999' in value
            if not is_full:
                continue
            for simple in sel.split(','):
                cm = re.search(r'\.([\w-]+)', simple)
                if not cm:
                    continue
                cls = cm.group(1).lower()
                if any(w in cls for w in overlay_words) and not cls.endswith(inner_suffixes):
                    problems.append(
                        f'{demo_dir / fname}: 面层容器 .{cm.group(1)} 声明 full 圆角；'
                        f'非胶囊体系面层容器只用档位圆角（见 inference §5 full 准入制），'
                        f'若项目为胶囊签名体系请在 DESIGN.md §1 显式声明'
                    )
                    break


def check_scrollbar_arrows(css, problems):
    """滚动条自绘块必须显式去掉箭头按钮：::-webkit-scrollbar-button 清零或 display:none。
    自定义滚动条规则存在时，Chromium 会退回旧式渲染，默认带上下箭头。"""
    if '::-webkit-scrollbar-button' not in css:
        problems.append(
            '滚动条：缺 ::-webkit-scrollbar-button 清零规则，'
            'Chromium 自定义滚动条会渲染上下箭头（应 display:none 或宽高 0）'
        )
        return
    for m in re.finditer(r'[^{}]*::-webkit-scrollbar-button[^{}]*\{([^}]*)\}', css):
        body = m.group(1)
        if re.search(r'display\s*:\s*none', body) or re.search(r'(width|height)\s*:\s*0', body):
            return
    problems.append('滚动条：::-webkit-scrollbar-button 未清零（需 display:none 或 width/height:0）')


def _strip_supports_blocks(css):
    """去掉所有 @supports 整块（允许一层嵌套规则），返回剩余文本。"""
    out = []
    i = 0
    while True:
        j = css.find('@supports', i)
        if j < 0:
            out.append(css[i:])
            break
        out.append(css[i:j])
        k = css.find('{', j)
        if k < 0:
            out.append(css[j:])
            break
        depth = 1
        k += 1
        while k < len(css) and depth:
            if css[k] == '{':
                depth += 1
            elif css[k] == '}':
                depth -= 1
            k += 1
        i = k
    return ''.join(out)


def check_scrollbar_engines(css, problems):
    """标准属性（scrollbar-width/color）只能放在 @supports not selector(::-webkit-scrollbar)
    块内兜底 Firefox：Chromium 121+ 标准属性优先于 WebKit 伪元素，同设会让
    Chromium 退回自带上下箭头的 thin 滚动条，button 清零规则随之失效。"""
    if '::-webkit-scrollbar' not in css:
        return
    std_re = re.compile(r'scrollbar-(width|color)\s*:')
    stripped = _strip_supports_blocks(css)
    if std_re.search(stripped):
        problems.append(
            '滚动条：scrollbar-width/color 与 ::-webkit-scrollbar 同设——Chromium 121+ 标准属性优先，'
            '会退回自带上下箭头的滚动条；标准属性只能放在 '
            '@supports not selector(::-webkit-scrollbar) 块内兜底 Firefox'
        )
    elif std_re.search(css) and 'not selector(::-webkit-scrollbar)' not in css:
        problems.append('滚动条：标准属性所在的 @supports 条件不是 not selector(::-webkit-scrollbar)，无法正确分流引擎')


def _rule_has(css, selector_pat, prop_pat):
    """selector_pat 出现在某规则选择器中，且该规则块含 prop_pat。"""
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        if re.search(selector_pat, m.group(1)) and re.search(prop_pat, m.group(2)):
            return True
    return False


def check_ua_reset(css, problems):
    """tokens.css 必须含 UA 重置全局块，页面才不会露出浏览器默认样式。"""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    if not re.search(r'box-sizing\s*:\s*border-box', css):
        problems.append('元素默认样式：缺 box-sizing: border-box（须写进 tokens.css 全局重置块）')
    if not re.search(r'(?:-webkit-)?appearance\s*:\s*none', css):
        problems.append('元素默认样式：缺 appearance: none（表单控件须重置后自绘）')
    if not (_rule_has(css, r'\bhtml\b', r'margin\s*:\s*0') or
            _rule_has(css, r'\bbody\b', r'margin\s*:\s*0')):
        problems.append('元素默认样式：html/body 未清零 UA margin')
    if not (_rule_has(css, r'\bbutton\b', r'font(?:-family)?\s*:\s*inherit') and
            _rule_has(css, r'\binput\b', r'font(?:-family)?\s*:\s*inherit')):
        problems.append('元素默认样式：button/input 未 font: inherit（UA 表单字体不继承）')
    if not _rule_has(css, r'\bh[1-6]\b', r'margin\s*:\s*0'):
        problems.append('元素默认样式：标题未清零 UA margin（字号须改走排版 Token）')
    if not re.search(r'list-style\s*:\s*none', css):
        problems.append('元素默认样式：缺 list-style: none（UI 列表会露出 UA 项目符号与缩进）')


def declared_theme_scope(problems):
    """只继承 DESIGN.md 的明确范围；未声明的新规范默认双主题。"""
    design = DESIGN_DIR / 'DESIGN.md'
    if not design.is_file():
        return '双主题'
    text = design.read_text(encoding='utf-8')
    # 文档中的围栏示例不能替代实际声明。
    text = re.sub(r'^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$', '', text, flags=re.M | re.S)
    values = re.findall(
        r'^[ \t]*(?:[-*][ \t]+)?(?:\*\*|`)?主题范围(?:\*\*|`)?[ \t]*[：:][ \t]*([^\r\n]*)$',
        text, re.M)
    if not values:
        return '双主题'
    values = [value.strip().strip('*`').strip() for value in values]
    if any(value not in ('浅色', '深色', '双主题') for value in values):
        problems.append(f'{design}: 主题范围声明无效（{values!r}，仅允许浅色 / 深色 / 双主题）')
        return None
    if len(set(values)) != 1:
        problems.append(f'{design}: 主题范围声明冲突（{values!r}）')
        return None
    return values[0]


def check_theme_blocks(css, problems):
    """按已声明范围检查实际 Token 块，注释示意或空块不能算主题产物。"""
    scope = declared_theme_scope(problems)
    if scope is None:
        return
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    themes = set()
    has_root = False
    for selector, body in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
        if not re.search(r'--[\w-]+\s*:\s*[^;\s}]+', body):
            continue
        for part in selector.split(','):
            part = part.strip()
            if part == ':root':
                has_root = True
                themes.add('浅色')
            if re.search(r'\[data-theme\s*=\s*[\"\']?light[\"\']?\s*\]', part):
                themes.add('浅色')
            if re.search(r'\[data-theme\s*=\s*[\"\']?dark[\"\']?\s*\]', part):
                themes.add('深色')
    if scope == '浅色':
        if not has_root:
            problems.append(f'{TOKENS}: 浅色主题范围缺少 :root 基础 Token 块（须含变量声明）')
        return
    if scope == '深色':
        if not has_root and '深色' not in themes:
            problems.append(f'{TOKENS}: 深色主题范围缺少可用初始 Token 块（:root 或 [data-theme="dark"]，须含变量声明）')
        return
    for theme, selector in (('浅色', ':root 或 [data-theme="light"]'),
                            ('深色', '[data-theme="dark"]')):
        if theme not in themes:
            problems.append(f'{TOKENS}: 缺少{theme}主题 Token 块（{selector}，须含变量声明）')


def main():
    if not os.path.isfile(TOKENS):
        print(f'{TOKENS}: 缺失')
        return 1
    css = open(TOKENS, encoding='utf-8').read()
    defs = dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+)', css))
    names = list(defs)
    lower = [n.lower() for n in names]

    problems = []
    for category, keywords, minimum in REQUIRED:
        count = sum(1 for n in lower if any(k in n for k in keywords))
        if count < minimum:
            problems.append(
                f'{category}: 仅 {count} 个（需 ≥ {minimum}），'
                f'命名需含关键词之一：{" / ".join(keywords)}'
            )

    check_theme_blocks(css, problems)
    check_z_order(defs, problems)
    check_overlay_full(problems)
    check_scrollbar_arrows(css, problems)
    check_scrollbar_engines(css, problems)
    check_ua_reset(css, problems)

    print('TOKEN CATEGORIES:', len(REQUIRED), 'DEFINED:', len(names))
    print('TOKENS PROBLEMS:', len(problems))
    for p in problems:
        print(' -', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
