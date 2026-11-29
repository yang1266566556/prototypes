args <- commandArgs(trailingOnly = TRUE)
if (!length(args)) stop("Usage: find_plot_examples.R <keywords>", call. = FALSE)

script_file <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
skill_dir <- normalizePath(file.path(dirname(script_file), ".."), winslash = "/", mustWork = TRUE)
index_file <- file.path(skill_dir, "references", "source-index.csv")
if (!file.exists(index_file)) stop("Missing source index. Run build_source_index.R first.", call. = FALSE)

query_terms <- strsplit(tolower(paste(args, collapse = " ")), "\\s+")[[1]]
index <- read.csv(index_file, check.names = FALSE, fileEncoding = "UTF-8")
haystack <- tolower(apply(index, 1, paste, collapse = " "))
score <- vapply(haystack, function(x) sum(vapply(query_terms, grepl, logical(1), x = x, fixed = TRUE)), integer(1))
matches <- index[score > 0, c("source_set", "family", "file", "packages", "geoms", "palettes", "themes")]
matches$score <- score[score > 0]
matches <- matches[order(-matches$score, matches$file), ]

if (!nrow(matches)) {
  cat("No matching examples. Try a geom, package, palette, or English chart-family keyword.\n")
} else {
  print(utils::head(matches, 20), row.names = FALSE, right = FALSE)
}

