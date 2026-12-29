"""Gera o site do dicionário a partir de docs/dicionario-consolidado.md. Usa só a biblioteca padrão."""

import html
import re
from pathlib import Path


ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "docs" / "dicionario-consolidado.md"
TARGET = ROOT / "site" / "index.html"
REPOSITORY = "https://github.com/Victor-TelesF/sql-lab"

PAGE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dicionário de dados · SQL Lab</title>
<meta name="description" content="Tabelas, colunas, tipos, chaves e códigos dos dados do SQL Lab, com pesquisa.">
<style>
:root { color-scheme: light dark; --bg: #fff; --fg: #1c2024; --muted: #5a636d; --line: #dde1e6; --head: #f4f6f8;
  --accent: #0b62a8; --mark: #ffe58a; --top: 65px; }
@media (prefers-color-scheme: dark) { :root { --bg: #15181b; --fg: #e4e7ea; --muted: #9aa4ae; --line: #30363c;
  --head: #1e2327; --accent: #7ab8ee; --mark: #6b5710; } }
* { box-sizing: border-box; }
html { scroll-padding-top: calc(var(--top) + 14px); }
body { margin: 0; background: var(--bg); color: var(--fg); font: 15px/1.5 system-ui, sans-serif; }
header { position: sticky; top: 0; z-index: 1; background: var(--bg); border-bottom: 1px solid var(--line);
  min-height: var(--top); padding: 12px 24px; display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: center; }
h1 { font-size: 17px; margin: 0; white-space: nowrap; }
input { font: inherit; color: inherit; background: var(--bg); border: 1px solid var(--muted); border-radius: 6px;
  padding: 7px 10px; flex: 1 1 260px; max-width: 640px; min-width: 0; }
#count { color: var(--muted); font-variant-numeric: tabular-nums; min-width: 9ch; }
.layout { display: grid; grid-template-columns: 290px minmax(0, 1fr); }
nav { border-right: 1px solid var(--line); font-size: 14px; }
nav > details { position: sticky; top: var(--top); max-height: calc(100vh - var(--top)); overflow-y: auto; padding: 14px 12px 24px 24px; }
nav summary { display: none; }
nav a { display: block; padding: 3px 8px; border-radius: 5px; text-decoration: none; color: inherit; overflow-wrap: anywhere; }
nav a:hover { background: var(--head); }
nav .topic { font-weight: 600; margin-top: 12px; }
nav .table { color: var(--muted); padding-left: 18px; }
nav [aria-current] { color: var(--accent); background: var(--head); }
main { padding: 18px 24px 60px; min-width: 0; }
h2 { font-size: 20px; margin: 34px 0 4px; }
h3 { font-size: 15px; margin: 26px 0 2px; display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: center; }
h3 a { color: inherit; text-decoration: none; }
h3 a:hover { text-decoration: underline; }
h3 code { font-size: 15px; }
button { font: 12px system-ui, sans-serif; color: var(--muted); background: none; border: 1px solid var(--line);
  border-radius: 5px; padding: 2px 8px; cursor: pointer; }
button:hover { color: var(--fg); border-color: var(--muted); }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
p { margin: 0 0 8px; color: var(--muted); max-width: 85ch; }
a { color: var(--accent); }
code { font: 13px ui-monospace, Consolas, monospace; }
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; vertical-align: top; padding: 6px 10px; border-bottom: 1px solid var(--line); }
th { background: var(--head); font-size: 13px; }
td:first-child { white-space: nowrap; }
footer { margin-top: 48px; border-top: 1px solid var(--line); padding-top: 14px; }
::highlight(found) { background-color: var(--mark); }
[hidden] { display: none !important; }
@media (max-width: 860px) {
  header { padding: 10px 16px; }
  .layout { display: block; }
  nav { border: 0; }
  nav > details { position: static; max-height: none; padding: 12px 16px 0; }
  nav summary { display: list-item; cursor: pointer; font-weight: 600; }
  main { padding: 10px 16px 48px; }
  thead { display: none; }
  tr { display: flex; flex-wrap: wrap; gap: 0 14px; padding: 8px 0; border-bottom: 1px solid var(--line); }
  td { border: 0; padding: 0; color: var(--muted); font-size: 14px; }
  td:empty { display: none; }
  td:first-child, td:last-child { flex-basis: 100%; color: inherit; font-size: inherit; white-space: normal; overflow-wrap: anywhere; }
  td:not(:first-child):not(:last-child)::before { content: attr(data-label) ": "; }
}
</style>
</head>
<body>
<header>
<h1>Dicionário de dados · SQL Lab</h1>
<input id="search" type="search" placeholder="Tabela, coluna, código ou assunto" aria-label="Pesquisar" autocomplete="off">
<span id="count" role="status"></span>
</header>
<div class="layout">
<nav aria-label="Tabelas"><details id="menu"><summary>Tabelas</summary>
<!--MENU-->
</details></nav>
<main>
<p>PK é a chave primária, composta quando aparece em várias colunas. FK aponta a tabela referenciada. No PostgreSQL,
“Nulo” diz se a coluna aceita valor ausente. No DuckDB e no NetCDF, diz se há valor ausente no recorte atual.</p>
<!--CONTENT-->
<p id="empty" hidden>Nenhum resultado. Tente menos palavras.</p>
<footer><p><a href="<!--REPOSITORY-->/edit/main/docs/dicionario-consolidado.md">Editar o dicionário</a> ·
<a href="<!--REPOSITORY-->">Projeto no GitHub</a></p></footer>
</main>
</div>
<script>
const fold = text => text.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
const search = document.getElementById("search"), menu = document.getElementById("menu");
const wide = matchMedia("(min-width: 861px)");
const fit = () => { menu.open = wide.matches; };
wide.addEventListener("change", fit);
fit();
const links = new Map([...menu.querySelectorAll("a")].map(link => [decodeURIComponent(link.hash.slice(1)), link]));
const sections = [...document.querySelectorAll("section")].map(node => {
  const title = node.querySelector("h2").textContent;
  return { node, blocks: [...node.querySelectorAll("article")].map(block => ({
    node: block, rows: [...block.querySelectorAll("tbody tr")].map(row => ({
      node: row, text: fold([title, block.querySelector("h3").textContent, block.querySelector("p").textContent,
        row.textContent].join(" ")) })) })) };
});
for (const code of document.querySelectorAll("h3 a > code")) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Copiar nome";
  button.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(code.textContent); button.textContent = "Copiado"; }
    catch { button.textContent = "Não foi possível copiar"; }
    setTimeout(() => { button.textContent = "Copiar nome"; }, 1500);
  });
  code.closest("h3").append(button);
}
function highlight(terms) {
  if (!window.CSS || !CSS.highlights) return;
  CSS.highlights.delete("found");
  if (!terms.length) return;
  const ranges = [];
  for (const row of document.querySelectorAll("tbody tr:not([hidden])")) {
    if (!row.offsetParent) continue;
    const walker = document.createTreeWalker(row, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode, text = fold(node.data);
      if (text.length !== node.data.length) continue;
      for (const term of terms)
        for (let at = text.indexOf(term); at >= 0; at = text.indexOf(term, at + term.length)) {
          const range = new Range(); range.setStart(node, at); range.setEnd(node, at + term.length); ranges.push(range);
        }
    }
  }
  CSS.highlights.set("found", new Highlight(...ranges));
}
function show(node, visible) {
  node.hidden = !visible;
  links.get(node.id).hidden = !visible;
}
function update() {
  const terms = fold(search.value).split(/\\s+/).filter(Boolean);
  let total = 0;
  for (const section of sections) {
    let inSection = 0;
    for (const block of section.blocks) {
      let inBlock = 0;
      for (const row of block.rows) {
        const visible = terms.every(term => row.text.includes(term));
        row.node.hidden = !visible;
        inBlock += visible;
      }
      show(block.node, inBlock);
      inSection += inBlock;
    }
    show(section.node, inSection);
    total += inSection;
  }
  document.getElementById("count").textContent = total + (total === 1 ? " linha" : " linhas");
  document.getElementById("empty").hidden = total > 0;
  highlight(terms);
}
function remember() {
  const url = new URL(location);
  if (search.value.trim()) url.searchParams.set("q", search.value.trim()); else url.searchParams.delete("q");
  url.hash = "";
  history.replaceState(null, "", url.href.replace(/#$/, ""));
}
document.querySelector("main").addEventListener("click", event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || !search.value) return;
  search.value = ""; remember(); update();
});
menu.addEventListener("click", event => { if (event.target.closest("a") && !wide.matches) menu.open = false; });
search.addEventListener("input", () => { remember(); update(); if (search.value) scrollTo(0, 0); });
document.addEventListener("keydown", event => {
  if (event.key === "/" && document.activeElement !== search && !event.ctrlKey && !event.metaKey && !event.altKey) {
    event.preventDefault(); search.focus(); search.select();
  }
});
const spy = new IntersectionObserver(entries => {
  for (const entry of entries) if (entry.isIntersecting) {
    menu.querySelector("[aria-current]")?.removeAttribute("aria-current");
    const link = links.get(entry.target.id);
    link.setAttribute("aria-current", "true");
    if (wide.matches) {
      const box = link.getBoundingClientRect(), frame = menu.getBoundingClientRect();
      if (box.top < frame.top || box.bottom > frame.bottom) menu.scrollTop += box.top - frame.top - frame.height / 3;
    }
  }
}, { rootMargin: "-80px 0px -75% 0px" });
for (const section of sections) for (const block of section.blocks) spy.observe(block.node);
search.value = new URLSearchParams(location.search).get("q") ?? "";
update();
if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
</script>
</body>
</html>
"""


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


def split(line):
    return [cell.strip() for cell in line.strip("|").split("|")]


def render(markdown):
    """Convert the sections after the index into content and menu. Only the constructs of the dictionary are supported."""
    output, menu, article, table = [], [], False, False
    lines = markdown[markdown.index("\n## "):].splitlines()
    for line in lines:
        if table and not line.startswith("|"):
            output.append("</tbody></table></div>")
            table = False
        if line.startswith("#"):
            if article:
                output.append("</article>")
            level, heading = line.split(" ", 1)
            article = level == "###"
            name = inline(heading)
            menu.append(f'<a class="{"table" if article else "topic"}" href="#{anchor(heading)}">'
                        f'{re.sub("</?code>", "", name)}</a>')
            if article:
                output.append(f'<article id="{anchor(heading)}"><h3><a href="#{anchor(heading)}">{name}</a></h3>')
            else:
                output.append(("</section>" if output else "")
                              + f'<section id="{anchor(heading)}"><h2>{name}</h2>')
        elif line.startswith("|---"):
            continue
        elif line.startswith("|") and not table:
            labels = split(line)
            heads = "".join(f"<th>{inline(label)}</th>" for label in labels)
            output.append(f'<div class="scroll"><table><thead><tr>{heads}</tr></thead><tbody>')
            table = True
        elif line.startswith("|"):
            output.append("<tr>" + "".join(f'<td data-label="{html.escape(label)}">{inline(cell)}</td>'
                                           for label, cell in zip(labels, split(line))) + "</tr>")
        elif line:
            output.append(f"<p>{inline(line)}</p>")
    output.append(("</tbody></table></div>" if table else "") + ("</article>" if article else "") + "</section>")
    return "\n".join(output), "\n".join(menu)


def main():
    content, menu = render(SOURCE.read_text(encoding="utf-8"))
    page = PAGE.replace("<!--REPOSITORY-->", REPOSITORY).replace("<!--MENU-->", menu).replace("<!--CONTENT-->", content)
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(page, encoding="utf-8")
    print(TARGET)


if __name__ == "__main__":
    main()
