"""Render the markdown subset used by the generated references into one HTML file.

A deliberately small renderer rather than a markdown dependency, for the
reason in docs/decisions/0009-avoid-heavy-dependencies.md: the subset in
play here is headings, tables, lists, bold, inline code, blockquotes and
rules, and it is produced by our own generator, so it is known exactly.

The output is self-contained — styles inlined, no fonts or scripts fetched —
so it renders identically offline and prints to PDF from any browser with
Ctrl+P. That is what makes the PDF reproducible on a machine with no
toolchain installed.
"""

import html
import re

CSS = """
@page { size: Letter; margin: 18mm 16mm 16mm 16mm; }
* { box-sizing: border-box; }
body {
  font: 10.5pt/1.55 "Segoe UI", -apple-system, system-ui, Arial, sans-serif;
  color: #1c1c1e; margin: 0 auto; max-width: 190mm; padding: 10mm 6mm;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1 { font-size: 22pt; margin: 0 0 4pt; letter-spacing: -0.4pt; }
h2 {
  font-size: 14pt; margin: 22pt 0 7pt; padding-bottom: 4pt;
  border-bottom: 1.5pt solid #5b21b6; color: #4c1d95;
  break-after: avoid; page-break-after: avoid;
}
h3 {
  font-size: 11pt; margin: 14pt 0 4pt; color: #1c1c1e;
  break-after: avoid; page-break-after: avoid;
}
p { margin: 0 0 7pt; }
ul, ol { margin: 0 0 8pt; padding-left: 17pt; }
li { margin: 0 0 2.5pt; }
strong { font-weight: 600; }
code {
  font: 9pt/1.4 "Cascadia Mono", Consolas, monospace;
  background: #f1f0f5; padding: 1pt 3pt; border-radius: 2pt;
}
hr { border: 0; border-top: 0.75pt solid #ddd; margin: 16pt 0; }
blockquote {
  margin: 9pt 0; padding: 7pt 11pt; background: #faf7ff;
  border-left: 2.5pt solid #7c3aed; break-inside: avoid; page-break-inside: avoid;
}
blockquote p:last-child { margin-bottom: 0; }
table {
  border-collapse: collapse; width: 100%; margin: 7pt 0 11pt; font-size: 9.5pt;
}
thead { display: table-header-group; }
th {
  text-align: left; background: #f4f1fa; color: #3b0764; font-weight: 600;
  padding: 5pt 7pt; border-bottom: 1pt solid #c4b5fd;
}
td { padding: 4.5pt 7pt; border-bottom: 0.5pt solid #e9e7ef; vertical-align: top; }
tr { break-inside: avoid; page-break-inside: avoid; }
tbody tr:nth-child(even) { background: #fbfafd; }
td:nth-child(3), th:nth-child(3) { white-space: nowrap; }
.lede { color: #555; font-size: 11pt; }
sub { color: #777; font-size: 8pt; }
"""


def _inline(text: str) -> str:
    """Escape, then re-apply the handful of inline marks we emit."""
    # <sub> is the only raw HTML the generator produces; protect it first.
    text = text.replace("<sub>", "\x00").replace("</sub>", "\x01")
    text = html.escape(text)
    text = text.replace("\x00", "<sub>").replace("\x01", "</sub>")
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # An escaped asterisk (\*) is a literal footnote marker, not emphasis.
    text = text.replace("\\*", "*")
    text = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<em>\1</em>", text)
    return text


def _is_divider(line: str) -> bool:
    return bool(re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", line.strip()))


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render(md: str, title: str) -> str:
    lines = md.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            out.append(f"<h{level}>{_inline(stripped[level:].strip())}</h{level}>")
            i += 1
            continue

        # Table: a header row followed by a |---| divider.
        if stripped.startswith("|") and i + 1 < len(lines) and _is_divider(lines[i + 1]):
            head = _cells(stripped)
            out.append("<table><thead><tr>")
            out.extend(f"<th>{_inline(c)}</th>" for c in head)
            out.append("</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                out.append("<tr>")
                out.extend(f"<td>{_inline(c)}</td>" for c in _cells(lines[i]))
                out.append("</tr>")
                i += 1
            out.append("</tbody></table>")
            continue

        if stripped.startswith("> "):
            body: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                body.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{_inline(' '.join(body))}</p></blockquote>")
            continue

        # Lists. Each item's continuation lines are gathered first and the
        # whole item inlined once, because a **bold run** may wrap across a
        # line break and a per-line pass would leave the asterisks visible.
        for marker, tag in ((r"- ", "ul"), (r"\d+\.\s", "ol")):
            if not re.match(marker, stripped):
                continue
            items: list[list[str]] = []
            while i < len(lines):
                raw = lines[i]
                if re.match(marker, raw.strip()):
                    items.append([re.sub(marker, "", raw.strip(), count=1)])
                elif raw.startswith(("  ", "\t")) and raw.strip() and items:
                    items[-1].append(raw.strip())
                else:
                    break
                i += 1
            out.append(f"<{tag}>")
            out.extend(f"<li>{_inline(' '.join(parts))}</li>" for parts in items)
            out.append(f"</{tag}>")
            break
        else:
            pass
        if re.match(r"- |\d+\.\s", stripped):
            continue

        # Everything else is a paragraph, joined until a blank line.
        para: list[str] = []
        while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith(("#", "|", "- ", "> ", "---")):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{_inline(' '.join(para))}</p>")

    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<title>{html.escape(title)}</title><style>{CSS}</style></head>\n"
        "<body>\n" + "\n".join(out) + "\n</body></html>\n"
    )
