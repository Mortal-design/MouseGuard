"""Explicit, deliberately simple compensation policy."""
from dataclasses import dataclass
from event_classifier import Button, Action, MouseEvent


@dataclass(frozen=True)
class CorrectionDecision:
    suppress_original: bool
    replacement_button: Button | None


def decide(event: MouseEvent, remap_right_to_left: bool) -> CorrectionDecision:
    """Remap right-button events only when the user explicitly enables the mode.

    This policy cannot infer intent. Every intentional right-click is also remapped.
    """
    if (
        remap_right_to_left
        and not event.injected
        and event.button is Button.RIGHT
        and event.action in (Action.DOWN, Action.UP)
    ):
        return CorrectionDecision(True, Button.LEFT)
    return CorrectionDecision(False, None)
