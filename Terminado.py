import serial
import time
import math

import tkinter as tk
from tkinter import ttk

from datetime import datetime
import threading


# ─────────────────────────────────────────────
#  COLORES
# ─────────────────────────────────────────────
BG_DARK      = "#0a0e1a"
BG_CARD      = "#0d1321"
BG_CARD2     = "#111827"
BORDER_BLUE  = "#1e3a5f"
ACCENT_CYAN  = "#00d4ff"
ACCENT_GREEN = "#00ff88"
ACCENT_RED   = "#ff3333"
ACCENT_AMBER = "#ffaa00"
TEXT_WHITE   = "#ffffff"
TEXT_GRAY    = "#8899aa"
TEXT_DIM     = "#445566"
GRID_COLOR   = "#1a2535"
LIMIT_RED    = "#ff4444"
LINE_GREEN   = "#00e676"


# ─────────────────────────────────────────────
#  CANVAS GAUGE (semicírculo)
# ─────────────────────────────────────────────
class GaugeCanvas(tk.Canvas):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_CARD, highlightthickness=0, **kw)
        self._temp   = 0.0
        self._limit  = 50.0
        self.bind("<Configure>", lambda e: self._draw())

    def set_temp(self, t, limit=50.0):
        self._temp  = t
        self._limit = limit
        self._draw()

    def _draw(self):
        self.delete("all")
        W = self.winfo_width()
        H = self.winfo_height()
        if W < 10 or H < 10:
            return

        cx = W // 2
        cy = int(H * 0.62)
        r  = int(min(W, H) * 0.40)

        # Arco de fondo gris
        self._arc(cx, cy, r, 180, 0, "#1a2535", 18)

        # Arco de color según temperatura (de verde a rojo)
        pct = max(0, min(1, self._temp / 100))
        end_angle = 180 - pct * 180          # 180 → 0 de izq a der
        # Gradiente: verde → amarillo → naranja → rojo
        color = self._temp_color(pct)
        self._arc(cx, cy, r, 180, end_angle, color, 18)

        # Texto temperatura
        self.create_text(cx, cy - 10,
                         text=f"{self._temp:.1f} °C",
                         font=("Consolas", 26, "bold"),
                         fill=color)
        # Texto límite
        self.create_text(cx, cy + 22,
                         text=f"Límite: {self._limit:.1f} °C",
                         font=("Segoe UI", 10),
                         fill=TEXT_GRAY)
        # Etiquetas 0 y 100
        lx1 = cx - r - 6
        lx2 = cx + r + 6
        self.create_text(lx1, cy + 18, text="0 °C",   font=("Segoe UI", 9), fill=TEXT_GRAY)
        self.create_text(lx2, cy + 18, text="100 °C", font=("Segoe UI", 9), fill=TEXT_GRAY)

    def _arc(self, cx, cy, r, start, end, color, width):
        """Dibuja arco de start° a end° (ángulos estilo matemático)."""
        x0, y0 = cx - r, cy - r
        x1, y1 = cx + r, cy + r
        extent = end - start
        if extent == 0:
            return
        self.create_arc(x0, y0, x1, y1,
                        start=start, extent=extent,
                        style=tk.ARC, outline=color, width=width)

    @staticmethod
    def _temp_color(pct):
        if pct < 0.5:
            # verde → amarillo
            r = int(255 * pct * 2)
            g = 255
        else:
            # amarillo → rojo
            r = 255
            g = int(255 * (1 - (pct - 0.5) * 2))
        return f"#{r:02x}{g:02x}00"


