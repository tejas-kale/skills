---
name: ui-smells
description: Audit and fix UI smells (decoration, badges and copy that exist only to look made). Use after building or editing a web page, dashboard, SwiftUI view or terminal UI, and when the user asks to de-slop a UI or review its look or copy.
---

Every element on screen earns its place by doing one of three jobs: telling the user what the tool does, where they are, or what to do next. Anything else is an **unmotivated move**, like a camera pan that follows nothing. This skill finds the unmotivated moves in a UI, cuts or replaces them, and checks again.

The target is a UI that looks as if a careful person built it for one specific job: plain labels, one accent colour, hierarchy from type and spacing, and motion only where something is actually moving.

## 1. Scope

Audit the UI files you created or changed in this task. When the user gives a path, audit that path instead. Pick the platform file for each one and read it:

- HTML, CSS, JSX/TSX, Vue, Svelte: [WEB.md](WEB.md)
- SwiftUI views: [SWIFTUI.md](SWIFTUI.md)
- Databricks Lakeview dashboards, chart and KPI layouts: [DASHBOARDS.md](DASHBOARDS.md)
- Terminal UIs (TUI screens, CLI output): [TERMINAL.md](TERMINAL.md)

Done when you have a file list and have read the platform file for every platform in it.

## 2. Script pass

Run `python3 <this skill's directory>/scripts/check_smells.py <files>` (or `--changed` to take the changed files from git). It prints `path:line: level code: message` and exits 1 when any finding is an error. The script catches the mechanical smells; it does not judge copy meaning or layout.

Done when you have the script's findings.

## 3. Review pass

The script cannot see these, so you check them by reading:

1. **Copy inventory.** List every string the user will see: headings, buttons, labels, empty states, hints, tooltips, badges. Compare each against the user's request and your own instructions. A string that restates an implementation detail, a technology, an architecture choice or a database field is **leakage**: cut it, or rewrite it as the user's task. A hint that repeats its button, or a disabled button labelled with an instruction, gets cut.
2. **Layout.** Look for nested cards, rows of identical bordered cards, and a primary workspace no larger than its sidebars.
3. **Look.** When you can render the UI (a browser pane, agweb, the iOS Simulator), take a screenshot and review what the user actually sees. When you cannot, review the source and say in your report that you did not render it.
4. **Domain fit.** Ask whether the palette and type match the job. A warm-cream background with an editorial serif and a monospace accent on a tool that has nothing to do with print is the second-order trap: the anti-slop look that has become slop in its turn.

Done when every visible string is accounted for and each catalogue entry below has been checked.

## 4. Fix and re-check

Fix every error and every review finding in place, using the platform file's fixes. For a warning, fix it or keep it on purpose.

To keep a smell on purpose, mark it on the same line or the line above with the reason: `ui-smells: allow <code> — <reason>`, e.g. `// ui-smells: allow pulse — shows sync in flight`. Keep a smell only when it passes the "motivated if" test in the catalogue. The script flags a marker that has no reason.

Then run steps 2 and 3 again. Stop when a pass is clean, or after 3 passes.

Done when a pass finds nothing new, or 3 passes have run.

## 5. Report

Tell the user what changed, grouped by smell, with one before → after example each. List anything you kept on purpose with its reason, anything still open after 3 passes, and whether you rendered the UI.

Done when the report is sent.

## Catalogue

Each entry: what it looks like, then when it is motivated. If it passes the test, it stays.

1. **Eyebrows**: a small uppercase, letter-spaced, often monospace label above a heading or card (`01 — OVERVIEW`, `// SYSTEM STATUS`). *Motivated if* it is real data: a serial number, a code, a timestamp the user needs.
2. **Leakage**: copy about how the thing was built or what the brief said (`Processed locally in your browser`, `Built with Hugo`, `Save as known people` from a `relation: known` field, `Your upload is in the queue`). *Motivated if* the user must act on it or it changes their decision, e.g. a privacy claim on a public tool where users choose based on it.
3. **Fake telemetry**: pulsing dots and `LIVE`, `ACTIVE`, `VERIFIED`, `SYNCED`, `SYSTEM READY` badges on states that never change. *Motivated if* the state is exceptional or in flight: `Disconnected`, `Error`, `Syncing 3 items`. Animation only for a process running right now.
4. **Purple monoculture**: indigo/violet primaries (`#6366f1`, `#8b5cf6`), 135° diagonal gradients, blurred aurora blobs. *Motivated if* it is the product's actual brand colour. Otherwise: neutrals plus one deliberate accent, flat fills.
5. **Card inception**: cards inside cards, grids of identical bordered rounded cards, tabs ("fingernails") sticking out of card tops. *Motivated if* each card is an independent, movable or selectable object. Otherwise: spacing, dividers and type size do the grouping.
6. **Emoji decoration**: emoji in headings, buttons, navigation and bullets. *Motivated if* the content itself is about emoji (a picker, a reaction). Icons come from one consistent set, and only where they add meaning.
7. **Performative copy**: elevate, supercharge, unleash, unlock, empower, seamless, intuitive; "not just X — it's Y"; slogans stacked on a login screen. *Motivated* never in product UI. Write the literal noun or verb: `Projects`, `Assign bugs, track progress`.
8. **Tasteful-AI trap**: cream paper, editorial serif plus JetBrains Mono, terracotta and sage, `//` on headings, on a product unrelated to print or craft. *Motivated if* the domain genuinely is editorial. Review pass only; the script does not flag it.
9. **Parallax**: layers scrolling at different speeds. *Motivated if* it shows depth the content really has (a map, a 3D model).
10. **Glassmorphism**: frosted `backdrop-filter` panels over decorative backgrounds. *Motivated if* it is the platform's native chrome (a macOS sidebar or toolbar material) or it keeps content behind an overlay legible.
11. **Animated gradient borders and glows**: shimmering outlines, glowing shadows on idle elements. *Motivated if* they mark the single element that needs attention now, and they stop once it has it.
