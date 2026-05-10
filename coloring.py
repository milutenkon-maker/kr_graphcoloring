"""
coloring.py
Модуль алгоритмів розфарбовування графів.

Класи:
    GraphColoring        — абстрактний базовий клас
    GreedyColoring       — жадібний метод
    BacktrackingMRV      — пошук з поверненням (MRV евристика)
    BacktrackingDegree   — пошук з поверненням (степенева евристика)
"""

from abc import ABC, abstractmethod
from graph import Graph


class GraphColoring(ABC):
    """
    Абстрактний базовий клас для алгоритмів розфарбовування графів.

    Атрибути:
        graph (Graph): граф для розфарбовування
        steps (list[dict]): журнал кроків алгоритму для покрокової анімації
        num_colors (int): кількість використаних кольорів після виконання
        iterations (int): лічильник ітерацій алгоритму
    """

    def __init__(self, graph: Graph):
        self.graph = graph
        self.steps: list[dict] = []  # кожен крок: {'vertex': id, 'color': int, 'action': str}
        self.num_colors: int = 0
        self.iterations: int = 0
        self.search_nodes: int = 0
        self.elapsed_ms: float = 0.0

    @abstractmethod
    def run(self) -> bool:
        """
        Запускає алгоритм розфарбовування.

        Повертає:
            bool: True якщо розфарбування знайдено
        """
        pass

    def _used_colors_by_neighbors(self, vertex_id: int) -> set[int]:
        """
        Повертає множину кольорів, вже призначених сусідам вершини.

        Параметри:
            vertex_id (int): ідентифікатор вершини

        Повертає:
            set[int]: множина зайнятих кольорів
        """
        used = set()
        for nb in self.graph.get_neighbors(vertex_id):
            c = self.graph.vertices[nb].color
            if c is not None:
                used.add(c)
        return used

    def get_statistics(self) -> dict:
        """
        Повертає статистику виконання алгоритму.

        Повертає:
            dict: словник зі статистикою
        """
        return {
            "algorithm": self.__class__.__name__,
            "num_colors": self.num_colors,
            "iterations": self.iterations,
            "search_nodes": self.search_nodes,
            "elapsed_ms": round(self.elapsed_ms, 4),
            "steps": len(self.steps),
        }


class GreedyColoring(GraphColoring):
    """
    Жадібний алгоритм розфарбовування графів.

    Обходить вершини у порядку спадання степеня.
    Кожній вершині призначає найменший доступний колір,
    що не використовується жодним сусідом.
    """

    def run(self) -> bool:
        """
        Виконує жадібне розфарбовування.

        Повертає:
            bool: завжди True (жадібний алгоритм завжди знаходить рішення)
        """
        import time
        self.graph.reset_colors()
        self.steps = []
        self.iterations = 0
        start = time.perf_counter()

        # Сортуємо за спаданням степеня
        order = sorted(self.graph.vertices.keys(),
                       key=lambda v: self.graph.degree(v), reverse=True)

        self.steps.append({
            "action": "start",
            "message": f"Починаємо жадібне розфарбовування. Порядок вершин: {order}",
            "coloring": {}
        })

        for vertex_id in order:
            self.iterations += 1
            used = self._used_colors_by_neighbors(vertex_id)

            # Знаходимо найменший доступний колір (починаємо з 0)
            color = 0
            while color in used:
                color += 1

            self.graph.vertices[vertex_id].color = color

            self.steps.append({
                "action": "assign",
                "vertex": vertex_id,
                "color": color,
                "used_by_neighbors": sorted(used),
                "message": (
                    f"Вершина {vertex_id}: сусіди використовують кольори {sorted(used)}, "
                    f"призначаємо колір {color}"
                ),
                "coloring": {v: self.graph.vertices[v].color
                             for v in self.graph.vertices}
            })

        self.num_colors = len(set(
            v.color for v in self.graph.vertices.values() if v.color is not None
        ))
        self.elapsed_ms = (time.perf_counter() - start) * 1000

        self.steps.append({
            "action": "done",
            "message": f"Готово! Використано {self.num_colors} кольорів.",
            "coloring": {v: self.graph.vertices[v].color
                         for v in self.graph.vertices}
        })
        return True


