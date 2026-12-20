import json
import os
from pathlib import Path

import pytest
from hypothesis import given, strategies as st


ROWS = json.loads(
    Path(os.environ.get("TEST_MATRIX", "test-matrix.json")).read_text(encoding="utf-8")
)


def hydrate(row):
    """Convert generated scalar values to the input types required by the contract."""
    raise NotImplementedError


@pytest.mark.parametrize("row", ROWS, ids=lambda row: str(row))
def test_generated_partition_and_combinations(row):
    # Arrange
    input_value = hydrate(row)
    expected = not row["_isInvalid"]
    # Act: call the production code; derive the oracle independently from its contract.
    actual = validate(input_value)
    # Assert
    assert actual is expected


@given(st.integers(min_value=1, max_value=10))
def test_valid_values_satisfy_contract(value):
    # Replace with a contract invariant, not an expectation copied from the implementation.
    assert validate(value) is True
