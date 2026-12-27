# Executor for book R scripts / gallery R code inside sci-plot studio.
# Args: <script_path> <user_csv_or_empty> <palette_hex_or_empty> <font_scale> <width_in> <height_in>
#       <out_pdf> <out_png> <dpi> <work_dir>

args <- commandArgs(trailingOnly = TRUE)
script_path <- args[1]
user_csv    <- args[2]
pal_hex     <- args[3]
font_scale  <- as.numeric(args[4])
width_in    <- as.numeric(args[5])
height_in   <- as.numeric(args[6])
out_pdf     <- args[7]
out_png     <- args[8]
dpi         <- as.numeric(args[9])
work_dir    <- args[10]
if (identical(user_csv, "NONE")) user_csv <- ""
if (identical(pal_hex, "NONE")) pal_hex <- ""

rt_path <- Sys.getenv("SCIPLOT_R_RUNTIME", "")
if (nzchar(rt_path) && file.exists(rt_path)) source(rt_path, local = globalenv())

setwd(work_dir)
set.seed(42)
if (nzchar(pal_hex)) Sys.setenv("SCIPLOT_PALETTE_HEX" = pal_hex)

.user_df <- NULL
if (nzchar(user_csv) && file.exists(user_csv)) {
  .user_df <- tryCatch(read.csv(user_csv, stringsAsFactors = FALSE, check.names = FALSE), error = function(e) NULL)
}

# When user dataset is supplied, substitute inline simulated CSV dataframes with mapped user columns
if (!is.null(.user_df) && nrow(.user_df) > 0) {
  .user_df_global <- .user_df
  .orig_read_csv <- utils::read.csv
  read.csv <- function(file, ...) {
    dots <- list(...)
    txt <- NULL
    if (!missing(file) && is.character(file) && length(file) == 1 && grepl("\n", file, fixed = TRUE)) txt <- file
    if (is.null(txt) && !is.null(dots$text)) txt <- dots$text
    if (!is.null(txt) && nchar(txt) > 80) {
      hdr <- strsplit(sub("\n.*$", "", txt), ",", fixed = TRUE)[[1]]
      hdr <- gsub('^"|"$', '', trimws(hdr))
      out <- data.frame(row.names = seq_len(nrow(.user_df_global)))
      for (h in hdr) {
        if (h %in% names(.user_df_global)) {
          out[[h]] <- .user_df_global[[h]]
        } else {
          out[[h]] <- 1
        }
      }
      return(out)
    }
    do.call(.orig_read_csv, c(list(file = file), dots))
  }
  assign("read.csv", read.csv, envir = globalenv())
}

scratch_pdf <- file.path(work_dir, ".sciplot_scratch.pdf")
if (capabilities("cairo")) cairo_pdf(scratch_pdf, width = width_in, height = height_in) else pdf(scratch_pdf, width = width_in, height = height_in)

lines_txt <- readLines(script_path, warn = FALSE, encoding = "UTF-8")
force_scratch <- any(grepl("^#[[:space:]]*@mode[[:space:]]+scratch", lines_txt))

