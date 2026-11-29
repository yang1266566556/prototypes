# Chart Catalog

## Source roots

- Journal-style library: `D:/R语言/R-learning/R语言学术图表绘制：用ggplot2绘制顶级期刊图表/配套资源`
- General scientific plotting library: `D:/R语言/R-learning/R语言科研绘图与学术图表绘制从入门到精通配套资源/code/code`

These are private local references. Read only the examples needed for the current figure. Do not redistribute the source tree or reproduce book prose.

## Routing table

| Need | Start with | Reuse |
| --- | --- | --- |
| Expression heatmap with groups/facets | `Chapter_8/8.6_8.7/8.6.R`, `8.7.R` | Cassatt palette, compact facets, axis treatment |
| Plain clustered heatmap | `Chapter_9/9.44_45/9.44_45.R` | clustering switches, borderless cells, compact labels |
| Standardized expression heatmap | `Chapter_9/9.40_41_43/9.40_41_43.R` | z-score mapping, Cassatt palette, dendrogram layout |
| Radial heatmap | `Chapter_9/9.48/9.48.R` | Hiroshige palette and radial coordinate logic; omit cell text by default |
| Correlation/significance matrix | `Chapter_9/9.46_47/9.46_47.R`, `Chapter_10/10.26/10.26.R` | diverging color, point-size overlay, significance marks |
| Categorical annotation heatmap | `Chapter_8/8.14/8.14.R` | grouped legend and discrete annotation rows |
| Basic heatmap | `chapter7/7.6.2 创建热力图1.R`, `创建热力图2.R` | minimal tile structure only; replace saturated blue-red defaults |
| Scatter/bubble/regression | `Chapter_7/7.1_7.2.R`, `Chapter_9/9.3/9.3.R`, `chapter7/7.1.2 示例：绘制汽车马力与燃油效率散点图.R` | point hierarchy, regression layer, group palettes |
| Box/violin/density/raincloud | `Chapter_7/7.3.R`, `Chapter_9/9.53/9.53.R`, `9.57/9.57.R`, `chapter6/6.3.2 示例：绘制婴儿生数据箱线图.R` | distribution layers and restrained fills |
| Bar/column/stacked composition | `Chapter_6/6.20_6.26.R`, `Chapter_9/9.29_30_31/9.29_30_31.R`, `chapter7/7.4.2 示例：绘制不同汽车型号的燃油效率柱状图.R` | ordering, baseline, discrete color |
| Time series/line/area | `Chapter_8/8.4/8.4.R`, `8.5.R`, `chapter7/7.2.2 示例：婴儿出生数据折线图.R` | line weights, ribbons, direct comparisons |
| PCA/PCoA/ordination | `Chapter_7/7.5/7.5.R`, `7.6/7.6.R` | group encoding, ellipses, equal coordinates |
| Volcano/forest/survival | `Chapter_9/9.12/9.12.R`, `9.37/9.37.R`, `Chapter_10/10.6/10.6.R` | threshold encoding, intervals, compact annotation |
| Alluvial/Sankey/chord/network | `Chapter_9/9.21/9.21.R`, `9.60/9.60.R`, `Chapter_10/10.13_14/10.13_14.R` | flow geometry and node/edge color systems |
| Map/spatial | `Chapter_9/9.6/9.6.R`, `chapter10/10.1 地图散点图.R`, `10.3.2 示例：加利福尼亚州城市人口密度热力图.R` | projection, spatial scales, map layering |
| 3D surface/scatter | `chapter9/9.2.2 绘制3D散点图.R`, `9.4.2 创建3D曲面图.R` | camera and surface palettes; use only when 3D is analytically justified |

## Search hints

Search `references/source-index.csv` by family, filename, package, geom, palette, or theme. Rebuild it with `scripts/build_source_index.R` if either source root changes.

