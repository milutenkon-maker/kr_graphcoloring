import unittest

from app import build_text_report
from graph import Graph


class TestAppReportExport(unittest.TestCase):
    def test_build_text_report_contains_graph_data(self):
        g = Graph()
        g.add_vertex(2, x=50, y=60)
        g.add_vertex(1, x=10, y=20)
        g.add_edge(1, 2)
        g.vertices[1].color = 0

        report = build_text_report(
            graph=g,
            status_text="Граф: 2 вершини, 1 ребро",
            log_text="Крок 1\nКрок 2",
            stat_text="Кольорів: 1",
        )

        self.assertIn("Звіт розфарбовування графа", report)
        self.assertIn("Вершин: 2", report)
        self.assertIn("Ребер: 1", report)
        self.assertIn("- 1, 0, 10.0, 20.0", report)
        self.assertIn("- 2, None, 50.0, 60.0", report)
        self.assertIn("- 1-2", report)
        self.assertIn("Крок 1", report)
        self.assertIn("Кольорів: 1", report)

    def test_build_text_report_empty_sections(self):
        g = Graph()
        report = build_text_report(graph=g, status_text="", log_text="\n", stat_text="\n")

        self.assertIn("Статус: -", report)
        self.assertIn("- (немає)", report)
        self.assertIn("(порожньо)", report)


if __name__ == "__main__":
    unittest.main()

