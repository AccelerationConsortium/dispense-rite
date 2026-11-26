# Example validation run: water, 5-50 µL (real hardware)

A real validation, run on 6 February 2026, of the parameters in
`../example_calibration_run/optimal_conditions_water.csv`. Five fresh measurements were taken at
each of 5, 10, 25 and 50 µL. The 25 µL volume was never calibrated directly; its parameters were
interpolated by `PipettingWizard`.

This folder is exactly what the validation run wrote. `experiment_config_used.yaml` is that run's
config as it was then, so it contains a few settings (such as the old LLM options) that this
version no longer has.

Result: 25 and 50 µL pass their 3% tolerance. 5 and 10 µL miss their 5% tolerance (9.6% and 5.3%
deviation), which is typical of small volumes and is what the validation is there to catch.

| File | Contents |
|---|---|
| `validation_summary.csv` | One row per volume: mean, standard deviation, CV, deviation, tolerance, pass/fail. |
| `raw_validation_data.csv` | Every validation measurement and the parameters used for it. |
| `validation_plots.png` | Target against measured volume, and accuracy and precision by volume against tolerance (dashed lines). |
| `validation_report.txt` | Human-readable summary. |
| `validation_analysis.json` | The same results in JSON. |
