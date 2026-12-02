# Independent complex-survey inference on fictional data only.

main <- function() {

    args <- commandArgs(trailingOnly = TRUE)

    if (length(args) != 3L) {
        stop("Expected input, estimates and model output paths.")
    }

    if (!requireNamespace("survey", quietly = TRUE)) {
        stop("The R survey package is required.")
    }

    options(
        survey.lonely.psu = "fail",
        survey.adjust.domain.lonely = FALSE,
        warn = 2
    )

    d <- read.csv(
        args[1L],
        stringsAsFactors = FALSE,
        check.names = FALSE,
        na.strings = "NA",
        colClasses = c(
            "character",
            "character",
            rep("numeric", 12L)
        )
    )

    expected_columns <- c(
        "synthetic_id",
        "data_origin",
        "stratum",
        "psu",
        "survey_weight",
        "age",
        "food_insecurity",
        "care_barrier",
        "chronic_condition",
        paste0("distress_item_", 1:4),
        "poor_self_rated_health"
    )

    if (!identical(names(d), expected_columns)) {
        stop("Unexpected synthetic input schema.")
    }

    if (
        nrow(d) == 0L ||
        anyNA(d$data_origin) ||
        !all(d$data_origin == "SYNTHETIC_DEMO") ||
        anyDuplicated(d$synthetic_id) ||
        !all(grepl("^SYN-[0-9]{6}$", d$synthetic_id))
    ) {
        stop("Invalid synthetic input provenance.")
    }

    if (
        any(!is.finite(d$survey_weight)) ||
        any(d$survey_weight <= 0) ||
        length(unique(d$psu)) != 16L ||
        length(unique(d$stratum)) != 4L
    ) {
        stop("Invalid synthetic survey design.")
    }

    d$age10 <- (d$age - 50) / 10

    items <- paste0("distress_item_", 1:4)

    d$distress_score <- rowSums(
        d[, items],
        na.rm = FALSE
    )

    design <- survey::svydesign(
        ids = ~psu,
        strata = ~stratum,
        weights = ~survey_weight,
        data = d,
        nest = TRUE
    )

    full_df <- survey::degf(design)

    if (full_df != 12) {
        stop("Unexpected full-design degrees of freedom.")
    }

    check_support <- function(mask, label) {

        mask[is.na(mask)] <- FALSE

        if (
            sum(mask) == 0L ||
            length(unique(d$psu[mask])) != 16L
        ) {
            stop(
                paste(
                    label,
                    "has insufficient synthetic PSU support."
                )
            )
        }

        mask
    }

    estimate_domain <- function(
        domain_id,
        variable,
        membership,
        scale = 1,
        unit = "score"
    ) {

        membership[is.na(membership)] <- FALSE

        eligible <- check_support(
            membership & !is.na(d[[variable]]),
            domain_id
        )

        subdesign <- design[eligible, ]

        fit <- survey::svymean(
            stats::reformulate(variable),
            subdesign
        )

        estimate <- as.numeric(stats::coef(fit))[1L] * scale

        variance <- as.numeric(stats::vcov(fit))[1L] *
            scale^2

        se <- sqrt(variance)

        df <- survey::degf(subdesign)

        if (
            !all(is.finite(c(estimate, variance, se))) ||
            variance < 0 ||
            df <= 0
        ) {
            stop(
                paste(domain_id, "invalid survey estimate.")
            )
        }

        critical <- stats::qt(0.975, df = df)

        data.frame(
            domain_id = domain_id,
            variable = variable,
            domain_n = sum(membership),
            eligible_n = sum(eligible),
            excluded_n = sum(membership) - sum(eligible),
            estimate = estimate,
            variance = variance,
            se = se,
            ci_low = estimate - critical * se,
            ci_high = estimate + critical * se,
            design_df = df,
            unit = unit,
            status = if (se > 0) "OK" else "ZERO_VARIANCE",
            data_origin = "SYNTHETIC_DEMO",
            stringsAsFactors = FALSE
        )
    }

    outcome <- "poor_self_rated_health"

    predictors <- c(
        "food_insecurity",
        "care_barrier",
        "chronic_condition"
    )

    all_rows <- rep(TRUE, nrow(d))

    estimates <- list()

    for (variable in c(outcome, predictors)) {

        estimates[[length(estimates) + 1L]] <-
            estimate_domain(
                paste0("overall_", variable),
                variable,
                all_rows,
                scale = 100,
                unit = "percent"
            )
    }

    estimates[[length(estimates) + 1L]] <-
        estimate_domain(
            "poor_health_age_18_64",
            outcome,
            d$age < 65,
            scale = 100,
            unit = "percent"
        )

    estimates[[length(estimates) + 1L]] <-
        estimate_domain(
            "poor_health_age_65_85",
            outcome,
            d$age >= 65,
            scale = 100,
            unit = "percent"
        )

    for (variable in predictors) {

        for (value in c(0, 1)) {

            estimates[[length(estimates) + 1L]] <-
                estimate_domain(
                    paste0(
                        "poor_health_", variable, "_", value
                    ),
                    outcome,
                    d[[variable]] == value,
                    scale = 100,
                    unit = "percent"
                )
        }
    }

    estimates[[length(estimates) + 1L]] <-
        estimate_domain(
            "overall_distress_score",
            "distress_score",
            all_rows
        )

    estimate_table <- do.call(rbind, estimates)

    estimate_table <- estimate_table[
        order(estimate_table$domain_id),
    ]


    # Common complete-case regression domain.
    # Construct the full design before subsetting.

    model_variables <- c(
        outcome,
        "food_insecurity",
        "age10",
        "care_barrier",
        "chronic_condition"
    )

    complete <- check_support(
        complete.cases(d[, model_variables]),
        "Regression domain"
    )

    if (length(unique(d[[outcome]][complete])) != 2L) {
        stop("Regression outcome requires both classes.")
    }

    model_design <- design[complete, ]

    fit_model <- function(model_id, formula) {

        fit <- survey::svyglm(
            formula,
            design = model_design,
            family = stats::quasibinomial(),
            na.action = stats::na.fail
        )

        beta <- stats::coef(fit)

        if (
            !isTRUE(fit$converged) ||
            fit$rank != length(beta) ||
            any(!is.finite(beta)) ||
            stats::nobs(fit) != sum(complete)
        ) {
            stop(
                paste(model_id, "model convergence or rank failure.")
            )
        }

        se <- sqrt(diag(stats::vcov(fit)))

        df <- stats::df.residual(fit)

        if (
            any(!is.finite(se)) ||
            any(se <= 0) ||
            !is.finite(df) ||
            df <= 0
        ) {
            stop(
                paste(model_id, "unsupported model inference.")
            )
        }

        critical <- stats::qt(0.975, df)

        low <- beta - critical * se
        high <- beta + critical * se

        result <- data.frame(
            model_id = model_id,
            term = names(beta),
            model_n = sum(complete),
            design_df = survey::degf(model_design),
            residual_df = df,
            coefficient = unname(beta),
            se = unname(se),
            ci_low = unname(low),
            ci_high = unname(high),
            odds_ratio = unname(exp(beta)),
            or_ci_low = unname(exp(low)),
            or_ci_high = unname(exp(high)),
            p_value = unname(
                2 * stats::pt(
                    -abs(beta / se),
                    df = df
                )
            ),
            data_origin = "SYNTHETIC_DEMO",
            stringsAsFactors = FALSE
        )

        numeric_values <- result[
            vapply(result, is.numeric, logical(1))
        ]

        if (!all(is.finite(as.matrix(numeric_values)))) {
            stop(
                paste(model_id, "non-finite model results.")
            )
        }

        result
    }

    crude <- fit_model(
        "CRUDE_COMMON_CC",
        poor_self_rated_health ~ food_insecurity
    )

    adjusted <- fit_model(
        "ADJUSTED_COMMON_CC",
        poor_self_rated_health ~
            food_insecurity +
            age10 +
            care_barrier +
            chronic_condition
    )

    model_table <- rbind(crude, adjusted)

    write.csv(
        estimate_table,
        args[2L],
        row.names = FALSE,
        na = ""
    )

    write.csv(
        model_table,
        args[3L],
        row.names = FALSE,
        na = ""
    )

    cat(
        "R survey version:",
        as.character(utils::packageVersion("survey")),
        "\n"
    )

    cat("Survey estimate rows:", nrow(estimate_table), "\n")
    cat("Regression coefficient rows:", nrow(model_table), "\n")
    cat("SYNTHETIC_SURVEY_INFERENCE_COMPLETE\n")
}

main()
