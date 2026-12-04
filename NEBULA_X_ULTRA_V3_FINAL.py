# -*- coding: utf-8 -*-
"""
NEBULA X ULTRA V3
Bilingual (FA/EN) scientific calculator for Android / Pydroid 3.
Kivy-only 2D graph engine; SymPy is optional for symbolic calculus.
"""

import ast
import json
import math
import operator
import os
import re
import statistics
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.modalview import ModalView
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget

try:
    import sympy as spx
except Exception:
    spx = None


# ----------------------------- THEME ---------------------------------
BG = (0.025, 0.035, 0.085, 1)
PANEL = (0.065, 0.085, 0.16, 1)
KEY = (0.10, 0.14, 0.25, 1)
MAIN_OP = (0.08, 0.72, 0.69, 1)
EQUAL = (0.10, 0.62, 0.38, 1)
PURPLE = (0.43, 0.22, 0.72, 1)
DANGER = (0.62, 0.12, 0.30, 1)
TEXT = (0.95, 0.97, 1, 1)
MUTED = (0.62, 0.70, 0.83, 1)
GRAPH_COLORS = [
    (0.10, 0.85, 0.80, 1), (0.95, 0.45, 0.75, 1),
    (0.95, 0.75, 0.25, 1), (0.55, 0.75, 1.0, 1)
]

TRANSLATIONS = {
    "EN": {
        "subtitle": "SCIENTIFIC CALCULATOR", "ready": "READY • SCIENTIFIC ENGINE",
        "history": "HISTORY", "advanced": "ADVANCED", "graph": "GRAPH",
        "close": "CLOSE", "calculate": "CALCULATE", "clear": "CLEAR",
        "copy": "COPY", "no_history": "No calculations yet.",
        "clear_q": "Delete all saved calculations?", "delete": "DELETE",
        "cancel": "CANCEL", "angle": "Angle mode", "calc_ok": "Calculation complete",
        "enter_expr": "Enter expression", "function": "Function of x",
        "x_min": "X minimum", "x_max": "X maximum", "plot": "PLOT",
        "graph_hint": "Examples: x**2   sin(x)   cos(x)+x",
        "graph_error": "Could not plot: ", "calculus": "CALCULUS",
        "derivative": "DERIVATIVE", "integral": "DEFINITE INTEGRAL",
        "lower": "Lower bound", "upper": "Upper bound",
        "stats_hint": "Enter numbers separated by commas",
        "unit": "UNIT CONVERTER", "statistics": "STATISTICS",
        "memory_clear": "Memory cleared", "memory_add": "Added to memory",
        "memory_sub": "Subtracted from memory", "display_copy": "Display copied",
        "history_copy": "History copied to clipboard", "empty": "Nothing to export",
        "error": "Error: ", "language": "Language",
        "graph_title": "NEBULA • 2D GRAPH", "degree": "DEG", "radian": "RAD",
        "tools": "TOOLS", "sympy_missing": "Install sympy in Pydroid Pip for calculus.",
        "invalid": "Please enter a valid expression."
    },
    "FA": {
        # Persian labels are transliterated into Latin characters because
        # this build intentionally does not bundle or require a Persian font.
        "subtitle": "Mohasebe-ye Elmi", "ready": "Amade • Motor-e Mohasebati",
        "history": "Tarikhche", "advanced": "Pishrafte", "graph": "Nemoodar",
        "close": "Bastan", "calculate": "Mohasebe", "clear": "Pak kardan",
        "copy": "Copy", "no_history": "Hanooz hich mohasebe-i sabt nashode ast.",
        "clear_q": "Hame mohasebat-e zakhire-shode hazf shavand?", "delete": "Hazf",
        "cancel": "Laghv", "angle": "Halat-e zavieh", "calc_ok": "Mohasebe anjam shod",
        "enter_expr": "Expression ra vared konid", "function": "Tabe bar hasb-e x",
        "x_min": "Hadaghal X", "x_max": "Hadaaksar X", "plot": "Rasm",
        "graph_hint": "Mesal: x**2   sin(x)   cos(x)+x",
        "graph_error": "Rasm-e nemoodar namovafagh: ", "calculus": "Hesaban",
        "derivative": "Moshtag", "integral": "Integral-e Moayyan",
        "lower": "Karan-e payin", "upper": "Karan-e bala",
        "stats_hint": "Adad ra ba virgool joda konid",
        "unit": "Tabdil-e Vahed", "statistics": "Amar",
        "memory_clear": "Hafeze pak shod", "memory_add": "Be hafeze ezafe shod",
        "memory_sub": "Az hafeze kam shod", "display_copy": "Namayeshgar copy shod",
        "history_copy": "Tarikhche copy shod", "empty": "Chizi baraye khorooji nist",
        "error": "Khata: ", "language": "Zaban",
        "graph_title": "NEBULA • Nemoodar-e 2D", "degree": "Daraje", "radian": "Radian",
        "tools": "Abzarha", "sympy_missing": "Baraye Hesaban, sympy ra az Pip nasb konid.",
        "invalid": "Lotfan yek expression-e motabar vared konid."
    }
}


