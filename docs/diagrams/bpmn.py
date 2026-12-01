"""BPMN-діаграми PitWall Analytics (AS-IS, TO-BE, ETL), компактне компонування.

Запуск: python bpmn.py  ->  bpmn_as_is.png, bpmn_to_be.png, bpmn_etl.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

plt.rcParams["font.family"] = "DejaVu Sans"
TW, TH, ER = 2.3, 1.15, 0.36          # ширина/висота задачі, радіус події
INK, MSG = "#1f2937", "#475569"


class Diagram:
    def __init__(self, w, h, title):
        self.fig, self.ax = plt.subplots(figsize=(w * 0.62, h * 0.62))
        self.ax.set_xlim(-0.2, w); self.ax.set_ylim(h, -0.6); self.ax.axis("off")
        self.ax.text(w / 2, -0.25, title, ha="center", va="center", fontsize=12, weight="bold")
        self.el = {}

    # --- контейнери ---
    def pool(self, x, y, w, h, label, lanes=(), blackbox=False):
        ax = self.ax
        ax.add_patch(Rectangle((x, y), w, h, fill=blackbox, fc="#eef2f7", ec=INK, lw=1.4))
        ax.add_patch(Rectangle((x, y), 0.55, h, fill=True, fc="#e5e7eb", ec=INK, lw=1.4))
        ax.text(x + 0.27, y + h / 2, label, rotation=90, ha="center", va="center", fontsize=9, weight="bold")
        if blackbox:
            self.el[label] = ("pool", x, y, w, h)
        for ly, lh, lname in lanes:
            ax.add_patch(Rectangle((x + 0.55, ly), w - 0.55, lh, fill=False, ec=INK, lw=1))
            ax.add_patch(Rectangle((x + 0.55, ly), 0.45, lh, fill=True, fc="#f3f4f6", ec=INK, lw=1))
            ax.text(x + 0.775, ly + lh / 2, lname, rotation=90, ha="center", va="center", fontsize=8.5)

    # --- елементи ---
    def task(self, key, x, y, text):
        self.ax.add_patch(FancyBboxPatch((x - TW / 2, y - TH / 2), TW, TH, boxstyle="round,pad=0,rounding_size=0.18",
                                         fc="#eff6ff", ec="#1d4ed8", lw=1.3, zorder=3))
        self.ax.text(x, y, text, ha="center", va="center", fontsize=7.6, zorder=4, wrap=True)
        self.el[key] = ("task", x, y)

    def event(self, key, x, y, kind, label="", above=False):
        ax = self.ax
        lw = {"start": 1.4, "end": 3.2, "msg_catch": 1.3, "timer": 1.4, "msg_start": 1.4}[kind]
        fc = {"start": "#dcfce7", "timer": "#dcfce7", "msg_start": "#dcfce7", "end": "#fee2e2", "msg_catch": "#fef9c3"}[kind]
        ax.add_patch(Circle((x, y), ER, fc=fc, ec=INK, lw=lw, zorder=3))
        if kind == "msg_catch":
            ax.add_patch(Circle((x, y), ER - 0.07, fill=False, ec=INK, lw=1.0, zorder=4))
        if kind in ("msg_catch", "msg_start"):
            ax.add_patch(Rectangle((x - 0.17, y - 0.11), 0.34, 0.22, fill=False, ec=INK, lw=0.9, zorder=5))
            ax.plot([x - 0.17, x, x + 0.17], [y - 0.11, y + 0.02, y - 0.11], color=INK, lw=0.9, zorder=5)
        if kind == "timer":
            ax.add_patch(Circle((x, y), ER - 0.09, fill=False, ec=INK, lw=0.9, zorder=4))
            ax.plot([x, x], [y, y - 0.17], color=INK, lw=1, zorder=5); ax.plot([x, x + 0.12], [y, y], color=INK, lw=1, zorder=5)
        if label:
            if above:
                ax.text(x, y - ER - 0.1, label, ha="center", va="bottom", fontsize=7, zorder=4)
            else:
                ax.text(x, y + ER + 0.12, label, ha="center", va="top", fontsize=7, zorder=4)
        self.el[key] = ("event", x, y)

    def gateway(self, key, x, y, label=""):
        d = 0.48
        self.ax.add_patch(Polygon([(x, y - d), (x + d, y), (x, y + d), (x - d, y)], fc="#fef9c3", ec="#854d0e", lw=1.3, zorder=3))
        self.ax.text(x, y, "×", ha="center", va="center", fontsize=13, zorder=4, weight="bold")
        if label:
            self.ax.text(x, y - d - 0.08, label, ha="center", va="bottom", fontsize=7.3, zorder=4)
        self.el[key] = ("gw", x, y)

    # --- точки приєднання ---
    def port(self, key, side, dx=0.0):
        kind, x, y = self.el[key][:3]
        hw, hh = {"task": (TW / 2, TH / 2), "event": (ER, ER), "gw": (0.48, 0.48)}[kind]
        return {"l": (x - hw, y + dx), "r": (x + hw, y + dx), "t": (x + dx, y - hh), "b": (x + dx, y + hh)}[side]

    # --- потоки ---
    def flow(self, a, b, out="r", inn="l", via=None, label="", lpos=0.5):
        p0, p1 = self.port(a, out), self.port(b, inn)
        pts = [p0] + (via or self._route(p0, p1, out, inn)) + [p1]
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=INK, lw=1.2, zorder=2)
        self.ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2, mutation_scale=11), zorder=2)
        if label:
            i = max(0, int((len(pts) - 1) * lpos) - 0)
            (x0, y0), (x1, y1) = pts[i], pts[min(i + 1, len(pts) - 1)]
            self.ax.text((x0 + x1) / 2 + 0.08, (y0 + y1) / 2 - 0.08, label, fontsize=7.3, color="#111827", zorder=5,
                         bbox=dict(fc="white", ec="none", pad=0.5))

    @staticmethod
    def _route(p0, p1, out, inn):
        (x0, y0), (x1, y1) = p0, p1
        if abs(y0 - y1) < 1e-6 or abs(x0 - x1) < 1e-6:
            return []
        if out in "rl" and inn in "rl":
            xm = (x0 + x1) / 2
            return [(xm, y0), (xm, y1)]
        if out in "tb" and inn in "tb":
            ym = (y0 + y1) / 2
            return [(x0, ym), (x1, ym)]
        if out in "rl":
            return [(x1, y0)]
        return [(x0, y1)]

    def message(self, a, b, out, inn, dx_a=0.0, dx_b=0.0, label="", lside="r", ly=None):
        """Потік повідомлень (пунктир): кружок на початку, порожня стрілка в кінці."""
        def pt(key, side, dx):
            if self.el[key][0] == "pool":
                _, x, y, w, h = self.el[key]
                return (dx, y + h) if side == "b" else (dx, y)
            return self.port(key, side, dx)
        p0, p1 = pt(a, out, dx_a), pt(b, inn, dx_b)
        if abs(p0[0] - p1[0]) > 1e-6:
            pts = [p0, (p0[0], (p0[1] + p1[1]) / 2), (p1[0], (p0[1] + p1[1]) / 2), p1]
        else:
            pts = [p0, p1]
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=MSG, lw=1.1, ls=(0, (4, 3)), zorder=2)
        self.ax.add_patch(Circle(p0, 0.09, fc="white", ec=MSG, lw=1, zorder=6))
        self.ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", fc="white", ec=MSG, lw=1.1, mutation_scale=12), zorder=6)
        if label:
            mx, my = pts[-2] if len(pts) > 2 else ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            self.ax.text(mx + (0.1 if lside == "r" else -0.1), ly if ly is not None else (p0[1] + p1[1]) / 2, label,
                         fontsize=6.8, color=MSG, ha="left" if lside == "r" else "right", va="center", zorder=6, style="italic")

    def save(self, path):
        self.fig.tight_layout()
        self.fig.savefig(path, dpi=200, bbox_inches="tight")
        plt.close(self.fig)
        print("saved", path)


# ===================== AS-IS =====================
GAP = 1.75                     # середина проміжку між пулами (для підписів повідомлень)
U, L = 3.65, 5.75              # ряди доріжки журналіста
EU, EL = 8.05, 9.55            # ряди доріжки редактора
LANES = [(2.3, 4.7, "Спортивний журналіст"), (7.0, 3.6, "Редактор")]


def return_loop(d, src, dst, x_turn, y_turn):
    """Повернення на доопрацювання: з верху src угору, ліворуч, униз у верх dst."""
    p0 = d.port(src, "t"); p1 = d.port(dst, "t", x_turn - d.el[dst][1])
    d.ax.plot([p0[0], p0[0], p1[0], p1[0]], [p0[1], y_turn, y_turn, p1[1]], color=INK, lw=1.2, zorder=2)
    d.ax.annotate("", xy=p1, xytext=(p1[0], p1[1] - 0.4), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2, mutation_scale=11))


d = Diagram(21.6, 10.9, "BPMN AS-IS: підготовка аналітичного прев'ю до Гран-прі (без інформаційної системи)")
d.pool(0, 0, 21.3, 1.2, "", blackbox=True)
d.ax.text(10.65, 0.6, "Зовнішні джерела (сайти статистики, Wikipedia, архіви погоди)", ha="center", va="center", fontsize=9, weight="bold")
d.el["SRC"] = ("pool", 0, 0, 21.3, 1.2)
d.pool(0, 2.3, 21.3, 8.3, "Редакція", lanes=LANES)
d.event("S", 1.95, U, "start", "Отримано\nзавдання", above=True)
d.task("T1", 3.8, U, "Знайти результати\nминулих гонок\nна трасі")
d.task("T2", 5.75, L, "Скопіювати таблиці\nв Excel вручну")
d.task("T3", 7.7, U, "Знайти архів погоди\nна дати гонок")
d.task("T4", 9.65, L, "Вручну порахувати\nстатистику (поул →\nперемога, піт-стопи)")
d.task("T5", 11.6, U, "Побудувати графіки")
d.task("T6", 13.55, L, "Написати текст\nпрев'ю")
d.task("T7", 15.5, EU, "Перевірити факти\nта цифри")
d.gateway("G", 17.45, EU, "Є помилки?")
d.task("T8", 18.75, L, "Виправити помилки\nу цифрах")
d.task("T9", 18.75, EL, "Опублікувати\nматеріал")
d.event("E", 20.55, EL, "end", "") 
d.ax.text(20.55, EL - 0.5, "Прев'ю\nопубліковано", ha="center", va="bottom", fontsize=7)
d.flow("S", "T1")
d.flow("T1", "T2", "r", "t", via=[(5.75, U)])
d.flow("T2", "T3", "r", "b", via=[(7.7, L)])
d.flow("T3", "T4", "r", "t", via=[(9.65, U)])
d.flow("T4", "T5", "r", "b", via=[(11.6, L)])
d.flow("T5", "T6", "r", "t", via=[(13.55, U)])
d.flow("T6", "T7", "b", "l", via=[(13.55, EU)])
d.flow("T7", "G", "r", "l")
d.flow("G", "T8", "t", "l", via=[(17.45, L)], label="так", lpos=0.0)
return_loop(d, "T8", "T7", 16.1, 4.45)
d.flow("G", "T9", "b", "l", via=[(17.45, EL)], label="ні", lpos=0.0)
d.flow("T9", "E", "r", "l")
# повідомлення до джерел — в обидва боки (запит / відповідь)
d.message("T1", "SRC", "t", "b", dx_a=-0.45, dx_b=3.35, label="запит\nрезультатів", lside="l", ly=GAP)
d.message("SRC", "T1", "b", "t", dx_a=4.25, dx_b=0.45, label="таблиці\nрезультатів", ly=GAP)
d.message("T3", "SRC", "t", "b", dx_a=-0.45, dx_b=7.25, label="запит\nпогоди", lside="l", ly=GAP)
d.message("SRC", "T3", "b", "t", dx_a=8.15, dx_b=0.45, label="архівні\nдані", ly=GAP)
d.save("bpmn_as_is.png")

# ===================== TO-BE =====================
d = Diagram(21.6, 10.9, "BPMN TO-BE: підготовка аналітичного прев'ю з інформаційною системою PitWall Analytics")
d.pool(0, 0, 21.3, 1.2, "", blackbox=True)
d.ax.text(10.65, 0.6, "ІС PitWall Analytics (дашборд + REST API + база даних)", ha="center", va="center", fontsize=9, weight="bold")
d.el["SYS"] = ("pool", 0, 0, 21.3, 1.2)
d.pool(0, 2.3, 21.3, 8.3, "Редакція", lanes=LANES)
d.event("S", 1.95, U, "start", "Отримано\nзавдання", above=True)
d.task("J1", 3.8, U, "Відкрити дашборд,\nобрати сезон\nі трасу")
d.event("IC", 5.9, U, "msg_catch", "Отримано таблиці\nта графіки")
d.task("J2", 7.8, L, "Переглянути статистику\nтраси, форму пілотів,\nвплив погоди")
d.task("J3", 9.75, U, "Експортувати\nграфіки і таблиці")
d.task("J4", 11.7, L, "Написати текст\nпрев'ю")
d.task("E1", 13.8, EU, "Звірити цифри\nз даними системи")
d.gateway("G", 15.75, EU, "Є зауваження?")
d.task("J5", 17.5, L, "Виправити текст")
d.task("E2", 17.5, EL, "Опублікувати\nматеріал")
d.event("E", 19.4, EL, "end", "")
d.ax.text(19.4, EL + 0.5, "Прев'ю\nопубліковано", ha="center", va="top", fontsize=7)
d.flow("S", "J1")
d.flow("J1", "IC")
d.flow("IC", "J2", "r", "t", via=[(7.8, U)])
d.flow("J2", "J3", "r", "b", via=[(9.75, L)])
d.flow("J3", "J4", "r", "t", via=[(11.7, U)])
d.flow("J4", "E1", "b", "l", via=[(11.7, EU)])
d.flow("E1", "G", "r", "l")
d.flow("G", "J5", "t", "l", via=[(15.75, L)], label="так", lpos=0.0)
return_loop(d, "J5", "E1", 14.6, 4.45)
d.flow("G", "E2", "b", "l", via=[(15.75, EL)], label="ні", lpos=0.0)
d.flow("E2", "E", "r", "l")
# повідомлення до системи — в обидва боки
d.message("J1", "SYS", "t", "b", dx_a=0.0, dx_b=3.8, label="запит\n(сезон, траса)", lside="l", ly=GAP)
d.message("SYS", "IC", "b", "t", dx_a=5.9, dx_b=0.0, label="таблиці\nта графіки", ly=GAP)
d.message("E1", "SYS", "t", "b", dx_a=-0.6, dx_b=13.2, label="запит даних\nдля перевірки", lside="l", ly=GAP)
d.message("SYS", "E1", "b", "t", dx_a=14.0, dx_b=0.2, label="дані\nзапиту", ly=GAP)
d.save("bpmn_to_be.png")

# ===================== ETL (окремий процес) =====================
d = Diagram(14.5, 6.2, "BPMN: оновлення даних у PitWall Analytics (ETL)")
d.pool(0, 0, 14.2, 1.1, "", blackbox=True)
d.ax.text(7.1, 0.55, "Open-Meteo Historical Weather API", ha="center", va="center", fontsize=9, weight="bold")
d.el["OM"] = ("pool", 0, 0, 14.2, 1.1)
d.pool(0, 1.9, 14.2, 3.9, "ІС PitWall Analytics", lanes=[(1.9, 3.9, "ETL-контейнер")])
Y = 4.1
d.event("S", 1.9, Y, "timer", "Після кожного\nетапу")
d.task("A", 3.9, Y, "Імпортувати нові\nCSV результатів")
d.task("B", 6.6, Y, "Отримати погоду\nдля нових гонок")
d.task("C", 9.3, Y, "Перевірити якість\nданих (DQ1–DQ4)")
d.event("E", 11.6, Y, "end", "Дані\nоновлено")
d.flow("S", "A"); d.flow("A", "B"); d.flow("B", "C"); d.flow("C", "E")
d.message("B", "OM", "t", "b", dx_a=-0.45, dx_b=6.15, label="запит (координати,\nдата гонки)", lside="l")
d.message("OM", "B", "b", "t", dx_a=7.05, dx_b=0.45, label="добова\nпогода")
d.save("bpmn_etl.png")
