# vistas/dialogo_pendientes.py - Diálogos de las ventas pendientes (F6)
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import pendientes as c_pend
from controladores.dinero import formato
from controladores.venta import ErrorVenta

BG_MAIN = "#f0f4f8"
BG_HEADER = "#2979c8"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
BTN_GREEN = "#4caf50"
BTN_RED = "#e53935"
BTN_GRAY = "#9e9e9e"
BTN_BLUE = "#4a90d9"

FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)


def _fmt_cant(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def _centrar(ventana, parent):
    ventana.update_idletasks()
    x = parent.winfo_rootx() + max((parent.winfo_width() - ventana.winfo_width()) // 2, 0)
    y = parent.winfo_rooty() + max((parent.winfo_height() - ventana.winfo_height()) // 4, 0)
    ventana.geometry(f"+{x}+{y}")


# ── Referencia al pausar ──────────────────────────────────────────────────────
class _DialogoReferencia(tk.Toplevel):
    def __init__(self, parent, resumen, titulo="Dejar venta pendiente", pregunta=None,
                 boton="Dejar pendiente", inicial=""):
        super().__init__(parent)
        self.resultado = None
        self.title(titulo)
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        banner = tk.Frame(self, bg=BG_HEADER, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  " + titulo.upper(), bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_TITLE).pack(side="left", pady=6)

        tk.Label(self, text=resumen, bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL,
                 justify="left").pack(anchor="w", padx=14, pady=(10, 4))
        tk.Label(self, text=pregunta or ("Referencia (opcional), para reconocerla después\n"
                            "(por ejemplo el nombre del cliente):"), bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_LABEL, justify="left").pack(anchor="w", padx=14)
        self.var = tk.StringVar(value=inicial)
        self.entry = tk.Entry(self, textvariable=self.var, width=42, font=FONT_LABEL,
                              relief="solid", bd=1)
        self.entry.pack(padx=14, pady=(4, 10), ipady=4)

        botones = tk.Frame(self, bg=BG_MAIN, pady=6)
        botones.pack(fill="x", padx=14)
        tk.Button(botones, text=boton, bg=BTN_GREEN, fg=FG_WHITE, font=FONT_BOLD,
                  relief="flat", padx=16, pady=6, cursor="hand2",
                  command=self._aceptar).pack(side="left", padx=(0, 8))
        tk.Button(botones, text="Cancelar", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_LABEL,
                  relief="flat", padx=16, pady=6, cursor="hand2",
                  command=self.destroy).pack(side="left")

        self.bind("<Return>", lambda e: self._aceptar())
        self.bind("<Escape>", lambda e: self.destroy())
        _centrar(self, parent)
        self.grab_set()
        self.entry.focus_set()
        self.entry.select_range(0, "end")

    def _aceptar(self):
        self.resultado = self.var.get()
        self.destroy()


def pedir_referencia(parent, resumen):
    """Devuelve la referencia (puede ser '') o None si se cancela."""
    d = _DialogoReferencia(parent, resumen)
    parent.wait_window(d)
    return d.resultado


def pedir_nombre_ticket(parent, resumen, actual):
    """Devuelve el nombre ('' = volver al nombre por defecto) o None si se cancela."""
    d = _DialogoReferencia(parent, resumen, titulo="Cambiar ticket",
                           pregunta="Nombre del ticket (por ejemplo el cliente).\n"
                                    "Déjalo vacío para volver al nombre por defecto:",
                           boton="Guardar", inicial=actual)
    parent.wait_window(d)
    return d.resultado


# ── Lista de pendientes ───────────────────────────────────────────────────────
class _DialogoPendientes(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.resultado = None
        self.title("Ventas pendientes")
        self.configure(bg=BG_MAIN)
        self.transient(parent)
        self.geometry("720x500")
        self.minsize(600, 420)

        banner = tk.Frame(self, bg=BG_HEADER, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  VENTAS PENDIENTES", bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_TITLE).pack(side="left", pady=6)

        style = ttk.Style()
        style.configure("Pend.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Pend.Treeview.Heading", font=FONT_BOLD)

        self.tree = ttk.Treeview(self, columns=("hora", "ref", "cajero", "arts", "total"), show="headings",
                                 height=7, selectmode="browse", style="Pend.Treeview")
        for col, texto, ancho, anchor in (("hora", "Hora", 90, "center"), ("ref", "Referencia", 230, "w"),
                                          ("cajero", "Cajero", 140, "w"), ("arts", "Arts.", 60, "center"),
                                          ("total", "Total", 100, "e")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor, stretch=(col == "ref"))
        self.tree.pack(fill="x", padx=12, pady=(10, 4))
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._mostrar_contenido())
        self.tree.bind("<Double-1>", lambda e: self._retomar())

        self.vacio_lbl = tk.Label(self, text="", bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL)
        self.vacio_lbl.pack()

        tk.Label(self, text="Contenido de la venta seleccionada:", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_BOLD).pack(anchor="w", padx=12, pady=(6, 2))
        marco = tk.Frame(self, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=12)
        self.detalle = ttk.Treeview(marco, columns=("cant", "desc", "importe"), show="headings",
                                    height=5, selectmode="none", style="Pend.Treeview")
        for col, texto, ancho, anchor in (("cant", "Cant.", 60, "center"), ("desc", "Descripción", 440, "w"),
                                          ("importe", "Importe", 100, "e")):
            self.detalle.heading(col, text=texto)
            self.detalle.column(col, width=ancho, anchor=anchor, stretch=(col == "desc"))
        vsb = ttk.Scrollbar(marco, orient="vertical", command=self.detalle.yview)
        self.detalle.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.detalle.pack(side="left", fill="both", expand=True)

        tk.Label(self, text="Doble clic = retomar. Las existencias se descuentan hasta que se cobra.",
                 bg=BG_MAIN, fg=FG_GRAY, font=FONT_SMALL).pack(anchor="w", padx=12, pady=(4, 0))

        botones = tk.Frame(self, bg=BG_MAIN, pady=10)
        botones.pack(fill="x", padx=12)
        tk.Button(botones, text="Retomar", bg=BTN_GREEN, fg=FG_WHITE, font=FONT_BOLD, relief="flat",
                  padx=18, pady=6, cursor="hand2", command=self._retomar).pack(side="left", padx=(0, 8))
        tk.Button(botones, text="Descartar", bg=BTN_RED, fg=FG_WHITE, font=FONT_BOLD, relief="flat",
                  padx=14, pady=6, cursor="hand2", command=self._descartar).pack(side="left")
        tk.Button(botones, text="Cerrar", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_LABEL, relief="flat",
                  padx=16, pady=6, cursor="hand2", command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda e: self.destroy())
        self._cargar()
        _centrar(self, parent)
        self.grab_set()

    def _cargar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        pendientes = c_pend.listar()
        for p in pendientes:
            f = p["fecha_hora"]                              # 'AAAA-MM-DD HH:MM:SS'
            hora = f"{f[8:10]}/{f[5:7]} {f[11:16]}"
            ref = p["referencia"] or f"({p['nombre_ticket'] or 'Sin referencia'})"
            self.tree.insert("", "end", iid=str(p["id_pendiente"]),
                             values=(hora, ref, p["cajero"], _fmt_cant(p["arts"]), formato(p["total"])))
        self.vacio_lbl.config(text="" if pendientes else "No hay ventas pendientes.")
        hijos = self.tree.get_children()
        if hijos:
            self.tree.selection_set(hijos[0])
        self._mostrar_contenido()

    def _id_seleccionado(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _mostrar_contenido(self):
        for item in self.detalle.get_children():
            self.detalle.delete(item)
        id_ = self._id_seleccionado()
        if id_ is None:
            return
        for l in c_pend.lineas(id_):
            self.detalle.insert("", "end", values=(_fmt_cant(l["cantidad"]), l["descripcion"],
                                                   formato(l["importe"])))

    def _retomar(self):
        id_ = self._id_seleccionado()
        if id_ is None:
            messagebox.showinfo("Pendientes", "Selecciona una venta de la lista.", parent=self)
            return
        self.resultado = id_
        self.destroy()

    def _descartar(self):
        id_ = self._id_seleccionado()
        if id_ is None:
            messagebox.showinfo("Pendientes", "Selecciona una venta de la lista.", parent=self)
            return
        if not messagebox.askyesno("Descartar venta pendiente",
                                   "¿Descartar esta venta pendiente?\nSe perderá su contenido.",
                                   parent=self):
            return
        try:
            c_pend.descartar(id_)
        except ErrorVenta as e:
            messagebox.showwarning("Pendientes", str(e), parent=self)
        self._cargar()


def elegir_pendiente(parent):
    """Muestra la lista. Devuelve el id del pendiente a retomar, o None."""
    d = _DialogoPendientes(parent)
    parent.wait_window(d)
    return d.resultado