class NeonButton(Button):
    def __init__(self, fill=KEY, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = TEXT
        self.bold = True
        self._fill = fill
        with self.canvas.before:
            Color(*fill)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(13)])
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class GraphView(Widget):
    """Simple Kivy Canvas graph; no Matplotlib required."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.functions = []
        self.xmin, self.xmax = -10.0, 10.0
        self.ymin, self.ymax = -10.0, 10.0
        self.bind(pos=self.redraw, size=self.redraw)

    def set_graphs(self, functions, xmin, xmax):
        self.functions = functions
        self.xmin, self.xmax = xmin, xmax
        self.ymin, self.ymax = -10.0, 10.0
        samples = []
        for fn in functions:
            for i in range(401):
                x = xmin + (xmax - xmin) * i / 400
                try:
                    y = fn(x)
                    if math.isfinite(y) and abs(y) < 1e6:
                        samples.append(y)
                except Exception:
                    pass
        if samples:
            lo, hi = min(samples), max(samples)
            if abs(hi - lo) < 1e-9:
                lo, hi = lo - 1, hi + 1
            pad = (hi - lo) * 0.12
            self.ymin, self.ymax = max(lo - pad, -1e6), min(hi + pad, 1e6)
        self.redraw()

    def redraw(self, *_):
        self.canvas.clear()
        if self.width < 5 or self.height < 5:
            return
        x0, y0, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(*PANEL)
            RoundedRectangle(pos=(x0, y0), size=(w, h), radius=[dp(12)])
            # Grid
            Color(0.20, 0.26, 0.39, 1)
            for i in range(11):
                gx = x0 + w * i / 10
                gy = y0 + h * i / 10
                Line(points=[gx, y0, gx, y0 + h], width=1)
                Line(points=[x0, gy, x0 + w, gy], width=1)
            # Axes
            Color(0.70, 0.78, 0.90, 0.9)
            if self.xmin <= 0 <= self.xmax:
                px = x0 + (0 - self.xmin) / (self.xmax - self.xmin) * w
                Line(points=[px, y0, px, y0 + h], width=1.4)
            if self.ymin <= 0 <= self.ymax:
                py = y0 + (0 - self.ymin) / (self.ymax - self.ymin) * h
                Line(points=[x0, py, x0 + w, py], width=1.4)
            # Curves
            for index, fn in enumerate(self.functions):
                Color(*GRAPH_COLORS[index % len(GRAPH_COLORS)])
                points = []
                previous_valid = False
                for i in range(801):
                    x = self.xmin + (self.xmax - self.xmin) * i / 800
                    try:
                        y = fn(x)
                        valid = math.isfinite(y) and self.ymin <= y <= self.ymax
                    except Exception:
                        valid = False
                    if valid:
                        px = x0 + (x - self.xmin) / (self.xmax - self.xmin) * w
                        py = y0 + (y - self.ymin) / (self.ymax - self.ymin) * h
                        if previous_valid:
                            points.extend([px, py])
                        else:
                            points = [px, py]
                        previous_valid = True
                    else:
                        if len(points) >= 4:
                            Line(points=points, width=1.8)
                        points = []
                        previous_valid = False
                if len(points) >= 4:
                    Line(points=points, width=1.8)


class NebulaXUltraV3(App):
    def build(self):
        self.title = "NEBULA X ULTRA V3"
        self.lang = "EN"
        self.degrees = True
        self.history = []
        self.memory = 0.0
        self.last_answer = 0.0
        self.just_calculated = False
        self.history_path = os.path.join(self.user_data_dir, "nebula_v3_history.json")
        self.load_history()
        self.root_box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        with self.root_box.canvas.before:
            Color(*BG)
            self.bg_rect = RoundedRectangle(pos=self.root_box.pos, size=self.root_box.size)
        self.root_box.bind(pos=self._sync_bg, size=self._sync_bg)
        self._build_ui()
        return self.root_box

    def _sync_bg(self, obj, *_):
        self.bg_rect.pos, self.bg_rect.size = obj.pos, obj.size

    def t(self, key):
        return TRANSLATIONS[self.lang].get(key, key)

    def label(self, text, **kwargs):
        kwargs.setdefault("color", TEXT)
        return Label(text=text, **kwargs)

    def _build_ui(self):
        root = self.root_box
        root.clear_widgets()
        header = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        title = Label(text="✦  N E B U L A   X   U L T R A  ✦",
                      color=(0.40, 0.91, 0.94, 1), bold=True, font_size=sp(18))
        self.lang_button = NeonButton(text="EN / FA", fill=PURPLE,
                                      size_hint_x=None, width=dp(82), font_size=sp(12))
        self.lang_button.bind(on_release=self.toggle_language)
        header.add_widget(title)
        header.add_widget(self.lang_button)
        root.add_widget(header)
        root.add_widget(self.label(self.t("subtitle"), color=MUTED,
                                   size_hint_y=None, height=dp(24)))

        self.display = TextInput(text="0", multiline=False, halign="right",
                                 font_size=sp(31), foreground_color=TEXT,
                                 cursor_color=MAIN_OP, background_normal="",
                                 background_active="", background_color=PANEL,
                                 padding=[dp(12), dp(15)], size_hint_y=None, height=dp(76))
        self.display.bind(on_text_validate=self.solve)
        root.add_widget(self.display)
        self.preview = self.label("0", color=(0.20, 0.82, 0.78, 1),
                                  font_size=sp(17), size_hint_y=None, height=dp(27))
        root.add_widget(self.preview)
        self.status = self.label(self.t("ready"), color=MUTED,
                                 font_size=sp(11), size_hint_y=None, height=dp(20))
        root.add_widget(self.status)

        mem = GridLayout(cols=5, spacing=dp(5), size_hint_y=None, height=dp(36))
        for key in ("MC", "MR", "M+", "M-", "COPY"):
            b = NeonButton(text=key, fill=KEY, font_size=sp(10))
            b.bind(on_release=lambda inst, k=key: self.memory_action(k))
            mem.add_widget(b)
        root.add_widget(mem)

        # Scientific keys stay visible and fit phone width.
        sci_rows = [
            ["sin", "cos", "tan", "√"],
            ["log", "ln", "exp", "π"],
            ["x²", "^", "!", "DEG"],
        ]
        for row in sci_rows:
            grid = GridLayout(cols=4, spacing=dp(5), size_hint_y=None, height=dp(42))
            for key in row:
                b = NeonButton(text=key, fill=PURPLE, font_size=sp(13))
                b.bind(on_release=lambda inst, k=key: self.scientific_press(k))
                grid.add_widget(b)
            root.add_widget(grid)

        rows = [
            ["AC", "DEL", "%", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "−"],
            ["1", "2", "3", "+"],
            ["(", "0", ".", ")"],
        ]
        keypad = GridLayout(cols=4, spacing=dp(5), size_hint_y=1)
        for row in rows:
            for key in row:
                fill = DANGER if key == "AC" else MAIN_OP if key in ("%", "÷", "×", "−", "+") else KEY
                b = NeonButton(text=key, fill=fill, font_size=sp(17))
                b.bind(on_release=lambda inst, k=key: self.press(k))
                keypad.add_widget(b)
        root.add_widget(keypad)

        equal = NeonButton(text="=", fill=EQUAL, font_size=sp(23),
                           size_hint_y=None, height=dp(49))
        equal.bind(on_release=self.solve)
        root.add_widget(equal)

        bottom = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(46))
        for text, callback in [
            (self.t("history"), self.show_history),
            (self.t("advanced"), self.open_advanced),
            (self.t("graph"), self.open_graph),
        ]:
            b = NeonButton(text=text, fill=PURPLE if text != self.t("history") else KEY,
                           font_size=sp(11))
            b.bind(on_release=callback)
            bottom.add_widget(b)
        root.add_widget(bottom)

    def toggle_language(self, *_):
        current_expression = self.display.text if hasattr(self, "display") else "0"
        self.lang = "EN" if self.lang == "FA" else "FA"
        self._build_ui()
        self.set_display(current_expression)
        self.status.text = self.t("ready")

    def toggle_mode(self, *_):
        self.degrees = not self.degrees
        self.status.text = self.t("angle") + ": " + ("DEG" if self.degrees else "RAD")

    def set_display(self, value):
        self.display.text = str(value) if str(value) else "0"
        self.preview.text = self.pretty_math(self.display.text)

    @staticmethod
    def pretty_math(expression):
        return str(expression).replace("**", "^").replace("*", " × ").replace("/", " ÷ ").replace("sqrt(", "√(").replace("pi", "π")

    def press(self, key):
        current = self.display.text
        if self.just_calculated:
            if key.isdigit() or key == ".":
                current = ""
            self.just_calculated = False
        if key == "AC":
            self.set_display("0")
        elif key == "DEL":
            self.set_display(current[:-1] or "0")
        elif key == "%":
            self.set_display(current + "/100")
        elif key in ("÷", "×", "−", "+"):
            self.set_display(current + {"÷": "/", "×": "*", "−": "-", "+": "+"}[key])
        else:
            if current == "0" and (key.isdigit() or key == "."):
                current = ""
            self.set_display(current + key)

    def functions(self):
        to_angle = math.radians if self.degrees else (lambda x: x)
        from_angle = math.degrees if self.degrees else (lambda x: x)
        return {
            "sin": lambda x: math.sin(to_angle(x)), "cos": lambda x: math.cos(to_angle(x)),
            "tan": lambda x: math.tan(to_angle(x)), "asin": lambda x: from_angle(math.asin(x)),
            "acos": lambda x: from_angle(math.acos(x)), "atan": lambda x: from_angle(math.atan(x)),
            "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
            "sqrt": math.sqrt, "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
            "log": math.log10, "ln": math.log, "log2": math.log2, "exp": math.exp,
            "abs": abs, "floor": math.floor, "ceil": math.ceil, "round": round,
            "factorial": math.factorial
        }

    def safe_eval(self, expression, x_value=None):
        expression = expression.replace("π", "pi").replace("τ", "tau")
        expression = expression.replace("×", "*").replace("÷", "/").replace("^", "**")
        expression = re.sub(r"(\d+(?:\.\d+)?)!", r"factorial(\1)", expression)
        tree = ast.parse(expression, mode="eval")
        funcs = self.functions()
        constants = {"pi": math.pi, "e": math.e, "tau": math.tau}
        if x_value is not None:
            constants["x"] = x_value
        bin_ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                   ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}
        unary_ops = {ast.UAdd: operator.pos, ast.USub: operator.neg}

        def visit(node):
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                return node.value
            if isinstance(node, ast.Name) and node.id in constants:
                return constants[node.id]
            if isinstance(node, ast.BinOp) and type(node.op) in bin_ops:
                a, b = visit(node.left), visit(node.right)
                if isinstance(node.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e100):
                    raise ValueError("Power too large")
                result = bin_ops[type(node.op)](a, b)
                if isinstance(result, complex) or not math.isfinite(float(result)):
                    raise ValueError("Non-finite result")
                return result
            if isinstance(node, ast.UnaryOp) and type(node.op) in unary_ops:
                return unary_ops[type(node.op)](visit(node.operand))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                name = node.func.id
                if name not in funcs or node.keywords or len(node.args) != 1:
                    raise ValueError("Function not allowed")
                args = [visit(a) for a in node.args]
                if name == "factorial" and (int(args[0]) != args[0] or not 0 <= args[0] <= 170):
                    raise ValueError("Factorial range is 0–170")
                return funcs[name](*args)
            raise ValueError("Invalid expression")
        result = visit(tree.body)
        if isinstance(result, bool) or not isinstance(result, (int, float)) or not math.isfinite(float(result)):
            raise ValueError("Invalid result")
        return result

    def solve(self, *_):
        expression = self.display.text.strip()
        if not expression or expression == "0":
            return
        try:
            result = self.safe_eval(expression)
            shown = str(round(result, 12)) if isinstance(result, float) else str(result)
            self.last_answer = result
            self.add_history(expression + " = " + shown)
            self.set_display(shown)
            self.just_calculated = True
            self.status.text = self.t("calc_ok")
        except Exception as exc:
            self.status.text = self.t("error") + str(exc)[:55]

    def scientific_press(self, key):
        if key == "DEG":
            self.toggle_mode()
            return
        if key == "x²":
            self.set_display(self.display.text + "**2")
        elif key == "^":
            self.set_display(self.display.text + "**")
        elif key == "!":
            self.set_display(self.display.text + "!")
        elif key == "π":
            self.set_display(self.display.text + "pi")
        elif key == "√":
            self.set_display(self.display.text + "sqrt(")
        else:
            self.set_display(self.display.text + key + "(")

    def open_advanced(self, *_):
        modal = ModalView(size_hint=(0.92, 0.72), background_color=(0, 0, 0, 0.65))
        panel = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        panel.add_widget(self.label("NEBULA • ADVANCED", size_hint_y=None, height=dp(35)))
        grid = GridLayout(cols=2, spacing=dp(8))
        options = [
            ("∫  " + self.t("integral"), lambda *_: (modal.dismiss(), self.calculus_dialog("integral"))),
            ("d/dx  " + self.t("derivative"), lambda *_: (modal.dismiss(), self.calculus_dialog("derivative"))),
            (self.t("statistics"), lambda *_: (modal.dismiss(), self.open_statistics())),
            (self.t("unit"), lambda *_: (modal.dismiss(), self.open_converter())),
            ("2D Graph", lambda *_: (modal.dismiss(), self.open_graph())),
            ("π  e  τ", lambda *_: (modal.dismiss(), self.set_display(self.display.text + "pi"))),
        ]
        for text, callback in options:
            b = NeonButton(text=text, fill=PURPLE, font_size=sp(12))
            b.bind(on_release=callback)
            grid.add_widget(b)
        panel.add_widget(grid)
        close = NeonButton(text=self.t("close"), fill=KEY, size_hint_y=None, height=dp(42))
        close.bind(on_release=modal.dismiss)
        panel.add_widget(close)
        modal.add_widget(panel)
        modal.open()

    def _popup(self, title, content, height=0.75):
        popup = Popup(title=title, content=content, size_hint=(0.94, height))
        popup.open()
        return popup

    def calculus_dialog(self, kind):
        if spx is None:
            self.status.text = self.t("sympy_missing")
            return
        content = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        expr = TextInput(text="x**2 + 3*x", multiline=False, size_hint_y=None, height=dp(44))
        content.add_widget(self.label(self.t("enter_expr"), size_hint_y=None, height=dp(25)))
        content.add_widget(expr)
        lower = upper = None
        if kind == "integral":
            bounds = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(42))
            lower = TextInput(text="0", multiline=False, hint_text=self.t("lower"))
            upper = TextInput(text="5", multiline=False, hint_text=self.t("upper"))
            bounds.add_widget(lower)
            bounds.add_widget(upper)
            content.add_widget(bounds)
        result = self.label("Result")
        content.add_widget(result)

        def compute(*_):
            try:
                raw = expr.text.strip().replace("^", "**")
                if not raw or not re.fullmatch(r"[0-9xX+\-*/(). \t_a-zA-Z]+", raw):
                    raise ValueError("Invalid characters")
                x = spx.Symbol("x")
                local = {n: getattr(spx, n) for n in ("sin", "cos", "tan", "sqrt", "log", "exp")}
                local["x"] = x
                symbolic = spx.sympify(raw, locals=local)
                if kind == "derivative":
                    answer = spx.diff(symbolic, x)
                    result.text = str(answer) + "\n≈ " + str(spx.N(answer, 12))
                    self.add_history("d/dx(" + raw + ") = " + str(answer))
                else:
                    a, b = float(lower.text), float(upper.text)
                    answer = spx.integrate(symbolic, (x, a, b))
                    result.text = str(answer) + "\n≈ " + str(spx.N(answer, 12))
                    self.add_history("Integral[" + str(a) + "," + str(b) + "] " + raw + " = " + str(answer))
            except Exception as exc:
                result.text = self.t("error") + str(exc)[:70]
        run = NeonButton(text=self.t("calculate"), fill=PURPLE, size_hint_y=None, height=dp(42))
        run.bind(on_release=compute)
        content.add_widget(run)
        close = NeonButton(text=self.t("close"), fill=KEY, size_hint_y=None, height=dp(40))
        content.add_widget(close)
        popup = self._popup(self.t("calculus"), content, 0.78)
        close.bind(on_release=popup.dismiss)

    def open_graph(self, *_):
        content = BoxLayout(orientation="vertical", padding=dp(9), spacing=dp(7))
        content.add_widget(self.label(self.t("graph_hint"), color=MUTED,
                                      size_hint_y=None, height=dp(27), font_size=sp(11)))
        expr = TextInput(text="x**2", multiline=False, size_hint_y=None, height=dp(43),
                         hint_text=self.t("function"))
        content.add_widget(expr)
        bounds = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(40))
        xmin = TextInput(text="-10", multiline=False, hint_text=self.t("x_min"))
        xmax = TextInput(text="10", multiline=False, hint_text=self.t("x_max"))
        bounds.add_widget(xmin)
        bounds.add_widget(xmax)
        content.add_widget(bounds)
        graph = GraphView(self, size_hint_y=1)
        content.add_widget(graph)
        info = self.label("y = x²", color=MUTED, size_hint_y=None, height=dp(22), font_size=sp(11))
        content.add_widget(info)

        def plot(*_):
            try:
                raw = expr.text.strip()
                a, b = float(xmin.text), float(xmax.text)
                if not raw or not -1e5 < a < b < 1e5:
                    raise ValueError("Check expression and X range")
                # Validate expression structure before graph sampling.
                self.safe_eval(raw, 0.25)
                fn = lambda x: float(self.safe_eval(raw, x))
                graph.set_graphs([fn], a, b)
                info.text = "y = " + raw
            except Exception as exc:
                info.text = self.t("graph_error") + str(exc)[:60]
        buttons = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(42))
        plot_button = NeonButton(text=self.t("plot"), fill=PURPLE)
        close = NeonButton(text=self.t("close"), fill=KEY)
        plot_button.bind(on_release=plot)
        buttons.add_widget(plot_button)
        buttons.add_widget(close)
        content.add_widget(buttons)
        popup = self._popup(self.t("graph_title"), content, 0.88)
        close.bind(on_release=popup.dismiss)
        Clock.schedule_once(plot, 0.2)

    def load_history(self):
        try:
            with open(self.history_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.history = data[-300:] if isinstance(data, list) else []
        except Exception:
            self.history = []

    def save_history(self):
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(self.history_path, "w", encoding="utf-8") as f:
                json.dump(self.history[-300:], f, ensure_ascii=False, indent=2)
        except OSError:
            self.status.text = "Could not save history"

    def add_history(self, text):
        self.history.append({"text": text, "time": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.history = self.history[-300:]
        self.save_history()

    def show_history(self, *_):
        content = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        if not self.history:
            content.add_widget(self.label(self.t("no_history")))
        else:
            scroll = ScrollView()
            items = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
            items.bind(minimum_height=items.setter("height"))
            for item in reversed(self.history):
                line = item.get("text", "") if isinstance(item, dict) else str(item)
                stamp = item.get("time", "") if isinstance(item, dict) else ""
                b = NeonButton(text=line + ("\n" + stamp if stamp else ""),
                               fill=KEY, size_hint_y=None, height=dp(55), font_size=sp(11))
                b.bind(on_release=lambda inst, value=line: self.load_history_item(value))
                items.add_widget(b)
            scroll.add_widget(items)
            content.add_widget(scroll)
        buttons = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(42))
        clear = NeonButton(text=self.t("clear"), fill=DANGER)
        close = NeonButton(text=self.t("close"), fill=PURPLE)
        buttons.add_widget(clear)
        buttons.add_widget(close)
        content.add_widget(buttons)
        popup = self._popup(self.t("history"), content, 0.82)
        clear.bind(on_release=lambda *_: self.clear_history(popup))
        close.bind(on_release=popup.dismiss)

    def load_history_item(self, line):
        self.set_display(line.split(" = ")[0])
        self.just_calculated = False

    def clear_history(self, popup):
        self.history = []
        self.save_history()
        popup.dismiss()
        self.status.text = self.t("clear")

    def memory_action(self, key):
        try:
            if key == "MC":
                self.memory = 0.0
                self.status.text = self.t("memory_clear")
            elif key == "MR":
                self.set_display((self.display.text if self.display.text != "0" else "") + str(self.memory))
            elif key == "M+":
                self.memory += float(self.safe_eval(self.display.text))
                self.status.text = self.t("memory_add")
            elif key == "M-":
                self.memory -= float(self.safe_eval(self.display.text))
                self.status.text = self.t("memory_sub")
            elif key == "COPY":
                Clipboard.copy(self.display.text)
                self.status.text = self.t("display_copy")
        except Exception as exc:
            self.status.text = self.t("error") + str(exc)[:45]

    def open_statistics(self, *_):
        content = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        values = TextInput(text="1, 2, 3, 4, 5", multiline=False,
                           size_hint_y=None, height=dp(43))
        content.add_widget(self.label(self.t("stats_hint"), size_hint_y=None, height=dp(25)))
        content.add_widget(values)
        result = self.label("Mean • Median • Mode • Standard deviation")
        content.add_widget(result)
        def calculate(*_):
            try:
                nums = [float(v.strip()) for v in values.text.split(",") if v.strip()]
                if not nums:
                    raise ValueError()
                result.text = (f"Count: {len(nums)}  Sum: {sum(nums):g}\n"
                               f"Mean: {statistics.mean(nums):g}\n"
                               f"Median: {statistics.median(nums):g}\n"
                               f"Mode(s): {statistics.multimode(nums)}\n"
                               f"Std dev: {statistics.pstdev(nums):g}\n"
                               f"Variance: {statistics.pvariance(nums):g}\n"
                               f"Min: {min(nums):g}  Max: {max(nums):g}")
            except Exception:
                result.text = self.t("invalid")
        run = NeonButton(text=self.t("calculate"), fill=PURPLE, size_hint_y=None, height=dp(42))
        close = NeonButton(text=self.t("close"), fill=KEY, size_hint_y=None, height=dp(40))
        run.bind(on_release=calculate)
        content.add_widget(run)
        content.add_widget(close)
        popup = self._popup(self.t("statistics"), content, 0.78)
        close.bind(on_release=popup.dismiss)

    def open_converter(self, *_):
        units = {
            "Length": {"Meter": 1.0, "Kilometer": 1000.0, "Centimeter": .01,
                       "Millimeter": .001, "Mile": 1609.344, "Foot": .3048, "Inch": .0254},
            "Mass": {"Kilogram": 1.0, "Gram": .001, "Milligram": .000001,
                     "Pound": .45359237, "Ounce": .028349523125},
            "Time": {"Second": 1.0, "Minute": 60.0, "Hour": 3600.0, "Day": 86400.0},
            "Speed": {"m/s": 1.0, "km/h": 1 / 3.6, "mph": .44704}
        }
        content = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        category = Spinner(text="Length", values=list(units), size_hint_y=None, height=dp(42))
        amount = TextInput(text="1", multiline=False, size_hint_y=None, height=dp(42))
        source = Spinner(text="Meter", values=list(units["Length"]), size_hint_y=None, height=dp(42))
        target = Spinner(text="Kilometer", values=list(units["Length"]), size_hint_y=None, height=dp(42))
        output = self.label("Result", color=(.3, .85, .82, 1))
        def update_units(*_):
            choices = list(units[category.text])
            source.values, target.values = choices, choices
            source.text, target.text = choices[0], choices[1] if len(choices) > 1 else choices[0]
        category.bind(text=update_units)
        def convert(*_):
            try:
                v = float(amount.text)
                ans = v * units[category.text][source.text] / units[category.text][target.text]
                output.text = f"{v:g} {source.text} = {ans:.10g} {target.text}"
            except Exception:
                output.text = self.t("invalid")
        for w in (category, amount, source, target, output):
            content.add_widget(w)
        run = NeonButton(text="CONVERT", fill=PURPLE, size_hint_y=None, height=dp(42))
        close = NeonButton(text=self.t("close"), fill=KEY, size_hint_y=None, height=dp(40))
        run.bind(on_release=convert)
        content.add_widget(run)
        content.add_widget(close)
        popup = self._popup(self.t("unit"), content, 0.80)
        close.bind(on_release=popup.dismiss)


if __name__ == "__main__":
    NebulaXUltraV3().run()
