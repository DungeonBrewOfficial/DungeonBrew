#!/usr/bin/env python3
"""Import a set of homebrew campaign pages into the site.

    python tools/import_homebrew.py CAMPAIGN SOURCE_DIR [--force]

CAMPAIGN is one of the keys in CAMPAIGNS below. SOURCE_DIR holds that
campaign's .md files. Each becomes a page under the campaign's folder in
docs/, with these adjustments:

  - links between the files (including links to a section, file.md#section)
    and to other DungeonBrew pages point at the site's own pages
  - a list starting right under a line of text, in a quote box or not, gets
    the blank line MkDocs needs to see it as a list
  - lists nested with two spaces are re-indented to the four MkDocs needs
  - a --- rule right under a line of text gets a blank line, so the text
    above it isn't read as a heading
  - lines that sit together (verse, stat-block headers, a run of quoted
    lines) keep their line breaks instead of merging into one paragraph

Every page except the campaign's index ends with the Fan Content Policy
notice; the index carries it in its credits.

Imports are one-time: pages may be edited on the site afterward, so the
script refuses to overwrite existing pages unless --force is given.
"""

import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(REPO_ROOT, "docs")

CAMPAIGNS = {
    "sotdq": {  # Shadow of the Dragon Queen, imported 2026-11-18
        "out": "dragonlance/shadow-of-the-dragon-queen",
        "pages": {  # source file -> page path under out
            "sotdq-index.md": "index.md",
            "sotdq-prelude-kender-jail.md": "preludes/kender-in-kalaman-jail.md",
            "sotdq-prelude-cleric-vision.md": "preludes/clerics-vision.md",
            "sotdq-prelude-wizard-trial.md": "preludes/wizards-trial.md",
            "sotdq-prelude-squire-thrip.md": "preludes/squire-at-thrip.md",
            "sotdq-prelude-paladin-dream.md": "preludes/paladins-dream.md",
            "sotdq-knight-test.md": "knights-test.md",
            "sotdq-mage-test.md": "test-of-high-sorcery.md",
            "sotdq-lore-and-songs.md": "lore-and-songs.md",
            "sotdq-legacy-items.md": "legacy-items.md",
        },
    },
    "veil": {  # Shadows of the Veil
        "out": "forgotten-realms/shadows-of-the-veil",
        "pages": {
            "veil-index.md": "index.md",
            "veil-overview.md": "overview.md",
            "veil-session-1.md": "sessions/session-1.md",
            "veil-session-2.md": "sessions/session-2.md",
            "veil-session-3.md": "sessions/session-3.md",
            "veil-session-4.md": "sessions/session-4.md",
            "veil-session-5.md": "sessions/session-5.md",
            "veil-bestiary.md": "bestiary.md",
            "veil-items.md": "items.md",
            "veil-tables.md": "tables.md",
            "veil-handouts.md": "handouts.md",
        },
    },
}
SITE_LINKS = {  # absolute DungeonBrew addresses -> docs/ paths
    "https://dungeonbrewofficial.github.io/DungeonBrew/supplements/lingering-injuries-and-insanity/":
        "supplements/lingering-injuries-and-insanity.md",
}
NOTICE = ("*This is unofficial Fan Content permitted under the Fan Content Policy. "
          "Not approved/endorsed by Wizards. Portions of the materials used are "
          "property of Wizards of the Coast. ©Wizards of the Coast LLC.*")

LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
BLOCK_START = re.compile(r"^\s*(?:#|\||---|___|```)")
LINK = re.compile(r"\]\(([^)#\s]+)(#[^)\s]*)?\)")


def relink(text, page, out, pages):
    here = os.path.dirname(os.path.join(out, page))

    def target(path):
        return os.path.relpath(path, here).replace(os.sep, "/")

    def swap(m):
        src, anchor = m.group(1), m.group(2) or ""
        if src in pages:
            return f"]({target(os.path.join(out, pages[src]))}{anchor})"
        if src in SITE_LINKS:
            return f"]({target(os.path.join(DOCS, SITE_LINKS[src]))}{anchor})"
        return m.group(0)

    return LINK.sub(swap, text)


def quoted(line):
    return line[1:].lstrip() if line.startswith(">") else None


def is_text(line):
    """A line of running text, as opposed to a list, table, heading, or rule."""
    body = line[1:].strip() if line.startswith(">") else line.strip()
    return bool(body) and not LIST_ITEM.match(body) and not BLOCK_START.match(body)


def reindent(line):
    """Double the indentation of nested lines: MkDocs needs four spaces a level."""
    body = line.lstrip(" ")
    return " " * (2 * (len(line) - len(body))) + body if body else line


def tidy(lines):
    out = []
    lines = [reindent(line) for line in lines]
    for i, line in enumerate(lines):
        prev = out[-1] if out else ""
        # a list right under text needs a blank line first
        if LIST_ITEM.match(line) and not line[:1].isspace() and prev.strip() \
                and not LIST_ITEM.match(prev) and not prev[:1].isspace():
            out.append("")
        # the same inside a quote box
        q, pq = quoted(line), quoted(prev)
        if q is not None and pq and LIST_ITEM.match(q) and not LIST_ITEM.match(pq):
            out.append(">")
        # a quote box nested in a list item needs a blank line too
        if line[:1] == " " and line.lstrip().startswith(">") and prev.strip() \
                and not prev.lstrip().startswith(">"):
            out.append("")
        # a rule right under text would turn the text into a heading
        if line.strip() == "---" and prev.strip():
            out.append("")
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        same_kind = line.startswith(">") == nxt.startswith(">")
        if is_text(line) and is_text(nxt) and same_kind and nxt.strip() != "---":
            line = line.rstrip() + "  "  # hard line break
        out.append(line)
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv
    if len(args) != 2 or args[0] not in CAMPAIGNS:
        sys.exit(f"usage: import_homebrew.py {{{','.join(CAMPAIGNS)}}} SOURCE_DIR [--force]")
    campaign, src_dir = CAMPAIGNS[args[0]], args[1]
    out, pages = os.path.join(DOCS, campaign["out"]), campaign["pages"]
    missing = [f for f in pages if not os.path.exists(os.path.join(src_dir, f))]
    if missing:
        sys.exit(f"import_homebrew: missing {', '.join(missing)}")
    existing = [p for p in pages.values() if os.path.exists(os.path.join(out, p))]
    if existing and not force:
        sys.exit("import_homebrew: pages already exist and may have been edited since; "
                 f"rerun with --force to overwrite ({', '.join(existing)})")
    for src, page in pages.items():
        with open(os.path.join(src_dir, src), encoding="utf-8") as f:
            text = f.read().rstrip("\n")
        lines = tidy(relink(text, page, out, pages).split("\n"))
        if page != "index.md":
            lines += ["", "---", "", NOTICE]
        path = os.path.join(out, page)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print(f"Wrote {len(pages)} pages to {os.path.relpath(out, REPO_ROOT)}")


if __name__ == "__main__":
    main()
