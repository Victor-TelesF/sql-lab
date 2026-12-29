"""Gera o site do dicionário a partir de docs/dicionario-consolidado.md. Usa só a biblioteca padrão."""

import html
import json
import re
from pathlib import Path


ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "docs" / "dicionario-consolidado.md"
TEMPLATE = Path(__file__).with_suffix(".html")
TARGET = ROOT / "site" / "index.html"
REPOSITORY = "https://github.com/Victor-TelesF/sql-lab"
COLUMN_HEAD = ["Coluna", "Tipo", "Nulo", "Chave", "Descrição"]
TYPE_GROUPS = (
    ("Texto", r"text|varchar"),
    ("Número", r"(big|small|utiny)int|u?integer|numeric|decimal|real|double|float"),
    ("Data e hora", r"date|timestamp"),
    ("Sim ou não", r"boolean"),
    ("Outros", r"jsonb"),
)


def anchor(heading):
    """Same anchor GitHub gives to a Markdown heading."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def address(target):
    """Links between project documents open on GitHub."""
    return target if re.match(r"https?:|#", target) else f"{REPOSITORY}/blob/main/docs/{target}"


def inline(text):
    parts = re.split(r"`([^`]+)`", text)
    for position, part in enumerate(parts):
        part = html.escape(part)
        parts[position] = f"<code>{part}</code>" if position % 2 else re.sub(r"\*([^*]+)\*", r"<em>\1</em>", part)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda match: f'<a href="{address(match[2])}">{match[1]}</a>',
                  "".join(parts))


def plain(text):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text).replace("`", "").replace("*", "")


def summary(text):
    """The sentences without links, which point to other documents."""
    return plain(" ".join(part for part in re.split(r"(?<=\.)\s+", text) if "](" not in part))


def split(line):
    return [cell.strip() for cell in line.strip("|").split("|")]


def type_group(name):
    for group, pattern in TYPE_GROUPS:
        if re.match(pattern, name):
            return group
    raise ValueError(f"Tipo sem grupo de filtro: {name}. Acrescente-o a TYPE_GROUPS.")


def sections(markdown):
    """Yield (section, table heading, introduction, rows); section introductions have no table heading."""
    section = heading = None
    introduction, rows = "", []
    for line in [*markdown.splitlines(), "## "]:
        if line.startswith("#"):
            if section:
                yield section, heading, introduction, rows
            level, title = line.split(" ", 1)
            section, heading = (title, None) if level == "##" else (section, title)
            introduction, rows = "", []
        elif line.startswith("|") and not line.startswith("|---"):
            rows.append(split(line))
        elif line and not line.startswith("|"):
            introduction = f"{introduction} {line}".strip()


def column(row, table):
    name, kind, nullable, key, description = row
    reference = re.search(r"FK → `([^`]+)`", key)
    if reference:
        reference = reference[1] if "." in reference[1] else f"{table.split('.')[0]}.{reference[1]}"
    return dict(name=plain(name), type=kind, group=type_group(kind), nullable=nullable == "sim",
                pk=key.startswith("PK"), fk=reference and anchor(reference),
                note="" if key.startswith(("PK", "FK")) else key, html=inline(description), text=plain(description))


def build(markdown):
    start = markdown.index("\n## ")
    themes = {}
    for line in markdown[:start].splitlines():
        if line.startswith("| ["):
            section, theme, _ = split(line)
            themes[re.match(r"\[([^\]]+)\]", section)[1]] = theme

    sources, entries = [], []
    for section, heading, introduction, rows in sections(markdown[start:]):
        codes = section == "Códigos"
        if heading is None:
            if not codes:
                if section not in themes:
                    raise ValueError(f"A seção {section} não tem tema no índice do dicionário.")
                sources.append(dict(id=anchor(section), title=section.replace(" (sintético)", ""), theme=themes[section],
                                    synthetic=section.endswith("(sintético)"), intro=inline(introduction),
                                    summary=summary(introduction)))
            continue
        entry = dict(id=anchor(heading), summary=summary(introduction), intro=inline(introduction))
        head, *body = rows
        if codes:
            owner = re.search(r" d[oa] (.+)$", heading)[1]
            position = next(index for index, source in enumerate(sources) if owner in source["title"])
            entry.update(kind="code", source=position, name=heading, label=heading, head=head,
                         rows=[dict(cells=[inline(cell) for cell in row], text=plain(" ".join(row))) for row in body])
        else:
            if head != COLUMN_HEAD:
                raise ValueError(f"Cabeçalho inesperado em {heading}: {head}.")
            name = re.match(r"`([^`]+)`", heading)[1]
            place = re.search(r"\((DuckDB|NetCDF)\)$", heading)
            entry.update(kind="table", source=len(sources) - 1, name=name, label=plain(heading),
                         where=place[1] if place else "PostgreSQL", columns=[column(row, name) for row in body])
        entries.append(entry)

    identifiers = {entry["id"] for entry in entries}
    missing = {item["fk"] for entry in entries for item in entry.get("columns", ()) if item["fk"]} - identifiers
    if missing or len(identifiers) != len(entries):
        raise ValueError(f"Chaves sem tabela ou títulos repetidos no dicionário: {sorted(missing)}.")
    return dict(sources=sources, entries=entries)


def main():
    data = json.dumps(build(SOURCE.read_text(encoding="utf-8")), ensure_ascii=False, separators=(",", ":"))
    page = TEMPLATE.read_text(encoding="utf-8").replace("<!--REPOSITORY-->", REPOSITORY)
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(page.replace("<!--DATA-->", data.replace("<", "\\u003c")), encoding="utf-8")
    print(TARGET)


if __name__ == "__main__":
    main()
