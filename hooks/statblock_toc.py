"""Keep the table of contents on stat block pages down to creature names.

Each stat block's section titles (Actions, Traits, Reactions, ...) are
headings, so they would otherwise be listed under every creature. A lore
heading that repeats a stat block's name on the same page is left out too,
so each creature appears once.
"""

from html.parser import HTMLParser


class _Headings(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.headings = []  # (id, classes, text)
        self._open = None

    def handle_starttag(self, tag, attrs):
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            a = dict(attrs)
            self._open = [a.get("id"), (a.get("class") or "").split(), []]

    def handle_data(self, data):
        if self._open is not None:
            self._open[2].append(data)

    def handle_endtag(self, tag):
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._open is not None:
            hid, classes, text = self._open
            self.headings.append((hid, classes, "".join(text).strip()))
            self._open = None


def _prune(items, hide):
    kept = []
    for item in items:
        item.children = _prune(item.children, hide)
        if item.id in hide:
            kept.extend(item.children)
        else:
            kept.append(item)
    return kept


def on_page_content(html, page, **kwargs):
    if 'class="statblock' not in html or page.toc is None:
        return html
    parser = _Headings()
    parser.feed(html)
    names = {text for _, classes, text in parser.headings if "statblock__name" in classes}
    hide = {
        hid for hid, classes, text in parser.headings
        if hid and ("statblock__section-title" in classes
                    or (text in names and "statblock__name" not in classes))
    }
    page.toc.items = _prune(page.toc.items, hide)
    return html
