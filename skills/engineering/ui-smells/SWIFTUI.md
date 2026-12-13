# SwiftUI: Mac and iOS

On Apple platforms the target is a UI that looks native: system fonts and colours, standard controls, `List`, `Form`, `Table`, sidebars and toolbars. Most generated smells come from styling SwiftUI as if it were a web page.

## 1 Eyebrows (`eyebrow`)

Shows as `.textCase(.uppercase)` with `.tracking(…)` or `.kerning(…)`, often with `.font(.caption.monospaced())`, above a section.

Fix: use `Section("Title")` in a `List` or `Form`, which gives the native section header, or just a `.headline`.

## 3 Fake telemetry (`pulse`, `telemetry`)

Shows as `.symbolEffect(.pulse)`, `.repeatForever(…)` animations on a dot's opacity or scale, or a `Capsule` badge reading `Active` or `Synced`.

Fix: show state with the system pattern: a `ProgressView` while work runs, and a warning or error label only when something is wrong. Remove permanent-state badges.

## 4 Purple monoculture (`purple`, `gradient`, `aurora`)

Shows as `.purple` or `.indigo` tints, `LinearGradient` backgrounds, and `.blur(radius: 40)` on decorative circles.

Fix: use `.accentColor` (the user's system accent, or the app's asset-catalogue accent) and semantic colours (`.primary`, `.secondary`, `Color(nsColor: .windowBackgroundColor)`). Delete decorative shapes.

## 5 Card inception (`card-grid`)

Shows as `RoundedRectangle(cornerRadius:)` backgrounds with `.shadow` around every group, and cards nested in a `ScrollView` of cards.

Fix: use `List`, `Form` with `.formStyle(.grouped)`, `Table`, or a `NavigationSplitView` sidebar. These give native grouping, selection and keyboard behaviour for free.

## 6 Emoji (`emoji`)

Fix: use SF Symbols with `Label("Title", systemImage: …)`, and only where the symbol adds meaning. Sidebar items and toolbar buttons conventionally carry one.

## 7 Performative copy (`hype`, `not-just`)

Fix: follow Apple's tone. Use title case for buttons and menu items on macOS, and short verb-first labels (`New Project`, `Export…`). Empty states say what is missing and give the one action (`No Transactions` / `Add Transaction`).

## 10 Glassmorphism (`glass`)

Shows as `.ultraThinMaterial` or `.regularMaterial` on content cards. Materials are motivated in the system chrome the OS already gives them to (sidebars, toolbars, popovers, HUDs). On content, replace them with a solid background.

## Review-only checks

- When the Simulator or the running Mac app is available, screenshot it in light and dark appearance.
- Check that standard keyboard shortcuts and menu items exist where a Mac user expects them. Custom-drawn controls often lose them.
