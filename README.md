# Prototypes

可复用的工作流与 Agent Skills。当前收录 **原生交通建模、学术图表设计、PDF 阅读与笔记** 三套技能。每个技能都有自己的 `SKILL.md`、运行说明和依赖边界。

![技能工作流：原生建模、学术绘图和 PDF 阅读，按任务选用](docs/media/skills-overview.svg)

## 技能目录

| Skill | 适合做什么 | 从哪里开始 |
| --- | --- | --- |
| **anylogic-native-modeling** | 检查、修改并验证原生 AnyLogic ALP；核对路网引用、相对资源与仿真验收 | [使用说明](skills/anylogic-native-modeling/SKILL.md) · [验收指南](skills/anylogic-native-modeling/references/validation-guide.md) |
| **r-academic-plots** | 统一论文与报告图表的主题、图例、配色和导出；可使用内置合成热图示例 | [使用说明](skills/r-academic-plots/SKILL.md) · [风格指南](skills/r-academic-plots/references/style-guide.md) |
| **pdf-to-notes** | 探测、提取和渲染 PDF，制作联系表并检查笔记项目 | [使用说明](skills/pdf-to-notes/SKILL.md) · [依赖](skills/pdf-to-notes/requirements.txt) |

## 安装与使用

每个 `skills/<name>/` 目录就是一套技能。可把**整个目录**复制到目标代理识别的技能位置；不要只复制 `SKILL.md`，脚本和参考资料需要一起保留。项目级常见目录包括 Codex 的 `.agents/skills/`、Cursor 的 `.cursor/skills/` 和 Claude Code 的 `.claude/skills/`。

如果你的 [GitHub CLI](https://cli.github.com/manual/gh_skill_install) 提供 `gh skill install`，也可按名称安装，例如：

```bash
gh skill install yang1266566556/prototypes anylogic-native-modeling --agent codex --scope project
```

安装后先读对应的 `SKILL.md`。逐项安装命令、R 的可选路径配置和 PDF 工具的示例见 [安装与环境配置](docs/skill-setup.md)。

## 选择工作流

- **已经有一个 AnyLogic 工程**：用 AnyLogic Skill 先做只读检查。文件结构检查不能替代同版本 IDE 打开、构建、运行和验收；交通模型公开示例另见 [complex-system-modeling](https://github.com/yang1266566556/complex-system-modeling/tree/main/anylogic)。
- **已整理好实验数据，需要结果图**：用 R Skill 统一风格并导出。没有私人书库也可使用自带主题、调色板和合成示例。
- **材料还是 PDF**：用 PDF Skill 先探测文件，然后选择提取文字或渲染页面；工具会说明实际使用的后端。

技能集中维护在 [`skills/`](skills/)，不在仓库里维护多份代理专用副本。私人书库、原始报告和机器专属配置不随技能分发。
