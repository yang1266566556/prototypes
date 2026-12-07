# Prototypes · 工作流技能手册

![Prototypes 技能手册：建模、绘图、文档三套独立工作流](docs/media/skills-overview.svg)

拿到一个 AnyLogic 工程，怎样区分「文件没报错」和「模型真能运行」？读一份 PDF，怎样避免把没有文字层的页面误当成空白？这里收录了三套可独立使用的 Agent Skills。每套都有操作说明、可直接运行的脚本，以及判断结果是否可信的方法。**按手头材料选一套即可，三者不是串行流水线。**

[按任务选工具](#按任务选工具) · [试读示例 PDF](#试读示例-pdf) · [复现热图](#复现热图) · [安装与验证](#安装与验证)

## 按任务选工具

**01 / 检查原生模型** · [anylogic-native-modeling](skills/anylogic-native-modeling/SKILL.md)<br>
检查现有 `.alp` 的道路、车道引用和资源路径；迁移工程前，先取得对象清单，再用同版本 AnyLogic 打开、构建、运行。脚本不会生成模型，也不能代替 IDE 验收。[检查器的能力边界](skills/anylogic-native-modeling/references/codex-tool-boundaries.md)

**02 / 从数据得到论文图** · [r-academic-plots](skills/r-academic-plots/SKILL.md)<br>
把表格映射为图形，选择配色与主题，导出保留坐标和图例的净图，以及带解读文字的说明图。内置合成数据可直接试画，不依赖私人图书或数据目录。[图型目录](skills/r-academic-plots/references/chart-catalog.md) · [样式约定](skills/r-academic-plots/references/style-guide.md)

**03 / 把 PDF 读成可回查的笔记** · [pdf-to-notes](skills/pdf-to-notes/SKILL.md)<br>
先按页探测文字层。能抽取就保留页码和正文；遇到图表或没有文字层的页面，转而渲染原页，必要时制作联系表或局部放大图。渲染不是 OCR。[后端与限制](skills/pdf-to-notes/references/pitfalls.md)

![三条独立工作流：ALP 检查后进 IDE 验收；表格按列标准化后出图；PDF 探测文字层后抽取或读图。](docs/media/skill-workflows.svg)

## 试读示例 PDF

[打开三页示例](docs/media/field-notes.pdf)。前两页有可选中的英文文字，第三页只有色块：画面不是空白，只是没有文字可抽取。下面两个命令从**仓库根目录**运行；PDF 后端首次使用时，可按 [requirements.txt](skills/pdf-to-notes/requirements.txt) 安装依赖。

```sh
python skills/pdf-to-notes/scripts/pdf_tools.py probe docs/media/field-notes.pdf
python skills/pdf-to-notes/scripts/pdf_tools.py text docs/media/field-notes.pdf output/text
```

预期：探测到 **3 页，其中 1 页没有可抽取文字**。`output/text/all.md` 汇总逐页正文，原页仍是图形含义的判断依据。示例是专为本手册生成的 PDF，不取自任何用户报告。[示例生成源文件](docs/visual-sources/make_field_notes.py)

## 复现热图

![六个合成样本、五项特征的 Cassatt 热图。每列单独标准化后映射为颜色，图右标尺为 Z-score。](docs/media/heatmap-cassatt.png)

这张图来自 [6 行 × 5 个特征的合成 TSV](skills/r-academic-plots/examples/heatmap_demo.tsv)，不是实测结果。行是样本，列是特征；颜色比较同一列中样本相对该列均值的位置。要比较配色，请看[同一份数据的四幅原始输出](docs/media/heatmap-gallery.png)：前三幅使用列标准分，Bluegreen 面板把最小标准分平移至零。

```sh
Rscript --vanilla skills/r-academic-plots/scripts/render_heatmap_gallery.R --output=output/heatmaps
```

需要 R、`ggplot2`、`readr`、`tidyr`、`dplyr`；另装 `patchwork` 才会生成四图拼版。脚本输出四套配色的 `-clean` / `-annotated` PNG 与 PDF。[绘图脚本](skills/r-academic-plots/scripts/render_heatmap_gallery.R) · [主题与热图函数](skills/r-academic-plots/scripts/academic_plot_helpers.R)

## 安装与验证

- **只想试跑**：直接在仓库根目录运行上面的命令，不必安装 Agent。PDF 相关依赖可用 `python -m pip install -r skills/pdf-to-notes/requirements.txt` 安装。要核对 PDF 工作流，可运行 `python skills/pdf-to-notes/tests/smoke_test.py`。
- **想在项目内调用**：复制所需的整个 `skills/<名称>/`，不只复制 `SKILL.md`。例如，在使用 Codex 的目标项目中放入 `.agents/skills/`。其他代理目录、可选 CLI 安装及 R 本地配置见[安装与环境配置](docs/skill-setup.md)。
- **手上有 ALP**：把下面的 `model.alp` 换成自己的文件。输出是静态对象清单；当前检查器针对 ALP，不据此判断 ALPX 或交通行为。按[验证指南](skills/anylogic-native-modeling/references/validation-guide.md)完成下一步。可编辑的公开工程见[建模案例仓库](https://github.com/yang1266566556/complex-system-modeling/tree/main/anylogic)，不随此技能包分发。

```sh
python skills/anylogic-native-modeling/scripts/inspect_model.py model.alp --json
```

如果本机的 `gh skill install --help` 能正常显示帮助，也可以按名称安装。这些是备选命令，不是一起运行的步骤：

```sh
gh skill install yang1266566556/prototypes pdf-to-notes --agent codex --scope user
gh skill install yang1266566556/prototypes r-academic-plots --agent cursor --scope user
```

Claude Code 可使用 `--agent claude-code --scope user`。技能目录自包含，不代表第三方运行时或软件许可证已随包安装。

**目录与维护状态**：[`skills/`](skills/) 是三套实现，[`docs/`](docs/) 是安装说明和公开示例。AnyLogic [交接记录](skills/anylogic-native-modeling/CHANGELOG.md)区分静态检查和已运行案例；PDF 的后端与 R 的可选包取决于本机环境。仓库不分发私人书库或原始课程报告；仓库根目录目前未附项目许可证。
