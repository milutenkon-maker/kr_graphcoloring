"""
graph.py
Модуль для представлення графу.
Містить класи Vertex, Edge, Graph.
"""

import re


MAX_VERTICES = 20


class Vertex:
    """
    Клас, що представляє вершину графу.

    Атрибути:
        vertex_id (int): унікальний ідентифікатор вершини
        x (float): координата X на полотні
        y (float): координата Y на полотні
        color (int | None): призначений колір (номер), або None якщо не розфарбована
    """

    def __init__(self, vertex_id: int, x: float = 0.0, y: float = 0.0):
        self.vertex_id = vertex_id
        self.x = x
        self.y = y
        self.color: int | None = None

    def __repr__(self):
        return f"Vertex({self.vertex_id}, color={self.color})"


class Edge:
    """
    Клас, що представляє ребро графу (незважений, неорієнтований).

    Атрибути:
        u (int): ідентифікатор першої вершини
        v (int): ідентифікатор другої вершини
    """

    def __init__(self, u: int, v: int):
        self.u = u
        self.v = v

    def __repr__(self):
        return f"Edge({self.u} -- {self.v})"


class Graph:
    """
    Клас, що представляє граф у вигляді списку суміжності.

    Атрибути:
        vertices (dict[int, Vertex]): словник вершин за id
        edges (list[Edge]): список ребер
        adjacency (dict[int, set[int]]): список суміжності
    """

    def __init__(self):
        self.vertices: dict[int, Vertex] = {}
        self.edges: list[Edge] = []
        self.adjacency: dict[int, set[int]] = {}

    def add_vertex(self, vertex_id: int, x: float = 0.0, y: float = 0.0) -> Vertex:
        """
        Додає вершину до графу.

        Параметри:
            vertex_id (int): ідентифікатор вершини
            x (float): координата X
            y (float): координата Y

        Повертає:
            Vertex: створена або існуюча вершина
        """
        if vertex_id in self.vertices:
            return self.vertices[vertex_id]

        if len(self.vertices) >= MAX_VERTICES:
            raise ValueError(
                f"У графі вже {MAX_VERTICES} вершин. Максимум — {MAX_VERTICES}."
            )

        self.vertices[vertex_id] = Vertex(vertex_id, x, y)
        self.adjacency[vertex_id] = set()
        return self.vertices[vertex_id]

    def add_edge(self, u: int, v: int) -> bool:
        """
        Додає ребро між вершинами u та v.

        Параметри:
            u (int): ідентифікатор першої вершини
            v (int): ідентифікатор другої вершини

        Повертає:
            bool: True якщо ребро додано, False якщо вже існує або петля
        """
        if u == v:
            return False
        # Канонічний порядок для неорієнтованого ребра.
        if u > v:
            u, v = v, u
        if u not in self.vertices or v not in self.vertices:
            return False
        # Перевірка на дублікат
        if v in self.adjacency[u]:
            return False

        self.edges.append(Edge(u, v))
        self.adjacency[u].add(v)
        self.adjacency[v].add(u)
        return True

    def remove_vertex(self, vertex_id: int):
        """
        Видаляє вершину та всі пов'язані ребра.

        Параметри:
            vertex_id (int): ідентифікатор вершини
        """
        if vertex_id not in self.vertices:
            return
        # Видалення ребер
        self.edges = [e for e in self.edges if e.u != vertex_id and e.v != vertex_id]
        # Видалення зі списків суміжності сусідів
        for neighbor in self.adjacency[vertex_id]:
            self.adjacency[neighbor].discard(vertex_id)
        del self.adjacency[vertex_id]
        del self.vertices[vertex_id]

    def remove_edge(self, u: int, v: int):
        """
        Видаляє ребро між вершинами u та v.

        Параметри:
            u (int): ідентифікатор першої вершини
            v (int): ідентифікатор другої вершини
        """
        if u > v:
            u, v = v, u

        self.edges = [
            e for e in self.edges
            if not ({e.u, e.v} == {u, v})
        ]
        if u in self.adjacency:
            self.adjacency[u].discard(v)
        if v in self.adjacency:
            self.adjacency[v].discard(u)

    def get_neighbors(self, vertex_id: int) -> set[int]:
        """
        Повертає множину сусідів вершини.

        Параметри:
            vertex_id (int): ідентифікатор вершини

        Повертає:
            set[int]: множина ідентифікаторів сусідів
        """
        return self.adjacency.get(vertex_id, set())

    def degree(self, vertex_id: int) -> int:
        """
        Повертає степінь вершини.

        Параметри:
            vertex_id (int): ідентифікатор вершини

        Повертає:
            int: кількість сусідів
        """
        return len(self.adjacency.get(vertex_id, set()))

    def reset_colors(self):
        """Скидає розфарбування всіх вершин."""
        for v in self.vertices.values():
            v.color = None

    def is_coloring_valid(self) -> bool:
        """
        Перевіряє чи поточне розфарбування є коректним
        (жодне ребро не з'єднує дві вершини одного кольору).

        Повертає:
            bool: True якщо розфарбування коректне
        """
        for edge in self.edges:
            cu = self.vertices[edge.u].color
            cv = self.vertices[edge.v].color
            if cu is not None and cv is not None and cu == cv:
                return False
        return True

    def clone(self) -> "Graph":
        """
        Повертає копію графу (без координат та кольорів).

        Повертає:
            Graph: новий граф з тими ж вершинами та ребрами
        """
        g = Graph()
        for vid, v in self.vertices.items():
            g.add_vertex(vid, v.x, v.y)
        for e in self.edges:
            g.add_edge(e.u, e.v)
        return g

    def from_edge_string(self, text: str):
        """
        Парсить текст із ребрами та будує граф.
        Підтримувані формати пар: 1-2, 1:2, 1 2, (1,2).
        Вершини автоматично отримують позиції 0,0 (потім розставляються візуалізатором).

        Параметри:
            text (str): рядок з описом ребер

        Повертає:
            list[str]: список помилок (порожній якщо все добре)
        """
        errors = []
        pair_re = re.compile(
            r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)"
            r"|(-?\d+)\s*[-:]\s*(-?\d+)"
            r"|(-?\d+)\s+(-?\d+)"
        )

        matches = list(pair_re.finditer(text))
        if not matches and text.strip():
            return [
                "Не вдалося розпізнати жодного ребра.",
                "Спробуйте один із форматів: 1-2, 1:2, 1 2, (1,2)",
            ]

        for m in matches:
            groups = m.groups()
            if groups[0] is not None:
                u, v = int(groups[0]), int(groups[1])
            elif groups[2] is not None:
                u, v = int(groups[2]), int(groups[3])
            else:
                u, v = int(groups[4]), int(groups[5])

            missing_vertices = [vid for vid in (u, v) if vid not in self.vertices]
            if len(self.vertices) + len(missing_vertices) > MAX_VERTICES:
                errors.append(
                    f"Не можна додати ребро {u}-{v}: у графі вже {MAX_VERTICES} вершин. "
                    f"Максимум — {MAX_VERTICES}."
                )
                continue

            self.add_vertex(u)
            self.add_vertex(v)
            result = self.add_edge(u, v)
            if not result:
                errors.append(f"Ребро {u}-{v} вже існує або є петлею")
        return errors

    def __repr__(self):
        return f"Graph(vertices={list(self.vertices.keys())}, edges={len(self.edges)})"
