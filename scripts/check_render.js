/* UI 渲染统一校验：全量生成 UI 后，把本文件内容整体粘贴到浏览器控制台执行。
   逐行输出 PASS / FAIL；任一 FAIL 修样式后整段重跑，不全绿不交付。
   检查项：1 横向溢出 · 2 禁用态对比度 · 3 同列行宽与相邻间隙 · 4 空滚动槽 ·
   5 浮层被全屏遮罩盖住 · 6 形状族统一（按钮 / 浮层容器全圆与档位圆角不并存） ·
   7 弹层锚定包含块（absolute 弹层落在触发器附近而非远处祖先） ·
   8 盒外焦点环无裁切残影 · 9 贴边装饰线不随圆角弯曲 · 10 输入框与容器同底隐形 ·
   11 行内文本垂直居中（Range 字形级，抓非对称 padding） ·
   12 元素默认样式（box-sizing / body margin / 可见表单控件 appearance:none） ·
   13 贴边装饰竖条（伪元素贴左右缘宽 ≤6px 彩条 / 元素左右边框 ≥3px 或 ≥2px 强调色；
      <html data-decoration-lines="allowed"> 豁免——仅限访谈显式选择装饰线手法的项目） ·
   14 复合输入组件重复焦点（容器 :focus-within 已表达焦点时内层输入再画焦点环；
      复合场景下直角焦点环嵌圆角容器即报） ·
   15 图标尺寸失控（class 含 ico 的 svg 渲染宽或高 >96px——.ico 页级基类缺失） ·
   16 单行控件内容溢出（input / select-trigger / combobox / aria-haspopup 内容换行或
      scrollHeight 超出控件高度——值容器须 nowrap + min-width:0 + ellipsis） */
