import sys
import unittest
sys.path.insert(0, "src")

from correction_engine import decide
from event_classifier import Button, Action, MouseEvent


class CorrectionTests(unittest.TestCase):
    def event(self, button=Button.RIGHT, action=Action.DOWN, injected=False):
        return MouseEvent(button, action, 100.0, injected)

    def test_observe_mode_never_changes_input(self):
        result = decide(self.event(), False)
        self.assertFalse(result.suppress_original)
        self.assertIsNone(result.replacement_button)

    def test_enabled_mode_remaps_right_down_and_up(self):
        for action in (Action.DOWN, Action.UP):
            result = decide(self.event(action=action), True)
            self.assertTrue(result.suppress_original)
            self.assertEqual(result.replacement_button, Button.LEFT)

    def test_left_click_is_unchanged(self):
        result = decide(self.event(button=Button.LEFT), True)
        self.assertFalse(result.suppress_original)

    def test_injected_events_are_not_remapped(self):
        result = decide(self.event(injected=True), True)
        self.assertFalse(result.suppress_original)


if __name__ == "__main__":
    unittest.main()
