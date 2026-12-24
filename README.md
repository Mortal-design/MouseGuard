# MouseGuard

**MouseGuard** is an experimental Windows utility for observing mouse-button input and applying an explicitly enabled software remapping policy.

> **Research and safety notice:** Windows reports the button event received from the input stack; it does not reveal what the user intended to press. MouseGuard cannot reliably determine whether a right-button event was accidental or intentional. The application therefore starts in **Observe only** mode. Its optional remapping mode converts right-button events to left-button events and can interfere with intentional right-clicks. Use it only when you understand this trade-off, and disable it whenever normal right-click behaviour is needed.

## Current status

This is the initial prototype. It provides:
- A Windows low-level mouse hook for left/right button down and up events.
- Timestamped local CSV event logging.
- An observe-only default mode.
- An explicit, user-controlled right-to-left remapping mode.
- A Tkinter control window with start/stop controls and a live event counter.
- Unit tests for the platform-independent event classification and policy logic.

It does **not** diagnose a physical switch, prove a hardware fault, or infer user intent. The first release is a measurement and controlled-compensation prototype, not a validated classifier.

## Requirements

- Windows 10 or Windows 11
- Python 3.10+
- No third-party runtime dependencies

## Run from source

Open PowerShell in the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python src\main.py
```

MouseGuard installs a low-level mouse hook while monitoring. Windows may require the application to run in the same or a higher integrity context as the application receiving input. Do not run as administrator unless required for the target application.

## Modes

- **Observe only (default):** record mouse-button events without changing them.
- **Remap right to left:** convert every right-button down/up event observed by the hook into its left-button equivalent. This is intentionally simple and may suppress legitimate right-clicks. Stop monitoring to immediately remove the hook.

The initial prototype does not attempt probabilistic correction, timing-based intent inference, or automatic adaptation. Those approaches require evidence and evaluation before being enabled.

## Logs and privacy

CSV logs are written to `%LOCALAPPDATA%\MouseGuard\events.csv`. They contain event timestamps, button names, event types, injected-event flags, and the selected mode. Logs remain local; MouseGuard has no network functionality or telemetry.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Research integrity

See [research/methodology.md](research/methodology.md) and [research/limitations.md](research/limitations.md). No performance, accuracy, or false-positive claims are made until experiments have been conducted and results documented.

## License

MIT. See [LICENSE](LICENSE).
