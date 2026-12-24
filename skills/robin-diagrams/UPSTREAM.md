# Upstream

本文件只记当前来源和本地差异；以前的版本说明和改动过程见 git 历史。

## 来源

- **zhangqian-silk/silk-hub**：https://github.com/zhangqian-silk/silk-hub/tree/0cbdc2f716b9dbc94f749a019666bbfadb7453d4/launch/skills ，2026-12-17 读取 `master` 提交 `0cbdc2f716b9dbc94f749a019666bbfadb7453d4`，MIT，Copyright (c) 2022 Zhang-000326（许可原文见下）。`SKILL.md`、`references/visual-primitives.md`、`references/common-patterns.md` 按 `diagram-design` 的同名文件改编，结构和内容基本照搬；90/10 中性底加单焦点强调色、禁止彩虹方框和装饰性数字角标取自 `frontend-design/SKILL.md`。2026-12-23 再核对 `master` 提交 `417ecf6600afa846dd04c00610b1d3a976b74035`（PR #35 `382eb71e6a40dbc855b97f78e038bdf0d50b8d15`），MIT。借鉴：同组图颜色含义一致、多线汇入合并整理。
- **一篇未公开技术文章的配图**：2026-12-17 对 13 张配图逐张取色，得到早期暖石点阵画布、白卡轻阴影、眉题和四种角色色；现只沿用白卡轻阴影和眉题，画布与色值已按下文改写。只取视觉参数，未复制图片。
- **arXiv:2504.12104**（*Logits DeConfusion with CLIP for Few-Shot Learning*，CC BY 4.0，https://arxiv.org/abs/2504.12104 ）：2026-12-23 对 Fig. 2 取色，得到主题“白底墨线”的深墨实线框、虚线分组，以及上下文、工具、警告三个角色的底色；其余角色色由本地补齐。只取视觉参数，未复制图片。

## 本地差异（当前）

- 上游里属于 Robin 全局禁用词表的词换成白话（流程或路径、拦截闸或守卫、启发、回路、收拢、并排对准、用量或液面、失效），其余措辞照旧。
- 复杂度分两档，取代上游与旧版本地的统一单图预算（2026-12-21 经 Robin 决定）：单机制图和前后对比图引导到约 5–9 个节点；全系统架构和半年规划全景不设节点上下限，改用结构检查（职责互不重复、各域参与带标签的跨域流向、能追出一条端到端路径、无孤立方阵和色块墙、桌面与 390px 下标签可读，否则拆图）。起因是旧的统一单元上限把一张 H1 规划图压成了 4 张大卡。对照表的「半年规划全景」一行和 `common-patterns.md` 第 10 节按此改写。
- 机理转译补充管道粗细、木桶短板、双泳道时序错位三种画法；模式 5 的序号改为不加底色的灰色小字。
- 上游要求颜色全部用宿主 CSS 变量；本地另加 `references/standalone-and-feishu.md`，给独立导出的画布、字体变量和十六进制色值，以及飞书画板交付规则。
- 不提供 HTML 模板、色板文件和静态检查脚本，验收只靠真实浏览器截图看图（2026-12-17 经 Robin 决定删除，同时删除来自 cathrynlavery/diagram-design 的全部内容和其 LICENSE）。
- 2026-12-23 经 Robin 决定：规划全景按已有、本期要做、探索项上色，不按 8 角色混涂；少写次级标签和说明文字，让布局和物象自己说话，取代旧版“每个组件一行职责”。
- 2026-12-23 经 Robin 决定升级 4 套主题：暖纸矿石改为净面暖米白画布加低饱和矿物色，观察与放行拉开色相；原“纯白粉彩”换成“白底墨线”，原“现代冷灰”换成“期刊双色”（无外框、顶栏粗线，松青对珊瑚，赭黄只标阈值和警告）；深色夜览色值不变，只把用户/入口改为中性暗卡。画布默认不画点阵。
- 同日：角色词典为 8 个角色，单张图最多启用 4 种角色色；用户/入口不再占暖黄色，改用中性卡配物象。
- 同日：`html5-block` 只用于技术拆解、评测对比或用户明确要交互的场合，高管汇报和规划评审只用 PNG 或原生画板。
- 同日：定量小图用同轴双折线标差值、等长横条分段标占比，折线用状态字色；没有实测数据不写数字，并标“示意”。

## silk-hub 许可文本

MIT License

Copyright (c) 2022 Zhang-000326

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
