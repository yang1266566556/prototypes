# prototypes

Prototypes built by Proto Bot

## 安装 r-academic-plots

可安装技能在 `skills/r-academic-plots/`。`SKILL.md` 里的 `name` 与目录名都是 `r-academic-plots`。GitHub CLI 会从 `skills/*/SKILL.md` 发现它：

```bash
gh skill install yang1266566556/prototypes r-academic-plots
```

安装到当前用户，并指定代理时加上 `--agent` 和 `--scope user`，例如：

```bash
gh skill install yang1266566556/prototypes r-academic-plots --agent cursor --scope user
gh skill install yang1266566556/prototypes r-academic-plots --agent claude-code --scope user
gh skill install yang1266566556/prototypes r-academic-plots --agent codex --scope user
```

Cursor、Claude Code 和 Codex 不会从仓库根目录的任意文件夹自动加载技能。项目级技能放在这些目录：

- `.agents/skills/`
- `.cursor/skills/`
- `.claude/skills/`
- `.codex/skills/`

把 `skills/r-academic-plots` 放到其中一处，对应工具才会加载。仓库里只保留这一份，避免两份拷贝各自改动。

## 没有私人书库也可以出图

技能自带学术图的视觉规则，不依赖任何图书源码：

- 主题、图例和导出见 `skills/r-academic-plots/references/style-guide.md`
- 调色板 `cassatt`、`hiroshige`、`rdbu`、`bluegreen`、`okabe-ito`，以及热图构造和导出函数，见 `skills/r-academic-plots/scripts/academic_plot_helpers.R`
- 默认同时给出 `-clean` 与 `-annotated`
- 矢量 PDF 或 SVG，再加 300-600 dpi 的 PNG
- 不要替用户运行 `install.packages()`

两套私人图书示例目录是可选的。本仓库不包含这些书的 `.R` 或数据，也不得再分发。书库路径留空是正常情况：不搜索、不打开私人示例文件，直接用 `scripts/academic_plot_helpers.R` 和 `references/style-guide.md` 出图。

`skills/r-academic-plots/config/roots.example.json` 是空白模板，没有解释器路径，也没有书库目录。要填写自己的路径时，把它复制到不提交的 `config/roots.local.json`，或 `%APPDATA%/r-academic-plots/roots.json`，或 `~/.config/r-academic-plots/roots.json`。解释器优先用环境变量 `RSCRIPT`，其次是 `PATH` 上的 `Rscript`，然后才是这份未提交的本地配置；只有解释器文件真实存在时才使用。不要把 `roots.example.json` 本身当成已经配置好的路径。可选书库目录用 `R_ACADEMIC_PLOTS_JOURNAL` 和 `R_ACADEMIC_PLOTS_GENERAL`，或本地配置里的 `roots.journal` 与 `roots.general`。`references/source-index.csv` 只保存相对各根目录的路径。根目录有变化时，用 `scripts/build_source_index.R` 重建；缺失的根目录会被跳过。

热图画廊脚本不默认读取某个盘符上的表。不传 `--input` 时，它使用技能内的合成示例 `examples/heatmap_demo.tsv`。那是示例数字，不是书中的数据。
