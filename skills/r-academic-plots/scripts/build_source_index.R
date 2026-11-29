args <- commandArgs(trailingOnly = TRUE)

script_arg <- grep("^--file=", commandArgs(FALSE), value = TRUE)
if (!length(script_arg)) stop("Run this file with Rscript.", call. = FALSE)
script_file <- sub("^--file=", "", script_arg[[1]])
script_dir <- dirname(normalizePath(script_file, winslash = "/", mustWork = TRUE))
source(file.path(script_dir, "skill_config.R"), encoding = "UTF-8")

skill_dir <- academic_plots_skill_dir()
output_file <- if (length(args)) args[[1]] else file.path(skill_dir, "references", "source-index.csv")
columns <- c("source_set", "family", "file", "packages", "geoms", "palettes", "themes")

empty_index <- function() {
  frame <- data.frame(
    source_set = character(),
    family = character(),
    file = character(),
    packages = character(),
    geoms = character(),
    palettes = character(),
    themes = character(),
    stringsAsFactors = FALSE
  )
  frame <- frame[columns]
  frame
}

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

read_index <- function(path) {
  if (!file.exists(path)) return(empty_index())
  frame <- read.csv(path, check.names = FALSE, fileEncoding = "UTF-8", stringsAsFactors = FALSE)
  missing <- setdiff(columns, names(frame))
  if (length(missing)) {
    stop("Existing source-index.csv is missing columns: ", paste(missing, collapse = ", "), call. = FALSE)
  }
  frame[columns]
}

report <- academic_plots_resolve_roots(skill_dir)
academic_plots_print_root_report(report)
roots <- academic_plots_existing_roots(skill_dir)

if (!length(roots)) {
  cat("No private source roots are present. Left source-index.csv unchanged.\n")
  cat("Empty book paths are normal. Create the figure from scripts/academic_plot_helpers.R and references/style-guide.md.\n")
  cat("To add roots, set R_ACADEMIC_PLOTS_JOURNAL and R_ACADEMIC_PLOTS_GENERAL, or copy config/roots.example.json to an uncommitted roots.local.json and fill only directories you have.\n")
} else {
  rows <- list()
  for (source_name in names(roots)) {
    root <- roots[[source_name]]
    root_norm <- normalizePath(root, winslash = "/", mustWork = TRUE)
    files <- list.files(root_norm, pattern = "\\.[Rr]$", recursive = TRUE, full.names = TRUE)
    prefix <- paste0(root_norm, "/")
    for (path in files) {
      path_norm <- normalizePath(path, winslash = "/", mustWork = TRUE)
      if (!startsWith(path_norm, prefix)) {
        warning("Skipping a file outside the configured root.", call. = FALSE)
        next
      }
      rel <- substring(path_norm, nchar(prefix) + 1L)
      text <- paste(readLines(path_norm, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
      rows[[length(rows) + 1L]] <- data.frame(
        source_set = source_name,
        family = detect_family(rel, text),
        file = rel,
        packages = extract_unique(text, "(?<=library\\()[A-Za-z][A-Za-z0-9.]*"),
        geoms = extract_unique(text, "geom_[A-Za-z0-9_]+"),
        palettes = extract_unique(text, "(met\\.brewer|brewer\\.pal|scale_(fill|color|colour)_[A-Za-z0-9_]+)"),
        themes = extract_unique(text, "theme(_[A-Za-z0-9_]+)?\\("),
        stringsAsFactors = FALSE
      )
    }
  }

  scanned <- names(roots)
  fresh <- if (length(rows)) do.call(rbind, rows) else empty_index()
  previous <- read_index(output_file)
  keep <- previous[!previous$source_set %in% scanned, , drop = FALSE]
  absolute <- grepl("^[A-Za-z]:[/\\\\]|^/", keep$file)
  if (any(absolute)) {
    cat(sprintf(
      "Dropped %d existing rows that still used absolute paths for roots that were not scanned.\n",
      sum(absolute)
    ))
    keep <- keep[!absolute, , drop = FALSE]
  }
  catalog <- rbind(fresh, keep)
  catalog <- catalog[columns]
  for (column in columns) catalog[[column]] <- as.character(catalog[[column]])

  if (any(grepl("^[A-Za-z]:[/\\\\]|^/", catalog$file))) {
    stop("Refusing to write absolute paths into source-index.csv.", call. = FALSE)
  }

  dir.create(dirname(output_file), recursive = TRUE, showWarnings = FALSE)
  write.csv(catalog, output_file, row.names = FALSE, fileEncoding = "UTF-8")
  cat(sprintf(
    "Wrote %d relative rows (%d scanned, %d kept) -> %s\n",
    nrow(catalog),
    nrow(fresh),
    nrow(keep),
    normalizePath(output_file, winslash = "/", mustWork = FALSE)
  ))
}
