# oss-pr-assets

Static assets (color swatches, screenshots) embedded from upstream PRs / issues.
Each subdirectory pins to a specific PR or issue.

## airflow-66323

Color swatches for [apache/airflow#66323](https://github.com/apache/airflow/issues/66323)
and [#66324](https://github.com/apache/airflow/pull/66324) — failed vs
upstream_failed task-state colors in normal vision + Brettel-1997 piecewise
CVD simulation, before / after orange.600 → amber.600.

`state_colors.py` is the source script (OKLCH→sRGB + daltonlens Brettel
simulation). `state_colors.svg` is the vector output. `state_colors.png` is the
rendered raster used for embedding.
