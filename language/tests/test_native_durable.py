# SPDX-License-Identifier: Apache-2.0
"""Discover the actual native durable process suite in the canonical test run."""
import importlib.util
from pathlib import Path

path = Path(__file__).with_name('native_durable') / 'run.py'
spec = importlib.util.spec_from_file_location('primordial_native_durable_tests', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
NativeDurableTests = module.NativeDurableTests
