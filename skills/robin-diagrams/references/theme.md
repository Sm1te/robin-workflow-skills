# 暖纸主题与 SVG 画法

默认只用这一套。用户指定纯白、期刊或深色时，改读 [other-themes.md](other-themes.md)。图嵌在有主题的网站里时，用网站自己的 CSS 变量。

## 颜色

| 部位 | 色值 |
| --- | --- |
| 画布底 / 外框 | `#faf7f1` / `#ded6c8` |
| 卡片底 / 边框 / 分组底 / 虚线 | `#ffffff` / `#d8d0c3` / `#f4efe6` / `#cfc5b6` |
| 主文字 / 副文字 / 连线 | `#2a241e` / `#63594f` / `#8a8075` |

| 含义 | 底 / 边 / 文字 |
| --- | --- |
| 用户、人工 | `#ffffff` / `#d8d0c3` / `#63594f` |
| 数据、存储、知识 | `#e3e8f4` / `#a7b5d6` / `#31466f` |
| 模型、Agent | `#eee6f1` / `#c3b0cc` / `#5a3b69` |
| 工具、执行 | `#f7e8d8` / `#dcae96` / `#86401f` |
| 观察、过滤 | `#dcebef` / `#9ec0c9` / `#235661` |
| 通过、本期重点 | `#e4eee0` / `#b7cfb0` / `#355c38` |
| 等待、警告 | `#fdf6e7` / `#d6a34a` / `#7d4e0d` |
| 失败、阻断 | `#f6dedd` / `#d9a09a` / `#8f2f2b` |

- **一种颜色只表示一个意思**，同一组图里保持一致，线型也一样。用颜色或线型区分两种以上含义时，放一行简短图例。
- 一张图最多 4 种含义色，其余用白卡。主文字用深色，多数连线用中性灰。
- 一张图先选一种用色：按组件类型，或按状态，默认不混用。按状态用时：白卡是已有，实线色框是本期要做，同色虚线框是探索项。

## 画布与字体

```css
:root {
  --font-sans: "Inter", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", "SFMono-Regular", ui-monospace, Menlo, Consolas, monospace;
}
body { background: transparent; margin: 0; }
/* min-width 等于 viewBox 宽：窄屏横向滚动，字号不缩到 12px 以下 */
.canvas { max-width: 980px; overflow-x: auto; }
.canvas svg { width: 100%; min-width: 960px; height: auto; display: block; }
```

```svg
<defs>
  <filter id="slug-shadow" x="-6%" y="-6%" width="112%" height="116%"><feDropShadow dx="0" dy="2" stdDeviation="3.5" flood-color="#1c1917" flood-opacity="0.045"/></filter>
</defs>
<!-- 净面画布加圆角外框 -->
<rect x="0.5" y="0.5" width="959" height="H" rx="18" fill="#faf7f1" stroke="#ded6c8" stroke-width="1.2"/>
```

- 画布净面，不画点阵。标题写在画布左上角。
- 截图前用 `fc-match "Inter"`、`fc-match "Noto Sans CJK SC:weight=bold"` 确认字体存在，缺了先装到 `~/.local/share/fonts/`。图标用 `<path>` 画，不用几何字符。
- 页面 CSS 写了 `svg text { fill: ... }` 时会盖住 `fill` 属性，单个文字上色改用 `style="fill:..."`。

## 几何

1. `viewBox` 宽 800–960，坐标落在 4px 网格。原理图和流程图的步骤间留 56–72px，架构图、版图和路线图的模块间留 16–32px。
2. 先画背景和分隔，再画连线，最后画图形和文字，线不穿过图形。
3. 折线圆角 6–8，平行线间距至少 12px。多条线汇到同一边时，挂点均匀分开，并留 64px 以上的过渡宽度。
4. 线上文字放在断开的线段中间。文字、图标与边框和连线保持距离；分组标题放在框内留白或框外，不压在边框上。
5. 每个色块都要有名称或图标，不留含义不明的空块。
6. `<svg role="img" aria-labelledby="<slug>-t <slug>-d">`，`<title>` 放第一个，`<desc>` 写图讲了什么；marker、filter 的 id 加同一前缀。
