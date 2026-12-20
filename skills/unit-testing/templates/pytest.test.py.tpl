import json
import os
from pathlib import Path

import pytest
from hypothesis import given, strategies as st


ROWS = json.loads(Path(os.environ.get("TEST_MATRIX", "test-matrix.json")).read_text(encoding="utf-8"))


# Remplacer par l'import de la fonction et par un oracle issu de son contrat.
def accepts_size(size):
    return 1 <= size <= 10


@pytest.mark.parametrize("row", ROWS)
def test_size_validation(row):
    # Arrange
    size = int(row["size"].removeprefix("~"))
    expected = 1 <= size <= 10
    # Act
    actual = accepts_size(size)
    # Assert
    assert actual is expected


@given(st.integers(min_value=1, max_value=10))
def test_valid_sizes_are_accepted(size):
    # Arrange
    expected = True
    # Act
    actual = accepts_size(size)
    # Assert
    assert actual is expected
