# Research methodology

## Objective

Evaluate whether Windows mouse-button events can be observed consistently and whether a deliberately simple user-selected remapping policy can mitigate a known right-for-left input symptom without concealing its side effects.

## Prototype method

The initial Windows prototype installs a low-level mouse hook (WH_MOUSE_LL) and records left, right, and middle button down/up events with timestamps and the injected-event flag. In observe-only mode it passes all events onward. In experimental remapping mode it suppresses physical right-button events and injects corresponding left-button events.

## Experimental protocol (to be completed)

1. Record the Windows version, device model, connection type, driver details, and application context.
2. Run observe-only mode during a defined sequence of ordinary left clicks, right clicks, and periods of inactivity.
3. Preserve the raw CSV log and note externally observed mismatches; do not label an event erroneous based only on its reported button identity.
4. Repeat with remapping enabled only in a controlled session where loss of intentional right-click functionality is acceptable.
5. Report event counts, observed mismatches, dropped/duplicated events, hook stability, and latency if measured.
6. Repeat trials and report sample sizes and uncertainty. Retain anonymized raw data where consent and privacy permit.

## Variables

- Independent: selected mode (observe or right-to-left remapping), test sequence, Windows environment.
- Outcomes: recorded event counts, externally observed mismatch counts, unintended remappings, dropped/duplicated events, stability and measured latency.
- Confounders: mouse firmware, USB/Bluetooth transport, drivers, accessibility settings, remote desktop, application integrity level, other input utilities.

## Current status

No controlled experiment has yet been completed. The repository's tests verify message classification and policy decisions only; they do not establish real-world accuracy or reliability.
