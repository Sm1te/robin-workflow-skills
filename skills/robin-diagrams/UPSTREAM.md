# Upstream

本文件只记当前来源和本地差异；以前的版本说明和改动过程见 git 历史。

## 来源

- **zhangqian-silk/silk-hub**：https://github.com/zhangqian-silk/silk-hub/tree/0cbdc2f716b9dbc94f749a019666bbfadb7453d4/launch/skills ，2026-12-17 读取 `master` 提交 `0cbdc2f716b9dbc94f749a019666bbfadb7453d4`，MIT，Copyright (c) 2022 Zhang-000326（许可原文见下）。2026-12-29 重写前的规则按 `diagram-design` 的同名文件改编，结构和内容基本照搬；90/10 中性底加单焦点强调色、禁止彩虹方框和装饰性数字角标取自 `frontend-design/SKILL.md`。2026-12-23 再核对 `master` 提交 `417ecf6600afa846dd04c00610b1d3a976b74035`（PR #35 `382eb71e6a40dbc855b97f78e038bdf0d50b8d15`），MIT。借鉴：同组图颜色含义一致、多线汇入合并整理。
- **一篇未公开技术文章的配图**：2026-12-17 对 13 张配图逐张取色，得到早期暖石点阵画布、白卡轻阴影、眉题和四种角色色；现只沿用白卡轻阴影和眉题，画布与色值已按下文改写。只取视觉参数，未复制图片。
- **arXiv:2504.12104**（*Logits DeConfusion with CLIP for Few-Shot Learning*，CC BY 4.0，https://arxiv.org/abs/2504.12104 ）：2026-12-23 对 Fig. 2 取色，得到主题“白底墨线”的深墨实线框、虚线分组，以及上下文、工具、警告三个角色的底色；其余角色色由本地补齐。只取视觉参数，未复制图片。

## 本地差异（当前）

- 2026-12-29 经 Robin 决定，按图型重写：系统架构图、业务流程图、业务版图、规划与路线图、原理与改动对比图各一份规则，只读选中的那份。起因是上游规则为原理图而写，用到架构图和版图上会误判大框套小块、图例和阶段编号，也缺少突出主角的要求。
- 上游的画前三问、常见图形、形状表达变化、通篇方框判不合格等规则保留在 `references/mechanism.md`。同日核对 `master` 提交 `5389a73`（PR #36、#37），补入局部放大、双轨、机制配小图、改前改后样例、阶梯、反向对照、小场景对照、决策平面、硬上限墙、业务对象轮廓，以及放行检查的去向、标题不压边框、汇入间距、完整截图等检查。
- 不采用上游的统一节点和连线上限；只有原理图参考 5–9 个节点。
- 默认暖纸主题，画布不画点阵；颜色数量不限死为一处焦点，但一种颜色只表示一个意思。其余 3 套主题放 `references/other-themes.md`。
- 细节拆成能力小块，不写成说明文字；新的版图、路线图和架构图默认给三种不同布局。
- 2026-12-29 新旧两版各画五张图，由 Codex 盲评并审阅全文后补充：逐根箭头和交付项对照材料、可选步骤画成旁路、不同对象用不同外形、时序图和状态图归入业务流程图。
- 2026-12-29 Robin 从 10 题 20 张图里亲自挑选并写了理由：偏好起点清楚、按顺序读、版面松、两条路分得开、验收画成场景；不喜欢紧凑绕行的架构、转盘式版图、多条刻度叠放的路线图，以及一张图讲几个重点。据此补了对应规则。
- 样图不放进 Skill（Robin 认为容易过时）。不提供模板和静态检查脚本，靠真实浏览器截图检查。
- 飞书交付规则在 `references/feishu.md`。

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
