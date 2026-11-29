args <- commandArgs(trailingOnly = TRUE)
if (!length(args)) stop("Usage: find_plot_examples.R <keywords>", call. = FALSE)

script_arg <- grep("^--file=", commandArgs(FALSE), value = TRUE)
if (!length(script_arg)) stop("Run this file with Rscript.", call. = FALSE)
script_file <- sub("^--file=", "", script_arg[[1]])
script_dir <- dirname(normalizePath(script_file, winslash = "/", mustWork = TRUE))
source(file.path(script_dir, "skill_config.R"), encoding = "UTF-8")

skill_dir <- academic_plots_skill_dir()
index_file <- file.path(skill_dir, "references", "source-index.csv")
if (!file.exists(index_file)) stop("Missing source-index.csv. Run build_source_index.R first.", call. = FALSE)

report <- academic_plots_resolve_roots(skill_dir)
academic_plots_print_root_report(report)
roots <- academic_plots_existing_roots(skill_dir)

query_terms <- strsplit(tolower(paste(args, collapse = " ")), "\\s+")[[1]]
catalog <- read.csv(index_file, check.names = FALSE, fileEncoding = "UTF-8", stringsAsFactors = FALSE)
if (!nrow(catalog)) {
  cat("source-index.csv has no rows.\n")
} else {
  haystack <- tolower(apply(catalog, 1, paste, collapse = " "))
  score <- vapply(haystack, function(x) sum(vapply(query_terms, grepl, logical(1), x = x, fixed = TRUE)), integer(1))
  matches <- catalog[score > 0, c("source_set", "family", "file", "packages", "geoms", "palettes", "themes"), drop = FALSE]
  if (!nrow(matches)) {
    cat("No matching examples. Try a geom, package, palette, or English chart-family keyword.\n")
  } else {
    matches$score <- score[score > 0]
    resolved <- character(nrow(matches))
    availability <- character(nrow(matches))
    for (i in seq_len(nrow(matches))) {
      rel <- as.character(matches$file[[i]])
      source_set <- as.character(matches$source_set[[i]])
      if (grepl("^[A-Za-z]:[/\\\\]|^/", rel)) {
        resolved[[i]] <- ""
        availability[[i]] <- "absolute-path-ignored"
        next
      }
      root <- if (source_set %in% names(roots)) roots[[source_set]] else NA_character_
      if (length(root) != 1L || is.na(root) || !nzchar(root)) {
        resolved[[i]] <- ""
        availability[[i]] <- "root-unavailable"
        next
      }
      full <- normalizePath(file.path(root, rel), winslash = "/", mustWork = FALSE)
      resolved[[i]] <- full
      availability[[i]] <- if (file.exists(full)) "ready" else "missing-file"
    }
    matches$availability <- availability
    matches$resolved <- resolved
    matches <- matches[order(-matches$score, matches$source_set, matches$file), ]
    ready <- sum(matches$availability == "ready")
    if (ready == 0) {
      cat("No matched example file is available on this machine. Create the figure from scripts/academic_plot_helpers.R and references/style-guide.md.\n")
    } else if (ready < nrow(matches)) {
      cat("Open only rows with availability ready. Skip rows whose private root is absent.\n")
    }
    options(width = 400)
    print(utils::head(matches, 20), row.names = FALSE, right = FALSE)
  }
}