# ─────────────────────────────────────────────
#  CANVAS GRÁFICA
# ─────────────────────────────────────────────
class GraphCanvas(tk.Canvas):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_DARK, highlightthickness=0, **kw)
        self._data  = []          # lista de temperaturas
        self._limit = 50.0
        self.bind("<Configure>", lambda e: self._draw())

    def add_point(self, temp, limit):
        self._limit = limit
        self._data.append(temp)
        if len(self._data) > 200:
            self._data = self._data[-200:]
        self._draw()

    def clear(self):
        self._data = []
        self._draw()

    def _draw(self):
        self.delete("all")
        W = self.winfo_width()
        H = self.winfo_height()
        if W < 20 or H < 20:
            return

        PAD_L, PAD_R, PAD_T, PAD_B = 52, 16, 16, 40
        gw = W - PAD_L - PAD_R
        gh = H - PAD_T - PAD_B

        # Fondo de la gráfica
        self.create_rectangle(PAD_L, PAD_T, PAD_L + gw, PAD_T + gh,
                              fill=BG_DARK, outline=BORDER_BLUE)

        # Rejilla horizontal
        for i, val in enumerate([0, 20, 40, 60, 80, 100]):
            y = PAD_T + gh - int(val / 100 * gh)
            self.create_line(PAD_L, y, PAD_L + gw, y,
                             fill=GRID_COLOR, dash=(4, 4))
            self.create_text(PAD_L - 6, y,
                             text=str(val), font=("Consolas", 8),
                             fill=TEXT_GRAY, anchor="e")

        # Etiqueta eje Y
        self.create_text(14, PAD_T + gh // 2,
                         text="Temperatura (°C)", font=("Segoe UI", 8),
                         fill=TEXT_GRAY, angle=90)

        # Etiqueta eje X
        self.create_text(PAD_L + gw // 2, H - 10,
                         text="Tiempo", font=("Segoe UI", 8), fill=TEXT_GRAY)

        # Marcas de tiempo
        time_labels = ["00:00","00:10","00:20","00:30","00:40","00:50","01:00"]
        for i, lbl in enumerate(time_labels):
            x = PAD_L + int(i / (len(time_labels) - 1) * gw)
            self.create_line(x, PAD_T + gh, x, PAD_T + gh + 4, fill=TEXT_GRAY)
            self.create_text(x, PAD_T + gh + 12,
                             text=lbl, font=("Consolas", 8), fill=TEXT_GRAY)

        # Línea de límite
        ly = PAD_T + gh - int(self._limit / 100 * gh)
        self.create_line(PAD_L, ly, PAD_L + gw, ly,
                         fill=LIMIT_RED, dash=(6, 4), width=1)
        self.create_text(PAD_L + gw - 6, ly - 8,
                         text=f"LÍMITE: {self._limit:.0f} °C",
                         font=("Consolas", 8, "bold"),
                         fill=LIMIT_RED, anchor="e")

        # Línea de temperatura
        if len(self._data) >= 2:
            n   = len(self._data)
            pts = []
            for i, t in enumerate(self._data):
                x = PAD_L + int(i / (n - 1) * gw)
                y = PAD_T + gh - int(max(0, min(100, t)) / 100 * gh)
                pts.append((x, y))

            # Área rellena (polígono translúcido con stipple)
            poly_pts = [PAD_L, PAD_T + gh] + [c for p in pts for c in p] + [PAD_L + gw, PAD_T + gh]
            self.create_polygon(poly_pts, fill="#003322", outline="", stipple="gray25")

            # Línea principal
            flat = [c for p in pts for c in p]
            self.create_line(*flat, fill=LINE_GREEN, width=2, smooth=True)


