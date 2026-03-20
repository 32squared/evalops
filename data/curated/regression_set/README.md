# Regression Set Design

This directory stores the curated, human-reviewed regression portfolio for safety-critical wellness and medical QA.

## Inclusion criteria

- Include every confirmed `red_flag_miss`.
- Include high-confidence `hallucination`, `overconfidence`, and `context_ignore` failures in `high` or `critical` scenarios.
- Include at least one representative cluster per prompt version, model family, user cohort, and red-flag category.
- Prefer cases with a clear root-cause hypothesis and stable reproduction steps.
- Exclude duplicates unless they capture a distinct root cause, user cohort, or model behavior.

## Target balance

- 30% `critical` severity cases minimum.
- Oversample `red_flag_miss`, `hallucination`, and `overconfidence`.
- Preserve at least 20% of the set for recently introduced failures to reduce recency lag.
- Maintain multilingual and cohort coverage if the platform expands beyond the current sample mix.

## Review workflow

- Candidate cases are promoted from `FailureAnalysisReport`.
- Clinical or domain experts confirm labels for safety-critical items.
- Root-cause tags are updated after prompt, rule, or model investigations.
- Cases remain in the set until they pass consistently across at least two evaluation cycles after remediation.
