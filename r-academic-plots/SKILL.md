---
name: r-academic-plots
description: Create consistent publication-ready academic charts in R with ggplot2 by reusing the user's private local chart library and its established palettes, themes, and plotting layers. Use for R scientific figures, paper figures, ggplot2 styling, heatmaps, correlation plots, boxplots, violin plots, ordination, networks, maps, and requests such as 学术绘图, 论文图表, 科研绘图, 热图, 配色, or 按书中风格出图.
---

# R Academic Plots

Create the figure, not a tutorial. Reuse the private source library for visual decisions while adapting mappings to the user's data.

## Workflow

1. Identify the statistical message and required chart family.
2. Read [references/chart-catalog.md](references/chart-catalog.md) and select the closest source example.
3. Search the complete local index when needed:

   ```powershell
   & "D:\R\R-4.6.0\bin\Rscript.exe" --encoding=UTF-8 scripts/find_plot_examples.R "heatmap correlation"
   ```

4. Inspect only the selected original `.R` files under the two private source roots listed in the catalog.
5. Reuse plotting layers, scale choices, theme logic, legend treatment, and export proportions. Write fresh data mapping for the current dataset.
6. Source `scripts/academic_plot_helpers.R` for stable themes, palettes, heatmaps, and export settings.
7. Export a paired set unless the user explicitly requests one version:
   - `-clean`: manuscript version without title, subtitle, caption, plot tag, or explanatory small text.
   - `-annotated`: review/presentation version with only concise, factual context that helps interpret the figure.
8. Export both a vector file (`.pdf` or `.svg`) and a 300-600 dpi PNG unless the user requests one format.
9. Render and visually inspect every final figure before delivery.

On this Windows machine, invoke skill R scripts with `Rscript --encoding=UTF-8` so the Chinese private-library paths remain intact.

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
- [references/chart-catalog.md](references/chart-catalog.md): chart-family routing and representative private source files.
- `references/source-index.csv`: generated inventory of all local R examples.
- `scripts/academic_plot_helpers.R`: reusable theme, palettes, heatmap constructor, and exporter.
- `scripts/find_plot_examples.R`: keyword search over the source index.
- `scripts/build_source_index.R`: rebuild the index after the private library changes.
- `scripts/render_heatmap_gallery.R`: generate directly comparable heatmap candidates.
