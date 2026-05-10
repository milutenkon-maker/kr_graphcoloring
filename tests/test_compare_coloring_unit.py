import tempfile
import unittest
from pathlib import Path

from compare_coloring import export_txt, load_txt


class TestCompareColoringTxtIO(unittest.TestCase):
    def test_export_and_load_txt_roundtrip(self):
        rows = [
            {
                "Граф": "P5",
                "Алгоритм": "GreedyColoring",
                "Коректно": True,
                "Кольорів": 2,
                "Вузлів дерева": 0,
                "Кроків": 7,
                "Час, мс": "< 1",
            },
            {
                "Граф": "C5",
                "Алгоритм": "BacktrackingMRV",
                "Коректно": True,
                "Кольорів": 3,
                "Вузлів дерева": 9,
                "Кроків": 7,
                "Час, мс": "1.234",
            },
        ]

        with tempfile.TemporaryDirectory() as tmp_dir:
            txt_path = Path(tmp_dir) / "table.txt"
            export_txt(rows, str(txt_path))
            loaded_rows = load_txt(str(txt_path))

        self.assertEqual(loaded_rows, rows)

    def test_load_txt_invalid_header_raises(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            txt_path = Path(tmp_dir) / "broken.txt"
            txt_path.write_text("A\tB\n1\t2\n", encoding="utf-8")

            with self.assertRaises(ValueError):
                load_txt(str(txt_path))


if __name__ == "__main__":
    unittest.main()

