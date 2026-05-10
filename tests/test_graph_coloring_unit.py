import unittest

from graph import Graph
from coloring import GreedyColoring, BacktrackingMRV, BacktrackingDegree


class GraphFactory:
    @staticmethod
    def path5() -> Graph:
        g = Graph()
        for v in range(1, 6):
            g.add_vertex(v)
        for u, v in [(1, 2), (2, 3), (3, 4), (4, 5)]:
            g.add_edge(u, v)
        return g

    @staticmethod
    def cycle5() -> Graph:
        g = GraphFactory.path5()
        g.add_edge(1, 5)
        return g

    @staticmethod
    def k4() -> Graph:
        g = Graph()
        for v in range(1, 5):
            g.add_vertex(v)
        for u in range(1, 5):
            for v in range(u + 1, 5):
                g.add_edge(u, v)
        return g

    @staticmethod
    def w6() -> Graph:
        g = Graph()
        for v in range(1, 8):
            g.add_vertex(v)
        for i in range(1, 7):
            g.add_edge(i, i % 6 + 1)
            g.add_edge(i, 7)
        return g

    @staticmethod
    def petersen() -> Graph:
        g = Graph()
        for v in range(1, 11):
            g.add_vertex(v)
        outer = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]
        inner = [(6, 8), (8, 10), (10, 7), (7, 9), (9, 6)]
        spokes = [(1, 6), (2, 7), (3, 8), (4, 9), (5, 10)]
        for u, v in outer + inner + spokes:
            g.add_edge(u, v)
        return g


class TestColoringPlanTable(unittest.TestCase):
    """15 кейсів за планом: 5 графів x 3 алгоритми."""

    def _run_case(self, graph_factory, algorithm_cls, expected_colors):
        graph = graph_factory()
        algorithm = algorithm_cls(graph)

        self.assertTrue(algorithm.run())
        self.assertTrue(graph.is_coloring_valid())
        self.assertEqual(algorithm.num_colors, expected_colors)

    # 1-3: P5
    def test_01_p5_greedy(self):
        self._run_case(GraphFactory.path5, GreedyColoring, 2)

    def test_02_p5_backtracking_mrv(self):
        self._run_case(GraphFactory.path5, BacktrackingMRV, 2)

    def test_03_p5_backtracking_degree(self):
        self._run_case(GraphFactory.path5, BacktrackingDegree, 2)

    # 4-6: C5
    def test_04_c5_greedy(self):
        self._run_case(GraphFactory.cycle5, GreedyColoring, 3)

    def test_05_c5_backtracking_mrv(self):
        self._run_case(GraphFactory.cycle5, BacktrackingMRV, 3)

    def test_06_c5_backtracking_degree(self):
        self._run_case(GraphFactory.cycle5, BacktrackingDegree, 3)

    # 7-9: K4
    def test_07_k4_greedy(self):
        self._run_case(GraphFactory.k4, GreedyColoring, 4)

    def test_08_k4_backtracking_mrv(self):
        self._run_case(GraphFactory.k4, BacktrackingMRV, 4)

    def test_09_k4_backtracking_degree(self):
        self._run_case(GraphFactory.k4, BacktrackingDegree, 4)

    # 10-12: W6
    def test_10_w6_greedy(self):
        self._run_case(GraphFactory.w6, GreedyColoring, 3)

    def test_11_w6_backtracking_mrv(self):
        self._run_case(GraphFactory.w6, BacktrackingMRV, 3)

    def test_12_w6_backtracking_degree(self):
        self._run_case(GraphFactory.w6, BacktrackingDegree, 3)

    # 13-15: Petersen
    def test_13_petersen_greedy(self):
        self._run_case(GraphFactory.petersen, GreedyColoring, 3)

    def test_14_petersen_backtracking_mrv(self):
        self._run_case(GraphFactory.petersen, BacktrackingMRV, 3)

    def test_15_petersen_backtracking_degree(self):
        self._run_case(GraphFactory.petersen, BacktrackingDegree, 3)


if __name__ == "__main__":
    unittest.main()
