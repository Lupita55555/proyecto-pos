# vistas/cobro.py - Pantalla de Cobro (ventana modal)
import math
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import venta as c_venta
from controladores.dinero import formato
from controladores.sesion import sesion
from vistas import dialogos_venta as dlg

BG_MAIN = "#dce8f5"
BG_HEADER = "#1a4f8a"
BG_RIGHT = "#f0f4f8"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_BLUE = "#1565c0"
FG_PRICE = "#1a6abf"
FG_RED = "#c62828"
BTN_GRAY = "#e0e0e0"
BTN_YELLOW = "#f9a825"
BTN_SEL = "#1a6abf"

FONT_TITLE = ("Segoe UI", 11, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_AMOUNT = ("Segoe UI", 38, "bold")
FONT_PAGO = ("Segoe UI", 14, "bold")
FONT_COUNT = ("Segoe UI", 22, "bold")

METODOS = [("EFECTIVO", "💰", "Efectivo"), ("TARJETA", "💳", "Tarjeta"),
           ("MIXTO", "🔀", "Mixto"), ("TRANSFERENCIA", "🏦", "Transferencia")]


def _fmt_cant(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def _num(texto):
    """Número del texto (vacío = 0). None si no es válido."""
    t = texto.replace("$", "").replace(",", "").strip()
    if t == "":
        return 0.0
    try:
        v = float(t)
    except ValueError:
        return None
    return v if math.isfinite(v) and v >= 0 else None


class VentanaCobro(tk.Toplevel):
    """Cobra el ticket. `resultado` = dict de la venta guardada, o None si se canceló."""

    @classmethod
    def pedir(cls, master, carrito):
        ventana = cls(master, carrito)
        master.wait_window(ventana)
        return ventana.resultado

    def __init__(self, master, carrito):
        super().__init__(master)
        self.carrito = carrito
        self.total = carrito.total
        self.notas = carrito.notas
        self.resultado = None
        self._procesando = False

        self.title("Venta de Productos: Cobrar")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

        self.metodo = tk.StringVar(value="EFECTIVO")
        self.v_pago = tk.StringVar(value=f"{self.total:.2f}")
        self.v_ef = tk.StringVar()
        self.v_tj = tk.StringVar()
        self.v_tr = tk.StringVar()
        self.cambio_var = tk.StringVar()
        self.mixto_var = tk.StringVar()
        self.notas_var = tk.StringVar()

        self._construir()
        for v in (self.v_pago, self.v_ef, self.v_tj, self.v_tr):
            v.trace_add("write", lambda *_: self._recalcular())
        self._seleccionar_metodo("EFECTIVO")
        self._actualizar_boton_notas()

        self.bind("<F1>", lambda e: self._finalizar(True))
        self.bind("<F2>", lambda e: self._finalizar(False))
        self.bind("<Return>", lambda e: self._finalizar(False))
        self.bind("<F4>", lambda e: self._notas())
        self.bind("<Escape>", lambda e: self._cancelar())

        self.update_idletasks()
        ancho, alto = 720, 480
        x = master.winfo_rootx() + (master.winfo_width() - ancho) // 2
        y = master.winfo_rooty() + (master.winfo_height() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.entry_pago.focus_set()
        self.entry_pago.select_range(0, "end")

    # ── Interfaz ──────────────────────────────────────────────────────────────
    def _construir(self):
        right = tk.Frame(self, bg=BG_RIGHT, width=210, bd=1, relief="solid")
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        left = tk.Frame(self, bg=BG_MAIN)
        left.pack(side="left", fill="both", expand=True)

        # Panel izquierdo
        banner = tk.Frame(left, bg=BG_HEADER, height=32)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  COBRAR", bg=BG_HEADER, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=4)
        tk.Label(left, text=formato(self.total), bg=BG_MAIN, fg=FG_PRICE, font=FONT_AMOUNT).pack(pady=(14, 8))

        marco_metodos = tk.Frame(left, bg=BG_MAIN)
        marco_metodos.pack(pady=(0, 14), padx=20, anchor="w")
        self._iconos = {}
        for clave, icono, texto in METODOS:
            col = tk.Frame(marco_metodos, bg=BG_MAIN, cursor="hand2")
            col.pack(side="left", padx=12)
            caja = tk.Frame(col, bg=BTN_GRAY, width=64, height=64, bd=2, relief="flat")
            caja.pack()
            caja.pack_propagate(False)
            lbl = tk.Label(caja, text=icono, bg=BTN_GRAY, font=("Segoe UI Emoji", 22))
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            txt = tk.Label(col, text=texto, bg=BG_MAIN, font=FONT_LABEL, fg=FG_DARK)
            txt.pack(pady=(4, 0))
            for w in (col, caja, lbl, txt):
                w.bind("<Button-1>", lambda e, c=clave: self._seleccionar_metodo(c))
            self._iconos[clave] = (caja, lbl)

        self.zona = tk.Frame(left, bg=BG_MAIN)
        self.zona.pack(anchor="w", padx=40, fill="x")

        # · Efectivo
        self.f_efectivo = tk.Frame(self.zona, bg=BG_MAIN)
        fila = tk.Frame(self.f_efectivo, bg=BG_MAIN)
        fila.pack(anchor="w", pady=6)
        tk.Label(fila, text="Pagó Con:", bg=BG_MAIN, font=FONT_PAGO, fg=FG_DARK).pack(side="left", padx=(0, 10))
        self.entry_pago = tk.Entry(fila, textvariable=self.v_pago, font=("Segoe UI", 14), width=12,
                                   relief="solid", bd=1, fg=FG_BLUE)
        self.entry_pago.pack(side="left", ipady=4)
        fila2 = tk.Frame(self.f_efectivo, bg=BG_MAIN)
        fila2.pack(anchor="w", pady=2)
        tk.Label(fila2, text="Su Cambio:", bg=BG_MAIN, font=FONT_PAGO, fg=FG_DARK).pack(side="left", padx=(0, 10))
        self.lbl_cambio = tk.Label(fila2, textvariable=self.cambio_var, bg=BG_MAIN, font=FONT_PAGO, fg=FG_BLUE)
        self.lbl_cambio.pack(side="left")

        # · Tarjeta / Transferencia
        self.f_electronico = tk.Frame(self.zona, bg=BG_MAIN)
        self.lbl_electronico = tk.Label(self.f_electronico, text="", bg=BG_MAIN, font=("Segoe UI", 12),
                                        fg=FG_DARK, justify="left", wraplength=400)
        self.lbl_electronico.pack(anchor="w", pady=6)

        # · Mixto
        self.f_mixto = tk.Frame(self.zona, bg=BG_MAIN)
        self.entradas_mixto = []
        for fila_n, (texto, var) in enumerate((("Efectivo:", self.v_ef), ("Tarjeta:", self.v_tj),
                                               ("Transferencia:", self.v_tr))):
            tk.Label(self.f_mixto, text=texto, bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, width=13,
                     anchor="e").grid(row=fila_n, column=0, pady=3, padx=(0, 8))
            e = tk.Entry(self.f_mixto, textvariable=var, font=("Segoe UI", 12), width=12, relief="solid", bd=1)
            e.grid(row=fila_n, column=1, pady=3, ipady=3)
            self.entradas_mixto.append(e)
        self.lbl_mixto = tk.Label(self.f_mixto, textvariable=self.mixto_var, bg=BG_MAIN,
                                  font=FONT_PAGO, fg=FG_BLUE)
        self.lbl_mixto.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))

        # Panel derecho
        pad = dict(fill="x", padx=10)
        tk.Button(right, text="🖨  F1 – Cobrar e Imprimir", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=8, pady=10, cursor="hand2",
                  command=lambda: self._finalizar(True)).pack(**pad, pady=(16, 6))
        tk.Button(right, text="🔀  F2 – Cobrar sin imprimir", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=8, pady=10, cursor="hand2",
                  command=lambda: self._finalizar(False)).pack(**pad, pady=6)
        tk.Button(right, text="⌨  ESC – Cancelar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=8, pady=10, cursor="hand2",
                  command=self._cancelar).pack(**pad, pady=6)
        ttk.Separator(right, orient="horizontal").pack(fill="x", padx=10, pady=8)
        self.btn_notas = tk.Button(right, text="", bg=BTN_YELLOW, fg=FG_DARK, font=FONT_LABEL, relief="flat",
                                   padx=8, pady=6, cursor="hand2", command=self._notas)
        self.btn_notas.pack(**pad)
        ttk.Separator(right, orient="horizontal").pack(fill="x", padx=10, pady=8)
        tk.Label(right, text="Total de Artículos:", bg=BG_RIGHT, font=FONT_BOLD, fg=FG_BLUE).pack()
        tk.Label(right, text=_fmt_cant(self.carrito.cantidad_total), bg=BG_RIGHT, font=FONT_COUNT,
                 fg=FG_BLUE).pack()

    # ── Método de pago ────────────────────────────────────────────────────────
    def _seleccionar_metodo(self, clave):
        self.metodo.set(clave)
        for k, (caja, lbl) in self._iconos.items():
            activo = k == clave
            color = BTN_SEL if activo else BTN_GRAY
            caja.config(bg=color, relief="solid" if activo else "flat")
            lbl.config(bg=color)
        for f in (self.f_efectivo, self.f_electronico, self.f_mixto):
            f.pack_forget()
        if clave == "EFECTIVO":
            self.f_efectivo.pack(anchor="w")
            self.entry_pago.focus_set()
            self.entry_pago.select_range(0, "end")
        elif clave == "MIXTO":
            self.f_mixto.pack(anchor="w")
            self.entradas_mixto[0].focus_set()
        else:
            nombre = "tarjeta" if clave == "TARJETA" else "transferencia"
            self.lbl_electronico.config(
                text=f"Se registrará un pago de {formato(self.total)} con {nombre}.\n"
                     f"Confirma que el cobro ya se hizo en la terminal / banco.")
            self.f_electronico.pack(anchor="w")
        self._recalcular()

    def _montos(self):
        """(efectivo, tarjeta, transferencia) según el método, o None si algún campo es inválido."""
        m = self.metodo.get()
        if m == "EFECTIVO":
            ef = _num(self.v_pago.get())
            return None if ef is None else (ef, 0.0, 0.0)
        if m == "TARJETA":
            return (0.0, self.total, 0.0)
        if m == "TRANSFERENCIA":
            return (0.0, 0.0, self.total)
        valores = (_num(self.v_ef.get()), _num(self.v_tj.get()), _num(self.v_tr.get()))
        return None if None in valores else valores

    def _recalcular(self):
        montos = self._montos()
        texto, color = "", FG_BLUE
        if montos is None:
            texto, color = "Revisa los montos", FG_RED
        else:
            try:
                r = c_venta.calcular_cobro(self.total, *montos)
            except c_venta.ErrorVenta as e:
                texto, color = str(e), FG_RED
            else:
                if r["falta"] > 0:
                    texto, color = f"Falta {formato(r['falta'])}", FG_RED
                else:
                    texto = formato(r["cambio"]) if self.metodo.get() == "EFECTIVO" else f"Cambio {formato(r['cambio'])}"
        self.cambio_var.set(texto)
        self.lbl_cambio.config(fg=color)
        self.mixto_var.set(texto)
        self.lbl_mixto.config(fg=color)

    # ── Acciones ──────────────────────────────────────────────────────────────
    def _actualizar_boton_notas(self):
        self.btn_notas.config(text="📝  F4 – Ingresar notas" + ("  ✓" if self.notas else ""))

    def _notas(self):
        texto = dlg.pedir_notas(self, self.notas)
        self.grab_set()                 # al cerrar la ventanita, Cobro vuelve a ser la ventana activa
        if texto is not None:
            self.notas = texto
            self._actualizar_boton_notas()

    def _finalizar(self, imprimir):
        if self._procesando:
            return
        montos = self._montos()
        if montos is None:
            messagebox.showwarning("Cobrar", "Revisa los montos: solo números, sin negativos.", parent=self)
            return
        self._procesando = True
        try:
            res = c_venta.cobrar(self.carrito, *montos, sesion.usuario["id_usuario"],
                                 sesion.turno["id_turno"], self.notas)
        except c_venta.ErrorVenta as e:
            self._procesando = False
            messagebox.showwarning("No se pudo cobrar", str(e), parent=self)
            return
        except Exception as e:
            self._procesando = False
            messagebox.showerror("Error", f"No se pudo guardar la venta:\n{e}", parent=self)
            return
        res["imprimir"] = imprimir
        self.resultado = res
        self.destroy()

    def _cancelar(self):
        self.resultado = None
        self.destroy()