"""Access rules (pure Python, unit-testable)."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from . import config


@dataclass
class Decision:
    granted: bool
    reason: str


def in_shift(start: int, end: int, hour: int) -> bool:
    """True if hour falls inside the shift. Handles overnight shifts (start > end)."""
    if start == end:
        return False
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def decide(user, zone: str, now: Optional[datetime] = None, emergency: bool = False) -> Decision:
    now = now or config.now()
    if user is None:
        return Decision(False, "UNKNOWN PERSON - not registered")
    u = dict(user)
    if not u["active"]:
        return Decision(False, "PASS DISABLED")
    vu = u.get("valid_until")
    if vu and now.date().isoformat() > vu:
        return Decision(False, f"PASS EXPIRED on {vu}")
    if emergency and u["role"] in config.EMERGENCY_ROLES and zone in config.CLINICAL_ZONES:
        return Decision(True, "CODE BLUE OVERRIDE - emergency access")
    if zone not in config.ROLE_ACCESS.get(u["role"], []):
        return Decision(False, f"{u['role']} NOT AUTHORISED FOR {zone.upper()}")
    if not in_shift(u["start_hour"], u["end_hour"], now.hour):
        return Decision(False, f"OUTSIDE SHIFT ({u['start_hour']}:00-{u['end_hour']}:00)")
    return Decision(True, "ACCESS GRANTED")
