# vistas/dialogos_venta.py - Ventanitas de la pantalla de Ventas
# (cantidad, artículo común, buscar producto, notas y vista previa del ticket)
import tkinter as tk
from tkinter import ttk, messagebox

from controladores.dinero import parsear_cantidad, parsear_monto, formato
from controladores.ticket import texto_ticket
from modelos import productos as m_prod

BG_MAIN = "#f0f0f0"
BG_HEADER = "#1a4f8a"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
BTN_GRAY = "#d0d0d0"

FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_ENTRY = ("Segoe UI", 11)


def _fmt_cant(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


class _Base(tk.Toplevel):
    """Ventana modal centrada sobre la ventana principal. `resultado` queda en None si se cancela."""
    def __init__(self, master, titulo, ancho):
        super().__init__(master)
        self.resultado = None
        self._ancho = ancho
        self.title(titulo)
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)
        self.bind("<Escape>", lambda e: self._cancelar())

    def _cuerpo(self):
        cuerpo = tk.Frame(self, bg=BG_MAIN, padx=16, pady=12)
        cuerpo.pack(fill="both", expand=True)
        return cuerpo

    def _botones(self, padre, texto_ok="Aceptar"):
        fila = tk.Frame(padre, bg=BG_MAIN)
        fila.pack(anchor="w", pady=(12, 0))
        tk.Button(fila, text=texto_ok, bg=BTN_GRAY, fg=FG_DARK, font=FONT_BOLD, relief="flat", bd=1,
                  padx=18, pady=5, cursor="hand2", command=self._aceptar).pack(side="left", padx=(0, 8))
        tk.Button(fila, text="Cancelar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat", bd=1,
                  padx=18, pady=5, cursor="hand2", command=self._cancelar).pack(side="left")

    def _mostrar(self, foco=None):
        self.update_idletasks()
        m = self.master
        alto = self.winfo_reqheight()
        x = m.winfo_rootx() + (m.winfo_width() - self._ancho) // 2
        y = m.winfo_rooty() + (m.winfo_height() - alto) // 2
        self.geometry(f"{self._ancho}x{alto}+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        if foco is not None:
            foco.focus_set()
            if isinstance(foco, tk.Entry):
                foco.select_range(0, "end")

    def _aceptar(self):
        self.destroy()

    def _cancelar(self):
        self.resultado = None
        self.destroy()


def _esperar(master, dlg):
    master.wait_window(dlg)
    return dlg.resultado


# ═════════════════════════════════════════════════════════════════════════════
# Cantidad
# ═════════════════════════════════════════════════════════════════════════════
class DialogoCantidad(_Base):
    def __init__(self, master, descripcion, inicial, granel):
        super().__init__(master, "Cantidad", 360)
        self.granel = granel
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text=descripcion, bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD,
                 wraplength=320, justify="left").pack(anchor="w")
        tk.Label(cuerpo, text="Cantidad (decimales permitidos):" if granel else "Cantidad (piezas):",
                 bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL).pack(anchor="w", pady=(8, 2))
        self.entry = tk.Entry(cuerpo, font=FONT_ENTRY, width=12, justify="right", relief="solid", bd=1)
        self.entry.insert(0, _fmt_cant(inicial))
        self.entry.pack(anchor="w", ipady=3)
        self._botones(cuerpo)
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(self.entry)

    def _aceptar(self):
        try:
            cantidad = parsear_cantidad(self.entry.get())
            if cantidad <= 0:
                raise ValueError("La cantidad debe ser mayor a 0.")
            if not self.granel and cantidad != int(cantidad):
                raise ValueError("Este producto se vende por pieza: usa números enteros.")
        except ValueError as e:
            messagebox.showwarning("Cantidad", str(e), parent=self)
            self.entry.focus_set()
            return
        self.resultado = cantidad
        self.destroy()


def pedir_cantidad(master, descripcion, inicial=1.0, granel=False):
    """Devuelve la cantidad (float) o None si se canceló."""
    return _esperar(master, DialogoCantidad(master, descripcion, inicial, granel))


