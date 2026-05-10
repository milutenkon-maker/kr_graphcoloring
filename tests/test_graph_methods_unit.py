import unittest

from graph import Graph


class TestGraphMethodsTable42(unittest.TestCase):

    def test_01_add_vertex(self):
        g = Graph()

        v = g.add_vertex(1, x=100, y=200)

        self.assertEqual(v.vertex_id, 1)
        self.assertEqual(v.x, 100)
        self.assertEqual(v.y, 200)
        self.assertIn(1, g.vertices)
        self.assertEqual(g.degree(1), 0)

    def test_02_add_edge_success(self):
        g = Graph()
        g.add_vertex(1)
        g.add_vertex(2)

        result = g.add_edge(1, 2)

        self.assertTrue(result)
        self.assertEqual(len(g.edges), 1)
        self.assertIn(2, g.get_neighbors(1))
        self.assertIn(1, g.get_neighbors(2))

    def test_03_add_edge_loop_rejected(self):
        g = Graph()
        g.add_vertex(1)

        result = g.add_edge(1, 1)

        self.assertFalse(result)
        self.assertEqual(len(g.edges), 0)

    def test_04_add_edge_duplicate_rejected(self):
        g = Graph()
        g.add_vertex(1)
        g.add_vertex(2)
        g.add_edge(1, 2)

        result = g.add_edge(1, 2)

        self.assertFalse(result)
        self.assertEqual(len(g.edges), 1)

    def test_05_remove_vertex_with_edges(self):
        g = Graph()
        for vid in [1, 2, 3]:
            g.add_vertex(vid)
        g.add_edge(1, 2)
        g.add_edge(1, 3)

        g.remove_vertex(1)

        self.assertNotIn(1, g.vertices)
        self.assertNotIn(1, g.adjacency)
        self.assertEqual(len(g.edges), 0)
        self.assertNotIn(1, g.get_neighbors(2))
        self.assertNotIn(1, g.get_neighbors(3))

    def test_06_is_coloring_valid_true(self):
        g = Graph()
        for vid in [1, 2, 3, 4]:
            g.add_vertex(vid)
        for u in [1, 2, 3, 4]:
            for v in range(u + 1, 5):
                g.add_edge(u, v)

        for vid, color in {1: 0, 2: 1, 3: 2, 4: 3}.items():
            g.vertices[vid].color = color

        self.assertTrue(g.is_coloring_valid())

    def test_07_is_coloring_valid_false_same_neighbor_colors(self):
        g = Graph()
        g.add_vertex(1)
        g.add_vertex(2)
        g.add_edge(1, 2)

        g.vertices[1].color = 0
        g.vertices[2].color = 0

        self.assertFalse(g.is_coloring_valid())

    def test_08_from_edge_string_valid_input(self):
        g = Graph()

        errors = g.from_edge_string("1-2, (1,3), 2 3, 2:4")

        self.assertEqual(errors, [])
        self.assertEqual(len(g.vertices), 4)
        self.assertEqual(len(g.edges), 4)

    def test_09_add_vertex_limit_is_enforced(self):
        g = Graph()
        for vid in range(1, 21):
            g.add_vertex(vid)

        with self.assertRaises(ValueError):
            g.add_vertex(21)

        self.assertEqual(len(g.vertices), 20)

    def test_10_from_edge_string_limit_is_enforced(self):
        g = Graph()
        for vid in range(1, 21):
            g.add_vertex(vid)

        errors = g.from_edge_string("20-21, 21-22")

        self.assertEqual(len(g.vertices), 20)
        self.assertTrue(any("Максимум" in err for err in errors))
        self.assertEqual(len(g.edges), 0)


if __name__ == "__main__":
    unittest.main()