# Robust native-R parser with safe multi-line continuation (only accumulates lines on "unexpected end of input")
parse_user_code <- function(lines_chr) {
  full <- tryCatch(parse(text = lines_chr, encoding = "UTF-8"), error = function(e) e)
  if (inherits(full, "expression")) return(full)
  out <- list()
  buf <- ""
  nlines <- length(lines_chr)
  for (k in seq_len(nlines)) {
    buf <- paste0(buf, if (nzchar(buf)) "\n" else "", lines_chr[k])
    parsed <- tryCatch(parse(text = buf, encoding = "UTF-8"), error = function(e) e)
    if (inherits(parsed, "expression")) {
      for (ei in seq_along(parsed)) out[[length(out) + 1L]] <- parsed[[ei]]
      buf <- ""
    } else {
      msg_e <- conditionMessage(parsed)
      incomplete <- grepl("unexpected end of input|unexpected end of line|unterminated", msg_e, ignore.case = TRUE)
      # If string literal left open on this line, keep accumulating
      n_quotes <- length(gregexpr('"', buf, fixed = TRUE)[[1]])
      if (n_quotes == -1) n_quotes <- 0
      n_quotes <- sum(gregexpr('"', buf, fixed = TRUE)[[1]] > 0)
      if (!incomplete && (n_quotes %% 2) == 0 && k < nlines) {
        # Genuine syntax error within a closed expression: drop just the last line and retry previous buffer
        prev_buf <- paste(lines_chr[max(1, k - 25):(k - 1)], collapse = "\n")
        buf <- prev_buf
        # Verify shorter buffer either parses or is incomplete; otherwise clear
        test_prev <- tryCatch(parse(text = buf, encoding = "UTF-8"), error = function(e) e)
        if (inherits(test_prev, "expression")) {
          for (ei in seq_along(test_prev)) out[[length(out) + 1L]] <- test_prev[[ei]]
          buf <- ""
        } else if (!grepl("unexpected end of input", conditionMessage(test_prev), ignore.case = TRUE)) {
          buf <- ""
        }
      }
    }
  }
  as.expression(out)
}

# Execute inside a dedicated function frame so loop-internal variables (ex, v_res, etc.) never leak or overwrite user variables
run_user_exprs_isolated <- function(lines_chr) {
  exprs_loc <- parse_user_code(lines_chr)
  user_env <- new.env(parent = globalenv())
  eval_ok_n <- 0L
  err_msgs_loc <- character(0)
  captured_loc <- list()
  src_names_loc <- character(0)
  record_gg_fn <- function(x_obj, src_nm = NA_character_) {
    captured_loc[[length(captured_loc) + 1L]] <<- x_obj
    src_names_loc <<- c(src_names_loc, if (is.null(src_nm) || is.na(src_nm)) NA_character_ else as.character(src_nm))
  }
  for (ex_item in exprs_loc) {
    preview <- substr(gsub("[[:space:]]+", " ", paste(deparse(ex_item), collapse = " ")), 1, 85)
    tryCatch({
      is_ass <- is.call(ex_item) && (identical(ex_item[[1]], as.name("<-")) || identical(ex_item[[1]], as.name("=")) || identical(ex_item[[1]], as.name("<<-")))
      lhs_name <- if (is_ass && is.symbol(ex_item[[2]])) as.character(ex_item[[2]]) else NULL
      vis_res <- withVisible(eval(ex_item, envir = user_env))
      if (!is.null(lhs_name) && exists(lhs_name, envir = user_env, inherits = FALSE)) {
        obj_val <- get(lhs_name, envir = user_env, inherits = FALSE)
        if (inherits(obj_val, c("gg", "patchwork", "grob", "gtable"))) record_gg_fn(obj_val, lhs_name)
      }
      if (!is.null(vis_res$value) && inherits(vis_res$value, c("gg", "patchwork"))) {
        record_gg_fn(vis_res$value, if (is_ass && !is.null(lhs_name)) lhs_name else NA_character_)
        if (vis_res$visible) tryCatch(print(vis_res$value), error = function(e) NULL)
      } else if (vis_res$visible && !is.null(vis_res$value)) {
        if (inherits(vis_res$value, c("grob", "gtable", "recordedplot", "ggmatrix"))) {
          record_gg_fn(vis_res$value)
        }
        if (!inherits(vis_res$value, c("element", "theme", "ggplot2::element", "ggplot2::theme"))) {
          tryCatch(print(vis_res$value), error = function(e) tryCatch(grid::grid.draw(vis_res$value), error = function(e2) NULL))
        }
      }
        for (fn_nm2 in ls(envir = user_env, all.names = TRUE)) {
        fv2 <- tryCatch(get(fn_nm2, envir = user_env, inherits = FALSE), error = function(e) NULL)
        if (is.function(fv2)) try(assign(fn_nm2, fv2, envir = globalenv()), silent = TRUE)
      }
      eval_ok_n <- eval_ok_n + 1L
    }, error = function(e) {
      err_msgs_loc <<- c(err_msgs_loc, paste0("{", preview, "} ", gsub("[\r\n]+", " ", substr(conditionMessage(e), 1, 150))))
    })
  }
  # Close any graphics devices user left open during script execution? Keep scratch_pdf open: close others if multiple devs
  list(eval_count = eval_ok_n, err_msgs = err_msgs_loc, captured = captured_loc, src_names = src_names_loc)
}