# ═════════════════════════════════════════════════════════════════════════════
# Artículo común (CTRL+P)
# ═════════════════════════════════════════════════════════════════════════════
class DialogoArticuloComun(_Base):
    def __init__(self, master):
        super().__init__(master, "Artículo común", 400)
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="Vender un artículo que no está registrado", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_BOLD).pack(anchor="w", pady=(0, 8))
        grid = tk.Frame(cuerpo, bg=BG_MAIN)
        grid.pack(anchor="w")
        self.e_desc = self._fila(grid, 0, "Descripción", 32, "Artículo común")
        self.e_precio = self._fila(grid, 1, "Precio", 12, "")
        self.e_cant = self._fila(grid, 2, "Cantidad", 12, "1")
        self._botones(cuerpo, "Agregar")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(self.e_precio)

    def _fila(self, grid, fila, texto, ancho, valor):
        tk.Label(grid, text=texto, bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, anchor="e",
                 width=11).grid(row=fila, column=0, sticky="e", pady=4, padx=(0, 8))
        e = tk.Entry(grid, font=FONT_LABEL, width=ancho, relief="solid", bd=1)
        e.insert(0, valor)
        e.grid(row=fila, column=1, sticky="w", pady=4, ipady=2)
        return e

    def _aceptar(self):
        descripcion = " ".join(self.e_desc.get().split())
        try:
            if not descripcion:
                raise ValueError("Escribe la descripción del artículo.")
            if len(descripcion) > 100:
                raise ValueError("La descripción es demasiado larga (máximo 100 caracteres).")
            precio = parsear_monto(self.e_precio.get())
            if precio <= 0:
                raise ValueError("El precio debe ser mayor a 0.")
            cantidad = parsear_cantidad(self.e_cant.get())
            if cantidad <= 0:
                raise ValueError("La cantidad debe ser mayor a 0.")
        except ValueError as e:
            messagebox.showwarning("Artículo común", str(e), parent=self)
            return
        self.resultado = {"descripcion": descripcion, "precio": precio, "cantidad": cantidad}
        self.destroy()


def articulo_comun(master):
    """Devuelve {'descripcion', 'precio', 'cantidad'} o None."""
    return _esperar(master, DialogoArticuloComun(master))


# ═════════════════════════════════════════════════════════════════════════════
# Buscar producto (F10)
# ═════════════════════════════════════════════════════════════════════════════
class DialogoBuscar(_Base):
    def __init__(self, master, texto_inicial):
        super().__init__(master, "Buscar producto", 660)
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="Escribe parte del nombre o del código:", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_LABEL).pack(anchor="w")
        self.var = tk.StringVar(value=texto_inicial)
        self.entry = tk.Entry(cuerpo, textvariable=self.var, font=FONT_ENTRY, relief="solid", bd=1)
        self.entry.pack(fill="x", pady=(2, 8), ipady=3)

        marco = tk.Frame(cuerpo, bd=1, relief="solid")
        marco.pack(fill="both", expand=True)
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("codigo", "descripcion", "precio", "existencia"),
                                 show="headings", height=12, selectmode="browse",
                                 yscrollcommand=vsb.set)
        vsb.config(command=self.tree.yview)
        for col, texto, ancho, anchor in (("codigo", "Código", 120, "w"), ("descripcion", "Descripción", 320, "w"),
                                          ("precio", "Precio", 90, "e"), ("existencia", "Exist.", 70, "center")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor)
        self.tree.pack(side="left", fill="both", expand=True)

        tk.Label(cuerpo, text="Enter o doble clic para agregar.  ↓ para bajar a la lista.",
                 bg=BG_MAIN, fg=FG_GRAY, font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))
        self._botones(cuerpo, "Agregar")

        self.var.trace_add("write", lambda *_: self._refrescar())
        self.entry.bind("<Return>", lambda e: self._aceptar())
        self.entry.bind("<Down>", self._bajar)
        self.tree.bind("<Return>", lambda e: self._aceptar())
        self.tree.bind("<Double-1>", lambda e: self._aceptar())
        self._refrescar()
        self._mostrar(self.entry)

    def _refrescar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for p in m_prod.buscar(self.var.get()):
            usa = bool(p["utiliza_inventario"])
            self.tree.insert("", "end", iid=str(p["id_producto"]),
                             values=(p["codigo_barras"], p["descripcion"], formato(p["precio_venta"]),
                                     _fmt_cant(p["existencia_actual"]) if usa else "—"))

    def _bajar(self, _evento=None):
        hijos = self.tree.get_children()
        if hijos:
            self.tree.focus_set()
            self.tree.selection_set(hijos[0])
            self.tree.focus(hijos[0])
        return "break"

    def _aceptar(self):
        sel = self.tree.selection()
        if not sel:
            hijos = self.tree.get_children()
            if not hijos:
                return
            sel = (hijos[0],)
        self.resultado = m_prod.obtener(int(sel[0]))
        self.destroy()


def buscar_producto(master, texto=""):
    """Devuelve el producto (dict de la tabla Productos) o None."""
    return _esperar(master, DialogoBuscar(master, texto))


