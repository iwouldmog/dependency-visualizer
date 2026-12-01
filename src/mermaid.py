"""Представление графа на языке диаграмм Mermaid и HTML-страница."""

import html
import os
import webbrowser

MERMAID_JS = ("https://cdn.jsdelivr.net/npm/mermaid@11.4.1/"
              "dist/mermaid.min.js")
ROOT_STYLE = "fill:#ffd8a8,stroke:#e8590c,stroke-width:2px"


def to_mermaid(graph, reverse=False):
    """Текст диаграммы ``graph TD``: стрелка — «зависит от».

    Для графа обратных зависимостей рёбра разворачиваются, чтобы
    стрелка по-прежнему вела от зависимого пакета к зависимости.
    Рёбра, замыкающие цикл, и рёбра к необязательным зависимостям
    рисуются пунктиром с подписью.
    """
    ids = {node: f"n{index}" for index, node in enumerate(graph.nodes)}
    lines = ["graph TD"]
    for node, node_id in ids.items():
        lines.append(f'    {node_id}["{_label(node)}"]')
    cycles = set(graph.cycles)
    for node, children in graph.edges.items():
        for child in children:
            arrow = _arrow(graph, cycles, (node, child))
            source, target = (child, node) if reverse else (node, child)
            lines.append(f"    {ids[source]} {arrow} {ids[target]}")
    lines.append(f"    style {ids[graph.root]} {ROOT_STYLE}")
    return "\n".join(lines)


def _arrow(graph, cycles, edge):
    """Стрелка ребра: цикл, необязательная зависимость или обычная."""
    if edge in cycles:
        return "-.->|цикл|"
    if edge in graph.optional:
        return "-.->|optional|"
    return "-->"


def _label(node):
    """Подпись узла с экранированием кавычек."""
    return str(node).replace('"', "#quot;")


def to_html(diagram, title):
    """HTML-страница, отрисовывающая диаграмму библиотекой mermaid.js."""
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<script src="{MERMAID_JS}"></script>
<style>body {{ font-family: sans-serif; margin: 24px; }}</style>
</head>
<body>
<h1>{html.escape(title)}</h1>
<pre class="mermaid">
{html.escape(diagram)}
</pre>
<script>mermaid.initialize({{ startOnLoad: true, maxEdges: 2000 }});</script>
</body>
</html>
"""


def save_image(diagram, title, path, show=True):
    """Сохранить HTML с изображением графа и открыть его в браузере."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(to_html(diagram, title))
    if show:
        webbrowser.open(f"file://{os.path.abspath(path)}")
