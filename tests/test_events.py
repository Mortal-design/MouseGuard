import sys
import unittest
sys.path.insert(0, "src")

from event_classifier import Button, Action, classify_button


class EventClassifierTests(unittest.TestCase):
    def test_left_events(self):
        self.assertEqual(classify_button(0x0201), (Button.LEFT, Action.DOWN))
        self.assertEqual(classify_button(0x0202), (Button.LEFT, Action.UP))

    def test_right_events(self):
        self.assertEqual(classify_button(0x0204), (Button.RIGHT, Action.DOWN))
        self.assertEqual(classify_button(0x0205), (Button.RIGHT, Action.UP))

    def test_unknown_event(self):
        self.assertEqual(classify_button(0x020A), (Button.OTHER, Action.OTHER))


if __name__ == "__main__":
    unittest.main()
