"""A short simulated calibration followed by validation of its output, as a new user would run it."""
from pathlib import Path

import pandas as pd
import pytest
import yaml

from dispense_rite import bayesian_recommender
from dispense_rite.run_calibration import main as calibrate
from dispense_rite.run_validation import main as validate

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(not bayesian_recommender.AX_AVAILABLE, reason="Requires ax-platform")


@pytest.fixture
def config_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # Log files land here, not in the repo
    raw = yaml.safe_load((ROOT / "examples/experiment_config.yaml").read_text(encoding="utf-8"))
    experiment = raw["experiment"]
    experiment.update(simulate=True, random_seed=0, volume_targets_ml=[0.02],
                      max_total_measurements=24, max_measurements_first_volume=24, num_screening_trials=4)
    raw["output"]["base_directory"] = "output/"
    raw["output"]["generate_plots"] = False
    raw["validation"].update(volumes_ml=[0.02], replicates_per_volume=2, output_directory="validation/")
    path = tmp_path / "experiment_config.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


def test_simulated_calibration_then_validation(config_file):
    calibrate([str(config_file)])

    runs = list((config_file.parent / "output").glob("run_*_SIMULATED"))
    assert len(runs) == 1
    run = runs[0]
    for name in ["optimal_conditions_water.csv", "raw_measurements.csv",
                 "experiment_summary.json", "experiment_config_used.yaml"]:
        assert (run / name).exists(), name
    assert not (run / "plots").exists()  # output.generate_plots: false is honored
    conditions = pd.read_csv(run / "optimal_conditions_water.csv")
    assert conditions["volume_target_ul"].tolist() == [20.0]

    raw = yaml.safe_load(config_file.read_text(encoding="utf-8"))
    raw["validation"]["optimal_conditions_file"] = str(run / "optimal_conditions_water.csv")
    config_file.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")

    validate([str(config_file)])  # Returns pass/fail; a short simulated run may not pass
    validation_runs = list((config_file.parent / "validation").glob("validation_run_*_SIMULATED"))
    assert len(validation_runs) == 1
    raw_validation = pd.read_csv(validation_runs[0] / "raw_validation_data.csv")
    assert len(raw_validation) == 2  # replicates_per_volume for the one volume


def test_example_run_redraws_its_plots(tmp_path):
    """The shipped real example stays readable by the plotting code."""
    import shutil
    from dispense_rite.visualization import plot_run
    run = tmp_path / "example_calibration_run"
    shutil.copytree(ROOT / "examples/example_calibration_run", run)
    shutil.rmtree(run / "plots")
    plot_run(str(run))
    assert {p.name for p in (run / "plots").glob("*.png")} == {
        "time_vs_deviation_scatter.png", "measured_volume_over_time.png", "improvement_summary.png"}
