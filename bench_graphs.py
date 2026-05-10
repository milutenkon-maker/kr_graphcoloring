from graph import Graph


def build_path5() -> Graph:
    g = Graph()
    for v in range(1, 6):
        g.add_vertex(v)
    for u, v in [(1, 2), (2, 3), (3, 4), (4, 5)]:
        g.add_edge(u, v)
    return g


def build_cycle5() -> Graph:
    g = build_path5()
    g.add_edge(1, 5)
    return g


def build_k4() -> Graph:
    g = Graph()
    for v in range(1, 5):
        g.add_vertex(v)
    for u in range(1, 5):
        for v in range(u + 1, 5):
            g.add_edge(u, v)
    return g


def build_w6() -> Graph:
    g = Graph()
    for v in range(1, 8):
        g.add_vertex(v)
    for i in range(1, 7):
        g.add_edge(i, i % 6 + 1)
        g.add_edge(i, 7)
    return g


def build_petersen() -> Graph:
    g = Graph()
    for v in range(1, 11):
        g.add_vertex(v)
    outer = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]
    inner = [(6, 8), (8, 10), (10, 7), (7, 9), (9, 6)]
    spokes = [(1, 6), (2, 7), (3, 8), (4, 9), (5, 10)]
    for u, v in outer + inner + spokes:
        g.add_edge(u, v)
    return g


def get_benchmark_graph_builders():
    """Returns ordered graph builders for table 4.3."""
    return [
        ("P5", build_path5),
        ("C5", build_cycle5),
        ("K4", build_k4),
        ("W6", build_w6),
        ("Петерсена", build_petersen),
    ]
