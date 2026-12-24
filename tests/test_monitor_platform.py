import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, "src")
from mouse_monitor import MouseMonitor


class MonitorPlatformTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "Non-Windows guard is only relevant off Windows")
    def test_start_fails_cleanly_off_windows(self):
        monitor = MouseMonitor()
        with self.assertRaisesRegex(OSError, "Windows only"):
            monitor.start()

    def test_custom_log_path_is_preserved(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "events.csv"
            monitor = MouseMonitor(log_path=path)
            self.assertEqual(monitor.log_path, path)


if __name__ == "__main__":
    unittest.main()
