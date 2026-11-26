"""Protocol lookup: bundled protocols, config search paths, the environment variable."""
from pathlib import Path

import pytest
import yaml

from dispense_rite.config_manager import ExperimentConfig
from dispense_rite.protocol_loader import ENV_SEARCH_PATH, available_protocols, load_hardware_protocol

ROOT = Path(__file__).resolve().parents[1]

EXTERNAL_PROTOCOL = '''
from dispense_rite.protocols.calibration_protocol_base import CalibrationProtocolBase


class MyLabProtocol(CalibrationProtocolBase):
    def initialize(self, cfg):
        return {"ok": True}

    def measure(self, state, volume_mL, params, replicates=1):
        return [{"replicate": i, "volume": volume_mL, "elapsed_s": 1.0} for i in range(replicates)]

    def wrapup(self, state):
        return None

    def get_parameter_constraints(self, target_volume_ml):
        return []


protocol_instance = MyLabProtocol()
'''


@pytest.fixture
def external_folder(tmp_path):
    folder = tmp_path / "my_protocols"
    folder.mkdir()
    (folder / "calibration_protocol_mylab.py").write_text(EXTERNAL_PROTOCOL, encoding="utf-8")
    return folder


def test_bundled_simulated_protocol_loads():
    protocol = load_hardware_protocol("calibration_protocol_simulated")
    assert hasattr(protocol, "measure")
    assert "calibration_protocol_simulated" in available_protocols()


def test_external_protocol_from_search_path(external_folder):
    protocol = load_hardware_protocol("calibration_protocol_mylab", [external_folder])
    assert protocol.measure({}, 0.01, {}, replicates=2)[1]["volume"] == 0.01
    assert "calibration_protocol_mylab" in available_protocols([external_folder])


def test_external_protocol_from_environment(external_folder, monkeypatch):
    monkeypatch.setenv(ENV_SEARCH_PATH, str(external_folder))
    assert load_hardware_protocol("calibration_protocol_mylab").initialize({}) == {"ok": True}


def test_config_search_paths_resolve_relative_to_config_file(external_folder):
    raw = yaml.safe_load((ROOT / "examples/experiment_config.yaml").read_text(encoding="utf-8"))
    raw["experiment"]["protocol_search_paths"] = ["my_protocols"]
    config_file = external_folder.parent / "experiment_config.yaml"
    config = ExperimentConfig(raw, str(config_file))
    assert config.get_protocol_search_paths() == [external_folder]


def test_unknown_protocol_lists_available():
    with pytest.raises(ImportError, match="Available protocols"):
        load_hardware_protocol("calibration_protocol_does_not_exist")


def test_north_protocol_without_lash_e_explains_requirement():
    with pytest.raises(ImportError, match="Lash-E"):
        load_hardware_protocol("calibration_protocol_northrobot")
