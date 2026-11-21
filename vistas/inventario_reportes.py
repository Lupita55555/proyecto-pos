# vistas/inventario_reportes.py - Inventario: Productos bajos, Reporte de inventario,
# Reporte de movimientos y Kardex (todos exportables a CSV/Excel)
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk, messagebox, filedialog

from controladores import inventario as c_inv
from controladores.dinero import formato
from controladores.exportar import guardar_csv
from controladores.inventario import ErrorInventario, fmt
from vistas import dialogos_venta as dlg

BG_WHITE = "#ffffff"
BTN_GRAY = "#e2e8f0"
FG_PURPLE = "#4a148c"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
FG_RED = "#c62828"
BTN_MORADO = "#4a3f9f"

FONT_SECTION = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")


def _guion(x):
    return "—" if x is None else fmt(x)


class _ReporteBase(tk.Frame):
    """Título + filtros + tabla + resumen + botón Exportar. Las subclases definen columnas y datos."""
    TITULO = ""
    COLUMNAS = []          # (id, texto, ancho, anchor)
    ARCHIVO = "reporte"    # nombre sugerido del CSV

    def __init__(self, master):
        super().__init__(master, bg=BG_WHITE)
        self.top = self.winfo_toplevel()
        self._export = []

        tk.Label(self, text=self.TITULO, bg=BG_WHITE, fg=FG_PURPLE, font=FONT_SECTION
                 ).pack(anchor="w", padx=12, pady=(10, 6))
        self.filtros = tk.Frame(self, bg=BG_WHITE)
        self.filtros.pack(fill="x", padx=12)
        self._construir_filtros(self.filtros)

        marco = tk.Frame(self, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=12, pady=(8, 4))
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        hsb = ttk.Scrollbar(marco, orient="horizontal")
        hsb.pack(side="bottom", fill="x")
        ids = [c[0] for c in self.COLUMNAS]
        self.tree = ttk.Treeview(marco, columns=ids, show="headings", style="Inv.Treeview",
                                 yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)
        for col, texto, ancho, anchor in self.COLUMNAS:
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor, stretch=False)
        self.tree.tag_configure("alerta", foreground=FG_RED)
        self.tree.pack(side="left", fill="both", expand=True)

        pie = tk.Frame(self, bg=BG_WHITE)
        pie.pack(fill="x", padx=12, pady=(0, 8))
        self.resumen_var = tk.StringVar()
        tk.Label(pie, textvariable=self.resumen_var, bg=BG_WHITE, fg=FG_DARK, font=FONT_BOLD,
                 anchor="w").pack(side="left")
        tk.Button(pie, text="📥 Exportar a Excel (CSV)", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat",
                  padx=10, pady=4, cursor="hand2", command=self._exportar).pack(side="right")
        self.actualizar()

    # ── a completar por las subclases ──
    def _construir_filtros(self, marco):
        pass

    def _cargar(self):
        """Devuelve (filas, resumen). Cada fila = (valores_mostrados, valores_exportados, etiqueta o '')."""
        raise NotImplementedError

    # ── comunes ──
    def actualizar(self):
        try:
            filas, resumen = self._cargar()
        except ErrorInventario as e:
            messagebox.showwarning("Reporte", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar el reporte:\n{e}", parent=self)
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._export = []
        for mostrar, exportar, etiqueta in filas:
            self.tree.insert("", "end", values=mostrar, tags=(etiqueta,) if etiqueta else ())
            self._export.append(exportar)
        self.resumen_var.set(resumen)

    def _exportar(self):
        if not self._export:
            messagebox.showinfo("Exportar", "No hay datos para exportar.", parent=self)
            return
        ruta = filedialog.asksaveasfilename(
            parent=self, title="Guardar reporte", defaultextension=".csv",
            initialfile=f"{self.ARCHIVO}_{date.today().strftime('%Y-%m-%d')}.csv",
            filetypes=[("CSV (se abre en Excel)", "*.csv")])
        if not ruta:
            return
        try:
            guardar_csv(ruta, [c[1] for c in self.COLUMNAS], self._export)
        except OSError as e:
            messagebox.showerror("Exportar", f"No se pudo guardar el archivo:\n{e}", parent=self)
            return
        messagebox.showinfo("Exportar", f"Reporte guardado en:\n{ruta}", parent=self)


# ═════════════════════════════════════════════════════════════════════════════
class PantallaBajos(_ReporteBase):
    TITULO = "PRODUCTOS BAJOS EN INVENTARIO"
    ARCHIVO = "productos_bajos"
    COLUMNAS = [("codigo", "Código", 130, "w"), ("descripcion", "Descripción", 280, "w"),
                ("departamento", "Departamento", 130, "w"), ("proveedor", "Proveedor", 150, "w"),
                ("existencia", "Existencia", 80, "center"), ("minimo", "Mínimo", 70, "center"),
                ("maximo", "Máximo", 70, "center"), ("sugerido", "Sugerido comprar", 110, "center")]

    def _construir_filtros(self, marco):
        tk.Label(marco, text="Productos con existencia igual o menor a su mínimo. En rojo: agotados.",
                 bg=BG_WHITE, fg=FG_GRAY, font=FONT_LABEL).pack(side="left")
        tk.Button(marco, text="🔄 Actualizar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat",
                  padx=8, pady=3, cursor="hand2", command=self.actualizar).pack(side="right")

    def _cargar(self):
        filas, agotados = [], 0
        for f in c_inv.productos_bajos():
            agotado = f["existencia_actual"] <= 0
            agotados += agotado
            comun = (f["codigo_barras"], f["descripcion"], f["departamento"] or "", f["proveedor"] or "")
            mostrar = comun + (fmt(f["existencia_actual"]), fmt(f["stock_minimo"]),
                               _guion(f["stock_maximo"] or None), _guion(f["sugerido"]))
            exportar = comun + (f["existencia_actual"], f["stock_minimo"], f["stock_maximo"],
                                "" if f["sugerido"] is None else f["sugerido"])
            filas.append((mostrar, exportar, "alerta" if agotado else ""))
        resumen = (f"{len(filas)} producto(s) por reabastecer ({agotados} agotado(s))." if filas
                   else "Todo en orden: ningún producto está en su mínimo.")
        return filas, resumen


# ═════════════════════════════════════════════════════════════════════════════
class PantallaInventario(_ReporteBase):
    TITULO = "REPORTE DE INVENTARIO"
    ARCHIVO = "reporte_inventario"
    COLUMNAS = [("codigo", "Código", 130, "w"), ("descripcion", "Descripción", 280, "w"),
                ("departamento", "Departamento", 130, "w"), ("existencia", "Existencia", 80, "center"),
                ("costo", "Costo", 80, "e"), ("venta", "Precio venta", 90, "e"),
                ("valor_costo", "Valor al costo", 110, "e"), ("valor_venta", "Valor de venta", 110, "e")]

    def _construir_filtros(self, marco):
        tk.Label(marco, text="Buscar:", bg=BG_WHITE, font=FONT_LABEL).pack(side="left")
        self.texto_var = tk.StringVar()
        tk.Entry(marco, textvariable=self.texto_var, font=FONT_LABEL, width=26, relief="solid", bd=1
                 ).pack(side="left", padx=(4, 12), ipady=3)
        tk.Label(marco, text="Departamento:", bg=BG_WHITE, font=FONT_LABEL).pack(side="left")
        self._deps = c_inv.departamentos()
        self.dep_cb = ttk.Combobox(marco, state="readonly", font=FONT_LABEL, width=22,
                                   values=["Todos"] + [d["nombre"] for d in self._deps])
        self.dep_cb.current(0)
        self.dep_cb.pack(side="left", padx=4)
        self.texto_var.trace_add("write", lambda *_: self.actualizar())
        self.dep_cb.bind("<<ComboboxSelected>>", lambda e: self.actualizar())

    def _cargar(self):
        idx = self.dep_cb.current()
        id_dep = self._deps[idx - 1]["id"] if idx > 0 else None
        datos, tot = c_inv.reporte_inventario(self.texto_var.get(), id_dep)
        filas = []
        for f in datos:
            comun = (f["codigo_barras"], f["descripcion"], f["departamento"] or "")
            mostrar = comun + (fmt(f["existencia_actual"]), formato(f["precio_costo"]), formato(f["precio_venta"]),
                               formato(f["valor_costo"]), formato(f["valor_venta"]))
            exportar = comun + (f["existencia_actual"], f["precio_costo"], f["precio_venta"],
                                f["valor_costo"], f["valor_venta"])
            filas.append((mostrar, exportar, "alerta" if f["existencia_actual"] <= 0 else ""))
        resumen = (f"{tot['productos']} producto(s)  ·  {fmt(tot['unidades'])} unidades  ·  "
                   f"Valor al costo: {formato(tot['valor_costo'])}  ·  Valor de venta: {formato(tot['valor_venta'])}")
        return filas, resumen


# ═════════════════════════════════════════════════════════════════════════════
class PantallaMovimientos(_ReporteBase):
    TITULO = "REPORTE DE MOVIMIENTOS"
    ARCHIVO = "movimientos_inventario"
    COLUMNAS = [("fecha", "Fecha", 120, "center"), ("codigo", "Código", 110, "w"),
                ("producto", "Producto", 220, "w"), ("tipo", "Tipo", 130, "w"),
                ("cant", "Cant.", 60, "center"), ("saldo", "Saldo", 60, "center"),
                ("motivo", "Motivo", 260, "w"), ("usuario", "Usuario", 120, "w"),
                ("ticket", "Ticket", 60, "center")]
    TIPOS = [("Todos", None)] + [(c_inv.NOMBRE_TIPO[k], k) for k in
                                 ("ENTRADA", "AJUSTE_ENTRADA", "AJUSTE_SALIDA", "VENTA", "DEVOLUCION", "CANCELACION")]

    def _construir_filtros(self, marco):
        self.desde_var = tk.StringVar(value=(date.today() - timedelta(days=29)).strftime("%d/%m/%Y"))
        self.hasta_var = tk.StringVar(value=c_inv.hoy_txt())
        self.texto_var = tk.StringVar()

        fila1 = tk.Frame(marco, bg=BG_WHITE)
        fila1.pack(fill="x")
        for texto, var in (("Desde:", self.desde_var), ("Hasta:", self.hasta_var)):
            tk.Label(fila1, text=texto, bg=BG_WHITE, font=FONT_LABEL).pack(side="left")
            e = tk.Entry(fila1, textvariable=var, font=FONT_LABEL, width=11, relief="solid", bd=1)
            e.pack(side="left", padx=(4, 10), ipady=3)
            e.bind("<Return>", lambda ev: self.actualizar())
        tk.Label(fila1, text="Tipo:", bg=BG_WHITE, font=FONT_LABEL).pack(side="left")
        self.tipo_cb = ttk.Combobox(fila1, state="readonly", font=FONT_LABEL, width=20,
                                    values=[t[0] for t in self.TIPOS])
        self.tipo_cb.current(0)
        self.tipo_cb.pack(side="left", padx=(4, 10))
        self.tipo_cb.bind("<<ComboboxSelected>>", lambda e: self.actualizar())
        tk.Label(fila1, text="Producto:", bg=BG_WHITE, font=FONT_LABEL).pack(side="left")
        e = tk.Entry(fila1, textvariable=self.texto_var, font=FONT_LABEL, width=20, relief="solid", bd=1)
        e.pack(side="left", padx=(4, 10), ipady=3)
        e.bind("<Return>", lambda ev: self.actualizar())
        tk.Button(fila1, text="🔍 Buscar", bg=BTN_MORADO, fg="white", font=FONT_BOLD, relief="flat", padx=10,
                  pady=3, cursor="hand2", command=self.actualizar).pack(side="left")

        fila2 = tk.Frame(marco, bg=BG_WHITE)
        fila2.pack(fill="x", pady=(6, 0))
        tk.Label(fila2, text="Atajos:", bg=BG_WHITE, fg=FG_GRAY, font=FONT_LABEL).pack(side="left")
        for texto, dias in (("Hoy", 0), ("Últimos 7 días", 6), ("Últimos 30 días", 29)):
            tk.Button(fila2, text=texto, bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat", padx=8, pady=2,
                      cursor="hand2", command=lambda d=dias: self._rango(d)).pack(side="left", padx=4)

    def _rango(self, dias):
        self.desde_var.set((date.today() - timedelta(days=dias)).strftime("%d/%m/%Y"))
        self.hasta_var.set(c_inv.hoy_txt())
        self.actualizar()

    def _cargar(self):
        tipo = self.TIPOS[self.tipo_cb.current()][1]
        datos, truncado = c_inv.reporte_movimientos(self.desde_var.get(), self.hasta_var.get(), tipo,
                                                    self.texto_var.get())
        filas = []
        for f in datos:
            sale = f["tipo"] not in c_inv.ENTRADAS
            cantidad = -f["cantidad"] if sale else f["cantidad"]
            comun = (c_inv.fecha_corta(f["fecha_hora"]), f["codigo_barras"], f["descripcion"],
                     c_inv.NOMBRE_TIPO.get(f["tipo"], f["tipo"]))
            cola = (f["motivo"] or "", f["usuario"], f["folio_ticket"] or "")
            filas.append((comun + (("+" if not sale else "") + fmt(cantidad), fmt(f["saldo_despues"])) + cola,
                          comun + (cantidad, f["saldo_despues"]) + cola, "alerta" if sale else ""))
        resumen = f"{len(filas)} movimiento(s)" + ("  (se muestran los primeros 1000: acota las fechas)" if truncado else "")
        return filas, resumen


# ═════════════════════════════════════════════════════════════════════════════
class PantallaKardex(_ReporteBase):
    TITULO = "KARDEX DE INVENTARIO"
    ARCHIVO = "kardex"
    COLUMNAS = [("fecha", "Fecha", 120, "center"), ("concepto", "Concepto", 340, "w"),
                ("entrada", "Entrada", 80, "center"), ("salida", "Salida", 80, "center"),
                ("saldo", "Saldo", 80, "center"), ("usuario", "Usuario", 130, "w"),
                ("ticket", "Ticket", 70, "center")]

    def _construir_filtros(self, marco):
        self.producto = None
        self.codigo_var = tk.StringVar()
        tk.Label(marco, text="Código del Producto", bg=BG_WHITE, font=FONT_LABEL).pack(side="left", padx=(0, 8))
        self.entry = tk.Entry(marco, textvariable=self.codigo_var, font=FONT_LABEL, width=28, relief="solid", bd=1)
        self.entry.pack(side="left", ipady=3)
        self.entry.bind("<Return>", lambda e: self._por_codigo())
        tk.Button(marco, text="Buscar por nombre…", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat", padx=8,
                  pady=3, cursor="hand2", command=self._por_lista).pack(side="left", padx=8)
        self.info_var = tk.StringVar(value="Elige un producto para ver su historial.")
        tk.Label(marco, textvariable=self.info_var, bg=BG_WHITE, fg=FG_PURPLE, font=FONT_BOLD).pack(side="left", padx=8)

    def _por_codigo(self):
        try:
            self.producto = c_inv.buscar_producto(self.codigo_var.get(), exigir_inventario=False)
        except ErrorInventario as e:
            messagebox.showwarning("Kardex", str(e), parent=self)
            return
        self._mostrar()

    def _por_lista(self):
        elegido = dlg.buscar_producto(self.top, self.codigo_var.get().strip())
        if elegido is not None:
            self.producto = elegido
            self._mostrar()

    def _mostrar(self):
        self.codigo_var.set("")
        p = self.producto
        self.info_var.set(f"{p['descripcion']}  ({p['codigo_barras']})  ·  Existencia actual: "
                          f"{fmt(p['existencia_actual'])}")
        self.actualizar()
        self.entry.focus_set()

    def _cargar(self):
        if self.producto is None:
            return [], ""
        filas = []
        for f in c_inv.kardex(self.producto["id_producto"]):
            concepto = c_inv.NOMBRE_TIPO.get(f["tipo"], f["tipo"]) + (f" – {f['motivo']}" if f["motivo"] else "")
            fila = (c_inv.fecha_corta(f["fecha_hora"]), concepto)
            mostrar = fila + (_guion(f["entrada"]), _guion(f["salida"]), fmt(f["saldo_despues"]),
                              f["usuario"], f["folio_ticket"] or "")
            exportar = fila + ("" if f["entrada"] is None else f["entrada"],
                               "" if f["salida"] is None else f["salida"], f["saldo_despues"],
                               f["usuario"], f["folio_ticket"] or "")
            filas.append((mostrar, exportar, ""))
        return filas, f"{len(filas)} movimiento(s) en el historial de este producto."