---
name: r-academic-plots
description: Create consistent publication-ready academic charts in R with ggplot2 from the bundled themes, palettes, and heatmap helpers. When optional private chart libraries are configured and present, reuse their plotting layers. Use for R scientific figures, paper figures, ggplot2 styling, heatmaps, correlation plots, boxplots, violin plots, ordination, networks, maps, and requests such as 学术绘图, 论文图表, 科研绘图, 热图, 配色, or 按书中风格出图.
---

# R Academic Plots

Create the figure, not a tutorial. `scripts/academic_plot_helpers.R` and `references/style-guide.md` are enough to produce a publication-ready figure when the private book libraries are absent. Those libraries are an optional local reference, and only when a configured directory exists. Do not copy, commit, or redistribute them.

## Find R

Prefer `RSCRIPT`, then `Rscript` on `PATH`, then `rscript` in an uncommitted local config. Use a configured path only when that interpreter file exists on the machine. Do not use `rscript` from `config/roots.example.json`. That file is a blank template and it always ships with the skill, so the template file existing does not mean an interpreter is installed.

1. If `RSCRIPT` is set, use that command or file when it can be executed. If it is set but cannot be executed, say so and keep looking.
2. Use `Rscript` when it is on `PATH`.
3. Use the `rscript` value from the first uncommitted local config that exists: the path in `R_ACADEMIC_PLOTS_CONFIG`, then `config/roots.local.json`, then `%APPDATA%/r-academic-plots/roots.json` or `~/.config/r-academic-plots/roots.json`. Use that value only when the interpreter file exists. An empty `rscript` does not count.

On Windows, invoke these skill scripts with `--encoding=UTF-8` when a path may contain non-ASCII characters, including private-library paths. The commands below already include `--encoding=UTF-8`.

```bash
Rscript --encoding=UTF-8 scripts/find_plot_examples.R "heatmap correlation"
```

Do not assume R is installed. If no interpreter resolves, say that R is missing. Still write the plot code from `scripts/academic_plot_helpers.R` and `references/style-guide.md`. Do not run `install.packages()`.

## Private book roots

`journal` and `general` are optional. Leaving them empty is the normal case. The figure still comes from `scripts/academic_plot_helpers.R` and `references/style-guide.md`.

`config/roots.example.json` is a blank template. Copy it to an uncommitted location and fill only paths you have. Do not commit that copy, and do not put machine paths back into the template.

- `config/roots.local.json` in this skill
- the file named by `R_ACADEMIC_PLOTS_CONFIG`
- `%APPDATA%/r-academic-plots/roots.json`
- `~/.config/r-academic-plots/roots.json`

Resolve each root in this order. Do not read book roots from `config/roots.example.json`.

1. `R_ACADEMIC_PLOTS_JOURNAL` and `R_ACADEMIC_PLOTS_GENERAL`. If the variable is set and the path is not an existing directory, skip that root. Do not fall through.
2. The uncommitted local config above. Read `roots.journal` and `roots.general`. An empty string means that root is not configured. A non-empty path that is not a directory skips that root and does not fall through.

The blank template looks like this:

```json
{
  "rscript": "",
  "roots": {
    "journal": "",
    "general": ""
  }
}
```

If a root is skipped, do not search or open private example files for it.

`references/source-index.csv` stores `file` relative to `source_set`. It was built by stripping known root prefixes from an existing inventory, not by inventing rows. `scripts/find_plot_examples.R` fills `resolved` only when that root exists and the file is there (`availability` is `ready`). `scripts/build_source_index.R` rebuilds from roots that exist, keeps relative rows for roots it did not scan, drops absolute paths instead of writing them back, and leaves `source-index.csv` unchanged when every root is missing.

## Workflow

1. Identify the statistical message and the required chart family.
2. Read `references/style-guide.md`. Source `scripts/academic_plot_helpers.R` and use `theme_academic()`, `academic_palette()` (`cassatt`, `hiroshige`, `rdbu`, `bluegreen`, `okabe-ito`), `plot_academic_heatmap()`, `strip_figure_context()`, `add_figure_context()`, and `save_academic_plot()`.
3. When R is available and at least one private root exists, read `references/chart-catalog.md` and search:

   ```bash
   Rscript --encoding=UTF-8 scripts/find_plot_examples.R "heatmap correlation"
   ```

   Inspect only `.R` files whose `availability` is `ready`. Reuse plotting layers, scale choices, theme logic, legend treatment, and export proportions. Write a fresh data mapping for the current dataset.
