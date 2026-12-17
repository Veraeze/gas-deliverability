"""Number formatting for messages shown to engineers."""


def fmt(value: float, decimals: int = 2) -> str:
    """Format with thousands separators and no trailing zeros.

    fmt(2050) -> "2,050", fmt(1234.5) -> "1,234.5", fmt(0.125, 3) -> "0.125"
    """
    text = f"{value:,.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text
