"""Windows low-level mouse hook and local CSV event logger."""
from __future__ import annotations

import csv
import ctypes
import os
import threading
import time
from ctypes import wintypes
from pathlib import Path

from configuration import LOG_PATH
from correction_engine import decide
from event_classifier import MouseEvent, classify_button

WH_MOUSE_LL = 14
WM_LBUTTONDOWN, WM_LBUTTONUP = 0x0201, 0x0202
WM_RBUTTONDOWN, WM_RBUTTONUP = 0x0204, 0x0205
WM_MBUTTONDOWN, WM_MBUTTONUP = 0x0207, 0x0208
LLMHF_INJECTED = 0x00000001
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

ULONG_PTR = wintypes.WPARAM


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG), ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


LowLevelMouseProc = ctypes.WINFUNCTYPE(
    wintypes.LPARAM, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
)


class MouseMonitor:
    def __init__(self, on_event=None, log_path: Path = LOG_PATH):
        self.on_event = on_event
        self.log_path = Path(log_path)
        self.remap_right_to_left = False
        self._thread = None
        self._stop = threading.Event()
        self._hook = None
        self._callback = None
        self._user32 = None
        self._kernel32 = None

    def start(self, remap_right_to_left: bool = False):
        if os.name != "nt":
            raise OSError("MouseGuard's live mouse hook is supported on Windows only.")
        if self._thread and self._thread.is_alive():
            return
        self.remap_right_to_left = bool(remap_right_to_left)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="MouseGuardHook", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if os.name == "nt" and self._thread and self._thread.is_alive():
            # Post WM_QUIT to the hook thread's message queue.
            if self._thread_id:
                ctypes.windll.user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)
            self._thread.join(timeout=2.0)

    def _write_event(self, event: MouseEvent):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        new_file = not self.log_path.exists()
        with self.log_path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            if new_file:
                writer.writerow(["unix_time", "button", "action", "injected", "mode"])
            writer.writerow([
                f"{event.timestamp:.6f}", event.button.value, event.action.value,
                int(event.injected), "remap_right_to_left" if self.remap_right_to_left else "observe",
            ])

    @staticmethod
    def _send_left(action):
        flags = MOUSEEVENTF_LEFTDOWN if action == "down" else MOUSEEVENTF_LEFTUP
        item = INPUT()
        item.type = INPUT_MOUSE
        item.union.mi = MOUSEINPUT(0, 0, 0, flags, 0, 0)
        ctypes.windll.user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT))

    def _run(self):
        self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        self._user32 = ctypes.windll.user32
        self._kernel32 = ctypes.windll.kernel32

        def hook_proc(n_code, w_param, l_param):
            if n_code >= 0:
                info = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                button, action = classify_button(int(w_param))
                if button.value != "other":
                    event = MouseEvent(button, action, time.time(), bool(info.flags & LLMHF_INJECTED))
                    try:
                        self._write_event(event)
                        if self.on_event:
                            self.on_event(event)
                    except Exception:
                        # Logging/UI callbacks must never crash the Windows hook chain.
                        pass
                    decision = decide(event, self.remap_right_to_left)
                    if decision.suppress_original:
                        self._send_left(action.value)
                        return 1
            return self._user32.CallNextHookEx(self._hook, n_code, w_param, l_param)

        self._callback = LowLevelMouseProc(hook_proc)
        self._hook = self._user32.SetWindowsHookExW(WH_MOUSE_LL, self._callback, self._kernel32.GetModuleHandleW(None), 0)
        if not self._hook:
            raise ctypes.WinError()
        msg = wintypes.MSG()
        try:
            while not self._stop.is_set():
                result = self._user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if result <= 0:
                    break
                self._user32.TranslateMessage(ctypes.byref(msg))
                self._user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            if self._hook:
                self._user32.UnhookWindowsHookEx(self._hook)
                self._hook = None
