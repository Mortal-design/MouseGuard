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
WM_QUIT = 0x0012
LLMHF_INJECTED = 0x00000001
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

ULONG_PTR = wintypes.WPARAM
HOOKPROC = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(
    wintypes.LPARAM, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
)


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


class MouseMonitor:
    """Owns one hook thread; start() waits until hook installation succeeds."""

    def __init__(self, on_event=None, log_path: Path = LOG_PATH):
        self.on_event = on_event
        self.log_path = Path(log_path)
        self.remap_right_to_left = False
        self._thread = None
        self._thread_id = None
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._startup_error = None
        self._hook = None
        self._callback = None
        self._user32 = None
        self._kernel32 = None

    def start(self, remap_right_to_left: bool = False):
        if os.name != "nt":
            raise OSError("MouseGuard's live mouse hook is supported on Windows only.")
        if self._thread and self._thread.is_alive():
            raise RuntimeError("MouseGuard is already monitoring.")
        self.remap_right_to_left = bool(remap_right_to_left)
        self._stop.clear()
        self._ready.clear()
        self._startup_error = None
        self._thread = threading.Thread(target=self._run, name="MouseGuardHook", daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=5):
            self._stop.set()
            raise TimeoutError("Timed out while installing the Windows mouse hook.")
        if self._startup_error:
            raise RuntimeError(f"Could not install the Windows mouse hook: {self._startup_error}") from self._startup_error

    def stop(self):
        self._stop.set()
        if os.name == "nt" and self._thread and self._thread.is_alive():
            if self._thread_id:
                ctypes.windll.user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)
            self._thread.join(timeout=3.0)
            if self._thread.is_alive():
                raise RuntimeError("Mouse hook thread did not stop within 3 seconds.")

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
        sent = ctypes.windll.user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT))
        if sent != 1:
            raise ctypes.WinError()

    def _run(self):
        try:
            self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
            self._user32 = ctypes.WinDLL("user32", use_last_error=True)
            self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

            self._user32.SetWindowsHookExW.restype = wintypes.HHOOK
            self._user32.SetWindowsHookExW.argtypes = [
                ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD
            ]
            self._user32.CallNextHookEx.restype = wintypes.LPARAM
            self._user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
            self._user32.GetMessageW.argtypes = [
                ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT
            ]
            self._user32.PostThreadMessageW.argtypes = [
                wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
            ]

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
                            # Never let logging/UI failures break the Windows hook chain.
                            pass
                        decision = decide(event, self.remap_right_to_left)
                        if decision.suppress_original:
                            self._send_left(action.value)
                            return 1
                return self._user32.CallNextHookEx(self._hook, n_code, w_param, l_param)

            self._callback = HOOKPROC(hook_proc)
            self._hook = self._user32.SetWindowsHookExW(
                WH_MOUSE_LL, self._callback, self._kernel32.GetModuleHandleW(None), 0
            )
            if not self._hook:
                raise ctypes.WinError(ctypes.get_last_error())

            # Force creation of this thread's message queue before start() returns.
            msg = wintypes.MSG()
            self._user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
            self._ready.set()

            while not self._stop.is_set():
                result = self._user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if result <= 0:
                    break
                self._user32.TranslateMessage(ctypes.byref(msg))
                self._user32.DispatchMessageW(ctypes.byref(msg))
        except BaseException as exc:
            self._startup_error = exc
            self._ready.set()
        finally:
            if self._hook:
                self._user32.UnhookWindowsHookEx(self._hook)
                self._hook = None
