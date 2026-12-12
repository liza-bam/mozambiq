"""Tier 3 (validation) of the source project: plausibility checks of the source values.

Plan: ``docs/validation/plan-validation-tier.md`` §3 and §4 (stages B1a and B1b).

    python -m data_source_check.validation_tier [--only <source>] [--cache <folder>]
    python -m data_source_check.validation_tier --report-only

``checks`` holds one pure function per check; ``sources`` reads the regression runs' caches;
``record`` turns results into check records (``tier = "validation"``) and writes one file per
source to ``site/validation/data/validation/<source>.json`` and the generated report
``docs/validation/reports/V11-validation-tier-sources.md``.
"""