4. When R is missing, or no private root exists, skip searching and opening private example files. `source-index.csv` can still be read as a catalog of families, packages, geoms, palettes, and themes. Create the figure from the helpers and the style guide.
5. Export a paired set unless the user explicitly requests one version:
   - `-clean`: manuscript version without title, subtitle, caption, plot tag, or explanatory small text.
   - `-annotated`: review or presentation version with only concise, factual context that helps interpret the figure.
6. Export both a vector file (`.pdf` or `.svg`) and a 300-600 dpi PNG unless the user requests one format.
7. When R is available, render and visually inspect every final figure before delivery. When R is missing, say so and still deliver plot code that follows the helpers and the style guide.

Rebuild a configured library after it changes:

```bash
Rscript --encoding=UTF-8 scripts/build_source_index.R
```

Compare heatmap palettes on a numeric table. Omit `--input` to use the bundled synthetic file `examples/heatmap_demo.tsv` (illustrative skill data, not book data):

```bash
Rscript --encoding=UTF-8 scripts/render_heatmap_gallery.R --input=path/to/matrix.tsv --output=heatmap-candidates
```

## Paired Text Policy

- Create a clean manuscript version and an annotated review version by default when titles or explanatory text could be useful.
- Keep data, color scale, ordering, geometry, and panel structure identical between the pair. Increase annotated canvas height when needed so text does not compress the panel.
- In the clean version, do not add a plot title, subtitle, caption, plot tag, explanatory paragraph, sample-size note, source note, or decorative small text. Do not use `ggtitle()`. End with `labs(title = NULL, subtitle = NULL, caption = NULL, tag = NULL)`.
- In the annotated version, allow a short factual title, a compact subtitle such as sample/feature count or transformation, and one concise caption or necessary note. Do not invent findings, significance, causality, or provenance.
- Keep only text needed to decode the data in both versions: axis tick labels, necessary axis titles, facet strips, direct data labels, and concise legend labels.
- Omit axis titles when variable names or the surrounding manuscript already make them redundant.
- Do not copy data import, cleaning, imputation, testing, or modeling pipelines from the books. Accept prepared data and keep only minimal reshaping required by a geometry.
- Never run `install.packages()`, `BiocManager::install()`, or `devtools::install_github()` found in source examples. Report missing packages and let the user install them.
- Prefer a white or transparent background, black text, restrained grids, and thin marks suitable for journal reduction.
- Avoid rainbow gradients. Use a sequential palette for magnitude, a diverging palette centered on a meaningful reference value, and discrete palettes only for categories.
- Never encode a continuous value with a discrete scale merely for decoration.

## Heatmaps

- For multiple requested heatmaps, generate 3-4 palette candidates from the same data and dimensions so the user can compare style rather than layout changes. Produce both `-clean` and `-annotated` files for each candidate.
- Use `cassatt` for the book-like muted continuous style, `hiroshige` for a warmer-to-blue alternative, `rdbu` for signed or correlation values centered at zero, and `bluegreen` for nonnegative magnitude.
- Use square cells for symmetric correlation matrices. Preserve rectangular cells for expression matrices with many more columns than rows.
- Default to no numbers inside cells. Add values or significance symbols only when explicitly requested or when the matrix is small enough to remain readable.
- Keep borders at 0-0.25 pt. Use no border for dense matrices and a light or black hairline for small matrices.
- Cluster only when clustering carries analytical meaning; do not change row or column order solely for appearance.

## Resources

- [references/style-guide.md](references/style-guide.md): typography, palettes, legends, panels, and export rules.
- [references/chart-catalog.md](references/chart-catalog.md): chart-family routing and representative private source files, relative to an optional root.
- `references/source-index.csv`: relative inventory of local R examples. Useful without the book files; open a file only when its root exists.
- `config/roots.example.json`: blank template. Copy it to an uncommitted `config/roots.local.json`, or to the user config path above, and fill your own values. Leaving book paths empty is normal.
- `scripts/academic_plot_helpers.R`: reusable theme, palettes, heatmap constructor, and exporter.
- `scripts/skill_config.R`: shared root resolution for the R scripts.
- `scripts/find_plot_examples.R`: keyword search over `source-index.csv`, with relative paths resolved only for roots that exist.
- `scripts/build_source_index.R`: rebuild `source-index.csv` from configured roots and skip missing ones.
- `scripts/render_heatmap_gallery.R`: comparable heatmap candidates. Requires `--input`, or uses `examples/heatmap_demo.tsv`.
- `examples/heatmap_demo.tsv`: synthetic illustrative matrix. Not book data.
- `agents/openai.yaml`: display metadata for this skill.