class _BacktrackingBase(GraphColoring):
    """
    Внутрішній базовий клас для обох варіантів пошуку з поверненням.
    Реалізує рекурсивний backtracking; підкласи визначають порядок вершин.
    """

    def _order_vertices(self) -> list[int]:
        """
        Повертає впорядкований список вершин для обходу.
        Перевизначається у підкласах.
        """
        return list(self.graph.vertices.keys())

    def run(self) -> bool:
        """
        Виконує пошук з поверненням.

        Повертає:
            bool: True якщо розфарбування знайдено
        """
        import time
        self.graph.reset_colors()
        self.steps = []
        self.iterations = 0
        self.search_nodes = 0
        self._order = self._order_vertices()
        start = time.perf_counter()

        self.steps.append({
            "action": "start",
            "message": f"Починаємо пошук з поверненням. Порядок вершин: {self._order}",
            "coloring": {}
        })

        result = self._backtrack(0)
        self.elapsed_ms = (time.perf_counter() - start) * 1000

        if result:
            self.num_colors = len(set(
                v.color for v in self.graph.vertices.values() if v.color is not None
            ))
            self.steps.append({
                "action": "done",
                "message": f"Готово! Використано {self.num_colors} кольорів.",
                "coloring": {v: self.graph.vertices[v].color
                             for v in self.graph.vertices}
            })
        else:
            self.steps.append({
                "action": "fail",
                "message": "Розфарбування не знайдено.",
                "coloring": {}
            })
        return result

    def _backtrack(self, index: int) -> bool:
        """
        Рекурсивна функція пошуку з поверненням.

        Параметри:
            index (int): індекс поточної вершини у впорядкованому списку

        Повертає:
            bool: True якщо розфарбування знайдено для всіх вершин від index
        """
        self.search_nodes += 1
        if index == len(self._order):
            return True

        vertex_id = self._order[index]
        used = self._used_colors_by_neighbors(vertex_id)
        max_color = len(self.graph.vertices)  # верхня межа кольорів

        for color in range(max_color):
            self.iterations += 1
            if color not in used:
                # Призначаємо колір
                self.graph.vertices[vertex_id].color = color
                self.steps.append({
                    "action": "assign",
                    "vertex": vertex_id,
                    "color": color,
                    "message": (
                        f"Вершина {vertex_id}: спробуємо колір {color} "
                        f"(зайняті: {sorted(used)})"
                    ),
                    "coloring": {v: self.graph.vertices[v].color
                                 for v in self.graph.vertices}
                })

                if self._backtrack(index + 1):
                    return True

                # Повернення — скидаємо колір
                self.graph.vertices[vertex_id].color = None
                self.steps.append({
                    "action": "backtrack",
                    "vertex": vertex_id,
                    "message": f"Повернення: скидаємо колір вершини {vertex_id}",
                    "coloring": {v: self.graph.vertices[v].color
                                 for v in self.graph.vertices}
                })

        return False


class BacktrackingMRV(_BacktrackingBase):
    """
    Пошук з поверненням з евристикою MRV
    (Minimum Remaining Values — мінімум залишкових значень).

    На кожному кроці обирає вершину з найменшою кількістю
    доступних кольорів (найбільш обмежена вершина).
    Динамічно перебудовує порядок після кожного призначення.
    """

    def _order_vertices(self) -> list[int]:
        """
        Статичний початковий порядок: за кількістю сусідів (спадання).
        Динамічна MRV-логіка реалізована в _backtrack_mrv.
        """
        return sorted(self.graph.vertices.keys(),
                      key=lambda v: self.graph.degree(v), reverse=True)

    def run(self) -> bool:
        import time
        self.graph.reset_colors()
        self.steps = []
        self.iterations = 0
        self.search_nodes = 0
        start = time.perf_counter()

        uncolored = set(self.graph.vertices.keys())

        self.steps.append({
            "action": "start",
            "message": "Починаємо backtracking з MRV евристикою.",
            "coloring": {}
        })

        result = self._backtrack_mrv(uncolored)
        self.elapsed_ms = (time.perf_counter() - start) * 1000

        if result:
            self.num_colors = len(set(
                v.color for v in self.graph.vertices.values() if v.color is not None
            ))
            self.steps.append({
                "action": "done",
                "message": f"Готово! Використано {self.num_colors} кольорів.",
                "coloring": {v: self.graph.vertices[v].color
                             for v in self.graph.vertices}
            })
        else:
            self.steps.append({
                "action": "fail",
                "message": "Розфарбування не знайдено.",
                "coloring": {}
            })
        return result

    def _remaining_values(self, vertex_id: int) -> int:
        """
        Повертає кількість доступних кольорів для вершини.

        Параметри:
            vertex_id (int): ідентифікатор вершини

        Повертає:
            int: кількість доступних кольорів
        """
        used = self._used_colors_by_neighbors(vertex_id)
        # Максимально можливих кольорів = кількість вершин
        return len(self.graph.vertices) - len(used)

    def _backtrack_mrv(self, uncolored: set) -> bool:
        """
        Рекурсивний backtracking з динамічним вибором вершини (MRV).

        Параметри:
            uncolored (set): множина ще не розфарбованих вершин

        Повертає:
            bool: True якщо розфарбування знайдено
        """
        self.search_nodes += 1
        if not uncolored:
            return True

        # MRV: обираємо вершину з мінімальною кількістю доступних кольорів
        vertex_id = min(uncolored, key=self._remaining_values)
        used = self._used_colors_by_neighbors(vertex_id)

        for color in range(len(self.graph.vertices)):
            self.iterations += 1
            if color not in used:
                self.graph.vertices[vertex_id].color = color
                self.steps.append({
                    "action": "assign",
                    "vertex": vertex_id,
                    "color": color,
                    "message": (
                        f"MRV: вершина {vertex_id} (найбільш обмежена), "
                        f"колір {color} (зайняті: {sorted(used)})"
                    ),
                    "coloring": {v: self.graph.vertices[v].color
                                 for v in self.graph.vertices}
                })

                uncolored.remove(vertex_id)
                if self._backtrack_mrv(uncolored):
                    return True
                uncolored.add(vertex_id)

                self.graph.vertices[vertex_id].color = None
                self.steps.append({
                    "action": "backtrack",
                    "vertex": vertex_id,
                    "message": f"MRV повернення: скидаємо колір вершини {vertex_id}",
                    "coloring": {v: self.graph.vertices[v].color
                                 for v in self.graph.vertices}
                })

        return False


