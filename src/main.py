"""MouseGuard desktop control panel."""
import os
import queue
import tkinter as tk
from tkinter import messagebox, ttk

from configuration import LOG_PATH
from mouse_monitor import MouseMonitor


class MouseGuardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MouseGuard")
        self.root.geometry("520x330")
        self.events = queue.Queue()
        self.monitor = MouseMonitor(on_event=self.events.put)
        self.count = 0
        self.mode = tk.StringVar(value="observe")

        ttk.Label(root, text="MouseGuard", font=("Segoe UI", 18, "bold")).pack(pady=(16, 4))
        ttk.Label(root, text="Mouse input monitor and experimental compensation").pack()
        ttk.Label(root, text="Mode").pack(anchor="w", padx=24, pady=(18, 3))
        ttk.Radiobutton(root, text="Observe only (recommended)", variable=self.mode, value="observe").pack(anchor="w", padx=32)
        ttk.Radiobutton(root, text="Remap every right-click to left-click", variable=self.mode, value="remap").pack(anchor="w", padx=32)
        ttk.Label(root, text="Warning: remapping also changes intentional right-clicks.", foreground="#9b2c2c").pack(anchor="w", padx=32, pady=(3, 8))

        buttons = ttk.Frame(root)
        buttons.pack(pady=8)
        self.start_button = ttk.Button(buttons, text="Start monitoring", command=self.start)
        self.start_button.pack(side="left", padx=5)
        self.stop_button = ttk.Button(buttons, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=5)

        self.status = tk.StringVar(value="Stopped")
        ttk.Label(root, textvariable=self.status).pack(pady=5)
        self.counter = tk.StringVar(value="Events recorded: 0")
        ttk.Label(root, textvariable=self.counter).pack()
        ttk.Label(root, text=f"Local log: {LOG_PATH}", wraplength=470).pack(padx=18, pady=(12, 0))
        ttk.Label(root, text="No network access or telemetry. Stop monitoring to remove the hook.", wraplength=470).pack(pady=8)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(150, self.poll_events)

    def start(self):
        try:
            self.monitor.start(remap_right_to_left=self.mode.get() == "remap")
        except Exception as exc:
            messagebox.showerror("MouseGuard could not start", str(exc))
            return
        self.status.set("Monitoring — " + ("right-to-left remapping ON" if self.mode.get() == "remap" else "observe only"))
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")

    def stop(self):
        self.monitor.stop()
        self.status.set("Stopped")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def poll_events(self):
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            self.count += 1
            self.counter.set(f"Events recorded: {self.count}  |  Last: {event.button.value} {event.action.value}")
        self.root.after(150, self.poll_events)

    def close(self):
        self.stop()
        self.root.destroy()


def main():
    if os.name != "nt":
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Windows required", "MouseGuard's live input hook requires Windows 10 or 11.")
        return
    root = tk.Tk()
    MouseGuardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
