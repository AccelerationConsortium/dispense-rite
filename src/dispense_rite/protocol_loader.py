"""
Hardware protocol loader
========================

A protocol is a Python module that exposes either a ``protocol_instance`` (an object
implementing ``CalibrationProtocolBase``) or three functions:

- ``initialize(cfg) -> state``
- ``measure(state, volume_mL, params, replicates) -> list of result dicts``
- ``wrapup(state) -> None``

``experiment.hardware_protocol`` / ``experiment.simulation_protocol`` in the config name the
module. A name is resolved in this order:

1. A dotted module path (``my_lab.my_protocol``) is imported as is.
2. A bare name (``calibration_protocol_simulated``) is looked up in the bundled
   ``dispense_rite.protocols`` package.
3. Otherwise ``<name>.py`` is searched for in each folder of ``search_paths``: the
   ``experiment.protocol_search_paths`` config list (relative to the config file), then the
   ``DISPENSE_RITE_PROTOCOL_PATH`` environment variable (``os.pathsep``-separated).

Bundled protocols:

- ``calibration_protocol_base``      abstract base class
- ``calibration_protocol_template``  starting point for new hardware
- ``calibration_protocol_simulated`` simulated hardware, no robot needed
- ``calibration_protocol_northrobot`` North Robotics reference protocol (requires Lash-E)
"""

import importlib
import importlib.util
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

logger = logging.getLogger(__name__)

_BUNDLED_PACKAGE = "dispense_rite.protocols"
_BUNDLED_DIR = Path(__file__).resolve().parent / "protocols"
ENV_SEARCH_PATH = "DISPENSE_RITE_PROTOCOL_PATH"


def _env_search_paths() -> List[Path]:
    value = os.environ.get(ENV_SEARCH_PATH, "")
    return [Path(p) for p in value.split(os.pathsep) if p]


def _import_module(protocol_name: str, search_paths: Iterable[Path]):
    if "." in protocol_name:
        return importlib.import_module(protocol_name)

    if (_BUNDLED_DIR / f"{protocol_name}.py").exists():
        return importlib.import_module(f"{_BUNDLED_PACKAGE}.{protocol_name}")

    for folder in search_paths:
        candidate = Path(folder) / f"{protocol_name}.py"
        if candidate.exists():
            # One module per file, so two folders with the same protocol name don't collide.
            key = abs(hash(str(candidate.resolve())))
            module_name = f"_dispense_rite_external_{protocol_name}_{key}"
            if module_name in sys.modules:
                return sys.modules[module_name]
            spec = importlib.util.spec_from_file_location(module_name, candidate)
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            try:
                spec.loader.exec_module(module)
            except BaseException:
                del sys.modules[module_name]  # Don't keep a half-loaded module around
                raise
            return module

    raise ImportError(f"No protocol module named '{protocol_name}'")


def available_protocols(search_paths: Optional[Iterable[Path]] = None) -> List[str]:
    """Protocol module names found in the bundled package and the search paths."""
    folders = [_BUNDLED_DIR, *(search_paths or []), *_env_search_paths()]
    names = set()
    for folder in folders:
        folder = Path(folder)
        if folder.is_dir():
            names.update(p.stem for p in folder.glob("calibration_protocol_*.py"))
    return sorted(names)


def load_hardware_protocol(protocol_name: str, search_paths: Optional[Iterable[Path]] = None):
    """Load a protocol module by name and return its protocol instance or the module itself.

    Args:
        protocol_name: Module name without ``.py``, or a dotted module path.
        search_paths: Extra folders to look in for ``<protocol_name>.py``.

    Raises:
        ImportError: If the module can't be found or lacks the protocol interface.
    """
    folders = [Path(p) for p in (search_paths or [])] + _env_search_paths()
    try:
        protocol_module = _import_module(protocol_name, folders)
    except ImportError as e:
        raise ImportError(f"Cannot load protocol '{protocol_name}': {e}\n"
                          f"Available protocols: {available_protocols(folders)}") from e

    if hasattr(protocol_module, 'protocol_instance'):
        return protocol_module.protocol_instance

    missing = [f for f in ('initialize', 'measure', 'wrapup') if not hasattr(protocol_module, f)]
    if missing:
        raise ImportError(f"Protocol '{protocol_name}' missing required functions: {missing}")
    return protocol_module


def create_protocol(config, simulate: bool = True):
    """Load the protocol named in ``config`` and wrap it for the validation runner.

    ``simulate`` is accepted for compatibility; the config decides which protocol is used.
    """
    protocol = load_hardware_protocol(config.get_protocol_module(), config.get_protocol_search_paths())
    return ProtocolWrapper(protocol, config)


class ProtocolWrapper:
    """Holds a protocol and its state so callers don't have to pass the state around."""

    def __init__(self, protocol, config):
        self.protocol = protocol
        self.config = config
        self.state = None

    def initialize(self) -> Dict[str, Any]:
        """Initialize the hardware protocol and return its state."""
        try:
            self.state = self.protocol.initialize(self._config_to_dict())
            return self.state
        except Exception as e:
            raise RuntimeError(f"Protocol initialization failed: {e}") from e

    def measure(self, protocol_state, target_volume_ml: float, parameters, replicates=1):
        """Run a measurement and return the protocol's list of result dicts."""
        if self.state is None:
            raise RuntimeError("Protocol not initialized - call initialize() first")
        if protocol_state is not self.state:
            logger.warning("Protocol state mismatch - using wrapper's state")
        params_dict = parameters.to_dict() if hasattr(parameters, 'to_dict') else parameters
        results = self.protocol.measure(self.state, target_volume_ml, params_dict, replicates=replicates)
        return results if results else []

    def wrapup(self, protocol_state=None) -> bool:
        """Clean up the hardware protocol. Returns False if cleanup raised."""
        try:
            if self.state is not None:
                self.protocol.wrapup(protocol_state if protocol_state is not None else self.state)
            return True
        except Exception as e:
            logger.error(f"Protocol cleanup failed: {e}")
            return False

    def _config_to_dict(self) -> Dict[str, Any]:
        """The ``cfg`` passed to the protocol's ``initialize``."""
        return {
            'experiment': {'liquid': self.config.get_liquid_name()},
            'random_seed': self.config.get_random_seed(),
        }
