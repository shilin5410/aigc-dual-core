# 来源、致谢与许可

`中英双轨论文降AIGC` 是方法层面的原创整合：提示规则、看板格式与 `scripts/rate_scan.py` 为本项目新写；没有复制上述项目的完整代码或大段规则文本。以下公开项目提供了思想与实证线索，特此致谢。

1.1 版新增的“聚焦卡 / 1-3-1 段落结构 / 限制防御性写作 / 聚焦 advisory”是按用户要求新增的本项目规则，不属于四个上游项目的原始主张。

## 主要来源

| 项目 | 作者 / 组织 | 许可 | 本 SKILL 借鉴的内核 |
|---|---|---|---|
| [LifelongLazyLearner/qu-ai-wei](https://github.com/LifelongLazyLearner/qu-ai-wei) | LifelongLazyLearner | MIT | 中文信息账本 / 论证图；结构重写；作者声口；八模式族的问题意识；一版交付 |
| [xiaofenggan01/aigc-reduce](https://github.com/xiaofenggan01/aigc-reduce) | xiaofenggan01 | MIT | 学术语体优先；确定性扫描与保护片段；口语化守门；英文事实门与“降重不等于口语化”的立场 |
| [sgaofen/humanizer-local-model](https://github.com/sgaofen/humanizer-local-model) | sgaofen 及贡献者 | Apache-2.0（代码与权重） | 事实守恒的深度改写方向；句法 / 段落节奏重构；具体词优先；多采样 + 事实裁判的思路 |
| [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) | AIScientists-Dev / Jie Ding | MIT | 学术 Claim–Evidence 纪律；动词强度匹配证据；保留 hedging、被动、`we`、定义和术语；作者声音与 venue 校准 |

## 对照阅读（用于核验，不被本 SKILL 调用）

- [blader/humanizer](https://github.com/blader/humanizer)：英文通用 AI 写作特征分类与“检测器不保证”的公开说明。
- [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh)：中文通用编辑边界、事实与确定程度保留。
- [liranmao/awesome-de-ai-writing](https://github.com/liranmao/awesome-de-ai-writing)：对去 AI 写作工具按机制分层，并提醒“让文字更好读 ≠ 改变商业检测器报告”。
- [AgentSkillsHub: anti-slop 横评](https://agentskillshub.top/best/anti-slop/) 与 [EfonMaker：10 个中文去 AI 味项目实测](https://efonmaker.com/articles/github-humanizer-skills-benchmark/)：作为第三方 / 独立单篇评测参考，用来提醒“高星、可读性和检测分不是同一件事”。
- `aigc-reduce` 公开 issue：[#4](https://github.com/xiaofenggan01/aigc-reduce/issues/4)、[#8](https://github.com/xiaofenggan01/aigc-reduce/issues/8)、[#10](https://github.com/xiaofenggan01/aigc-reduce/issues/10)：正面与负面真实反馈，以及作者对英文轨局限的说明。
- `humanizer-local-model` 公开 issue：[#17](https://github.com/sgaofen/humanizer-local-model/issues/17)：检测器更新导致结果漂移的真实反馈。

## 方法边界声明

- 本 SKILL 没有获得上述作者的背书；所有整合后的规则与评分解释权归本项目。
- 上述项目的 README 中的效果数字多来自作者自测、单篇实测或小样本，不等于独立验证，也不等于知网 / 万方 / 维普 / Turnitin / GPTZero 的官方结果。
- 本 SKILL 不提供也不伪造官方检测报告。用户提供的官方数字只作为备注记录在 `official` 字段和看板中。
- 本 SKILL 的规则和看板不得用于伪造作者身份、编造研究数据、冒充官方检测报告或规避机构强制披露要求。事实、数字与引用的准确性始终由作者负责。

## 本 SKILL 许可

MIT License。见项目根目录 `LICENSE`。