(function () {
  const out = [];
  const say = (ok, name, d) => out.push((ok ? 'PASS ' : 'FAIL ') + name + (ok || !d ? '' : '：' + d));
  const lum = (c) => { const m = c.match(/\d+/g); if (!m) return null;
    const [r, g, b] = m.slice(0, 3).map(Number);
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const cr = (a, b) => { const x = lum(a), y = lum(b);
    return x == null || y == null ? null : (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const hostName = (el) => typeof el.className === 'string'
    ? (el.className.trim().split(/\s+/)[0] || el.tagName.toLowerCase()) : el.tagName.toLowerCase();

  // 1 横向溢出
  say(document.documentElement.scrollWidth <= window.innerWidth, '无横向溢出',
      document.documentElement.scrollWidth + '>' + window.innerWidth);

  // 2 禁用态文字可辨（有效对比度 ≥ 3:1，透明度按合成色算）
  document.querySelectorAll('[disabled]').forEach((el) => {
    if (!el.textContent.trim() || el.getBoundingClientRect().width === 0) return;
    const ratio = cr(getComputedStyle(el).color, getComputedStyle(el).backgroundColor);
    if (ratio != null) say(ratio >= 3, '禁用态对比度≥3:1(' + el.tagName.toLowerCase() + ')', ratio.toFixed(2));
  });

  // 3 同列重复行：宽度一致 + 相邻间隙 > 0（有圆角且有 hover 底色的行）。
  //    只测「同列」——两元素 x 区间有交集（纵向堆叠）才比较；水平排列（按钮组，x 不交）跳过。
  const groups = new Map();
  document.querySelectorAll('body *').forEach((el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 40 || r.height < 12 || !el.className || el.children.length > 0) return;
    const cs = getComputedStyle(el);
    if (parseFloat(cs.borderTopLeftRadius) <= 0) return;
    if (cs.cursor !== 'pointer' && el.tagName !== 'A' && el.tagName !== 'BUTTON') return;
    const key = (el.parentElement || document.body).className + '|' + el.className;
    (groups.get(key) || groups.set(key, []).get(key)).push(el);
  });
  groups.forEach((els) => {
    if (els.length < 2) return;
    const name = (els[0].className || '').toString().split(' ')[0];
    // 相邻且同列（x 有交）的元素对才测纵向间隙
    const pairs = [];
    for (let i = 1; i < els.length; i++) {
      const a = els[i - 1].getBoundingClientRect(), b = els[i].getBoundingClientRect();
      const xOverlap = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      if (xOverlap > 0 && b.top >= a.bottom) pairs.push([a, b]);
    }
    if (!pairs.length) return;
    const gap = Math.round(pairs[0][1].top - pairs[0][0].bottom);
    say(gap > 0, '相邻行间隙>0(' + name + ')', gap + 'px');
    say(new Set(els.map((e) => Math.round(e.getBoundingClientRect().width))).size === 1,
        '同列行宽一致(' + name + ')');
  });

  // 4 空滚动槽：不滚动的容器不占轨道（scrollbar-gutter: stable 的常滚容器豁免）
  document.querySelectorAll('*').forEach((el) => {
    const cs = getComputedStyle(el);
    if (cs.overflowY !== 'auto' && cs.overflowY !== 'scroll') return;
    if (el.scrollHeight > el.clientHeight) return;
    if (cs.scrollbarGutter === 'stable') return;
    const b = parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth);
    if (el.offsetWidth - el.clientWidth - b > 4)
      say(false, '不滚动却留空槽(' + (el.className || el.tagName) + ')');
  });

  // 5 浮层不得被全屏遮罩盖住：可见的 fixed/absolute 浮层（菜单 / 下拉 / 命令面板 / Toast）
  //    中心点若命中的是近全屏元素（遮罩），即为层级错误——挂遮罩的容器必须高于遮罩层
  const floatRe = /(menu|dropdown|popover|tooltip|palette|toast|snackbar|notification|combobox|listbox)/i;
  const maskW = window.innerWidth * 0.95, maskH = window.innerHeight * 0.95;
  document.querySelectorAll('body *').forEach((el) => {
    const cls = typeof el.className === 'string' ? el.className : '';
    const role = el.getAttribute && el.getAttribute('role') ? el.getAttribute('role') : '';
    if (!floatRe.test(cls + ' ' + role)) return;
    const cs = getComputedStyle(el);
    if (cs.position !== 'fixed' && cs.position !== 'absolute') return;  // 静态元素被模态压暗属正常
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) return;
    const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (!top || top === el || el.contains(top) || top.contains(el)) return;
    const tr = top.getBoundingClientRect();
    if (tr.width >= maskW && tr.height >= maskH)
      say(false, '浮层被全屏遮罩盖住(' + (cls.trim().split(/\s+/)[0] || role) + ')');
  });

  // 6 形状族统一：按钮族与浮层容器族各自只能有一个形状族——
  //    「全圆/胶囊」与「固定圆角档」在同族并存即分裂。胶囊体系（全族统一 full）不报。
  //    full 判定：圆角 ≥ min(宽,高)/2（视觉全圆）或 ≥ 100px。
  const shapeGroups = { '浮层容器': [], '按钮': [] };
  document.querySelectorAll('body *').forEach((el) => {
    const cls = typeof el.className === 'string' ? el.className : '';
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const rad = parseFloat(cs.borderTopLeftRadius) || 0;
    if (!rad) return;
    const isFull = rad >= Math.min(r.width, r.height) / 2 || rad >= 100;
    const hasLift = cs.boxShadow !== 'none' || cs.backgroundColor !== 'rgba(0, 0, 0, 0)';
    if (floatRe.test(cls) && r.width >= 80 && r.height >= 24 && hasLift)
      shapeGroups['浮层容器'].push({ cls, rad, isFull });
    else if (/(^|\s)(btn|button)/i.test(cls) && r.height >= 20 && r.height <= 56 && r.width <= 320)
      shapeGroups['按钮'].push({ cls, rad, isFull });
  });
  Object.entries(shapeGroups).forEach(([g, items]) => {
    const full = items.filter((i) => i.isFull), tier = items.filter((i) => !i.isFull);
    if (!full.length || !tier.length) return;
    const fname = (full[0].cls.trim().split(/\s+/)[0] || '元素');
    say(false, '形状族分裂(' + g + ')：' + fname + ' 全圆 ' + Math.round(full[0].rad) +
        'px 与 ' + Math.round(tier[0].rad) + 'px 圆角并存；同族只能有一个形状族，胶囊须全族统一才合法');
  });

  // 7 弹层锚定包含块：absolute 弹层（menu/dropdown/popover 等命名）必须落在其触发器
  //    （或挂载容器）附近——top/bottom 100%±gap 锚定语义。弹层矩形与最近的静态祖先内容区
  //    相距过远（> 40% 视口）即包含块逃逸。仅检查可见的展开态弹层。
  document.querySelectorAll('body *').forEach((el) => {
    const cls = typeof el.className === 'string' ? el.className : '';
    if (!floatRe.test(cls) || /stack|wrap|anchor|group|row|list/.test(cls)) return;
    const cs = getComputedStyle(el);
    if (cs.position !== 'absolute') return;
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const r = el.getBoundingClientRect();
    if (r.width < 40 || r.height < 12) return;
    // 逃逸判定：弹层大部分在视口外（含块逃逸的典型结局）
    const outOfViewport = r.bottom < 0 || r.top > window.innerHeight || r.right < 0 || r.left > window.innerWidth;
    if (outOfViewport)
      say(false, '弹层逃逸视口外(' + (cls.trim().split(/\s+/)[0] || el.tagName) +
          ')：挂载容器缺 position:relative，弹层锚到远处定位祖先——补包含块或 portal');
  });

  // 8 盒外焦点环裁切残影：滚动态元素带非 none 的盒外 box-shadow，且其 1px 外扩矩形
  //    超出最近的 overflow 裁切祖先（或视口）——环被裁即残影/截断。焦点表达应盒内化。
  document.querySelectorAll('body *').forEach((el) => {
    if (el !== document.activeElement) return;
    const cs = getComputedStyle(el);
    const sh = cs.boxShadow;
    if (!sh || sh === 'none') return;
    // 提取 spread（最后一个长度段）；外扩 ring 才在盒外
    const lens = sh.match(/-?[0-9.]+px/g);
    if (!lens || lens.length < 4) return;
    const spread = parseFloat(lens[3]);
    if (spread <= 0) return;
    const r = el.getBoundingClientRect();
    const outer = { l: r.left - spread, t: r.top - spread, r: r.right + spread, b: r.bottom + spread };
    // 找最近的裁切祖先，逐边检查环是否越出
    let anc = el.parentElement, clipRect = null;
    while (anc && anc !== document.body) {
      const acs = getComputedStyle(anc);
      if (/(auto|hidden|clip)/.test(acs.overflow + acs.overflowX + acs.overflowY)) { clipRect = anc.getBoundingClientRect(); break; }
      anc = anc.parentElement;
    }
    const clipped = clipRect
      ? outer.l < clipRect.left - 0.5 || outer.t < clipRect.top - 0.5 || outer.r > clipRect.right + 0.5 || outer.b > clipRect.bottom + 0.5
      : outer.l < 0 || outer.t < 0 || outer.r > window.innerWidth || outer.b > window.innerHeight;
    if (clipped)
      say(false, '焦点环被裁切(' + (el.className || el.tagName) +
          ')：盒外 ring 无绘制空间（overflow 祖先或视口）——改盒内焦点表达（caret / focus-within）');
  });

  // 9 贴边装饰线不跨圆角：激活态元素用 inset 阴影画贴边线（x 偏移 0、y 偏移 = ±线宽、
  //    spread 0）且自身有圆角——阴影随圆角弯曲成弧线。要求 radius 0 或改伪元素画线。
  //    注意 inset 底边线在计算值里是负 y 偏移（inset 0 -2px = y:-2，阴影从底边向内）。
  document.querySelectorAll('body *').forEach((el) => {
    const cs = getComputedStyle(el);
    const sh = cs.boxShadow;
    if (!sh || sh === 'none' || !sh.includes('inset')) return;
    const rad = Math.max(parseFloat(cs.borderBottomLeftRadius) || 0, parseFloat(cs.borderBottomRightRadius) || 0);
    if (rad <= 0) return;
    // 逐段解析 inset 阴影：贴边线 = x 偏移 0、y 偏移 ±≤4px、spread 0（或省略）
    sh.split(/,(?![^(]*\))/).forEach((seg) => {
      if (!seg.includes('inset')) return;
      const lens = (seg.match(/-?[0-9.]+px/g) || []).map(parseFloat);
      if (lens.length < 2) return;
      const [ox, oy, blur, spread] = lens;
      const noSpread = lens.length === 2 || spread === 0;
      const noBlur = lens.length === 2 || blur === 0;
      if (ox === 0 && oy !== 0 && Math.abs(oy) <= 4 && noSpread && noBlur)
        say(false, '装饰线跨圆角(' + (typeof el.className === 'string' ? el.className.trim().split(/\s+/)[0] : el.tagName) +
            ')：inset y' + oy + 'px 贴边线随 ' + rad + 'px 圆角弯曲成弧线——容器 radius 0 或改伪元素画线');
    });
  });

  // 10 输入框与容器同底隐形：无边框策略靠底色差辨认输入位——非禁用、非透明底、非聚焦的
  //    input/textarea，若其 backgroundColor 与最近非透明背景祖先相同，即同底叠加（输入位隐形）。
  //    聚焦态换底（bg-surface + 描边）不算；透明底输入（叠层镜像等）跳过。
  document.querySelectorAll('input, textarea').forEach((el) => {
    if (el.disabled || document.activeElement === el) return;
    const r = el.getBoundingClientRect();
    if (r.width < 20 || r.height < 10) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const selfBg = cs.backgroundColor;
    if (!selfBg || selfBg === 'rgba(0, 0, 0, 0)' || selfBg === 'transparent') return;
    let anc = el.parentElement, ancBg = null;
    while (anc && anc !== document.body) {
      const acs = getComputedStyle(anc);
      if (parseFloat(acs.opacity) === 0) { anc = anc.parentElement; continue; }
      const bg = acs.backgroundColor;
      if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') { ancBg = bg; break; }
      anc = anc.parentElement;
    }
    if (ancBg && ancBg === selfBg)
      say(false, '输入框与容器同底隐形(' + (typeof el.className === 'string' ? el.className.trim().split(/\s+/)[0] : el.tagName) +
          ')：无边框输入的父容器必须与其有底色差（bg-field 输入落在 surface/base 上）');
  });

  // 11 行内文本垂直居中：带底部分隔线的单行（高度 ≥ 24px、flex 居中行）内，
  //    最长文本节点的字形中心与行 border-box 中心偏差 > 2.5px 即偏上/偏下——
  //    典型根因是非对称 padding（如 padding: 0 0 8px 把余量全压到分隔线一侧），
  //    元素盒居中正确而字形偏移，盒级测量测不出，必须 Range 量字形。
  document.querySelectorAll('body *').forEach((el) => {
    const r = el.getBoundingClientRect();
    if (r.height < 24 || r.height > 60 || r.width < 80) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    if (!getComputedStyle(el).borderBottomWidth || parseFloat(getComputedStyle(el).borderBottomWidth) < 1) return;
    if (/(auto|hidden|scroll)/.test(getComputedStyle(el).overflowY)) return; // 滚动容器标题行跳过
    // 取最长直接文本节点
    let best = null, bestLen = 0;
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.textContent.trim().length > 3 && n.parentElement === el ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT),
    });
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (n.textContent.trim().length > bestLen) { best = n; bestLen = n.textContent.trim().length; }
    }
    if (!best) return;
    const range = document.createRange();
    range.selectNodeContents(best);
    const tr = range.getBoundingClientRect();
    if (!tr.height) return;
    const off = Math.abs((tr.top + tr.height / 2) - (r.top + r.height / 2));
    if (off > 2.5)
      say(false, '行内文本未垂直居中(' + (typeof el.className === 'string' ? el.className.trim().split(/\s+/)[0] : el.tagName) +
          ')：字形中心偏 ' + Math.round(off * 10) / 10 + 'px（多为非对称 padding，上下余量应均衡）');
  });

  // 12 元素默认样式：body 须 border-box 且无 UA margin；可见表单控件须 appearance:none。
  const bcs = getComputedStyle(document.body);
  if (bcs.boxSizing !== 'border-box')
    say(false, '未重置 box-sizing', bcs.boxSizing + '（须 border-box，写进 tokens.css 全局块）');
  const bm = parseFloat(bcs.marginTop) || 0;
  if (bm > 0)
    say(false, 'body 残留 UA margin', bm + 'px（html/body 须 margin:0）');
  document.querySelectorAll('button, input, textarea, select').forEach((el) => {
    const type = (el.getAttribute('type') || '').toLowerCase();
    if (type === 'hidden' || type === 'file') return;
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const app = (cs.getPropertyValue('appearance') || cs.getPropertyValue('-webkit-appearance') || '').trim();
    if (app && app !== 'none')
      say(false, '未重置 UA 外观(' + el.tagName.toLowerCase() + (type ? '[type=' + type + ']' : '') + ')',
          app + '（须 appearance:none 后自绘）');
  });

  // 13 贴边装饰竖条：装饰线是决策型手法，未显式选择不得出现（interview.md 装饰线纪律）——
  //    伪元素（::before/::after）绝对定位贴左/右缘、宽 ≤6px、高 ≥8px、非透明彩底；
  //    或元素自身左/右边框 ≥3px，或 ≥2px 且为强调色（色度 >30 的彩色，中性灰结构线不算）。
  //    显式选择装饰线手法的项目在 <html data-decoration-lines="allowed"> 声明豁免。
  if (document.documentElement.dataset.decorationLines !== 'allowed') {
    const chroma = (c) => { const m = c.match(/\d+/g); if (!m || m.length < 3) return 0;
      const [r, g, b] = m.slice(0, 3).map(Number);
      return Math.max(r, g, b) - Math.min(r, g, b); };
    document.querySelectorAll('body *').forEach((el) => {
      const name = typeof el.className === 'string'
        ? (el.className.trim().split(/\s+/)[0] || el.tagName.toLowerCase()) : el.tagName.toLowerCase();
      ['::before', '::after'].forEach((pseudo) => {
        const cs = getComputedStyle(el, pseudo);
        if (!cs.content || cs.content === 'none') return;
        if (cs.position !== 'absolute') return;
        if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
        const w = parseFloat(cs.width), h = parseFloat(cs.height);
        if (!(w > 0 && w <= 6 && h >= 8)) return;
        const bg = cs.backgroundColor;
        if (!bg || bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent') return;
        const l = parseFloat(cs.left), rgt = parseFloat(cs.right);
        if (!(l <= 2 || rgt <= 2)) return;
        if (chroma(bg) <= 30) return; // 中性结构线（引用条、分隔线）不算装饰
        say(false, '贴边装饰竖条(' + name + ' ' + pseudo + ')：未授权的 ' + w + 'px 贴边色条' +
            '——移除，或访谈显式选择装饰线手法后在 html 根元素声明 data-decoration-lines="allowed"');
      });
      const ecs = getComputedStyle(el);
      if (ecs.display === 'none' || ecs.visibility === 'hidden') return;
      [['左', parseFloat(ecs.borderLeftWidth), ecs.borderLeftColor, ecs.borderLeftStyle],
       ['右', parseFloat(ecs.borderRightWidth), ecs.borderRightColor, ecs.borderRightStyle]].forEach(([sd, bw, bc, bs]) => {
        if (!bw || bw < 2 || bs === 'none') return;
        if (bw < 3 && chroma(bc) <= 30) return; // <3px 且中性灰 = 结构边界
        say(false, '贴边装饰竖条(' + name + ' ' + sd + '边框 ' + bw + 'px)：未授权的侧边色条' +
            '——改 1px 结构边界，或访谈显式选择装饰线手法后在 html 根元素声明 data-decoration-lines="allowed"');
      });
    });
  }

  // 14 复合输入组件重复焦点：文本输入聚焦且自身画出焦点环（outline 可见或盒阴影环）时，
  //    若样式表里有 :focus-within 规则命中其祖先容器（容器已在表达焦点），内层不得重复
  //    画环——容器即输入位的复合组件（Composer、搜索栏等）焦点只由容器表达，内层
  //    outline:none；复合场景下内层焦点环还应跟随容器形状族，直角环嵌圆角容器即报。
  //    独立输入框（祖先无 :focus-within 规则）不受影响。
  (() => {
    const el = document.activeElement;
    if (!el || (el.tagName !== 'INPUT' && el.tagName !== 'TEXTAREA')) return;
    const type = (el.getAttribute('type') || '').toLowerCase();
    if (type === 'hidden' || type === 'file' || el.disabled || el.readOnly) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const ow = parseFloat(cs.outlineWidth) || 0;
    const hasOutline = ow >= 1 && cs.outlineStyle !== 'none' && cs.outlineStyle !== 'hidden';
    const hasShadow = cs.boxShadow && cs.boxShadow !== 'none';
    if (!hasOutline && !hasShadow) return;
    // 扫样式表找 :focus-within 规则（:focus-within 会命中所有祖先，必须看是否有规则附着）
    const fwSelectors = [];
    for (const sheet of document.styleSheets) {
      let rules;
      try { rules = sheet.cssRules; } catch (e) { continue; }
      for (const rule of rules) {
        if (rule.selectorText && rule.selectorText.includes(':focus-within'))
          fwSelectors.push(rule.selectorText);
      }
    }
    let focusHost = null, roundedHost = null;
    for (let anc = el.parentElement; anc && anc !== document.body; anc = anc.parentElement) {
      const rad = parseFloat(getComputedStyle(anc).borderTopLeftRadius) || 0;
      if (!roundedHost && rad > 0) roundedHost = { el: anc, name: hostName(anc), rad };
      if (!focusHost) {
        for (const sel of fwSelectors) {
          try { if (anc.matches(sel)) { focusHost = anc; break; } } catch (e) { /* 非法选择器跳过 */ }
        }
      }
    }
    if (!focusHost) return;
    say(false, '复合输入组件重复焦点(' + hostName(el) + ')：容器 ' + hostName(focusHost) +
        ' 已用 :focus-within 表达焦点，内层输入又画出焦点环——内层 outline:none，焦点只由容器表达');
    if (hasOutline && roundedHost && (focusHost === roundedHost.el || focusHost.contains(roundedHost.el))) {
      const ir = parseFloat(cs.borderTopLeftRadius) || 0;
      if (ir === 0)
        say(false, '焦点环不随形状族(' + hostName(el) + ')：直角焦点环嵌在 ' + roundedHost.name +
            ' 的 ' + roundedHost.rad + 'px 圆角容器内——焦点由容器表达，或内层圆角跟随容器');
    }
  })();

  // 15 图标尺寸失控：class 含 ico 的 svg 必须由页级基类给固定尺寸（LESSON-002 防线：
  //    无固有尺寸的 svg 按 CSS 默认拉伸数百像素，或以 flex:none 吃光行内空间把值挤成
  //    多行）。正常图标 16–24px；96px 阈值之上的 ico 即失控。
  document.querySelectorAll('svg').forEach((svg) => {
    const cls = (svg.getAttribute('class') || '').split(/\s+/);
    if (!cls.includes('ico')) return;
    const r = svg.getBoundingClientRect();
    if (r.width <= 96 && r.height <= 96) return;
    say(false, '图标尺寸失控(' + (cls[0] || 'svg') + ' ' + Math.round(r.width) + '×' + Math.round(r.height) +
        ')：.ico 页级基类缺失或未给固定尺寸——补 width/height:var(--icon-*)，无尺寸 svg 不得进 flex 行');
  });

  const iconStrokeWidth = Number(getComputedStyle(document.documentElement).getPropertyValue('--ui-icon-stroke-width'));
  let checkedIcons = 0;
  const invalidIcons = [];
  document.querySelectorAll('svg[viewBox="0 0 24 24"], svg.spin').forEach(svg => {
    const shapes = [...svg.querySelectorAll('path, circle, rect, line, polyline, polygon, ellipse')];
    if (!shapes.length && svg.querySelector('use')) return;
    checkedIcons++;
    const ring = svg.matches('.spin');
    const outlines = ring ? shapes.filter(shape => getComputedStyle(shape).stroke !== 'none') : shapes;
    const consistent = iconStrokeWidth > 0 && outlines.length > 0 && outlines.every(shape => {
      const style = getComputedStyle(shape);
      return style.stroke !== 'none' && style.fill === 'none' && parseFloat(style.strokeWidth) === iconStrokeWidth &&
        (ring || (style.strokeLinecap === 'round' && style.strokeLinejoin === 'round'));
    });
    if (!consistent) invalidIcons.push(svg.getAttribute('class') || svg.parentElement.getAttribute('aria-label') || 'svg');
  });
  if (checkedIcons) say(invalidIcons.length === 0, `细线图标轮廓一致（${checkedIcons} 个）`, invalidIcons.join('、'));

  // 16 单行控件内容溢出：输入框与自绘触发器内容必须单行且被控件高度容纳——内容换行或
  //    垂直溢出（scrollHeight 超出 clientHeight）即违规。常见根因：值容器缺
  //    nowrap + min-width:0 + ellipsis，或无尺寸图标挤占文本空间（见第 15 项）。
  document.querySelectorAll(
    'input, [aria-haspopup], [role="combobox"], [class*="select-trigger"], [class*="combobox"]').forEach((el) => {
    const type = (el.getAttribute && el.getAttribute('type') || '').toLowerCase();
    if (el.tagName === 'INPUT' && /^(hidden|file|checkbox|radio|range|color)$/.test(type)) return;
    const r = el.getBoundingClientRect();
    if (r.width < 20 || r.height < 10) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    if (el.scrollHeight > el.clientHeight + 2)
      say(false, '单行控件内容溢出(' + hostName(el) + ')：内容 ' + el.scrollHeight + 'px 高于控件 ' +
          el.clientHeight + 'px（值换行或被挤压）——值容器 nowrap + min-width:0 + ellipsis，图标用固定尺寸基类');
  });

  const fails = out.filter((l) => l.startsWith('FAIL')).length;
  console.log(out.join('\n') + (out.length ? '' : 'PASS 全部通过'));
  console.log(fails === 0 ? '== 渲染校验通过 ==' : '== 渲染校验 ' + fails + ' 项 FAIL，修复后整段重跑 ==');
})();
