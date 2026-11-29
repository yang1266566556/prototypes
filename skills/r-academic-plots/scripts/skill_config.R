# Resolve optional private-library roots. Paths come from the environment,
# an uncommitted local config, or config/roots.example.json when that
# directory exists. This file does not embed machine-specific paths.

academic_plots_skill_dir <- function() {
  file_arg <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (!length(file_arg)) {
    stop("Cannot locate the skill directory. Run this script with Rscript.", call. = FALSE)
  }
  script_file <- sub("^--file=", "", file_arg[[1]])
  normalizePath(file.path(dirname(script_file), ".."), winslash = "/", mustWork = TRUE)
}

academic_plots_unescape_json <- function(value) {
  raw <- charToRaw(value)
  out <- raw(0)
  i <- 1L
  n <- length(raw)
  is_hex <- function(byte) grepl("^[0-9A-Fa-f]$", rawToChar(as.raw(byte)))
  while (i <= n) {
    if (raw[[i]] == 0x5c && i < n) {
      nxt <- raw[[i + 1L]]
      if (nxt == 0x75 && i + 5L <= n && all(vapply(as.raw(raw[(i + 2L):(i + 5L)]), is_hex, logical(1)))) {
        cp <- strtoi(rawToChar(raw[(i + 2L):(i + 5L)]), 16L)
        out <- c(out, charToRaw(intToUtf8(cp)))
        i <- i + 6L
        next
      }
      mapped <- switch(
        rawToChar(as.raw(nxt)),
        "\"" = as.raw(0x22),
        "\\" = as.raw(0x5c),
        "/" = as.raw(0x2f),
        "b" = as.raw(0x08),
        "f" = as.raw(0x0c),
        "n" = as.raw(0x0a),
        "r" = as.raw(0x0d),
        "t" = as.raw(0x09),
        as.raw(nxt)
      )
      out <- c(out, mapped)
      i <- i + 2L
      next
    }
    out <- c(out, raw[[i]])
    i <- i + 1L
  }
  text <- rawToChar(out)
  Encoding(text) <- "UTF-8"
  text
}

academic_plots_json_pairs <- function(text) {
  pattern <- "\"((?:[^\"\\\\]|\\\\.)*)\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\""
  found <- gregexpr(pattern, text, perl = TRUE)[[1]]
  if (found[[1]] == -1L) return(list())
  full <- regmatches(text, list(found))[[1]]
  lapply(full, function(item) {
    parts <- regmatches(item, regexec(pattern, item, perl = TRUE))[[1]]
    list(
      key = academic_plots_unescape_json(parts[[2]]),
      value = academic_plots_unescape_json(parts[[3]])
    )
  })
}

academic_plots_empty_config <- function() {
  list(rscript = NA_character_, roots = list())
}

academic_plots_read_config <- function(path) {
  if (length(path) != 1L || is.na(path) || !nzchar(path) || !file.exists(path)) {
    return(academic_plots_empty_config())
  }
  lines <- tryCatch(readLines(path, warn = FALSE, encoding = "UTF-8"), error = function(e) NULL)
  if (is.null(lines)) {
    warning("Could not read config: ", path, call. = FALSE)
    return(academic_plots_empty_config())
  }
  pairs <- tryCatch(academic_plots_json_pairs(paste(lines, collapse = "\n")), error = function(e) NULL)
  if (is.null(pairs)) {
    warning("Could not parse config: ", path, call. = FALSE)
    return(academic_plots_empty_config())
  }
  config <- academic_plots_empty_config()
  for (pair in pairs) {
    if (pair$key == "rscript") config$rscript <- pair$value
    if (pair$key %in% c("journal", "general")) config$roots[[pair$key]] <- pair$value
  }
  config
}

academic_plots_user_config_path <- function(skill_dir) {
  explicit <- Sys.getenv("R_ACADEMIC_PLOTS_CONFIG", unset = NA_character_)
  if (!is.na(explicit)) return(explicit)

  rooted <- function(base, ...) {
    if (!nzchar(base)) return(NA_character_)
    file.path(base, ...)
  }
  candidates <- c(
    file.path(skill_dir, "config", "roots.local.json"),
    rooted(Sys.getenv("APPDATA", unset = ""), "r-academic-plots", "roots.json"),
    rooted(Sys.getenv("HOME", unset = ""), ".config", "r-academic-plots", "roots.json"),
    rooted(Sys.getenv("USERPROFILE", unset = ""), ".config", "r-academic-plots", "roots.json")
  )
  candidates <- candidates[!is.na(candidates) & nzchar(candidates)]
  existing <- candidates[file.exists(candidates)]
  if (length(existing)) existing[[1]] else NA_character_
}

academic_plots_normalize_dir <- function(path) {
  normalizePath(path, winslash = "/", mustWork = TRUE)
}

academic_plots_resolve_roots <- function(skill_dir) {
  user_cfg <- academic_plots_read_config(academic_plots_user_config_path(skill_dir))
  example_cfg <- academic_plots_read_config(file.path(skill_dir, "config", "roots.example.json"))
  env_names <- c(journal = "R_ACADEMIC_PLOTS_JOURNAL", general = "R_ACADEMIC_PLOTS_GENERAL")

  lapply(names(env_names), function(name) {
    env_val <- Sys.getenv(env_names[[name]], unset = NA_character_)
    if (!is.na(env_val)) {
      if (nzchar(env_val) && dir.exists(env_val)) {
        return(list(name = name, path = academic_plots_normalize_dir(env_val), status = "env"))
      }
      return(list(name = name, path = NA_character_, status = "env-missing"))
    }

    user_val <- user_cfg$roots[[name]]
    if (!is.null(user_val) && !is.na(user_val) && nzchar(user_val)) {
      if (dir.exists(user_val)) {
        return(list(name = name, path = academic_plots_normalize_dir(user_val), status = "config"))
      }
      return(list(name = name, path = NA_character_, status = "config-missing"))
    }

    example_val <- example_cfg$roots[[name]]
    if (!is.null(example_val) && !is.na(example_val) && nzchar(example_val) && dir.exists(example_val)) {
      return(list(name = name, path = academic_plots_normalize_dir(example_val), status = "example"))
    }
    list(name = name, path = NA_character_, status = "absent")
  })
}

academic_plots_existing_roots <- function(skill_dir) {
  report <- academic_plots_resolve_roots(skill_dir)
  present <- Filter(function(row) row$status %in% c("env", "config", "example"), report)
  if (!length(present)) return(character())
  paths <- vapply(present, function(row) row$path, character(1))
  names(paths) <- vapply(present, function(row) row$name, character(1))
  paths
}

academic_plots_print_root_report <- function(report) {
  for (row in report) {
    detail <- switch(
      row$status,
      env = row$path,
      config = row$path,
      example = row$path,
      "env-missing" = "skipped because the environment path is not a directory",
      "config-missing" = "skipped because the configured path is not a directory",
      absent = "not configured",
      row$status
    )
    cat(sprintf("Root %s [%s]: %s\n", row$name, row$status, detail))
  }
  invisible(report)
}
