#!/usr/bin/env python3
"""Find mechanical UI smells. Usage: check_smells.py [--changed] [path ...]

Paths may be files or directories. --changed adds the UI files git reports as changed or untracked.
Prints `path:line: level code: message` per finding and exits 1 when any finding is an error.
Keep a smell on purpose with `ui-smells: allow <code>[,<code>] — <reason>` on its line or the line above.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass

WEB_MARKUP = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro"}
WEB_STYLE = {".css", ".scss", ".sass", ".less"}
WEB_CODE = {".js", ".ts", ".mjs", ".cjs"}
SWIFT = {".swift"}
TERM_CODE = {".py", ".go", ".rs", ".sh"}
HASH_COMMENTS = {".py", ".sh"}
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".venv", "venv", "__pycache__", ".next", "DerivedData", "Pods"}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    level: str  # "error" or "warning"
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.level} {self.code}: {self.message}"


def kind_of(path: str) -> str | None:
    name = path.lower()
    if name.endswith(".lvdash.json"):
        return "dashboard"
    ext = os.path.splitext(name)[1]
    for kind, exts in (("markup", WEB_MARKUP), ("style", WEB_STYLE), ("webcode", WEB_CODE),
                       ("swift", SWIFT), ("termcode", TERM_CODE)):
        if ext in exts:
            return kind
    return None


# ---- rules on style (classes, CSS, modifiers) ----

R = re.compile
WEB_STYLE_RULES = [
    ("purple", "error", R(r"#(6366f1|8b5cf6|7c3aed|a855f7|4f46e5|818cf8|a78bfa|9333ea)\b|"
                          r"\b(bg|text|from|via|to|border|ring|fill|stroke|shadow|outline|accent|decoration)-(indigo|violet|purple)-\d{2,3}\b", re.I),
     "indigo/violet colour: use neutrals plus the product's own accent"),
    ("gradient", "warning", R(r"linear-gradient\(\s*1[23]5deg|\bbg-gradient-to-(r|br|tr|bl|l|t|b|tl)\b|\bbg-linear-(to-)?\w+"),
     "decorative gradient: a flat fill usually works better"),
    ("aurora", "error", R(r"\bblur-3xl\b|\bblur-\[\d{2,}px\]|filter:\s*blur\(\s*([3-9]\d|\d{3,})px"),
     "large blur, usually an aurora blob: delete it"),
    ("pulse", "error", R(r"\banimate-(pulse|ping)\b|@keyframes\s+(pulse|ping|glow|breathe)\b|animation(-name)?:[^;]*\b(pulse|ping|glow|breathe)\b"),
     "pulsing animation: only for a process running right now"),
    ("parallax", "warning", R(r"background-attachment:\s*fixed|\bparallax\b|\buseScroll\(|\bdata-speed=|\brellax\b", re.I),
     "scroll parallax: delete unless it shows real depth"),
    ("glass", "warning", R(r"backdrop-filter|\bbackdrop-blur(-\w+)?\b"),
     "glassmorphism blur: use a solid background"),
    ("glow", "warning", R(r"border-image:[^;]*gradient|\bshadow-(indigo|violet|purple|blue|cyan|sky|emerald|green|pink|fuchsia|teal)-\d{3}(/\d+)?\b|"
                          r"animation(-name)?:[^;]*\b(shimmer|glow|gradient|shine)\b|drop-shadow-\[0_0_"),
     "glow or animated border on an idle element: delete it"),
]
SWIFT_STYLE_RULES = [
    ("purple", "error", R(r"(?<![\w])\.(purple|indigo)\b|Color\.(purple|indigo)\b"),
     "purple/indigo tint: use .accentColor and semantic colours"),
    ("gradient", "warning", R(r"\b(LinearGradient|AngularGradient|MeshGradient|RadialGradient)\("),
     "decorative gradient: use a solid semantic colour"),
    ("aurora", "error", R(r"\.blur\(radius:\s*([2-9]\d|\d{3,})"),
     "large blur, usually a decorative blob: delete it"),
    ("pulse", "error", R(r"\.symbolEffect\(\s*\.(pulse|breathe)|\.repeatForever\("),
     "endless animation: only for work running right now (ProgressView)"),
    ("glass", "warning", R(r"\.(ultraThin|thin|regular|thick|ultraThick)Material\b"),
     "material on content: keep materials for system chrome"),
]

EYEBROW_CASE = R(r"\buppercase\b|text-transform:\s*uppercase|\.textCase\(\s*\.uppercase\s*\)")
EYEBROW_TRACK = R(r"\btracking-(wide|wider|widest|\[[^\]]+\])\b|letter-spacing|\.tracking\(|\.kerning\(")

CARD_LINE = {
    "web": R(r"\brounded-(lg|xl|2xl|3xl)\b.*\b(border|shadow(-\w+)?)\b|\b(border|shadow(-\w+)?)\b.*\brounded-(lg|xl|2xl|3xl)\b"),
    "swift": R(r"RoundedRectangle\(\s*cornerRadius"),
}
CARD_LIMIT = {"web": 6, "swift": 4}
AUTO_GRID = R(r"repeat\(\s*auto-(fit|fill)\s*,\s*minmax\(")

# ---- rules on copy (text the user reads) ----

HYPE = R(r"\b(elevate[sd]?|supercharg\w*|unleash\w*|empower\w*|streamlin\w*|seamless(ly)?|cutting[- ]edge|next[- ]gen(eration)?|"
         r"intuitive(ly)?|effortless(ly)?|revolutioni[sz]\w*|game[- ]chang\w*|blazing(ly)?[- ]fast|world[- ]class|"
         r"unlock (your|the|new|a)|transform(s|ing)? (your|the|how)|take \w+ to the next level|harness the power|experience the power)\b", re.I)
NOT_JUST = R(r"\bnot just\b[^.!?\n]{0,60}?(—|–|--|,|;)\s*(it'?s|it is|this is|we'?re)\b", re.I)
EMOJI = R("[\U0001F300-\U0001FAFF\U0001F1E6-\U0001F1FF✨⭐⚡✅❌❤☀☁⚠⛔♻]")
TELEMETRY = R(r"(●|•|◉)?\s*(live|active|verified|synced|online|operational|system ready|all systems (go|operational)|"
              r"real-?time|connected|secure|status: optimal)\s*(●)?", re.I)
EYEBROW_TEXT = R(r"^\s*(0\d\s*(—|–|/|\||·|-)\s*[A-Za-z]|//+\s*[A-Z0-9]{2,}|\[\s*0\d\s*\])|\b[A-Z]{3,}\s*//\s")

STRING_LIT = R(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\]|\\.)*`')
ATTR = R(r'\b(class|className|style|href|src|id|d|viewBox|xmlns|for|key|ref|type|name|role|data-[\w-]+)\s*=\s*("[^"]*"|\'[^\']*\'|\{[^}]*\})')
ALLOW = R(r"ui-smells:\s*allow\s+([\w-]+(?:\s*,\s*[\w-]+)*)\s*(?:(?:—|–|--|-|:)\s*(.*))?")
COMMENT_TAIL = R(r"\s*(\*/\}?|-->)\s*$")


def is_comment(line: str, ext: str) -> bool:
    s = line.lstrip()
    if s.startswith(("//", "/*", "* ", "<!--", "{/*")) or s == "*":
        return True
    return ext in HASH_COMMENTS and s.startswith("#")


def text_segments(line: str, kind: str) -> list[str]:
    """The parts of a line a user would read."""
    if kind == "markup":
        line = ATTR.sub(" ", line)
        return [seg for seg in re.split(r"<[^>]*>|[{}]", line) if seg.strip()]
    if kind in ("webcode", "swift", "termcode", "dashboard"):
        return [m.group(0)[1:-1] for m in STRING_LIT.finditer(line)]
    return []  # plain stylesheets carry no copy


def copy_findings(seg: str) -> list[tuple[str, str, str]]:
    out = []
    if m := HYPE.search(seg):
        out.append(("hype", "error", f"marketing word '{m.group(0)}': write the literal task"))
    if NOT_JUST.search(seg):
        out.append(("not-just", "error", "'not just X — it's Y' formula: say what it is"))
    if m := EMOJI.search(seg):
        out.append(("emoji", "error", f"emoji '{m.group(0)}' in UI text: delete it or use the icon set"))
    if TELEMETRY.fullmatch(seg.strip()):
        out.append(("telemetry", "warning", f"status badge '{seg.strip()}': show state only when it is exceptional or in flight"))
    if EYEBROW_TEXT.search(seg):
        out.append(("eyebrow", "error", f"numbered or slashed label '{seg.strip()[:40]}': let the heading carry the section"))
    return out


def check_text(path: str, text: str) -> list[Finding]:
    kind = kind_of(path)
    if kind is None:
        return []
    ext = os.path.splitext(path.lower())[1]
    lines = text.splitlines()
    platform = "swift" if kind == "swift" else "web" if kind in ("markup", "style", "webcode") else None
    style_rules = SWIFT_STYLE_RULES if platform == "swift" else WEB_STYLE_RULES if platform == "web" else []
    raw: list[tuple[int, str, str, str]] = []  # (line, level, code, message)

    for i, line in enumerate(lines, 1):
        if is_comment(line, ext):
            continue
        for code, level, rx, msg in style_rules:
            if rx.search(line):
                raw.append((i, level, code, msg))
        if platform and EYEBROW_CASE.search(line):
            window = " ".join(lines[max(0, i - 3):i + 2])
            if EYEBROW_TRACK.search(window):
                raw.append((i, "warning", "eyebrow", "uppercase letter-spaced label: delete it unless it is a table header or real data"))
        if platform == "web" and AUTO_GRID.search(line):
            raw.append((i, "warning", "card-grid", "auto-fit card grid: check whether spacing and type would group this better"))
        seen = set()
        for seg in text_segments(line, kind):
            for code, level, msg in copy_findings(seg):
                if code not in seen:
                    seen.add(code)
                    raw.append((i, level, code, msg))

    if platform:
        card_lines = [i for i, line in enumerate(lines, 1) if CARD_LINE[platform].search(line) and not is_comment(line, ext)]
        if len(card_lines) >= CARD_LIMIT[platform]:
            raw.append((card_lines[0], "warning", "card-grid",
                        f"{len(card_lines)} bordered rounded containers: group with spacing, dividers and type instead"))

    # allow markers apply to their own line and the next one
    allowed: dict[int, set[str]] = {}
    findings: list[Finding] = []
    for i, line in enumerate(lines, 1):
        if m := ALLOW.search(COMMENT_TAIL.sub("", line)):
            codes = {c.strip() for c in m.group(1).split(",")}
            reason = (m.group(2) or "").strip()
            if not reason:
                findings.append(Finding(path, i, "error", "allow-no-reason", "allow marker needs a reason after a dash"))
                continue
            for n in (i, i + 1):
                allowed.setdefault(n, set()).update(codes)
    for i, level, code, msg in raw:
        if code not in allowed.get(i, set()):
            findings.append(Finding(path, i, level, code, msg))
    return sorted(set(findings), key=lambda f: (f.line, f.code))


def changed_files() -> list[str]:
    def git(*args: str) -> list[str]:
        r = subprocess.run(["git", *args], capture_output=True, text=True)
        return r.stdout.splitlines() if r.returncode == 0 else []
    root = git("rev-parse", "--show-toplevel")
    if not root:
        sys.exit("check_smells: --changed needs a git repository")
    names = git("diff", "--name-only", "HEAD") or git("diff", "--name-only", "--cached")
    names += git("ls-files", "--others", "--exclude-standard")
    return [os.path.join(root[0], n) for n in dict.fromkeys(names)]


def expand(paths: list[str]) -> list[str]:
    out = []
    for p in paths:
        if os.path.isdir(p):
            for d, dirs, files in os.walk(p):
                dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
                out += [os.path.join(d, f) for f in sorted(files)]
        else:
            out.append(p)
    return [p for p in out if kind_of(p) and os.path.isfile(p)]


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--changed"]
    if any(a in ("-h", "--help") for a in args) or (not args and "--changed" not in argv):
        print(__doc__.strip())
        return 0 if args else 2
    paths = expand(args + (changed_files() if "--changed" in argv else []))
    findings: list[Finding] = []
    for p in paths:
        with open(p, encoding="utf-8", errors="replace") as fh:
            findings += check_text(os.path.relpath(p), fh.read())
    for f in findings:
        print(f)
    errors = sum(f.level == "error" for f in findings)
    print(f"{errors} errors, {len(findings) - errors} warnings in {len(paths)} files")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