# ═════════════════════════════════════════════════════════════════════════════
# Notas del ticket (F4)
# ═════════════════════════════════════════════════════════════════════════════
class DialogoNotas(_Base):
    def __init__(self, master, actual):
        super().__init__(master, "Notas del ticket", 420)
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="Comentario o recordatorio para este ticket:", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_LABEL).pack(anchor="w", pady=(0, 4))
        self.entry = tk.Entry(cuerpo, font=FONT_LABEL, relief="solid", bd=1)
        self.entry.insert(0, actual)
        self.entry.pack(fill="x", ipady=4)
        self._botones(cuerpo)
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(self.entry)

    def _aceptar(self):
        texto = " ".join(self.entry.get().split())
        if len(texto) > 255:
            messagebox.showwarning("Notas", "La nota es demasiado larga (máximo 255 caracteres).", parent=self)
            return
        self.resultado = texto          # "" = sin nota; None = canceló
        self.destroy()


def pedir_notas(master, actual=""):
    """Devuelve el texto (puede ser "") o None si se canceló."""
    return _esperar(master, DialogoNotas(master, actual))


# ═════════════════════════════════════════════════════════════════════════════
# Vista previa del ticket
# ═════════════════════════════════════════════════════════════════════════════
class DialogoTicket(_Base):
    """Vista previa del ticket con botones para imprimirlo y para elegir la impresora."""
    def __init__(self, master, texto, folio=None, copia=False):
        from controladores import impresion as c_imp
        super().__init__(master, "Ticket de venta", 360)
        self.texto, self.folio, self.copia = texto, folio, copia
        cuerpo = self._cuerpo()
        lineas = texto.count("\n") + 1
        ancho = max((len(l) for l in texto.split("\n")), default=32)
        caja = tk.Text(cuerpo, font=("Courier New", 9), width=max(ancho, 32), height=min(lineas + 1, 30),
                       relief="solid", bd=1, wrap="none")
        caja.insert("1.0", texto)
        caja.config(state="disabled")
        caja.pack()
        botones = tk.Frame(cuerpo, bg=BG_MAIN)
        botones.pack(anchor="w", pady=(10, 0))
        tk.Button(botones, text="🖨 Imprimir", bg=BTN_GRAY, fg=FG_DARK, font=FONT_BOLD, relief="flat", bd=1,
                  padx=14, pady=5, cursor="hand2", command=self._imprimir).pack(side="left", padx=(0, 6))
        tk.Button(botones, text="⚙ Impresora", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat", bd=1,
                  padx=10, pady=5, cursor="hand2", command=self._impresora).pack(side="left", padx=(0, 6))
        tk.Button(botones, text="Cerrar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat", bd=1,
                  padx=14, pady=5, cursor="hand2", command=self.destroy).pack(side="left")
        self.estado = tk.Label(cuerpo, text="", bg=BG_MAIN, fg=FG_GRAY, font=("Segoe UI", 8),
                               wraplength=320, justify="left")
        self.estado.pack(anchor="w", pady=(6, 0))
        self.bind("<Return>", lambda e: self.destroy())
        self._mostrar()

    def _imprimir(self):
        from controladores import impresion as c_imp
        try:
            if self.folio is not None:            # se regenera con el ancho del papel configurado
                pdf = c_imp.imprimir_ticket(self.folio, self.copia)
            else:
                pdf = c_imp.imprimir_texto(self.texto)
        except c_imp.ErrorImpresion as e:
            messagebox.showwarning("Imprimir", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Imprimir", f"No se pudo imprimir:\n{e}", parent=self)
            return
        self.estado.config(text=f"Guardado como PDF en:\n{pdf}" if pdf else "Ticket enviado a la impresora.")

    def _impresora(self):
        from vistas.dialogo_impresora import configurar_impresora
        configurar_impresora(self)
        self.grab_set()


def ver_ticket(master, folio, copia=False):
    from controladores import impresion as c_imp
    try:
        texto = texto_ticket(folio, ancho=c_imp.leer_config()["ancho"], copia=copia)
    except Exception as e:
        messagebox.showerror("Ticket", f"No se pudo generar el ticket:\n{e}", parent=master)
        return
    _esperar(master, DialogoTicket(master, texto, folio, copia))


def imprimir_ticket(master, folio):
    """F1 al cobrar: manda el ticket a la impresora. Si no se puede, avisa y lo muestra en pantalla."""
    from controladores import impresion as c_imp
    try:
        c_imp.imprimir_ticket(folio)
    except Exception as e:
        messagebox.showwarning("Imprimir", f"{e}\n\nSe muestra el ticket en pantalla; desde ahí puedes "
                                           "elegir la impresora con «⚙ Impresora».", parent=master)
        ver_ticket(master, folio)
