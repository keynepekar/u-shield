"""Offline input contract and leakage-resistant partitioning (no model fitting)."""

from .core import (Record, build_split, feature_hash, fixture, load_csv,
                   model_inputs, sample_csv, validate_split, write_fixture)

__all__ = ["Record", "build_split", "feature_hash", "fixture", "load_csv",
           "model_inputs", "sample_csv", "validate_split", "write_fixture"]
