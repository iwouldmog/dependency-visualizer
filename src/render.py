"""Текстовое представление графа зависимостей."""


def format_edges(graph, title="Граф зависимостей"):
    """Строки списка смежности графа и найденных циклов."""
    lines = [f"{title} {graph.root}: пакетов {len(graph.edges)}, "
             f"связей {graph.edge_count()}"]
    for node, children in graph.edges.items():
        names = ", ".join(map(str, children)) or "(нет)"
        lines.append(f"  {node} -> {names}")
    lines.extend(format_cycles(graph))
    return lines


def format_cycles(graph):
    """Строки с перечнем циклических зависимостей."""
    if not graph.cycles:
        return []
    lines = [f"Циклические зависимости: {len(graph.cycles)}"]
    for node, child in graph.cycles:
        lines.append(f"  {node} -> {child}")
    return lines
