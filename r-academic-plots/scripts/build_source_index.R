args <- commandArgs(trailingOnly = TRUE)

skill_dir <- normalizePath(file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])), ".."), winslash = "/", mustWork = TRUE)
output_file <- if (length(args)) args[[1]] else file.path(skill_dir, "references", "source-index.csv")

source_roots <- c(
  journal = "D:/R语言/R-learning/R语言学术图表绘制：用ggplot2绘制顶级期刊图表/配套资源",
  general = "D:/R语言/R-learning/R语言科研绘图与学术图表绘制从入门到精通配套资源/code/code"
)

detect_family <- function(path, text) {
  haystack <- tolower(paste(path, text, collapse = " "))
  rules <- list(
    heatmap = "heatmap|geom_tile|geom_raster|corrplot|热力图",
    map = "geom_sf|leaflet|map_data|地形图|地图",
    network_flow = "ggraph|igraph|alluvial|sankey|chord|network|tree|网络图|树状图",
    ordination = "pca|pcoa|ordination|主成分",
    distribution = "boxplot|violin|density|histogram|箱线图|小提琴|密度图|直方图",
    bar = "geom_bar|geom_col|barplot|柱状图|条形图",
    time_series = "geom_line|geom_area|time series|时间序列|折线图|面积图",
    scatter = "geom_point|scatter|bubble|regression|散点图|气泡图|回归图",
    three_d = "plot_ly|scatter3d|surface|3d|三维|3D",
    composition = "pie|waffle|mosaic|radar|ternary|饼图|雷达图|三元",
    interval = "forest|survival|volcano|errorbar|森林图|生存|火山图"
  )
  hits <- names(rules)[vapply(rules, function(pattern) grepl(pattern, haystack, perl = TRUE), logical(1))]
  if (length(hits)) paste(hits, collapse = ";") else "other"
}

extract_unique <- function(text, pattern) {
  hits <- unlist(regmatches(text, gregexpr(pattern, text, perl = TRUE)), use.names = FALSE)
  paste(sort(unique(hits[nzchar(hits)])), collapse = ";")
}

rows <- list()
for (source_name in names(source_roots)) {
  root <- source_roots[[source_name]]
  if (!dir.exists(root)) next
  files <- list.files(root, pattern = "\\.[Rr]$", recursive = TRUE, full.names = TRUE)
  for (path in files) {
    text <- paste(readLines(path, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
    rows[[length(rows) + 1L]] <- data.frame(
      source_set = source_name,
      family = detect_family(path, text),
      file = normalizePath(path, winslash = "/", mustWork = FALSE),
      packages = extract_unique(text, "(?<=library\\()[A-Za-z][A-Za-z0-9.]*"),
      geoms = extract_unique(text, "geom_[A-Za-z0-9_]+"),
      palettes = extract_unique(text, "(met\\.brewer|brewer\\.pal|scale_(fill|color|colour)_[A-Za-z0-9_]+)"),
      themes = extract_unique(text, "theme(_[A-Za-z0-9_]+)?\\("),
      stringsAsFactors = FALSE
    )
  }
}

index <- if (length(rows)) do.call(rbind, rows) else data.frame()
dir.create(dirname(output_file), recursive = TRUE, showWarnings = FALSE)
write.csv(index, output_file, row.names = FALSE, fileEncoding = "UTF-8")
cat(sprintf("Indexed %d R scripts -> %s\n", nrow(index), normalizePath(output_file, winslash = "/", mustWork = FALSE)))

