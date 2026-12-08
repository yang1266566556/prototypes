<picture>
  <source media="(max-width: 600px)" srcset="docs/media/native-toolkit-mobile.svg">
  <img src="docs/media/native-toolkit.svg" width="1040" alt="Prototypes：ALP 原生模型、TSV 数据表和 PDF 页面各有自己的工具入口；顶层色阵取自内置合成示例。">
</picture>

# Agent 工作流工具箱

手头有一个 AnyLogic 模型、一张数据表，还是一份 PDF？这里的三套 Skill 都以**明确的输入、可检查的输出**为单位。它们互不依赖：只取你需要的一套，不必搭建整条流水线。

[选工具](#工具索引)　/　[复现一张热图](#复现热图)　/　[试读三页示例](#试读示例-pdf)　/　[安装与验证](#安装与验证)

## 工具索引

### 01　原生模型检查

<table><tr>
<td width="38%" valign="middle"><a href="skills/anylogic-native-modeling/SKILL.md"><img src="docs/media/native-tool-1.svg" alt="ALP 静态检查不等于 AnyLogic 运行验收" width="450"></a></td>
<td valign="middle"><strong>从一个可编辑的 <code>.alp</code> 开始</strong><p>列出模型对象，检查引用和资源路径。脚本的输出是静态证据，不是仿真结果；迁移后仍需用同版 AnyLogic 打开、构建、运行。</p><a href="skills/anylogic-native-modeling/SKILL.md"><strong>打开 Skill</strong></a> · <a href="skills/anylogic-native-modeling/references/codex-tool-boundaries.md">检查器边界</a></td>
</tr></table>

### 02　科研绘图

<table><tr>
<td width="38%" valign="middle"><a href="skills/r-academic-plots/SKILL.md"><img src="docs/media/native-tool-2.svg" alt="真实合成 TSV 的六行五列热图" width="450"></a></td>
<td valign="middle"><strong>把一张表变成能复核的图</strong><p>给同一份合成 TSV 做列标准化，再比较配色与主题。保留干净的出图和带说明的图，两者使用相同数据。</p><a href="skills/r-academic-plots/SKILL.md"><strong>打开 Skill</strong></a> · <a href="skills/r-academic-plots/references/chart-catalog.md">图型目录</a></td>
</tr></table>

### 03　逐页文档提取

<table><tr>
<td width="38%" valign="middle"><a href="skills/pdf-to-notes/SKILL.md"><img src="docs/media/native-tool-3.svg" alt="三页说明图，两页有文字层，第三页为图形" width="450"></a></td>
<td valign="middle"><strong>区分「没有文字层」与「没有内容」</strong><p>先探测 PDF 文字层，再提取正文或查看页面图像。三页示例的第三页有图形却无可提取文字；渲染不是 OCR。</p><a href="skills/pdf-to-notes/SKILL.md"><strong>打开 Skill</strong></a> · <a href="skills/pdf-to-notes/references/pitfalls.md">读取限制</a></td>
</tr></table>

## 复现热图

![六个合成样本、五项特征的 Cassatt 热图。每列单独标准化后映射为颜色，图右标尺为 Z-score。](docs/media/heatmap-cassatt.png)

这张图来自 [6 行 × 5 个特征的合成 TSV](skills/r-academic-plots/examples/heatmap_demo.tsv)，不是实测结果。行是样本，列是特征；颜色比较同一列中样本相对该列均值的位置。要比较配色，请看[同一份数据的四幅原始输出](docs/media/heatmap-gallery.png)：前三幅使用列标准分，Bluegreen 面板把最小标准分平移至零。

```sh
Rscript --vanilla skills/r-academic-plots/scripts/render_heatmap_gallery.R --output=output/heatmaps
```

需要 R、`ggplot2`、`readr`、`tidyr`、`dplyr`；另装 `patchwork` 才会生成四图拼版。脚本输出四套配色的 `-clean` / `-annotated` PNG 与 PDF。[绘图脚本](skills/r-academic-plots/scripts/render_heatmap_gallery.R) · [主题与热图函数](skills/r-academic-plots/scripts/academic_plot_helpers.R)


## 试读示例 PDF

[打开三页示例](docs/media/field-notes.pdf)。前两页有可选中的英文文字，第三页只有色块：画面不是空白，只是没有文字可抽取。下面两个命令从**仓库根目录**运行；PDF 后端首次使用时，可按 [requirements.txt](skills/pdf-to-notes/requirements.txt) 安装依赖。

```sh
python skills/pdf-to-notes/scripts/pdf_tools.py probe docs/media/field-notes.pdf
python skills/pdf-to-notes/scripts/pdf_tools.py text docs/media/field-notes.pdf output/text
```

预期：探测到 **3 页，其中 1 页没有可抽取文字**。`output/text/all.md` 汇总逐页正文，原页仍是图形含义的判断依据。示例是专为本手册生成的 PDF，不取自任何用户报告。[示例生成源文件](docs/visual-sources/make_field_notes.py)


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


<details>
<summary>封面和工具图版如何生成？</summary>

封面上层与第二个工具的紫蓝色矩阵，取自同一份公开的 6 × 5 合成数据。按列计算样本标准分后重新配色，用于展示数据结构，不是新增实验；下方 Cassatt 图保留原始 R 输出。其余两层是工具职责示意，不是 AnyLogic 或 PDF 阅读器截图。[图版生成源码](docs/visual-sources/native-toolkit.py)

</details>