class BacktrackingDegree(_BacktrackingBase):
    """
    Пошук з поверненням зі степеневою евристикою (Degree Heuristic).

    Обирає вершину з найбільшим степенем серед не розфарбованих
    (найбільше зв'язків з іншими не розфарбованими вершинами).
    Допомагає раніше виявляти конфлікти.
    """

    def run(self) -> bool:
        import time
        self.graph.reset_colors()
        self.steps = []
        self.iterations = 0
        self.search_nodes = 0
        start = time.perf_counter()

        uncolored = set(self.graph.vertices.keys())

        self.steps.append({
            "action": "start",
            "message": "Починаємо backtracking зі степеневою евристикою.",
            "coloring": {}
        })

        result = self._backtrack_degree(uncolored)
        self.elapsed_ms = (time.perf_counter() - start) * 1000

        if result:
            self.num_colors = len(set(
                v.color for v in self.graph.vertices.values() if v.color is not None
            ))
            self.steps.append({
                "action": "done",
                "message": f"Готово! Використано {self.num_colors} кольорів.",
                "coloring": {v: self.graph.vertices[v].color
                             for v in self.graph.vertices}
            })
        else:
            self.steps.append({
                "action": "fail",
                "message": "Розфарбування не знайдено.",
                "coloring": {}
            })
        return result

    def _uncolored_degree(self, vertex_id: int, uncolored: set) -> int:
        """
        Повертає кількість не розфарбованих сусідів вершини.

        Параметри:
            vertex_id (int): ідентифікатор вершини
            uncolored (set): множина не розфарбованих вершин

        Повертає:
            int: кількість не розфарбованих сусідів
        """
        return len(self.graph.get_neighbors(vertex_id) & uncolored)

    def _backtrack_degree(self, uncolored: set) -> bool:
        """
        Рекурсивний backtracking з динамічним вибором вершини (степенева евристика).

        Параметри:
            uncolored (set): множина ще не розфарбованих вершин

        Повертає:
            bool: True якщо розфарбування знайдено
        """
        self.search_nodes += 1
        if not uncolored:
            return True

        # Степенева евристика: вершина з найбільшим числом не розфарбованих сусідів
        vertex_id = max(uncolored,
                        key=lambda v: self._uncolored_degree(v, uncolored))
        used = self._used_colors_by_neighbors(vertex_id)

        for color in range(len(self.graph.vertices)):
            self.iterations += 1
            if color not in used:
                self.graph.vertices[vertex_id].color = color
                deg = self._uncolored_degree(vertex_id, uncolored)
                self.steps.append({
                    "action": "assign",
                    "vertex": vertex_id,
                    "color": color,
                    "message": (
                        f"Степ. евристика: вершина {vertex_id} "
                        f"(нерозф. сусідів: {deg}), "
                        f"колір {color} (зайняті: {sorted(used)})"
                    ),
                    "coloring": {v: self.graph.vertices[v].color
                                 for v in self.graph.vertices}
                })

                uncolored.remove(vertex_id)
                if self._backtrack_degree(uncolored):
                    return True
                uncolored.add(vertex_id)

                self.graph.vertices[vertex_id].color = None
                self.steps.append({
                    "action": "backtrack",
                    "vertex": vertex_id,
                    "message": f"Степ. повернення: скидаємо колір вершини {vertex_id}",
                    "coloring": {v: self.graph.vertices[v].color
                                 for v in self.graph.vertices}
                })

        return False