render_grob_pdf <- function(obj, path) {
  if (capabilities("cairo")) cairo_pdf(path, width = width_in, height = height_in) else pdf(path, width = width_in, height = height_in)
  tryCatch(draw_object_with_font_scale(obj, font_scale), error = function(e) cat('RENDER_ERR:', conditionMessage(e), '\n'))
  while (length(dev.list()) > 0) try(dev.off(), silent = TRUE)
}
render_grob_png <- function(obj, path) {
  if (requireNamespace("ragg", quietly = TRUE)) {
    ragg::agg_png(path, width = width_in, height = height_in, units = "in", res = min(dpi, 600))
  } else {
    grDevices::png(path, width = width_in, height = height_in, units = "in", res = min(dpi, 600), type = "cairo")
  }
  tryCatch(draw_object_with_font_scale(obj, font_scale), error = function(e) cat('RENDER_ERR:', conditionMessage(e), '\n'))
  while (length(dev.list()) > 0) try(dev.off(), silent = TRUE)
}


# ---- Preferred path: execute whole script via sys.source in isolated env (RStudio-equivalent) ----
# Preserves multi-layer chaining without partial-layer silent skipping; falls back to per-expression eval on error.
full_source_done <- FALSE
if (Sys.getenv("SCIPLOT_R_FULL_SOURCE", "1") != "0") {
  tmp_fs_pdf <- file.path(work_dir, ".sciplot_fs_scratch.pdf")
  if (file.exists(tmp_fs_pdf)) try(file.remove(tmp_fs_pdf), silent = TRUE)
  if (capabilities("cairo")) cairo_pdf(tmp_fs_pdf, width = width_in, height = height_in) else pdf(tmp_fs_pdf, width = width_in, height = height_in)
  fs_ok <- FALSE
  fs_obj <- NULL
  tryCatch({
    es <- new.env(parent = globalenv())
    es$print <- function(x, ...) {
      if (inherits(x, c("gg", "patchwork", "grob", "gtable"))) {
        assign(".fs_last_printed", x, envir = es)
        # keep print behavior for non-ggplot handled below; suppress drawing here so we render chosen object once
      }
      invisible(x)
    }
    fs_first <- tryCatch({ sys.source(script_path, envir = es); TRUE }, error = function(e) e)
    if (inherits(fs_first, "condition")) {
      msg1 <- conditionMessage(fs_first)
      if (grepl("could not find function|there is no package called", msg1, ignore.case = TRUE)) {
        while (length(dev.list()) > 0) try(dev.off(), silent = TRUE)
        if (capabilities("cairo")) cairo_pdf(tmp_fs_pdf, width = width_in, height = height_in) else pdf(tmp_fs_pdf, width = width_in, height = height_in)
        .sci_load_all_pkgs()
        sys.source(script_path, envir = es)
      } else {
        stop(fs_first)
      }
    }
    fs_ok <- TRUE
  }, error = function(e) {
    fs_ok <<- FALSE
    fs_err_msg <<- conditionMessage(e)
  })
  while (length(dev.list()) > 0) try(dev.off(), silent = TRUE)
  if (fs_ok) {
      # Expose user-defined helper functions (e.g. mean_sd) to globalenv so ggplot2 stat_summary/get() resolves them
      for (fn_nm in ls(envir = es, all.names = TRUE)) {
        fv <- tryCatch(get(fn_nm, envir = es, inherits = FALSE), error = function(e) NULL)
        if (is.function(fv) && !identical(fn_nm, "print")) try(assign(fn_nm, fv, envir = globalenv()), silent = TRUE)
      }
    # Choose final object: printed gg > `out` > `p` > last gg/patchwork variable in es
    if (exists(".fs_last_printed", envir = es, inherits = FALSE) && inherits(get(".fs_last_printed", envir = es), c("gg", "patchwork"))) {
      fs_obj <- get(".fs_last_printed", envir = es)
    }
    if (is.null(fs_obj)) {
      for (nm in c("out", "p", "p_all", "fig")) {
        if (exists(nm, envir = es, inherits = FALSE) && inherits(get(nm, envir = es), c("gg", "patchwork"))) {
          fs_obj <- get(nm, envir = es)
          break
        }
      }
    }
    if (is.null(fs_obj)) {
      cand_nms <- rev(ls(envir = es, all.names = TRUE))
      for (nm in cand_nms) {
        v <- tryCatch(get(nm, envir = es, inherits = FALSE), error = function(e) NULL)
        if (inherits(v, c("patchwork", "gg"))) { fs_obj <- v; break }
      }
    }
    if (!is.null(fs_obj) && inherits(fs_obj, c("gg", "patchwork"))) {
      render_grob_pdf(fs_obj, out_pdf)
      render_grob_png(fs_obj, out_png)
      ok_fs <- file.exists(out_pdf) && file.info(out_pdf)$size > 1200
      if (ok_fs) {
        try(file.remove(tmp_fs_pdf), silent = TRUE)
        try(file.remove(scratch_pdf), silent = TRUE)
        cat(sprintf("EXEC_STATUS ok=TRUE mode=full_source n_captured=1 eval_ok=1 eval_err=0\n"))
        quit(save = "no", status = 0)
      }
    } else if (file.exists(tmp_fs_pdf) && file.info(tmp_fs_pdf)$size > 1200) {
      # Non-gg graphics (circlize / base R / ComplexHeatmap) drawn directly to device: use captured PDF pages
      file.copy(tmp_fs_pdf, out_pdf, overwrite = TRUE)
      if (requireNamespace("pdftools", quietly = TRUE)) {
        try(pdftools::pdf_render_png(tmp_fs_pdf, dpi = min(dpi, 300), pages = 1) -> pg1, silent = TRUE)
        if (exists("pg1")) try(png::writePNG(pg1, out_png), silent = TRUE)
      }
      try(file.remove(tmp_fs_pdf), silent = TRUE)
      try(file.remove(scratch_pdf), silent = TRUE)
      cat(sprintf("EXEC_STATUS ok=TRUE mode=full_source_device n_captured=0 eval_ok=1 eval_err=0\n"))
      quit(save = "no", status = 0)
    }
  } else {
    cat(sprintf("FULL_SOURCE_FALLBACK: %s\n", substr(fs_err_msg, 1, 200)))
  }
  try(file.remove(tmp_fs_pdf), silent = TRUE)
}

