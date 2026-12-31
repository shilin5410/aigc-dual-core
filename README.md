# 中英双轨论文降AIGC

**一个给 DeepSeek Harness / Claude Code / Codex 用的中文名论文 Skill：限制防御性写作，不把论文写散，抓住重点、突出主论点，并在回答最前面显示 AI 率前后变化。**

当前版本 **v1.2.0** · 显示名 **中英双轨论文降AIGC** · DSH 机器标识 `aigc-dual-core`（平台名称只接受 kebab-case）

![中英双轨论文降AIGC · 聚焦 / 反防御看板预览](assets/preview-focus.png)

> **看板上的 AI 率是本地确定性代理分，不是知网 / 万方 / 维普 / Turnitin / GPTZero 官方结果。** 用户提供官方复测数字时，可以单独记录并显示“平台复测（用户提供）”。

## 这个 SKILL 整合了什么

| 内核 | 来源 | 在本 SKILL 中负责 |
|---|---|---|
| 中文整篇编辑：信息账本 / 论证图 / 结构重写 / 作者声口 | [qu-ai-wei](https://github.com/LifelongLazyLearner/qu-ai-wei) | 中文轨主流程 |
| 学术语体硬底线 / 保护片段 / 确定性扫描 / 事实闸门 | [aigc-reduce](https://github.com/xiaofenggan01/aigc-reduce) | 完整性闸门与语体守门 |
| 节奏重构 / 具体化 / 事实守恒 / 多候选思想 | [humanizer-local-model](https://github.com/sgaofen/humanizer-local-model) | 英文轨改写取向 |
| 学术 Claim–Evidence / 保留 hedging 与证据强度 | [academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) | 英文轨（及中文）学术复核 |

四者不是简单堆叠：`中英双轨论文降AIGC` 把“结构改写”“事实保护”“节奏调整”“学术论证”分开管理，最后加一个统一、可复算的本地看板。完整归类见 [references/core-blueprint.md](references/core-blueprint.md)。

### v1.1 新增：聚焦与反防御层

- **限制防御性写作**：同句 ≥2 个防御性限定词、同一免责反复出现、“仅供参考 / 水平有限 / 敬请指正”或空泛 “further research is needed” 等要删 / 并；证据必需的限定与真实局限只保留一次。
- **不分散写作**：每段 1 个中心句、≤3 个最强支撑、1 个推进；关键数字 / 结论放主句，避免用“此外 / 另外 / 同时 / Moreover / Additionally”把无关小点铺开。
- **突出重点**：先写“聚焦卡”（全文主论点 1 句 + 每段唯一任务 + 中心句），再按主线重排证据；不以“突出”为名提高结论强度、夸大贡献或删掉真实局限 / 负结果。
- **看板可见**：Markdown 与 HTML 看板新增“聚焦 / 反防御自检（advisory）”，显示防御性叠用句、空泛免责 / 套话、附加式过渡密度的前后变化；该项不计入代理率，也不作为硬失败。

## 快速使用（DSH）

本 SKILL 已安装到 `%USERPROFILE%\.dsh\skills\中英双轨论文降AIGC`（本机即 `C:\Users\UserX\.dsh\skills\中英双轨论文降AIGC`）。DeepSeek Harness 的 `name` 字段只能使用 kebab-case，所以内部机器标识仍为 `aigc-dual-core`；日常直接用中文显示名触发即可。

新开一个会话或重新加载技能后，直接说：

```text
用「中英双轨论文降AIGC」改写下面这篇中文论文，限制防御性写作，不要写散，抓住重点、突出主论点，保留全部数字、引用和结论强度，开头显示 AI 率前后变化和聚焦 / 反防御自检：

[粘贴论文正文]
```

或给文件路径：

```text
用「中英双轨论文降AIGC」处理 D:\path\to\paper.docx，输出到同目录 aigc_out 文件夹，
保留全部数字、引文和术语，并把 HTML 看板一起生成。
```

英文稿同理，把 `zh` 对应换成英文论文 / 英文摘要即可；SKILL 会自动识别语言。

## 手动运行脚本

```bash
cd "<skill_dir>"

# 只看基线
python scripts/rate_scan.py "paper.md"

# 改写前后对比 + 三类报告
python scripts/rate_scan.py "paper.md" \
  --after "paper.rewritten.md" \
  --protect "NF-κB;P < 0.05;核心术语" \
  --out-md "report.md" --out-json "metrics.json" --out-html "report.html"

# 记录用户提供的官方检测器前后数字
python scripts/rate_scan.py "paper.md" --after "paper.rewritten.md" \
  --official-before 31 --official-after 8 --detector "知网"
```

支持 `.txt`、`.md`、`.docx`（`.docx` 仅抽取正文，不保留排版）。脚本仅用 Python 标准库、不联网、不上传文本。

## 看板示例（来自仓库样例的真实脚本输出）

```markdown
### AI 率看板 · 本地代理（非官方检测）

**47.8% → 15.5%**　**↓ 32.3 个百分点**　相对下降 **67.6%**

改写前  ██████████░░░░░░░░░░   47.8%
改写后  ███░░░░░░░░░░░░░░░░░   15.5%

- 完整性闸门：✅ 通过
- 聚焦 / 反防御自检（advisory）：防御性叠用句 0→0 · 空泛免责 / 套话 0→0 · 附加式过渡 6.1→4.4/千字
- 说明：本地代理分，不是知网 / 万方 / 维普 / Turnitin / GPTZero 官方结果。
```

英文合成样例为 `76.7% → 14.2%`（↓62.5 个百分点）。专门的聚焦样例为 `17.2% → 0.0%`，其防御性叠用句 `1→0`、空泛免责 / 套话 `4→1`、附加式过渡 `42.5→0.0/千字`。这些是仓库自带合成样例的自测结果，不代表任何真实论文或官方检测器。

## 目录结构

```text
中英双轨论文降AIGC/
├── SKILL.md                         # 技能入口：工作流 + 前台输出契约
├── README.md
├── INSTALL.md                       # 安装、升级、跨客户端复制说明
├── VERSION
├── LICENSE
├── agents/openai.yaml               # Codex UI 元数据
├── assets/preview-focus.png         # README 看板预览
├── references/
│   ├── core-blueprint.md            # 四源内核归类与取舍
│   ├── zh-playbook.md               # 中文论文改写规则
│   ├── en-playbook.md               # 英文论文改写规则
│   ├── verification.md              # 评分口径、闸门、看板与复算
│   └── source-attribution.md        # 来源、致谢与许可
├── scripts/rate_scan.py             # 代理评分 + 完整性闸门 + Markdown/HTML 看板
├── evals/                           # 中英文正反样例
└── tests/test_rate_scan.py          # 17 项无依赖单元测试
```

## 边界

- 本地代理分越高，只表示规则可识别的模板特征越密；它不能证明作者身份，也不能预测知网 / Turnitin 的具体结果。
- 官方 AIGC 分数只有学校 / 期刊检测器能给。脚本没有检测器账号，也不伪造官方报告。
- 自动闸门只核对数字、引文、引语、受保护术语、语言与篇幅；语义、论证强度和限定词仍须人工逐字对照。
- 聚焦 / 反防御自检是写作提示（advisory）：不进入代理率、不是硬失败，也存在误报；“有待进一步研究 / may”等合法限定一次不算叠用。不得为了清零提示删真实局限、负结果或范围条件。
- 不靠反复全量重写刷分：一轮主改 + 最多两轮定点修正。

## 验证

```bash
python -m unittest discover -s tests -v
```

许可：MIT。详见 `references/source-attribution.md`。
