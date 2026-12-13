# Terminal UIs and CLI output

A terminal UI is monospace by nature, so eyebrows and box-drawing count as smells only when they decorate. The script reads string literals in Python, Go, Rust, JS/TS and shell files.

## 1 Eyebrows and furniture (`eyebrow`)

Shows as banners like `// SYSTEM STATUS: OPTIMAL`, `[ 01 ] ── MODULE ──`, and ASCII-art logos on every run.

Fix: print the content. A section heading in a TUI is a bold or dim line of plain words. Show the logo, if anywhere, only in `--help` or `--version`.

## 3 Fake telemetry (`telemetry`)

Shows as `● ONLINE`, `✓ System ready`, and spinners that keep turning after the work is done.

Fix: print status only when it changes or goes wrong. Show a spinner only while work is running, then replace it with the result (`Indexed 1,204 sessions in 3.1 s`).

## 6 Emoji (`emoji`)

Shows as `🚀 Starting…`, `✨ Done!`, `🔥 3 errors`.

Fix: use plain text, and colour only for meaning (red for errors, yellow for warnings). `✓` and `✗` stay allowed as status marks in a list of results.

## 7 Performative copy (`hype`, `not-just`)

Fix: write messages as facts plus the next action: `No config found at ~/.periscope.toml. Run periscope init to create one.`

## Review-only checks

- Output piped to a file or another program carries no colour or spinner (check `isatty`).
- Error messages name what failed and what to do next.