.run_out <- run_user_exprs_isolated(lines_txt)
captured <- .run_out$captured
src_names <- .run_out$src_names
eval_count <- .run_out$eval_count
err_msgs <- .run_out$err_msgs
while (length(dev.list()) > 0) try(dev.off(), silent = TRUE)

# Deduplicate gg objects by layer signature
gg_list <- list(); gg_srcs <- character(0)
for (ii in seq_along(captured)) {
  if (inherits(captured[[ii]], c("gg", "patchwork"))) {
    gg_list[[length(gg_list) + 1L]] <- captured[[ii]]
    gg_srcs <- c(gg_srcs, src_names[ii])
  }
}
uniq_gg <- gg_list

final_obj <- NULL
mode_used <- "none"
if (length(gg_list) >= 1) {
  # Rule 1: any patchwork present -> use the LAST patchwork object (most complete composition)
  pw_flags <- sapply(gg_list, function(x) inherits(x, "patchwork"))
  if (any(pw_flags)) {
    pw_idx <- which(pw_flags)
    final_obj <- gg_list[[pw_idx[length(pw_idx)]]]
    mode_used <- "patchwork"
  } else {
    last_src <- gg_srcs[length(gg_srcs)]
    # Rule 2: last captured came from print(p) or bare expression (NA source) -> trust final printed object
    if (is.na(last_src)) {
      final_obj <- gg_list[[length(gg_list)]]
      mode_used <- "single_gg"
    } else {
      valid_srcs <- gg_srcs[!is.na(gg_srcs)]
      u_srcs <- unique(valid_srcs)
      # Rule 3: single variable reassigned repeatedly -> use last value of that variable
      if (length(u_srcs) <= 1) {
        final_obj <- gg_list[[length(gg_list)]]
        mode_used <- "single_gg"
      } else if (requireNamespace("patchwork", quietly = TRUE)) {
        # Rule 4: multiple distinct plot variables and no print/patchwork combination -> compose last of each variable
        pick_idx <- sapply(u_srcs, function(nm) max(which(!is.na(gg_srcs) & gg_srcs == nm)))
        if (length(pick_idx) > 1 && all(pick_idx == seq.int(pick_idx[1], length.out = length(pick_idx)))) {
          # Only compose consecutive variable definitions (e.g., p1, p2 assigned and never printed)
          use_g <- gg_list[pick_idx][seq_len(min(6, length(pick_idx)))]
          nc <- if (length(use_g) == 2) 2 else 2
          final_obj <- patchwork::wrap_plots(use_g, ncol = nc)
          mode_used <- "wrap_plots"
        } else {
          final_obj <- gg_list[[length(gg_list)]]
          mode_used <- "single_gg"
        }
      } else {
        final_obj <- gg_list[[length(gg_list)]]
        mode_used <- "single_gg"
      }
    }
  }
}

