"""Текстовое представление графа зависимостей."""


FORWARD = "->"
BACKWARD = "<-"
OPTIONAL_MARK = " (optional)"


def format_edges(graph, reverse=False):
    """Строки списка смежности графа и найденных циклов.

    При ``reverse`` граф содержит обратные рёбра (зависимые пакеты).
    """
    arrow = BACKWARD if reverse else FORWARD
    title = "Обратные зависимости" if reverse else "Граф зависимостей"
    lines = [f"{title} {graph.root}: пакетов {len(graph.edges)}, "
             f"связей {graph.edge_count()}"]
    for node, children in graph.edges.items():
        names = ", ".join(
            f"{child}{optional_mark(graph, node, child)}"
            for child in children) or "(нет)"
        lines.append(f"  {node} {arrow} {names}")
    if reverse:
        lines.append(format_dependents(graph))
    lines.extend(format_cycles(graph, arrow))
    return lines


def optional_mark(graph, node, child):
    """Пометка ребра к необязательной зависимости."""
    return OPTIONAL_MARK if (node, child) in graph.optional else ""


def format_dependents(graph):
    """Итоговая строка: все пакеты, зависящие от корня."""
    others = [str(node) for node in graph.nodes if node != graph.root]
    names = ", ".join(others) or "(нет)"
    return f"Зависят от {graph.root} ({len(others)}): {names}"


def format_cycles(graph, arrow=FORWARD):
    """Строки с перечнем циклических зависимостей."""
    if not graph.cycles:
        return []
    lines = [f"Циклические зависимости: {len(graph.cycles)}"]
    for node, child in graph.cycles:
        lines.append(f"  {node} {arrow} {child}")
    return lines
