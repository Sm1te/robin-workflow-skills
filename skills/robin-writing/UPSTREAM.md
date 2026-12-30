# 外部参考来源

本文件只记当前来源和本地差异；以前的版本说明和改动过程见 git 历史。各来源均只借鉴思路，用本地措辞重写，未安装上游 Skill，未复制脚本或语料。

## 来源

- **larashero3-dotcom/lieflat-less-ai-tone**：https://github.com/larashero3-dotcom/lieflat-less-ai-tone ，2026-09-16 核对版本 `27d29232f10124db904ca9c0536d0b67cb3b2833`，MIT（许可原文见下）。借鉴：去套话时原意优先，保留状态和必要项目的正反改写示例。
- **zhangqian-silk/silk-hub** `launch/skills/writing/SKILL.md`：https://github.com/zhangqian-silk/silk-hub/tree/0cbdc2f716b9dbc94f749a019666bbfadb7453d4/launch/skills ，2026-12-17 读取 `master` 提交 `0cbdc2f716b9dbc94f749a019666bbfadb7453d4`，MIT，Copyright (c) 2022 Zhang-000326。借鉴：先建最小模型再切正交维度、不硬凑对称条数、去英文直译、只引一手来源、母语朗读复核。2026-12-23 再核对 `master` 提交 `417ecf6600afa846dd04c00610b1d3a976b74035`（PR #34 `d4683fd814df7d022b1208c04f2307e0861caa23`），MIT。借鉴：按因果层数拆长句；不采用硬字数上限。2026-12-29 再核对 `master` 提交 `5389a73`（含 PR #36、#38），MIT。借鉴：同一机制一章讲完、补充时整节重排、不挂孤立子标题、图紧跟导语且不连排；不采用其中默认用表格展开细节的写法。
- **未声明开源许可的社区中文写作参考**（5 份，2026-12-07 至 2026-12-23 阅读）：仅借鉴思路，全部用本地措辞原创重写，未复制任何原文、词表或脚本。
  - 用词：字面本义检验（不能按字面理解的比喻造词不写，也不从输入材料照抄黑话）；没有新信息的翻案套话只留判断；空泛免责改写成已查和待查的范围；内部编号换成能力名；保留 `p95`、`bad case`、`pp` 等通行指标词；替换研发生硬词。
  - 句子和标题：读着憋气的长句先补逗号，再考虑拆句；标题不硬凑假工整数字，也不用冒号长句和加号拼词。
  - 读者：只引读者有权限打开的链接并放在句末；按受众删减细节，用平等的跨团队语气。
  - 技术分享：找冲突四问、论证顺序、类比与收尾规则。不引入作者人设和讽刺文风。
  - 交付：草稿放 `/tmp`。不采用固定中英双语 RFC 模板和“无自动编号”规则。
- **William Zinsser《On Writing Well》**：只借鉴去冗词、用主动动词、口吻统一、反复改写和念出来检查这些原则，用中文重写，未摘录原文；2026-12-29 对照英文第 6 版相关章节的部分段落，没有通读全书。“不凑三项排比”“不每段一句金句”是本地规则，不出自该书。
- **anthropics/skills** `skills/doc-coauthoring/SKILL.md`：https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/doc-coauthoring ，2026-12-23 读取 `main` 提交 `719bc4d770751e89b8937629f83a2f87bcdef070`，Apache-2.0（依据仓库 README 对多数 skill 的声明，该目录未单独附 LICENSE）。借鉴：交付前只看成稿试答读者问题的零上下文自检；不引入三阶段问答流程和子 Agent。

## 本地差异（当前）

- Robin 2026-12-14 偏好：汇报、总结、周报、复盘、策略和架构思考类飞书文档默认不用表格，建表需至少 3 个对象 × 3 个维度；`1.` 加 `1.1` 判断式标题；黑色加粗加一处蓝色加粗；`外包` 改为 `新接入同学` 或 `业务同学`。
- 规则集中在 `SKILL.md`、`references/genres-and-samples.md`、`references/style-and-feishu.md` 三个文件（2026-12-16 由 7 个参考文件合并，删除销售与直播业务词表）。
- 2026-12-21 经 Robin 决定：新增“每段落在具体的人和失败点上”、禁止无主语电报体清单、失败场景开头、决定性限制紧挨结论；体裁改按五类场景（规划与 OKR、周报与里程碑、技术长文与分享、复盘与调查、实验与评测）加外部调用方接入说明组织，删去前端开发入门写法；evals 收为 3 条来自真实失败的回归用例。写法来自对公开技术方案的总结（失败场景开头、机制与取舍成段），未复制原文。
- 2026-12-23：通用平台的能力名、主流程和指标不拿单个子业务命名；用户明确要 OKR 格式时才用 `O / KR` 标签，默认仍写叙述式规划；主文件删去与 `genres-and-samples.md` 第三节重复的两条。
- 2026-12-28：不缩写条款补充表头、短标题和图中标签放不下时调宽或换行，不把正常短语硬压成缩略词。

## 上游许可文本

MIT License

Copyright (c) 2026 shiujan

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
