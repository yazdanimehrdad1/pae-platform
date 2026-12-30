"""Numbers as the formulation pages write them inside expressions."""

from optimizer.constants.formulation import (
    FORMULATION_DECIMALS,
    FORMULATION_SMALL_NUMBER,
    FORMULATION_SMALL_SIGNIFICANT_FIGURES,
)


def number(value: float) -> str:
    """Up to 4 decimals, no trailing zeros (640.2, 0.152, 100); tiny values in scientific form
    (1e-06), never rounded to 0."""
    if value != 0 and abs(value) < FORMULATION_SMALL_NUMBER:
        return f"{value:.{FORMULATION_SMALL_SIGNIFICANT_FIGURES}g}"
    text = f"{value:.{FORMULATION_DECIMALS}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text