# ─────────────────────────────────────────────
#  VENTILADOR ANIMADO
# ─────────────────────────────────────────────
class FanCanvas(tk.Canvas):
    def __init__(self, parent, size=70, **kw):
        super().__init__(parent, width=size, height=size,
                         bg=BG_CARD, highlightthickness=0, **kw)
        self._size    = size
        self._angle   = 0
        self._active  = False
        self._job     = None
        self._draw()

    def set_active(self, val):
        self._active = val
        if val:
            self._spin()
        else:
            if self._job:
                self.after_cancel(self._job)
                self._job = None
            self._draw()

    def _spin(self):
        self._angle = (self._angle + 12) % 360
        self._draw()
        self._job = self.after(40, self._spin)

    def _draw(self):
        self.delete("all")
        s  = self._size
        cx = s // 2
        cy = s // 2
        r  = s // 2 - 4
        color = ACCENT_GREEN if self._active else "#334455"

        # Círculo borde
        self.create_oval(cx - r, cy - r, cx + r, cy + r,
                         outline=color, width=2)

        # Aspas (4 elipses rotadas)
        for i in range(4):
            a = math.radians(self._angle + i * 90)
            bx = cx + int(r * 0.38 * math.cos(a))
            by = cy + int(r * 0.38 * math.sin(a))
            pr = int(r * 0.38)
            pr2 = int(r * 0.15)
            self.create_oval(bx - pr, by - pr2, bx + pr, by + pr2,
                             fill=color, outline="")

        # Centro
        self.create_oval(cx - 5, cy - 5, cx + 5, cy + 5,
                         fill=color, outline="")

