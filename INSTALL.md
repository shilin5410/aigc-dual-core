# 安装与升级

当前版本：1.2.0（中文显示名「中英双轨论文降AIGC」，并包含聚焦 / 反防御性写作硬约束与看板 advisory）。

## 本机（DeepSeek Harness · Windows）

把整个 `中英双轨论文降AIGC` 文件夹放到：

```text
%USERPROFILE%\.dsh\skills\中英双轨论文降AIGC
```

本机实际路径：`C:\Users\UserX\.dsh\skills\中英双轨论文降AIGC`。DeepSeek Harness 的 `name` 字段只接受 kebab-case，所以技能内部机器标识保留为 `aigc-dual-core`；自然语言直接用中文名即可。放好后重新加载技能或新开会话，对助手说：

```text
用「中英双轨论文降AIGC」改写这篇论文，限制防御性写作、不要写散、抓住重点突出主论点，保留数字、引用和真实局限，开头显示 AI 率前后变化和聚焦 / 反防御自检。
```

## 其他 Agent 主机

把同一文件夹复制到对应 Skills 目录（保持文件夹名 `中英双轨论文降AIGC`）：

| 客户端 | 目录 |
|---|---|
| Claude Code | `%USERPROFILE%\.claude\skills\中英双轨论文降AIGC`（macOS/Linux: `~/.claude/skills/`） |
| Codex / 通用 Agent Skills | `%USERPROFILE%\.agents\skills\中英双轨论文降AIGC` |
| Cursor / 其他支持 Agent Skills 的客户端 | 对应的 skills 目录或项目内 `.agents/skills/` |

## 安装后自检

```powershell
cd "$env:USERPROFILE\.dsh\skills\中英双轨论文降AIGC"
python scripts\rate_scan.py evals\sample_zh_before.txt --after evals\sample_zh_after.txt
python scripts\rate_scan.py evals\sample_en_before.txt --after evals\sample_en_after.txt
python scripts\rate_scan.py evals\sample_focus_before.txt --after evals\sample_focus_after.txt
python -m unittest discover -s tests -v
```

第一条应显示 `47.8% → 15.5%` 且完整性闸门通过；第二条应显示 `76.7% → 14.2%`（英文样例伴随一条缩写出现次数减少的警告）；第三条聚焦样例应显示防御性叠用句 `1→0`、空泛免责 / 套话 `4→1`、附加式过渡 `42.5→0.0/千字`；测试应全部通过（17 项）。

## 升级 / 卸载

- 升级：备份旧目录，用新版本整个文件夹替换；不要只替换 `SKILL.md`，`scripts/` 与 `references/` 必须一起更新。
- 卸载：删除对应的 `中英双轨论文降AIGC` 文件夹即可；不会影响其他技能或原始论文。