ok_render <- FALSE
if (!is.null(final_obj)) {
  render_grob_pdf(final_obj, out_pdf)
  render_grob_png(final_obj, out_png)
  ok_render <- file.exists(out_pdf) && file.info(out_pdf)$size > 1200
}

if (force_scratch && file.exists(scratch_pdf) && file.info(scratch_pdf)$size > 1200) {
  file.copy(scratch_pdf, out_pdf, overwrite = TRUE)
  ok_render <- TRUE
  mode_used <- "scratch_pages"
}
# Fallback: render non-gg captured grob/gtable objects, or use scratch_pdf pages for base-R graphics
if (!ok_render) {
  non_gg <- Filter(function(x) inherits(x, c("grob", "gtable", "ggmatrix")) && !inherits(x, "gg"), captured)
  if (length(non_gg) > 0) {
    obj <- non_gg[[length(non_gg)]]
    render_grob_pdf(obj, out_pdf)
    render_grob_png(obj, out_png)
    ok_render <- file.exists(out_pdf) && file.info(out_pdf)$size > 1200
  }
}
if (!ok_render && file.exists(scratch_pdf) && file.info(scratch_pdf)$size > 1500) {
  file.copy(scratch_pdf, out_pdf, overwrite = TRUE)
  ok_render <- TRUE
  mode_used <- "scratch_pages"
}
try(file.remove(scratch_pdf), silent = TRUE)

cat(sprintf("EXEC_STATUS ok=%s mode=%s n_captured=%d eval_ok=%d eval_err=%d\n",
            ok_render, mode_used, length(captured), eval_count, length(err_msgs)))
if (length(err_msgs) > 0) cat("ERR_SAMPLE:", paste(head(err_msgs, 4), collapse = " || "), "\n")