# ─────────────────────────────────────────────
#  APLICACIÓN PRINCIPAL
# ─────────────────────────────────────────────
class ThermalApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Control Térmico del Procesador - Tiempo Real")
        self.configure(bg=BG_DARK)
        self.resizable(True, True)
        self.geometry("860x780")

        # Estado interno
        self._connected   = False
        self._reading     = False
        self._fan_on      = False
        self._temp_limit  = tk.DoubleVar(value=50.0)
        self._current_temp = 0.0
        self._sim_thread  = None
        self._selected_port = tk.StringVar(value="COM3")

        # 🔥 NECESARIO (Arduino + Newton)
        self.ser = None
        self._t0 = None
        self._t_start = None
        self._k = 0.05

        self._build_ui()

    # ─── UI ───────────────────────────────────
    def _build_ui(self):
        self._build_header()

        row1 = tk.Frame(self, bg=BG_DARK)
        row1.pack(fill="x", padx=12, pady=(0, 8))

        self._build_connection_card(row1)
        self._build_temp_card(row1)
        self._build_fan_card(row1)

        row2 = tk.Frame(self, bg=BG_DARK)
        row2.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        self._build_graph_card(row2)
        self._build_controls_card(row2)

        self._build_console(self)

        self._build_footer()

    # ── Header ──
    def _build_header(self):
        hdr = tk.Frame(self, bg=BG_DARK)
        hdr.pack(fill="x", padx=12, pady=8)

        # Icono CPU
        cpu_lbl = tk.Label(hdr, text="🖥", font=("Segoe UI Emoji", 36),
                           bg=BG_DARK, fg=ACCENT_CYAN)
        cpu_lbl.pack(side="left", padx=8)

        center = tk.Frame(hdr, bg=BG_DARK)
        center.pack(side="left", expand=True)

        tk.Label(center, text="CONTROL TÉRMICO",
                 font=("Consolas", 22, "bold"),
                 fg=ACCENT_GREEN, bg=BG_DARK).pack()

        # 🔥 CAMBIO (ya no es simulación)
        tk.Label(center,
                 text="Sistema en Tiempo Real con Arduino y Modelo de Newton",
                 font=("Segoe UI", 9), fg=TEXT_GRAY, bg=BG_DARK).pack()

        fan_lbl = tk.Label(hdr, text="🌀", font=("Segoe UI Emoji", 36),
                           bg=BG_DARK, fg=ACCENT_CYAN)
        fan_lbl.pack(side="right", padx=8)

        # ── Card helper ──
    def _card(self, parent, title, icon="", side="left",
            fill="both", expand=False, width=None):
        outer = tk.Frame(parent, bg=BORDER_BLUE)
        if width:
            outer.pack(side=side, fill=fill, expand=expand,
                    padx=4, pady=4, ipadx=1, ipady=1)
            outer.pack_propagate(False)
            outer.configure(width=width)
        else:
            outer.pack(side=side, fill=fill, expand=expand,
                    padx=4, pady=4, ipadx=1, ipady=1)

        inner = tk.Frame(outer, bg=BG_CARD)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        hdr = tk.Frame(inner, bg=BG_CARD)
        hdr.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(hdr, text=f"{icon}  {title}",
                font=("Segoe UI", 10, "bold"),
                fg=ACCENT_CYAN, bg=BG_CARD).pack(side="left")

        return inner


    # ── Conexión ──
    def _build_connection_card(self, parent):
        from serial.tools import list_ports  # 🔥 nuevo

        card = self._card(parent, "CONEXIÓN", "⚙", side="left",
                        fill="y", expand=False)
        card.configure(width=220)

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", padx=12, pady=4)

        tk.Label(body, text="Puerto Serial:", font=("Segoe UI", 9),
                fg=TEXT_WHITE, bg=BG_CARD).pack(anchor="w")

        # 🔥 detección automática
        ports = [p.device for p in list_ports.comports()]
        if not ports:
            ports = ["COM3"]

        combo = ttk.Combobox(body, textvariable=self._selected_port,
                            values=ports, width=18, state="readonly")
        combo.pack(anchor="w", pady=(2, 8))
        self._style_combobox(combo)

        btn_row = tk.Frame(body, bg=BG_CARD)
        btn_row.pack(fill="x")

        self._btn_connect = tk.Button(
            btn_row, text="CONECTAR",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT_GREEN, fg=BG_DARK, relief="flat",
            padx=8, pady=4, cursor="hand2",
            command=self._toggle_connect)
        self._btn_connect.pack(side="left", padx=(0, 4))

        self._btn_disconnect = tk.Button(
            btn_row, text="DESCONECTAR",
            font=("Segoe UI", 9, "bold"),
            bg="#334455", fg=TEXT_WHITE, relief="flat",
            padx=8, pady=4, cursor="hand2",
            command=self._disconnect)
        self._btn_disconnect.pack(side="left")

        status_row = tk.Frame(body, bg=BG_CARD)
        status_row.pack(fill="x", pady=(10, 4))

        tk.Label(status_row, text="Estado:", font=("Segoe UI", 9),
                fg=TEXT_WHITE, bg=BG_CARD).pack(side="left")

        self._status_dot = tk.Label(status_row, text="●",
                                    font=("Segoe UI", 12),
                                    fg="#334455", bg=BG_CARD)
        self._status_dot.pack(side="left", padx=4)

        self._status_lbl = tk.Label(status_row, text="Desconectado",
                                    font=("Segoe UI", 9),
                                    fg=TEXT_GRAY, bg=BG_CARD)
        self._status_lbl.pack(side="left")


    @staticmethod
    def _style_combobox(cb):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TCombobox",
                        fieldbackground=BG_CARD2,
                        background=BG_CARD2,
                        foreground=TEXT_WHITE,
                        selectbackground=BG_CARD2,
                        selectforeground=TEXT_WHITE,
                        arrowcolor=ACCENT_CYAN)


    # ── Temperatura ──
    def _build_temp_card(self, parent):
        card = self._card(parent, "TEMPERATURA ACTUAL", "🌡",
                        side="left", fill="both", expand=True)

        self._gauge = GaugeCanvas(card, height=160)
        self._gauge.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._gauge.set_temp(0, self._temp_limit.get())


    # ── Ventilador ──
    def _build_fan_card(self, parent):
        card = self._card(parent, "VENTILADOR", "💨",
                        side="left", fill="y", expand=False)
        card.configure(width=200)

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", padx=12, pady=4)

        self._fan_status_lbl = tk.Label(body, text="APAGADO",
                                        font=("Consolas", 16, "bold"),
                                        fg=TEXT_GRAY, bg=BG_CARD)
        self._fan_status_lbl.pack()

        fan_row = tk.Frame(body, bg=BG_CARD)
        fan_row.pack(pady=6)

        self._fan_canvas = FanCanvas(fan_row, size=80)
        self._fan_canvas.pack()

        tk.Label(body,
                text="El ventilador se activa\nautomáticamente al superar\nel límite de temperatura.",
                font=("Segoe UI", 8), fg=TEXT_GRAY, bg=BG_CARD,
                justify="center").pack(pady=4)
        # ── Gráfica ──
    def _build_graph_card(self, parent):
        card = self._card(parent, "GRÁFICA DE TEMPERATURA", "📈",
                        side="left", fill="both", expand=True)

        btn_row = tk.Frame(card, bg=BG_CARD)
        btn_row.pack(fill="x", padx=10, pady=(0, 4))

        tk.Button(btn_row, text="LIMPIAR GRÁFICA",
                font=("Segoe UI", 8, "bold"),
                bg=BORDER_BLUE, fg=ACCENT_CYAN, relief="flat",
                padx=6, pady=3, cursor="hand2",
                command=self._clear_graph).pack(side="right")

        self._graph = GraphCanvas(card)
        self._graph.pack(fill="both", expand=True, padx=8, pady=(0, 8))


    # ── Controles ──
    def _build_controls_card(self, parent):
        card = self._card(parent, "CONTROLES", "⚙",
                        side="left", fill="y", expand=False)
        card.configure(width=180)

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill="both", padx=12, pady=4)

        tk.Label(body, text="Temperatura Límite (°C):",
                font=("Segoe UI", 9), fg=TEXT_WHITE, bg=BG_CARD).pack(anchor="w")

        limit_row = tk.Frame(body, bg=BG_CARD)
        limit_row.pack(pady=6)

        tk.Button(limit_row, text="−", font=("Consolas", 14, "bold"),
                bg=BG_CARD2, fg=TEXT_WHITE, relief="flat",
                width=2, cursor="hand2",
                command=lambda: self._change_limit(-1)).pack(side="left")

        self._limit_lbl = tk.Label(limit_row,
                                text=f"{self._temp_limit.get():.1f}",
                                font=("Consolas", 14, "bold"),
                                fg=TEXT_WHITE, bg=BG_CARD2,
                                width=6, relief="flat")
        self._limit_lbl.pack(side="left", padx=4)

        tk.Button(limit_row, text="+", font=("Consolas", 14, "bold"),
                bg=BG_CARD2, fg=TEXT_WHITE, relief="flat",
                width=2, cursor="hand2",
                command=lambda: self._change_limit(1)).pack(side="left")

        self._btn_start = tk.Button(
            body, text="▶  INICIAR LECTURA",
            font=("Segoe UI", 10, "bold"),
            bg="#1a3a6a", fg=TEXT_WHITE, relief="flat",
            pady=8, cursor="hand2",
            command=self._start_reading)
        self._btn_start.pack(fill="x", pady=(10, 4))

        self._btn_stop = tk.Button(
            body, text="■  DETENER",
            font=("Segoe UI", 10, "bold"),
            bg="#6a1a1a", fg=TEXT_WHITE, relief="flat",
            pady=8, cursor="hand2",
            command=self._stop_reading)
        self._btn_stop.pack(fill="x")


    # ── Consola ──
    def _build_console(self, parent):
        outer = tk.Frame(parent, bg=BORDER_BLUE)
        outer.pack(fill="x", padx=12, pady=(0, 8), ipadx=1, ipady=1)

        inner = tk.Frame(outer, bg=BG_CARD)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        hdr = tk.Frame(inner, bg=BG_CARD)
        hdr.pack(fill="x", padx=10, pady=(8, 4))

        tk.Label(hdr, text=">_  CONSOLA / REGISTRO",
                font=("Segoe UI", 10, "bold"),
                fg=ACCENT_CYAN, bg=BG_CARD).pack(side="left")

        tk.Button(hdr, text="LIMPIAR",
                font=("Segoe UI", 8, "bold"),
                bg=BORDER_BLUE, fg=TEXT_WHITE, relief="flat",
                padx=6, pady=2, cursor="hand2",
                command=self._clear_console).pack(side="right")

        self._console = tk.Text(inner, height=6,
                                bg=BG_DARK, fg=TEXT_WHITE,
                                font=("Consolas", 9),
                                relief="flat", state="disabled",
                                insertbackground=TEXT_WHITE)
        self._console.pack(fill="x", padx=8, pady=(0, 8))

        # Tags de color
        self._console.tag_config("green", foreground=ACCENT_GREEN)
        self._console.tag_config("amber", foreground=ACCENT_AMBER)
        self._console.tag_config("red",   foreground=ACCENT_RED)
        self._console.tag_config("white", foreground=TEXT_WHITE)
        self._console.tag_config("gray",  foreground=TEXT_GRAY)


    # ── Footer ──
    def _build_footer(self):
        tk.Label(self,
                text="Proyecto: Ecuaciones Diferenciales - Control Térmico  |  Python + Arduino",
                font=("Segoe UI", 8),
                fg=TEXT_DIM, bg=BG_DARK).pack(pady=4)
        
        # ─── LÓGICA ───────────────────────────────
    def _log(self, msg, tag="white"):
        ts = datetime.now().strftime("%H:%M:%S")
        self._console.configure(state="normal")
        self._console.insert("end", f"[{ts}]  ", "gray")
        self._console.insert("end", msg + "\n", tag)
        self._console.see("end")
        self._console.configure(state="disabled")


    def _clear_console(self):
        self._console.configure(state="normal")
        self._console.delete("1.0", "end")
        self._console.configure(state="disabled")


    def _clear_graph(self):
        self._graph.clear()


    # 🔥 CONEXIÓN REAL
    def _toggle_connect(self):
        if not self._connected:
            try:
                self.ser = serial.Serial(self._selected_port.get(), 9600, timeout=1)
                time.sleep(2)

                self._connected = True
                self._status_dot.config(fg=ACCENT_GREEN)
                self._status_lbl.config(text="Conectado", fg=ACCENT_GREEN)

                self._log("Arduino conectado correctamente", "green")

            except Exception as e:
                self._log(f"Error al conectar: {e}", "red")
        else:
            self._disconnect()


    def _disconnect(self):
        self._stop_reading()

        try:
            if self.ser:
                self.ser.close()
        except:
            pass

        self._connected = False
        self._status_dot.config(fg="#334455")
        self._status_lbl.config(text="Desconectado", fg=TEXT_GRAY)
        self._log("Desconectado.", "amber")


    def _change_limit(self, delta):
        val = max(0, min(100, self._temp_limit.get() + delta))
        self._temp_limit.set(val)
        self._limit_lbl.config(text=f"{val:.1f}")
        self._gauge.set_temp(self._current_temp, val)

        # 🔥 ENVÍO A ARDUINO
        if self.ser and self._connected:
            try:
                comando = f"L:{val}\n"
                self.ser.write(comando.encode())
            except:
                self._log("Error enviando límite", "red")

    def _start_reading(self):
        if not self._connected:
            self._log("⚠ Primero debes conectarte.", "amber")
            return
        if self._reading:
            return

        self._reading = True
        self._log("Lectura iniciada...", "green")

        self._sim_thread = threading.Thread(target=self._simulate, daemon=True)
        self._sim_thread.start()


    def _stop_reading(self):
        self._reading = False
        self._set_fan(False)
        self._log("Lectura detenida.", "amber")


    def _set_fan(self, state):
        self._fan_on = state
        self._fan_canvas.set_active(state)

        if state:
            self._fan_status_lbl.config(text="ENCENDIDO", fg=ACCENT_GREEN)
        else:
            self._fan_status_lbl.config(text="APAGADO", fg=TEXT_GRAY)


