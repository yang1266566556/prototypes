# 安装与环境配置

以下是各技能的详细安装和选用说明。先确认目标代理支持的技能目录；示例中的 GitHub CLI 命令仅适用于提供 `gh skill install` 的版本。

## 安装 anylogic-native-modeling

```bash
gh skill install yang1266566556/prototypes anylogic-native-modeling
```

也可以复制 [完整技能目录](../skills/anylogic-native-modeling/)。先读 [SKILL.md](../skills/anylogic-native-modeling/SKILL.md)，再按同版本 AnyLogic 的验收步骤运行；只有静态检查不能证明模型可运行。项目模型不随技能分发。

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

Cursor、Claude Code 和 Codex 不会从仓库根目录的任意文件夹自动加载技能。项目级技能应放在各代理识别的目录，例如：

- `.agents/skills/`
- `.cursor/skills/`
- `.claude/skills/`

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

## 安装 pdf-to-notes

可安装技能在 `skills/pdf-to-notes/`。`SKILL.md` 里的 `name` 与目录名都是 `pdf-to-notes`。GitHub CLI 会从 `skills/*/SKILL.md` 发现它：

```bash
gh skill install yang1266566556/prototypes pdf-to-notes
```

安装到当前用户，并指定代理时加上 `--agent` 和 `--scope user`，例如：

```bash
gh skill install yang1266566556/prototypes pdf-to-notes --agent cursor --scope user
gh skill install yang1266566556/prototypes pdf-to-notes --agent claude-code --scope user
gh skill install yang1266566556/prototypes pdf-to-notes --agent codex --scope user
```

这个包是自包含的。另一台电脑上的 Cursor、Claude Code、Codex、WorkBuddy，或其他能跑 shell 的 agent，可以用上面的命令安装，也可以直接复制 `skills/pdf-to-notes/`。复制过去之后仍然按 `SKILL.md` 里的命令调用脚本，不依赖这一台机器上的路径。仓库里只保留这一份，不要再复制到 `.agents/skills`、`.cursor/skills`、`.claude/skills` 或 `.codex/skills`。

`scripts/check_docs.py` 只使用 Python 标准库。按 `SKILL.md` 在某个笔记项目里使用时，把它复制到该项目的 `docs/tools/check_docs.py` 即可。`scripts/pdf_tools.py` 拼联系表和放大图需要 Pillow；读 PDF 时按 PyMuPDF、poppler（`pdftotext` / `pdftoppm`）、PATH 上的 `workbuddy-pdf` 这个顺序降级，缺哪个就跳过哪个，并在输出里写明实际用了哪一个。

```bash
pip install -r skills/pdf-to-notes/requirements.txt
python skills/pdf-to-notes/scripts/pdf_tools.py probe 文件.pdf
python skills/pdf-to-notes/scripts/pdf_tools.py text 文件.pdf ./text
python skills/pdf-to-notes/scripts/pdf_tools.py render 文件.pdf ./pages
python skills/pdf-to-notes/scripts/pdf_tools.py sheet ./pages s1.png --from 1 --to 48
python skills/pdf-to-notes/scripts/pdf_tools.py zoom ./pages z1.png --pages 12,13,40,41
python skills/pdf-to-notes/scripts/check_docs.py docs/
python skills/pdf-to-notes/tests/smoke_test.py
```

Windows 上如果 `python` 不在 PATH 里，把上面的 `python` 换成 `py -3`。poppler 是系统里的命令，不是 pip 包；不安装它也可以，只要 PyMuPDF 或 `workbuddy-pdf` 有一个能用。
