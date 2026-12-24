# Limitations and safety

- **Intent is not observable from the button event alone.** A right-button event may be intentional or may reflect a faulty switch. This prototype cannot know which.
- **Remapping is blunt.** When enabled, all non-injected right-button down/up events are replaced with left-button events. Intentional context-menu clicks are therefore lost.
- **No hardware diagnosis.** The software does not identify worn contacts, electrical noise, firmware faults, or driver causes.
- **Hook scope and integrity.** Windows low-level hooks can be affected by application integrity boundaries, session context, security software, and system policy. Behaviour must be evaluated on the target setup.
- **Timing and stability.** Hook callbacks must return promptly. Logging and callback work in this prototype are intentionally small but still require performance testing.
- **Injected-event handling.** The prototype avoids reprocessing events marked injected, but other software and unusual input paths may behave differently.
- **Not an accessibility or safety-critical input device.** Do not rely on this prototype where an incorrect click could cause harm or irreversible actions.

Default to observe-only mode. Stop monitoring to remove the hook. Disable remapping whenever normal right-click behaviour is required.