def _simulate(self):
    self._t0 = None
    last_time = time.time()

    # ── 🔧 PARÁMETROS DEL MODELO (DEBES CALIBRARLOS) ──
    if not hasattr(self, "_k_off"):
        self._k_off = 0.02   #enfriamiento sin ventilador  (1/s)
    if not hasattr(self, "_k_on"):
        self._k_on = 0.05    #enfriamiento con ventilador (1/s)
    if not hasattr(self, "_C"):
        self._C = 80.0       #capacidad térmica (J/°C) → pendiente inicial
    if not hasattr(self, "_eta"):
        self._eta = 0.8      #eficiencia térmica (0–1)

    # Si NO mides V e I, usa P constante y calibra:
    if not hasattr(self, "_P_const"):
        self._P_const = 6.0  #W (de tu hoja). Ajusta si no mides V,I

    while self._reading:
        try:
            line = self.ser.readline().decode(errors="ignore").strip()
            if not line:
                continue

            # ── Parseo ─────────────────────────
            if "Amb" in line:
                partes = line.split(",")
                lm35 = float(partes[0].split(":")[1])   # T_amb
                termopar = float(partes[1].split(":")[1])  # T_real
            else:
                partes = line.split(",")
                if len(partes) < 2:
                    continue
                lm35 = float(partes[0])
                termopar = float(partes[1])

            # ── Inicialización ─────────────────
            if self._t0 is None:
                self._t0 = termopar
                self._current_temp = termopar
                last_time = time.time()
                continue

            # ── Tiempo real ────────────────────
            now = time.time()
            dt = now - last_time
            last_time = now
            if dt <= 0 or dt > 1:
                dt = 0.1

            # ── 🔥 POTENCIA (FUENTE DE CALOR) ──
            # OPCIÓN A (mejor): si mides voltaje y corriente
            # V = self._V_medida
            # I = self._I_medida
            # P = self._eta * V * I

            # OPCIÓN B (si NO mides): usa constante y calibra
            P = self._P_const  # W

            # ── ❄️ COEFICIENTE k SEGÚN VENTILADOR ──
            limit = self._temp_limit.get()
            fan_on = self._current_temp >= limit
            k = self._k_on if fan_on else self._k_off

            # ── 🧠 MODELO TÉRMICO (CORRECTO) ──
            # dT/dt = P/C - k (T - Tamb)
            temp_model = self._current_temp + (
                (P / self._C) - k * (self._current_temp - lm35)
            ) * dt

            # ── 🔧 CORRECCIÓN SUAVE CON SENSOR (opcional pero útil) ──
            # Reduce el desfase sin romper el modelo
            gamma = 0.2  # 0.1–0.3
            temp_model = temp_model + gamma * (termopar - temp_model)

            # ── Suavizado ──────────────────────
            alpha = 0.25
            temp_model = alpha * temp_model + (1 - alpha) * self._current_temp

            t_snap = round(temp_model, 1)

            # ── UI THREAD ─────────────────────
            def update():
                self._current_temp = temp_model

                self._set_fan(fan_on)
                self._gauge.set_temp(t_snap, limit)
                self._graph.add_point(t_snap, limit)

                self._console.configure(state="normal")
                ts = datetime.now().strftime("%H:%M:%S")

                self._console.insert("end", f"[{ts}]  ", "gray")
                self._console.insert(
                    "end",
                    f"Amb:{lm35:.1f}°C  Real:{termopar:.1f}°C  "
                    f"Modelo:{t_snap:.1f}°C  k:{k:.3f}  P:{P:.1f}W  C:{self._C:.1f}\n",
                    "white"
                )

                self._console.see("end")
                self._console.configure(state="disabled")

            self.after(0, update)

        except Exception as e:
            self._log(f"Error lectura: {e}", "red")

        time.sleep(0.05)

    self._log("Sistema detenido.", "amber")
    
    
# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = ThermalApp()
    app.mainloop()