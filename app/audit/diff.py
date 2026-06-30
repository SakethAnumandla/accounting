from typing import Any


def compute_diff(
    old: dict[str, Any] | None,
    new: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return only changed fields as old_values / new_values."""
    if old is None and new is None:
        return None, None

    old = old or {}
    new = new or {}

    old_values: dict[str, Any] = {}
    new_values: dict[str, Any] = {}

    keys = set(old) | set(new)
    for key in sorted(keys):
        old_val = old.get(key)
        new_val = new.get(key)
        if old_val != new_val:
            if key in old:
                old_values[key] = old_val
            if key in new:
                new_values[key] = new_val

    return (
        old_values or None,
        new_values or None,
    )
