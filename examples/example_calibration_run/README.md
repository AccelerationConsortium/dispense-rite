# Example calibration run: water, 5-50 µL (real hardware)

A real calibration of water at 50, 20, 10 and 5 µL on the North Robotics robot with a
balance (gravimetric measurement), run on 6 February 2026: 28 trials, 93 measurements.

The original run folder was not kept. These files were rebuilt from the lab's compiled
dataset (run `run_1770404169_water_5_50`) in the layout a calibration run writes today, and
the plots were redrawn from them with `python -m dispense_rite.visualization`. A run also
writes JSON copies, a config snapshot and a summary, which are not included here.

| File | Contents |
|---|---|
| `optimal_conditions_water.csv` | **The result.** One row per volume: the best parameters found and the accuracy, precision and time they achieved. The same file as `../optimal_conditions_water_example.csv`. |
| `trial_results.csv` | One row per trial (one parameter set): its `strategy` (`screening`, `optimization`, `inherited` from the previous volume, or two-point `calibration`), mean measured volume, deviation, CV and time. |
| `raw_measurements.csv` | One row per individual dispense measured on the balance. |
| `plots/time_vs_deviation_scatter.png` | Every trial: time per dispense against deviation from target, by volume. |
| `plots/measured_volume_over_time.png` | Every measurement in order, against its target (dashed line). |
| `plots/improvement_summary.png` | How much deviation, time and variability improved from the first to the second half of each volume's trials. |
| `optimization_dashboard.png` | One-page summary from `tools/post_optimization_dashboard.py`. |

Its independent validation, measured afterwards with these parameters, is in
`../example_validation_run/`.
