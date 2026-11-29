args <- commandArgs(trailingOnly = TRUE)
script_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
script_dir <- dirname(normalizePath(script_file, winslash = "/", mustWork = TRUE))
skill_dir <- normalizePath(file.path(script_dir, ".."), winslash = "/", mustWork = TRUE)
source(file.path(script_dir, "academic_plot_helpers.R"), encoding = "UTF-8")

named_value <- function(prefix) {
  hit <- grep(paste0("^", prefix, "="), args, value = TRUE)
  if (length(hit)) sub(paste0("^", prefix, "="), "", hit[[1]]) else NULL
}

positional <- args[!grepl("^--(input|output)=", args)]
input_file <- named_value("--input")
output_dir <- named_value("--output")
if (is.null(input_file)) {
  if (length(positional) >= 1) {
    input_file <- positional[[1]]
  } else {
    input_file <- file.path(skill_dir, "examples", "heatmap_demo.tsv")
    cat("No input path given. Using bundled synthetic example examples/heatmap_demo.tsv. This is illustrative skill data, not private book data.\n")
  }
}
if (!nzchar(input_file) || !file.exists(input_file)) {
  stop("Heatmap input TSV not found. Pass --input=PATH. A synthetic example is shipped at examples/heatmap_demo.tsv.", call. = FALSE)
}
if (is.null(output_dir)) {
  output_dir <- if (length(positional) >= 2) positional[[2]] else file.path(getwd(), "heatmap-candidates")
}

if (!requireNamespace("readr", quietly = TRUE) ||
    !requireNamespace("tidyr", quietly = TRUE) ||
    !requireNamespace("dplyr", quietly = TRUE)) {
  stop("Packages 'readr', 'tidyr', and 'dplyr' are required. Install them manually, then rerun.", call. = FALSE)
}

wide <- readr::read_tsv(input_file, show_col_types = FALSE)
id_column <- names(wide)[1]
numeric_columns <- names(wide)[vapply(wide, is.numeric, logical(1))]
if (!length(numeric_columns)) stop("The input must contain numeric heatmap columns.", call. = FALSE)

matrix_values <- as.matrix(wide[numeric_columns])
scaled_values <- scale(matrix_values)
scaled_values[!is.finite(scaled_values)] <- 0
scaled <- data.frame(sample = wide[[id_column]], scaled_values, check.names = FALSE)
long <- tidyr::pivot_longer(scaled, -sample, names_to = "feature", values_to = "z")
long$sample <- factor(long$sample, levels = rev(wide[[id_column]]))
long$feature <- factor(long$feature, levels = numeric_columns)

dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
presets <- list(
  cassatt = list(palette = "cassatt", border = "#1F1F1F", width = 0.12),
  hiroshige = list(palette = "hiroshige", border = "white", width = 0.16),
  rdbu = list(palette = "rdbu", border = NA, width = 0),
  bluegreen = list(palette = "bluegreen", border = "#F2F2F2", width = 0.10)
)

clean_plots <- list()
annotated_plots <- list()
for (name in names(presets)) {
  preset <- presets[[name]]
  midpoint <- if (name == "bluegreen") NULL else 0
  values <- if (name == "bluegreen") {
    transform(long, z = z - min(z, na.rm = TRUE))
  } else {
    long
  }
  clean_plot <- plot_academic_heatmap(
    values,
    x = "feature",
    y = "sample",
    fill = "z",
    palette = preset$palette,
    midpoint = midpoint,
    border_color = preset$border,
    border_width = preset$width,
    legend_title = if (name == "bluegreen") "Relative value" else "Z-score",
    base_size = 8,
    x_angle = 60
  ) +
    ggplot2::theme(
      axis.text.x = ggplot2::element_text(size = 6.5, angle = 60, hjust = 1, vjust = 1),
      axis.text.y = ggplot2::element_text(size = 6.5),
      legend.title = ggplot2::element_text(size = 8),
      legend.text = ggplot2::element_text(size = 7),
      plot.margin = ggplot2::margin(4, 4, 4, 4, unit = "mm")
    )
  context <- if (name == "bluegreen") {
    list(
      title = "Relative expression profile",
      subtitle = sprintf("%d samples x %d features | Shifted column-wise z-score", nrow(wide), length(numeric_columns)),
      caption = "Darker green shows a larger relative value."
    )
  } else {
    list(
      title = "Standardized expression profile",
      subtitle = sprintf("%d samples x %d features | Column-wise z-score", nrow(wide), length(numeric_columns)),
      caption = "Color shows the standardized value within each feature."
    )
  }
  annotated_plot <- add_figure_context(
    clean_plot,
    title = context$title,
    subtitle = context$subtitle,
    caption = context$caption,
    base_size = 8
  )
  clean_plots[[name]] <- clean_plot
  annotated_plots[[name]] <- annotated_plot
  save_academic_plot(
    clean_plot,
    file.path(output_dir, paste0("heatmap-", name, "-clean.png")),
    width_mm = 178,
    height_mm = 90,
    dpi = 300
  )
  save_academic_plot(
    clean_plot,
    file.path(output_dir, paste0("heatmap-", name, "-clean.pdf")),
    width_mm = 178,
    height_mm = 90,
    dpi = 300
  )
  save_academic_plot(
    annotated_plot,
    file.path(output_dir, paste0("heatmap-", name, "-annotated.png")),
    width_mm = 178,
    height_mm = 105,
    dpi = 300
  )
  save_academic_plot(
    annotated_plot,
    file.path(output_dir, paste0("heatmap-", name, "-annotated.pdf")),
    width_mm = 178,
    height_mm = 105,
    dpi = 300
  )
}

if (requireNamespace("patchwork", quietly = TRUE)) {
  clean_gallery <- patchwork::wrap_plots(clean_plots, ncol = 2) + patchwork::plot_layout(guides = "collect")
  clean_gallery <- clean_gallery & ggplot2::theme(legend.position = "right")
  save_academic_plot(
    clean_gallery,
    file.path(output_dir, "heatmap-gallery-clean.png"),
    width_mm = 260,
    height_mm = 190,
    dpi = 300
  )
  annotated_gallery <- patchwork::wrap_plots(annotated_plots, ncol = 2) + patchwork::plot_layout(guides = "collect")
  annotated_gallery <- annotated_gallery & ggplot2::theme(legend.position = "right")
  save_academic_plot(
    annotated_gallery,
    file.path(output_dir, "heatmap-gallery-annotated.png"),
    width_mm = 260,
    height_mm = 220,
    dpi = 300
  )
}

cat(sprintf("Rendered %d heatmap presets in clean and annotated variants -> %s\n", length(clean_plots), normalizePath(output_dir, winslash = "/", mustWork = FALSE)))
