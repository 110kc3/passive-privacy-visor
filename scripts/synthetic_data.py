from __future__ import annotations

from typing import Any

SYNTHETIC_EXIT_CODE = 2
NOT_SYNTHETIC_VALUES = ("", "none", "false", "0", "no")


def is_marked_synthetic(record: dict[str, Any], label_fields: tuple[str, ...]) -> bool:
    flag = str(record.get("synthetic", "")).strip().lower()
    if flag not in NOT_SYNTHETIC_VALUES:
        return True
    return any("synthetic" in str(record.get(field, "")).lower() for field in label_fields)
