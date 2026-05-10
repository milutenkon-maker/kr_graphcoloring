"""
app.py
Головний модуль застосунку «Розфарбовування графів».

Клас App — головне вікно Tkinter з меню, панелями керування,
полотном для графа та панеллю статистики.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from graph import Graph
from coloring import GreedyColoring, BacktrackingMRV, BacktrackingDegree
from visualizer import GraphVisualizer

ANIMATION_DELAY_DEFAULT = 600  # мс між кроками анімації


def build_text_report(graph: Graph, status_text: str, log_text: str, stat_text: str) -> str:
    """Формує текстовий звіт про поточний стан графа та результати запусків."""
    vertices = sorted(graph.vertices.values(), key=lambda v: v.vertex_id)
    edges = sorted((min(e.u, e.v), max(e.u, e.v)) for e in graph.edges)

    lines = [
        "Звіт розфарбовування графа",
        "=" * 32,
        "",
        f"Статус: {status_text or '-'}",
        f"Вершин: {len(vertices)}",
        f"Ребер: {len(edges)}",
        "",
        "Вершини (id, колір, x, y):",
    ]

    if vertices:
        for v in vertices:
            lines.append(f"- {v.vertex_id}, {v.color}, {v.x:.1f}, {v.y:.1f}")
    else:
        lines.append("- (немає)")

    lines.append("")
    lines.append("Ребра (u-v):")
    if edges:
        for u, v in edges:
            lines.append(f"- {u}-{v}")
    else:
        lines.append("- (немає)")

    lines.extend([
        "",
        "Журнал кроків:",
        log_text.strip() or "(порожньо)",
        "",
        "Статистика:",
        stat_text.strip() or "(порожньо)",
        "",
    ])

    return "\n".join(lines)


class App(tk.Tk):
    """
    Головне вікно застосунку.

    Відповідає за:
      - меню (Файл, Граф, Алгоритм, Довідка)
      - ліву панель керування
      - центральне полотно (GraphVisualizer)
      - нижню панель: журнал кроків + статистика
    """

    def __init__(self):
        super().__init__()
        self.title("Розфарбовування графів")
        self.geometry("1200x750")
        self.minsize(900, 600)
        self.configure(bg="#1E2A38")

        self.graph = Graph()
        self._algorithm = None  # поточний алгоритм після run()
        self._steps = []  # кроки поточного алгоритму
        self._step_index = 0
        self._playing = False
        self._anim_delay = ANIMATION_DELAY_DEFAULT
        self._anim_after_id = None

        self._build_menu()
        self._build_ui()

        self.visualizer = GraphVisualizer(self.canvas, self.graph)
        self.visualizer.on_vertex_added = self._on_graph_changed
        self.visualizer.on_edge_added = self._on_graph_changed
        self.visualizer.on_vertex_removed = self._on_graph_changed
        self.visualizer.on_edge_removed = self._on_graph_changed

        self._set_mode("add_vertex")

    def _build_menu(self):
        menubar = tk.Menu(self, bg="#2C3E50", fg="white",
                          activebackground="#3498DB", activeforeground="white")

        # --- Файл ---
        file_menu = tk.Menu(menubar, tearoff=0, bg="#2C3E50", fg="white",
                            activebackground="#3498DB", activeforeground="white")
        file_menu.add_command(label="Новий граф", command=self._new_graph,
                              accelerator="Ctrl+N")
        file_menu.add_command(label="Зберегти звіт у TXT…", command=self._save_report_txt)
        file_menu.add_separator()
        file_menu.add_command(label="Вийти", command=self.destroy)
        menubar.add_cascade(label="Файл", menu=file_menu)
        self.bind("<Control-n>", lambda e: self._new_graph())

        # --- Граф ---
        graph_menu = tk.Menu(menubar, tearoff=0, bg="#2C3E50", fg="white",
                             activebackground="#3498DB", activeforeground="white")
        graph_menu.add_command(label="Ввести ребра текстом…",
                               command=self._input_edges_text)
        graph_menu.add_command(label="Розставити по колу",
                               command=self._arrange_circle)
        graph_menu.add_separator()
        graph_menu.add_command(label="Приклад: K4",
                               command=lambda: self._load_example("K4"))
        graph_menu.add_command(label="Приклад: Петерсена",
                               command=lambda: self._load_example("Petersen"))
        graph_menu.add_command(label="Приклад: Колесо W6",
                               command=lambda: self._load_example("W6"))
        # Вкладку "Граф" тимчасово прибрано з меню.

        # --- Алгоритм ---
        alg_menu = tk.Menu(menubar, tearoff=0, bg="#2C3E50", fg="white",
                           activebackground="#3498DB", activeforeground="white")
        alg_menu.add_command(label="Запустити обраний",
                             command=self._run_algorithm, accelerator="F5")
        alg_menu.add_command(label="Порівняти всі три",
                             command=self._compare_all)
        menubar.add_cascade(label="Алгоритм", menu=alg_menu)
        self.bind("<F5>", lambda e: self._run_algorithm())

        # --- Довідка ---
        help_menu = tk.Menu(menubar, tearoff=0, bg="#2C3E50", fg="white",
                            activebackground="#3498DB", activeforeground="white")
        help_menu.add_command(label="Про програму", command=self._show_about)
        menubar.add_cascade(label="Довідка", menu=help_menu)

        self.config(menu=menubar)

    def _build_ui(self):
        # Головний контейнер
        main = tk.Frame(self, bg="#1E2A38")
        main.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # Ліва панель
        left = tk.Frame(main, bg="#243447", width=220, relief="flat")
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
        left.pack_propagate(False)
        self._build_left_panel(left)

        # Права частина (canvas + нижня панель)
        right = tk.Frame(main, bg="#1E2A38")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Canvas
        canvas_frame = tk.Frame(right, bg="#0F1923", relief="flat", bd=1)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg="#0F1923",
                                highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Нижня панель
        bottom = tk.Frame(right, bg="#1E2A38", height=180)
        bottom.pack(fill=tk.X, pady=(6, 0))
        bottom.pack_propagate(False)
        self._build_bottom_panel(bottom)

    def _build_left_panel(self, parent):
        s = {"bg": "#243447", "fg": "#ECF0F1", "font": ("Helvetica", 10)}
        sh = {"bg": "#243447", "fg": "#3498DB",
              "font": ("Helvetica", 10, "bold")}

        tk.Label(parent, text="ІНСТРУМЕНТИ", **sh).pack(pady=(14, 4))

        # Режими
        self._mode_var = tk.StringVar(value="add_vertex")
        modes = [
            ("Додати вершину", "add_vertex"),
            ("Додати ребро", "add_edge"),
            ("Перемістити", "select"),
            ("Видалити", "delete"),
        ]
        for label, mode in modes:
            rb = tk.Radiobutton(
                parent, text=label, variable=self._mode_var, value=mode,
                command=lambda m=mode: self._set_mode(m),
                bg="#243447", fg="#ECF0F1", selectcolor="#2C3E50",
                activebackground="#2C3E50", activeforeground="#3498DB",
                font=("Helvetica", 10), anchor="w"
            )
            rb.pack(fill=tk.X, padx=12, pady=2)

        ttk.Separator(parent, orient="horizontal").pack(fill=tk.X, pady=10)

        # Алгоритм
        tk.Label(parent, text="АЛГОРИТМ", **sh).pack(pady=(0, 4))
        self._alg_var = tk.StringVar(value="greedy")
        algs = [
            ("Жадібний", "greedy"),
            ("Backtracking MRV", "mrv"),
            ("Backtracking Степ.", "degree"),
        ]
        for label, alg in algs:
            rb = tk.Radiobutton(
                parent, text=label, variable=self._alg_var, value=alg,
                bg="#243447", fg="#ECF0F1", selectcolor="#2C3E50",
                activebackground="#2C3E50", activeforeground="#3498DB",
                font=("Helvetica", 10), anchor="w"
            )
            rb.pack(fill=tk.X, padx=12, pady=2)

        ttk.Separator(parent, orient="horizontal").pack(fill=tk.X, pady=10)

        # Швидкість анімації
        tk.Label(parent, text="ШВИДКІСТЬ АНІМАЦІЇ", **sh).pack(pady=(0, 2))
        self._speed_var = tk.IntVar(value=ANIMATION_DELAY_DEFAULT)
        speed_scale = tk.Scale(
            parent, from_=100, to=2000, orient=tk.HORIZONTAL,
            variable=self._speed_var, resolution=100,
            bg="#243447", fg="#ECF0F1", troughcolor="#2C3E50",
            highlightthickness=0, font=("Helvetica", 9),
            label="мс/крок"
        )
        speed_scale.pack(fill=tk.X, padx=12)

        ttk.Separator(parent, orient="horizontal").pack(fill=tk.X, pady=10)

        # Кнопки керування алгоритмом
        btn_cfg = {"bg": "#2C3E50", "fg": "#ECF0F1",
                   "activebackground": "#3498DB", "activeforeground": "white",
                   "relief": "flat", "font": ("Helvetica", 10, "bold"),
                   "cursor": "hand2", "pady": 6}

        tk.Button(parent, text="▶  Запустити (F5)",
                  command=self._run_algorithm, **btn_cfg).pack(
            fill=tk.X, padx=12, pady=3)
        tk.Button(parent, text="⏭  Порівняти всі",
                  command=self._compare_all, **btn_cfg).pack(
            fill=tk.X, padx=12, pady=3)
        tk.Button(parent, text="💾  Зберегти у TXT",
                  command=self._save_report_txt, **btn_cfg).pack(
            fill=tk.X, padx=12, pady=3)

        ttk.Separator(parent, orient="horizontal").pack(fill=tk.X, pady=8)

        # Крок вперед / назад
        nav_frame = tk.Frame(parent, bg="#243447")
        nav_frame.pack(fill=tk.X, padx=12)
        tk.Button(nav_frame, text="◀", command=self._step_back,
                  **btn_cfg, width=4).pack(side=tk.LEFT, expand=True)
        tk.Button(nav_frame, text="▶", command=self._step_forward,
                  **btn_cfg, width=4).pack(side=tk.LEFT, expand=True)

        tk.Button(parent, text="⏸  Пауза / Продовжити",
                  command=self._toggle_play, **btn_cfg).pack(
            fill=tk.X, padx=12, pady=3)
        tk.Button(parent, text="↺  Скинути",
                  command=self._reset_coloring, **btn_cfg).pack(
            fill=tk.X, padx=12, pady=3)

        ttk.Separator(parent, orient="horizontal").pack(fill=tk.X, pady=8)

        # Статус
        self._status_var = tk.StringVar(value="Готово")
        tk.Label(parent, textvariable=self._status_var,
                 bg="#243447", fg="#95A5A6",
                 font=("Helvetica", 9), wraplength=190,
                 justify="left").pack(padx=12, pady=4)

    def _build_bottom_panel(self, parent):
        # Дві колонки: журнал кроків | статистика порівняння
        parent.columnconfigure(0, weight=2)
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(0, weight=1)

        # Журнал кроків
        log_frame = tk.LabelFrame(parent, text=" Журнал кроків ",
                                  bg="#1E2A38", fg="#3498DB",
                                  font=("Helvetica", 9, "bold"))
        log_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        self._log_text = tk.Text(log_frame, height=8, wrap=tk.WORD,
                                 bg="#0F1923", fg="#BDC3C7",
                                 font=("Courier", 9), relief="flat",
                                 state=tk.DISABLED)
        log_scroll = ttk.Scrollbar(log_frame, command=self._log_text.yview)
        self._log_text.configure(yscrollcommand=log_scroll.set)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._log_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # Статистика
        stat_frame = tk.LabelFrame(parent, text=" Статистика ",
                                   bg="#1E2A38", fg="#3498DB",
                                   font=("Helvetica", 9, "bold"))
        stat_frame.grid(row=0, column=1, sticky="nsew")

        self._stat_text = tk.Text(stat_frame, height=8, wrap=tk.WORD,
                                  bg="#0F1923", fg="#2ECC71",
                                  font=("Courier", 9), relief="flat",
                                  state=tk.DISABLED)
        self._stat_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

    def _set_mode(self, mode: str):
        self._mode_var.set(mode)
        if hasattr(self, "visualizer"):
            self.visualizer.set_mode(mode)
        labels = {
            "add_vertex": "Клікніть на полотно, щоб додати вершину",
            "add_edge": "Клікніть на дві вершини, щоб з'єднати їх",
            "select": "Перетягуйте вершини",
            "delete": "Клікніть на вершину або ребро, щоб видалити",
        }
        self._status_var.set(labels.get(mode, ""))

    def _on_graph_changed(self, *args):
        n = len(self.graph.vertices)
        e = len(self.graph.edges)
        self._status_var.set(f"Граф: {n} вершин, {e} ребер")
        self._reset_coloring(redraw=False)

    def _new_graph(self):
        if not messagebox.askyesno("Новий граф",
                                   "Очистити поточний граф?"):
            return
        self.graph = Graph()
        self.visualizer.graph = self.graph
        self.visualizer.redraw()
        self._reset_coloring()
        self._clear_log()
        self._clear_stat()
        self._status_var.set("Новий граф створено")

    def _input_edges_text(self):
        dlg = _EdgeInputDialog(self)
        self.wait_window(dlg)
        if dlg.result is None:
            return
        self.graph = Graph()
        errors = self.graph.from_edge_string(dlg.result)
        self._show_graph_from_menu(auto_arrange=True)
        if errors:
            messagebox.showwarning("Попередження",
                                   "Деякі ребра не додано:\n" + "\n".join(errors))
        self._reset_coloring(redraw=False)
        self._clear_log()
        self._log("Граф завантажено з тексту: " + dlg.result)

    def _arrange_circle(self):
        if len(self.graph.vertices) == 0:
            return
        if not self.canvas.find_withtag("vertex"):
            self.visualizer.redraw()
        self.after_idle(self.visualizer.arrange_circle)

    def _load_example(self, name: str):
        self.graph = Graph()
        if name == "K4":
            for i in range(1, 5):
                self.graph.add_vertex(i)
            for i in range(1, 5):
                for j in range(i + 1, 5):
                    self.graph.add_edge(i, j)
        elif name == "Petersen":
            for i in range(1, 11):
                self.graph.add_vertex(i)
            outer = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]
            inner = [(6, 8), (8, 10), (10, 7), (7, 9), (9, 6)]
            spokes = [(1, 6), (2, 7), (3, 8), (4, 9), (5, 10)]
            for u, v in outer + inner + spokes:
                self.graph.add_edge(u, v)
        elif name == "W6":
            for i in range(1, 8):
                self.graph.add_vertex(i)
            # Центр=7, зовнішнє коло 1..6
            for i in range(1, 7):
                self.graph.add_edge(i, i % 6 + 1)
                self.graph.add_edge(i, 7)

        self._show_graph_from_menu(auto_arrange=True)
        self._reset_coloring(redraw=False)
        self._clear_log()
        self._log(f"Приклад '{name}' завантажено")

    def _show_graph_from_menu(self, auto_arrange: bool = False):
        self.visualizer.graph = self.graph
        self.visualizer.redraw()
        if auto_arrange:
            self.after_idle(self.visualizer.arrange_circle)

    def _get_algorithm_instance(self, key: str):
        mapping = {
            "greedy": GreedyColoring,
            "mrv": BacktrackingMRV,
            "degree": BacktrackingDegree,
        }
        cls = mapping.get(key, GreedyColoring)
        return cls(self.graph)

    def _stat_metric_for(self, stats: dict) -> tuple[str, int]:
        if stats.get("algorithm") == "GreedyColoring":
            return ("Ітерацій", int(stats.get("iterations", 0)))
        return ("Вузлів дерева", int(stats.get("search_nodes", 0)))

    def _render_algorithm_stats(self, stats: dict, title: str | None = None):
        names = {
            "GreedyColoring": "Жадібний",
            "BacktrackingMRV": "BT MRV",
            "BacktrackingDegree": "BT Степ.",
        }
        metric_label, metric_value = self._stat_metric_for(stats)
        algorithm_name = str(stats.get("algorithm") or "")
        alg_name = names.get(algorithm_name, algorithm_name)

        self._clear_stat()
        self._write_stat("╔══════════════════════════════╗\n")
        self._write_stat(f"║ {title or 'СТАТИСТИКА':^28} ║\n")
        self._write_stat("╚══════════════════════════════╝\n\n")
        self._write_stat(f"▸ {alg_name}\n")
        self._write_stat(f"  Кольорів:    {stats.get('num_colors', 0)}\n")
        self._write_stat(f"  {metric_label}: {metric_value}\n")
        self._write_stat(f"  Час (мс):    {stats.get('elapsed_ms', 0)}\n")
        self._write_stat(f"  Кроків:      {stats.get('steps', 0)}\n\n")

    def _run_algorithm(self):
        if len(self.graph.vertices) == 0:
            messagebox.showinfo("Увага", "Граф порожній. Додайте вершини.")
            return
        self._stop_animation()
        self.graph.reset_colors()
        self.visualizer.update_colors({})

        key = self._alg_var.get()
        alg = self._get_algorithm_instance(key)
        alg.run()

        # Алгоритм обчислює фінальний стан у graph; для коректної покрокової
        # анімації повертаємося до "чистого" полотна перед відтворенням steps.
        self.graph.reset_colors()
        self.visualizer.update_colors({})

        self._algorithm = alg
        self._steps = alg.steps
        self._step_index = 0

        self._render_algorithm_stats(alg.get_statistics(), title="СТАТИСТИКА")

        self._clear_log()
        names = {"greedy": "Жадібний",
                 "mrv": "Backtracking MRV",
                 "degree": "Backtracking Степ."}
        self._log(f"=== {names.get(key)} ===")
        self._anim_delay = self._speed_var.get()
        self._playing = True
        self._play_next_step()

    def _compare_all(self):
        if len(self.graph.vertices) == 0:
            messagebox.showinfo("Увага", "Граф порожній.")
            return
        self._stop_animation()
        results = []
        for key, cls in [("greedy", GreedyColoring),
                         ("mrv", BacktrackingMRV),
                         ("degree", BacktrackingDegree)]:
            # Клонуємо граф, щоб не псувати поточний
            import copy
            g_copy = copy.deepcopy(self.graph)
            alg = cls(g_copy)
            alg.run()
            results.append(alg.get_statistics())

        self._clear_stat()
        self._write_stat("╔══════════════════════════════╗\n")
        self._write_stat("║      ПОРІВНЯЛЬНИЙ АНАЛІЗ     ║\n")
        self._write_stat("╚══════════════════════════════╝\n\n")
        for r in results:
            metric_label, metric_value = self._stat_metric_for(r)
            names = {
                "GreedyColoring": "Жадібний",
                "BacktrackingMRV": "BT MRV",
                "BacktrackingDegree": "BT Степ.",
            }
            n = names.get(r["algorithm"], r["algorithm"])
            self._write_stat(f"▸ {n}\n")
            self._write_stat(f"  Кольорів:    {r['num_colors']}\n")
            self._write_stat(f"  {metric_label}: {metric_value}\n")
            self._write_stat(f"  Час (мс):    {r['elapsed_ms']}\n")
            self._write_stat(f"  Кроків:      {r['steps']}\n\n")

        # Залишаємо на полотні розфарбовування першого (жадібного)
        alg0 = GreedyColoring(self.graph)
        alg0.run()
        if alg0.steps:
            final_coloring = alg0.steps[-1].get("coloring", {})
        else:
            final_coloring = {v: self.graph.vertices[v].color for v in self.graph.vertices}
        # Не робимо повний redraw, щоб не втрачати поточне відображення графа.
        self.visualizer.update_colors(final_coloring)

    def _play_next_step(self):
        if not self._playing:
            return
        if self._step_index >= len(self._steps):
            self._playing = False
            self._status_var.set("Анімацію завершено")
            return
        self._apply_step(self._step_index)
        self._step_index += 1
        self._anim_after_id = self.after(self._speed_var.get(), self._play_next_step)

    def _apply_step(self, index: int):
        if index < 0 or index >= len(self._steps):
            return
        step = self._steps[index]
        coloring = step.get("coloring", {})
        highlighted = step.get("vertex", None)
        self.visualizer.update_colors(coloring, highlighted)
        self._log(f"[{index + 1}/{len(self._steps)}] {step.get('message', '')}")

    def _step_forward(self):
        if not self._steps:
            return
        self._stop_animation()
        if self._step_index < len(self._steps):
            self._apply_step(self._step_index)
            self._step_index += 1

    def _step_back(self):
        if not self._steps:
            return
        self._stop_animation()
        if self._step_index > 1:
            self._step_index -= 2
            self._apply_step(self._step_index)
            self._step_index += 1

    def _toggle_play(self):
        if self._playing:
            self._stop_animation()
            self._status_var.set("Пауза")
        else:
            if not self._steps:
                return
            if self._step_index >= len(self._steps):
                self._step_index = 0
            self._playing = True
            self._play_next_step()

    def _stop_animation(self):
        self._playing = False
        if self._anim_after_id:
            self.after_cancel(self._anim_after_id)
            self._anim_after_id = None

    def _reset_coloring(self, redraw: bool = False):
        self._stop_animation()
        self._steps = []
        self._step_index = 0
        self.graph.reset_colors()
        if hasattr(self, "visualizer"):
            if redraw:
                self.visualizer.redraw()
            else:
                # Очищаємо лише кольори без повного перемальовування canvas.
                self.visualizer.update_colors({})

    def _log(self, text: str):
        self._log_text.configure(state=tk.NORMAL)
        self._log_text.insert(tk.END, text + "\n")
        self._log_text.see(tk.END)
        self._log_text.configure(state=tk.DISABLED)

    def _clear_log(self):
        self._log_text.configure(state=tk.NORMAL)
        self._log_text.delete("1.0", tk.END)
        self._log_text.configure(state=tk.DISABLED)

    def _write_stat(self, text: str):
        self._stat_text.configure(state=tk.NORMAL)
        self._stat_text.insert(tk.END, text)
        self._stat_text.configure(state=tk.DISABLED)

    def _clear_stat(self):
        self._stat_text.configure(state=tk.NORMAL)
        self._stat_text.delete("1.0", tk.END)
        self._stat_text.configure(state=tk.DISABLED)

    def _show_about(self):
        messagebox.showinfo(
            "Про програму",
            "Розфарбовування графів\n"
            "Курсова робота з дисципліни «Основи програмування»\n"
            "КПІ ім. Ігоря Сікорського, кафедра ІПЗ\n\n"
            "Алгоритми:\n"
            "• Жадібний метод\n"
            "• Backtracking (MRV евристика)\n"
            "• Backtracking (Степенева евристика)\n\n"
            "Мова: Python + Tkinter"
        )

    def _save_report_txt(self):
        file_path = filedialog.asksaveasfilename(
            title="Зберегти звіт у TXT",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="graph_report.txt",
        )
        if not file_path:
            self._status_var.set("Збереження у TXT скасовано")
            return

        report_text = build_text_report(
            graph=self.graph,
            status_text=self._status_var.get(),
            log_text=self._log_text.get("1.0", tk.END),
            stat_text=self._stat_text.get("1.0", tk.END),
        )

        try:
            # utf-8-sig дає коректне відкриття українського тексту в Windows Notepad.
            with open(file_path, "w", encoding="utf-8-sig") as f:
                f.write(report_text)
        except (OSError, UnicodeError) as exc:
            messagebox.showerror("Помилка", f"Не вдалося зберегти файл:\n{exc}")
            self._status_var.set("Помилка збереження TXT")
            return

        self._log(f"Звiт збережено у TXT: {file_path}")
        self._status_var.set("TXT звіт успішно збережено")
        messagebox.showinfo("Готово", f"Файл збережено:\n{file_path}")


class _EdgeInputDialog(tk.Toplevel):
    """
    Діалогове вікно для введення ребер у текстовому форматі.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Ввести ребра")
        self.resizable(False, False)
        self.grab_set()
        self.result = None
        self.configure(bg="#1E2A38")

        tk.Label(self, text="Формати: 1-2, 1:2, 1 2, (1,2)",
                 bg="#1E2A38", fg="#ECF0F1",
                 font=("Helvetica", 10)).pack(padx=16, pady=(14, 4))

        self._entry = tk.Text(self, height=5, width=44,
                              bg="#0F1923", fg="#ECF0F1",
                              insertbackground="white",
                              font=("Courier", 11), relief="flat")
        self._entry.pack(padx=16, pady=4)
        self._entry.insert("1.0", "1-2, (1,3), 2 3, 2:4, 3-5, 4-5")

        btn_frame = tk.Frame(self, bg="#1E2A38")
        btn_frame.pack(pady=(4, 14))
        tk.Button(btn_frame, text="Додати", command=self._ok,
                  bg="#2ECC71", fg="white", relief="flat",
                  font=("Helvetica", 10, "bold"), padx=16).pack(side=tk.LEFT, padx=6)
        tk.Button(btn_frame, text="Скасувати", command=self.destroy,
                  bg="#E74C3C", fg="white", relief="flat",
                  font=("Helvetica", 10, "bold"), padx=16).pack(side=tk.LEFT, padx=6)

        self._entry.focus_set()

    def _ok(self):
        self.result = self._entry.get("1.0", tk.END).strip()
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.mainloop()
