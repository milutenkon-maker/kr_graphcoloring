"""
visualizer.py
Модуль візуалізації графу на Tkinter Canvas.

Клас GraphVisualizer відповідає за:
  - малювання вершин та ребер
  - підтримку drag-and-drop переміщення вершин
  - відображення розфарбування (кольори вершин)
  - підсвічування поточного кроку анімації
"""

import tkinter as tk
import math

from tkinter import messagebox

from graph import MAX_VERTICES

# Палітра кольорів для розфарбовування (до 12 кольорів)
PALETTE = [
    "#E74C3C",  # 0 — червоний
    "#3498DB",  # 1 — синій
    "#2ECC71",  # 2 — зелений
    "#F39C12",  # 3 — жовтогарячий
    "#9B59B6",  # 4 — фіолетовий
    "#1ABC9C",  # 5 — бірюзовий
    "#E67E22",  # 6 — помаранчевий
    "#34495E",  # 7 — темно-сірий
    "#E91E63",  # 8 — рожевий
    "#00BCD4",  # 9 — блакитний
    "#8BC34A",  # 10 — жовто-зелений
    "#FF5722",  # 11 — глибокий помаранчевий
]

VERTEX_RADIUS = 22
VERTEX_DEFAULT_COLOR = "#BDC3C7"
VERTEX_ACTIVE_COLOR = "#F1C40F"  # підсвічування поточного кроку
EDGE_COLOR = "#7F8C8D"
EDGE_WIDTH = 2
FONT_VERTEX = ("Helvetica", 11, "bold")


