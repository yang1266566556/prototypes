# Prototypes · 工作流与 Agent Skills

![技能目录：AnyLogic 原生交通建模、R 学术绘图、PDF 阅读与笔记](docs/media/skills-overview.svg)

按任务选用的三套独立技能。每套都包含 `SKILL.md`、参考资料和可复用工具，便于把一个验证过的工作流迁移到下一个项目。

[选择技能](#选择技能) · [安装和起步](#安装和起步) · [验证与分发边界](#验证与分发边界)

## 选择技能

| 输入或目标 | 工作流 | 起步入口 |
| --- | --- | --- |
| 已有一个需要检查、迁移或编辑的 AnyLogic 工程 | **AnyLogic 原生建模**：盘点对象和引用，排查相对路径，在同版本 IDE 验收 | [SKILL.md](skills/anylogic-native-modeling/SKILL.md) · [验证指南](skills/anylogic-native-modeling/references/validation-guide.md) |
| 已有数据，需要统一论文与报告图表 | **R 学术绘图**：选择图型、主题与配色，导出干净版和标注版 | [SKILL.md](skills/r-academic-plots/SKILL.md) · [图形目录](skills/r-academic-plots/references/chart-catalog.md) · [样式指南](skills/r-academic-plots/references/style-guide.md) |
| 已有 PDF，需要读正文、查图表或整理笔记 | **PDF 阅读与笔记**：探测文字能力；提取正文，或渲染页面与联系表 | [SKILL.md](skills/pdf-to-notes/SKILL.md) · [依赖说明](skills/pdf-to-notes/requirements.txt) |

```mermaid
flowchart TB
    A["从手头已有的材料开始"] --> B["原生 ALP 工程"] --> E["结构检查 → IDE 验收"]
    A --> C["表格或实验数据"] --> F["主题和配色 → 出图与导出"]
    A --> D["论文或报告 PDF"] --> G["先探测 → 按需提取或渲染"]
    classDef root fill:#292744,color:#fff,stroke:#7e79ac
    classDef model fill:#d7f4e7,color:#1a4738,stroke:#5da58c
    classDef charts fill:#ffe9de,color:#582f21,stroke:#c58366
    classDef pdf fill:#e9e8fc,color:#342d5a,stroke:#8a80c9
    class A root
    class B,E model
    class C,F charts
    class D,G pdf
```

## 实际出图预览

![R 学术绘图技能用合成数据生成的四种热图色板：Cassatt、Hiroshige、RdBu、Bluegreen](docs/media/heatmap-gallery.png)

*由仓库的 R 脚本使用内置合成 TSV 生成。左上至右下依次为 Cassatt、Hiroshige、RdBu、Bluegreen；前三幅显示标准分，Bluegreen 为平移后的相对值。这不是实验结果，也不包含私人数据。*

## 安装和起步

**复制安装**：将 `skills/<name>/` 整个目录复制到目标代理识别的技能位置。不要只复制 `SKILL.md`，否则会缺少脚本和参考资料。项目级目录示例：Codex 为 `.agents/skills/`，Cursor 为 `.cursor/skills/`，Claude Code 为 `.claude/skills/`。

如果本机的 [GitHub CLI](https://cli.github.com/manual/gh_skill_install) 提供 `gh skill install`，也可按名称安装，例如：

```bash
gh skill install yang1266566556/prototypes anylogic-native-modeling --agent codex --scope project
```

安装后从对应 `SKILL.md` 开始。其他安装命令、R 的可选路径配置和 PDF 示例见 [安装与环境配置](docs/skill-setup.md)。

## 验证与分发边界

- **AnyLogic**：静态检查不是运行验收；需在适配版本的 IDE 中打开、构建、运行。原生交通模型不随技能分发，可在 [complex-system-modeling](https://github.com/yang1266566556/complex-system-modeling/tree/main/anylogic) 查看公开案例。
- **R 绘图**：自带 [合成示例数据](skills/r-academic-plots/examples/heatmap_demo.tsv)，不依赖私人书库。出图脚本见 [render_heatmap_gallery.R](skills/r-academic-plots/scripts/render_heatmap_gallery.R)。
- **PDF 阅读**：可用后端取决于本机依赖，脚本会记录实际使用的后端。页面渲染不会把扫描页自动变成可检索文字。

技能集中维护在 [`skills/`](skills/)。私人书库、原始报告和机器专属配置不随技能分发。
