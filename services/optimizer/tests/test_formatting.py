"""Numbers in the formulation pages' expressions."""

import pytest

from optimizer.utils.formatting import number


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (640.2, "640.2"),
        (0.1520, "0.152"),
        (100.0, "100"),
        (-0.0, "0"),
        (0.0, "0"),
        (1e-6, "1e-06"),
        (-2.5e-5, "-2.5e-05"),
    ],
)
def test_numbers_keep_their_meaning(value: float, text: str) -> None:
    assert number(value) == text
