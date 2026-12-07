# Web: HTML, CSS, JSX/TSX, Vue, Svelte

Each entry below gives the catalogue number and the script codes it raises, how the smell shows up in web code, and the fix.

## 1 Eyebrows (`eyebrow`)

Shows as `uppercase tracking-widest text-xs font-mono` (or `text-transform: uppercase; letter-spacing`) on a `<span>` or `<p>` just above an `<h2>`, or text like `01 —` or `// SECTION`.

Fix: delete the element and let the heading carry the section. When the label held real information, such as a count, put it in the heading (`Open tasks (12)`) or in a muted line below it.

## 3 Fake telemetry (`pulse`, `telemetry`)

Shows as `animate-pulse` or `animate-ping` on a dot, `@keyframes pulse`, or a green pill reading `Live` or `Active`.

Fix: remove the badge for any normal, permanent state. For a real in-flight process, show what is happening (`Syncing 3 of 10`) and stop animating when it finishes. Skeleton loaders that pulse while data loads are motivated: mark them.

## 4 Purple monoculture (`purple`, `gradient`, `aurora`)

Shows as Tailwind `indigo-*`, `violet-*` or `purple-*`, the hexes `#6366f1`, `#8b5cf6`, `#7c3aed` or `#a855f7`, `bg-gradient-to-*`, `linear-gradient(135deg, …)`, and `blur-3xl` or `filter: blur(80px)` on absolutely positioned blobs.

Fix: pick neutrals with clear contrast (text near `#111` on white, or near `#eee` on dark), plus one accent taken from the product or the domain. Use a flat fill for buttons. Delete the blobs.

## 5 Card inception (`card-grid`)

Shows as `border rounded-xl shadow-sm p-4` repeated across a `grid-cols-3` or `repeat(auto-fit, minmax(280px, 1fr))` grid, cards inside cards, or a pill tab overhanging a card's top edge.

Fix: remove the outer containers first. Group with spacing (`gap`, section margins), a hairline divider, or heading size. Give the main workspace most of the width; set details in a compact sidebar or list. Keep a card border only where each card is its own selectable object.

## 6 Emoji (`emoji`)

Fix: delete emoji from headings, nav, buttons and lists. Where an icon helps people recognise an action, use the project's icon set (Lucide, Heroicons, Phosphor) at one size and stroke weight.

## 7 Performative copy (`hype`, `not-just`)

Fix: rewrite as the literal task: the noun for a heading, the verb plus object for a button. On a login screen, keep the product name and the form. Delete hints that repeat their button. A disabled button keeps its action label (`Import`), and the reason it is disabled goes beside it only if the reason is not obvious.

## 9–11 Motion (`parallax`, `glass`, `glow`)

Shows as `background-attachment: fixed`, scroll-linked transforms (`useScroll`, `data-speed`), `backdrop-filter` / `backdrop-blur-*`, `border-image` gradients, and coloured `box-shadow` glows or `shadow-*-500/50`.

Fix: delete them. Keep a transition only where it shows cause and effect, such as a panel sliding in from the button that opened it, and keep it under about 200 ms.

## Review-only checks

- Look at the page at phone width as well as desktop. Generated layouts often hide a broken card grid at one width.
- Fonts: Inter by default, or Fraunces with JetBrains Mono as the "tasteful" default, both signal that no one chose. Use the system UI font stack unless the project already has a type choice.
