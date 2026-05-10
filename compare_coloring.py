import argparse
import csv
from typing import Any

from bench_graphs import get_benchmark_graph_builders
from coloring import GreedyColoring, BacktrackingMRV, BacktrackingDegree


HEADERS = ["Граф", "Алгоритм", "Коректно", "Кольорів", "Вузлів дерева", "Кроків", "Час, мс"]
LEGACY_HEADERS = ["Граф", "Алгоритм", "Коректно", "Кольорів", "Ітерацій", "Кроків", "Час, мс"]


def _format_ms(ms: float) -> str:
    return "< 1" if ms < 1 else f"{ms:.3f}"


def collect_rows() -> list[dict[str, Any]]:
    rows = []
    algorithms = [
        ("GreedyColoring", GreedyColoring),
        ("BacktrackingMRV", BacktrackingMRV),
        ("BacktrackingDegree", BacktrackingDegree),
    ]

    for graph_name, graph_builder in get_benchmark_graph_builders():
        for algorithm_name, algorithm_cls in algorithms:
            graph = graph_builder()
            algorithm = algorithm_cls(graph)
            result = algorithm.run()
            stats = algorithm.get_statistics()

            rows.append(
                {
                    "Граф": graph_name,
                    "Алгоритм": algorithm_name,
                    "Коректно": bool(result and graph.is_coloring_valid()),
                    "Кольорів": stats["num_colors"],
                    "Вузлів дерева": stats["search_nodes"],
                    "Кроків": stats["steps"],
                    "Час, мс": _format_ms(float(stats["elapsed_ms"])),
                }
            )

    return rows


def print_markdown_table(rows: list[dict[str, Any]]) -> None:
    print("| " + " | ".join(HEADERS) + " |")
    print("|" + "|".join(["---"] * len(HEADERS)) + "|")
    for row in rows:
        print("| " + " | ".join(str(row[h]) for h in HEADERS) + " |")


def export_csv(rows: list[dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(rows)


def export_txt(rows: list[dict[str, Any]], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write("\t".join(HEADERS) + "\n")
        for row in rows:
            f.write("\t".join(str(row[h]) for h in HEADERS) + "\n")


def _parse_txt_value(header: str, value: str) -> Any:
    if header == "Коректно":
        return value.strip().lower() in {"true", "1", "yes", "так"}
    if header in {"Кольорів", "Вузлів дерева", "Кроків"}:
        return int(value)
    return value


def _normalize_txt_headers(file_headers: list[str]) -> list[str]:
    if file_headers == HEADERS:
        return HEADERS
    if file_headers == LEGACY_HEADERS:
        return HEADERS
    return file_headers


def load_txt(path: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f if line.strip()]

    if not lines:
        return rows

    file_headers = lines[0].split("\t")
    normalized_headers = _normalize_txt_headers(file_headers)
    if normalized_headers != HEADERS:
        raise ValueError("Невірний формат TXT: заголовок не відповідає очікуваному")

    for line in lines[1:]:
        parts = line.split("\t")
        if len(parts) != len(HEADERS):
            raise ValueError("Невірний формат TXT: некоректна кількість колонок")
        rows.append({header: _parse_txt_value(header, value) for header, value in zip(normalized_headers, parts)})

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Порівняльний аналіз алгоритмів розфарбовування")
    parser.add_argument(
        "--csv",
        type=str,
        default=None,
        help="Шлях до CSV-файлу для експорту (наприклад, table_4_3.csv)",
    )
    parser.add_argument(
        "--txt-save",
        type=str,
        default=None,
        help="Шлях до TXT-файлу для експорту таблиці (tab-separated)",
    )
    parser.add_argument(
        "--txt-load",
        type=str,
        default=None,
        help="Шлях до TXT-файлу для завантаження таблиці без повторного обчислення",
    )
    args = parser.parse_args()

    rows = load_txt(args.txt_load) if args.txt_load else collect_rows()
    print_markdown_table(rows)

    if args.csv:
        export_csv(rows, args.csv)
        print(f"\nCSV збережено: {args.csv}")
    if args.txt_save:
        export_txt(rows, args.txt_save)
        print(f"TXT збережено: {args.txt_save}")


if __name__ == "__main__":
    main()