class GraphVisualizer:
    """
    Відповідає за відображення графу на Tkinter Canvas.

    Атрибути:
        canvas (tk.Canvas): полотно для малювання
        graph (Graph): граф для відображення
        on_vertex_added (callable | None): callback при додаванні вершини кліком
        on_edge_added (callable | None): callback при з'єднанні двох вершин
        on_vertex_removed (callable | None): callback при видаленні вершини
    """

    def __init__(self, canvas: tk.Canvas, graph):
        self.canvas = canvas
        self.graph = graph

        # Стан взаємодії
        self._mode = "select"  # "select" | "add_vertex" | "add_edge" | "delete"
        self._selected: int | None = None  # id вершини при з'єднанні ребер
        self._drag_vertex: int | None = None
        self._drag_offset = (0, 0)
        self._highlighted: int | None = None  # поточна анімована вершина
        self._arrange_retry_scheduled = False

        # Canvas item ids
        self._vertex_items: dict[int, tuple] = {}  # vid -> (oval_id, text_id)
        self._edge_items: dict[tuple, int] = {}  # (u,v) -> line_id

        # Callbacks
        self.on_vertex_added = None
        self.on_edge_added = None
        self.on_vertex_removed = None
        self.on_edge_removed = None

        self._bind_events()

    def set_mode(self, mode: str):
        """
        Встановлює режим взаємодії з полотном.

        Параметри:
            mode (str): "select" | "add_vertex" | "add_edge" | "delete"
        """
        self._mode = mode
        self._selected = None
        self._clear_selection_highlight()

        cursors = {
            "select": "fleur",
            "add_vertex": "crosshair",
            "add_edge": "crosshair",
            "delete": "X_cursor",
        }
        self.canvas.config(cursor=cursors.get(mode, "arrow"))

    def _bind_events(self):
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)

    def _on_click(self, event):
        x, y = event.x, event.y
        clicked = self._find_vertex_at(x, y)

        if self._mode == "add_vertex":
            if clicked is None:
                self._create_vertex_at(x, y)

        elif self._mode == "add_edge":
            if clicked is not None:
                if self._selected is None:
                    self._selected = clicked
                    self._highlight_vertex(clicked, VERTEX_ACTIVE_COLOR)
                elif self._selected != clicked:
                    # Додаємо ребро
                    u = self._selected
                    v = clicked
                    if u is not None and v is not None:
                        added = self.graph.add_edge(u, v)
                        if added:
                            self._draw_edge(u, v)
                            if self.on_edge_added:
                                self.on_edge_added(u, v)
                    self._clear_selection_highlight()
                    self._selected = None

        elif self._mode == "delete":
            if clicked is not None:
                # Видалення вершини
                self._remove_vertex(clicked)
            else:
                # Перевіряємо чи клацнули на ребро
                edge = self._find_edge_at(x, y)
                if edge:
                    self._remove_edge(*edge)

        elif self._mode == "select":
            if clicked is not None:
                self._drag_vertex = clicked
                v = self.graph.vertices[clicked]
                self._drag_offset = (v.x - x, v.y - y)

    def _on_drag(self, event):
        if self._mode == "select" and self._drag_vertex is not None:
            vid = self._drag_vertex
            nx = event.x + self._drag_offset[0]
            ny = event.y + self._drag_offset[1]
            self.graph.vertices[vid].x = nx
            self.graph.vertices[vid].y = ny
            self._update_vertex_position(vid)

    def _on_release(self, event):
        self._drag_vertex = None

    def _find_vertex_at(self, x: float, y: float) -> int | None:
        for vid, v in self.graph.vertices.items():
            if math.hypot(v.x - x, v.y - y) <= VERTEX_RADIUS:
                return vid
        return None

    def _find_edge_at(self, x: float, y: float, tol: float = 6.0) -> tuple | None:
        """Знаходить ребро поблизу точки (x, y)."""
        for edge in self.graph.edges:
            u = self.graph.vertices[edge.u]
            v = self.graph.vertices[edge.v]
            # Відстань від точки до відрізка
            dist = self._point_to_segment(x, y, u.x, u.y, v.x, v.y)
            if dist <= tol:
                return (edge.u, edge.v)
        return None

    @staticmethod
    def _point_to_segment(px, py, ax, ay, bx, by) -> float:
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return math.hypot(px - ax, py - ay)
        t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    def _get_color(self, vertex_id: int) -> str:
        c = self.graph.vertices[vertex_id].color
        if c is None:
            return VERTEX_DEFAULT_COLOR
        return PALETTE[c % len(PALETTE)]

    def _create_vertex_at(self, x: float, y: float):
        if len(self.graph.vertices) >= MAX_VERTICES:
            messagebox.showwarning(
                "Максимум вершин",
                f"У графі вже {MAX_VERTICES} вершин. Максимум — {MAX_VERTICES}.\n"
                "Видаліть одну вершину, щоб додати нову.",
            )
            return

        # Знаходимо вільний id
        existing = set(self.graph.vertices.keys())
        vid = 1
        while vid in existing:
            vid += 1
        try:
            self.graph.add_vertex(vid, x, y)
        except ValueError as exc:
            messagebox.showwarning("Максимум вершин", str(exc))
            return
        self._draw_vertex(vid)
        if self.on_vertex_added:
            self.on_vertex_added(vid)

        if len(self.graph.vertices) == 19:
            messagebox.showinfo(
                "Попередження",
                f"Ви додали 19-ту вершину.\nМаксимально допустима кількість — {MAX_VERTICES}."
            )

    def _draw_vertex(self, vertex_id: int):
        v = self.graph.vertices[vertex_id]
        r = VERTEX_RADIUS
        fill = self._get_color(vertex_id)
        oval = self.canvas.create_oval(
            v.x - r, v.y - r, v.x + r, v.y + r,
            fill=fill, outline="#2C3E50", width=2,
            tags=("vertex", f"v{vertex_id}")
        )
        text = self.canvas.create_text(
            v.x, v.y, text=str(vertex_id),
            font=FONT_VERTEX, fill="#2C3E50",
            tags=("vtext", f"vt{vertex_id}")
        )
        self._vertex_items[vertex_id] = (oval, text)

    def _draw_edge(self, u: int, v: int):
        vu = self.graph.vertices[u]
        vv = self.graph.vertices[v]
        key = (min(u, v), max(u, v))
        line = self.canvas.create_line(
            vu.x, vu.y, vv.x, vv.y,
            fill=EDGE_COLOR, width=EDGE_WIDTH,
            tags=("edge", f"e{u}_{v}")
        )
        self._edge_items[key] = line
        # Ребра — під вершинами
        self.canvas.tag_lower("edge", "vertex")

    def _update_vertex_position(self, vertex_id: int):
        v = self.graph.vertices[vertex_id]
        r = VERTEX_RADIUS
        oval, text = self._vertex_items[vertex_id]
        self.canvas.coords(oval, v.x - r, v.y - r, v.x + r, v.y + r)
        self.canvas.coords(text, v.x, v.y)
        # Оновлення ребер
        for edge in self.graph.edges:
            if edge.u == vertex_id or edge.v == vertex_id:
                key = (min(edge.u, edge.v), max(edge.u, edge.v))
                if key in self._edge_items:
                    vu = self.graph.vertices[edge.u]
                    vv = self.graph.vertices[edge.v]
                    self.canvas.coords(self._edge_items[key],
                                       vu.x, vu.y, vv.x, vv.y)

    def _remove_vertex(self, vertex_id: int):
        # Видаляємо ребра з canvas
        to_remove = [(min(e.u, e.v), max(e.u, e.v))
                     for e in self.graph.edges
                     if e.u == vertex_id or e.v == vertex_id]
        for key in to_remove:
            if key in self._edge_items:
                self.canvas.delete(self._edge_items[key])
                del self._edge_items[key]

        # Видаляємо вершину з canvas
        if vertex_id in self._vertex_items:
            oval, text = self._vertex_items[vertex_id]
            self.canvas.delete(oval)
            self.canvas.delete(text)
            del self._vertex_items[vertex_id]

        self.graph.remove_vertex(vertex_id)
        if self.on_vertex_removed:
            self.on_vertex_removed(vertex_id)

    def _remove_edge(self, u: int, v: int):
        key = (min(u, v), max(u, v))
        if key in self._edge_items:
            self.canvas.delete(self._edge_items[key])
            del self._edge_items[key]
        self.graph.remove_edge(u, v)
        if self.on_edge_removed:
            self.on_edge_removed(u, v)

    def redraw(self):
        """Повністю перемальовує граф (після змін або завантаження)."""
        self.canvas.delete("all")
        self._vertex_items.clear()
        self._edge_items.clear()
        for edge in self.graph.edges:
            self._draw_edge(edge.u, edge.v)
        for vid in self.graph.vertices:
            self._draw_vertex(vid)

    def update_colors(self, coloring: dict, highlighted: int | None = None):
        """
        Оновлює кольори вершин згідно зі словником розфарбовування.

        Параметри:
            coloring (dict): {vertex_id: color_int | None}
            highlighted (int | None): вершина для підсвічування
        """
        self._ensure_canvas_consistency()
        # Спочатку очищаємо кольори, щоб попередні кроки анімації не "протікали".
        for v in self.graph.vertices.values():
            v.color = None
        for vid, color in coloring.items():
            if vid in self.graph.vertices:
                self.graph.vertices[vid].color = color
        self._highlighted = highlighted
        self._refresh_vertex_colors(highlighted)

    def _ensure_canvas_consistency(self):
        """Відновлює малювання, якщо canvas розсинхронізувався з graph."""
        if not self.graph.vertices:
            return

        vertices_ok = len(self._vertex_items) == len(self.graph.vertices)
        edges_ok = len(self._edge_items) == len(self.graph.edges)

        if vertices_ok:
            for oval_id, text_id in self._vertex_items.values():
                if self.canvas.type(oval_id) != "oval" or self.canvas.type(text_id) != "text":
                    vertices_ok = False
                    break

        if edges_ok:
            for line_id in self._edge_items.values():
                if self.canvas.type(line_id) != "line":
                    edges_ok = False
                    break

        if not (vertices_ok and edges_ok):
            self.redraw()

    def _refresh_vertex_colors(self, highlighted: int | None = None):
        for vid, (oval, _) in self._vertex_items.items():
            if vid == highlighted:
                fill = VERTEX_ACTIVE_COLOR
            else:
                fill = self._get_color(vid)
            self.canvas.itemconfig(oval, fill=fill)

    def _highlight_vertex(self, vertex_id: int, color: str):
        if vertex_id in self._vertex_items:
            self.canvas.itemconfig(self._vertex_items[vertex_id][0], fill=color)

    def _clear_selection_highlight(self):
        for vid in self._vertex_items:
            fill = self._get_color(vid)
            self.canvas.itemconfig(self._vertex_items[vid][0], fill=fill)

    def arrange_circle(self):
        """
        Автоматично розставляє вершини по колу.
        Зручно після введення графу текстом.
        """
        vids = list(self.graph.vertices.keys())
        n = len(vids)
        if n == 0:
            return
        self.canvas.update_idletasks()
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 200 or h < 200:
            # Якщо canvas ще не отримав валідний розмір, малюємо за fallback
            # і плануємо повторну розкладку після стабілізації геометрії.
            req_w = self.canvas.winfo_reqwidth()
            req_h = self.canvas.winfo_reqheight()
            w = max(req_w, 800)
            h = max(req_h, 600)
            if not self._arrange_retry_scheduled:
                self._arrange_retry_scheduled = True
                self.canvas.after(60, lambda: self._retry_arrange_circle())
        else:
            self._arrange_retry_scheduled = False
        cx, cy = w // 2, h // 2
        radius = max(min(w, h) // 2 - 50, 40)
        for i, vid in enumerate(vids):
            angle = 2 * math.pi * i / n - math.pi / 2
            self.graph.vertices[vid].x = cx + radius * math.cos(angle)
            self.graph.vertices[vid].y = cy + radius * math.sin(angle)
        self.redraw()

    def _retry_arrange_circle(self):
        self._arrange_retry_scheduled = False
        self.arrange_circle()
