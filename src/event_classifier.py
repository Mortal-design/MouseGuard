"""Platform-independent mouse event classification helpers."""
from dataclasses import dataclass
from enum import Enum


class Button(str, Enum):
    LEFT = "left"
    RIGHT = "right"
    MIDDLE = "middle"
    OTHER = "other"


class Action(str, Enum):
    DOWN = "down"
    UP = "up"
    OTHER = "other"


@dataclass(frozen=True)
class MouseEvent:
    button: Button
    action: Action
    timestamp: float
    injected: bool = False


def classify_button(message: int) -> tuple[Button, Action]:
    """Map Win32 low-level mouse messages to a button/action pair."""
    mapping = {
        0x0201: (Button.LEFT, Action.DOWN),   # WM_LBUTTONDOWN
        0x0202: (Button.LEFT, Action.UP),     # WM_LBUTTONUP
        0x0204: (Button.RIGHT, Action.DOWN),  # WM_RBUTTONDOWN
        0x0205: (Button.RIGHT, Action.UP),    # WM_RBUTTONUP
        0x0207: (Button.MIDDLE, Action.DOWN), # WM_MBUTTONDOWN
        0x0208: (Button.MIDDLE, Action.UP),   # WM_MBUTTONUP
    }
    return mapping.get(message, (Button.OTHER, Action.OTHER))
