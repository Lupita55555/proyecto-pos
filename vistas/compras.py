# vistas/compras.py - Compras: entrada de mercancía con proveedor y costo + historial de compras
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from controladores import compras as c_compras
from controladores.dinero import formato
from controladores.sesion import sesion

BG_MAIN = "#f0f4f8"
BG_HEADER = "#1a4f8a"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
FG_RED = "#c62828"
BTN_GREEN = "#2e7d32"
BTN_BLUE = "#1565c0"
BTN_GRAY = "#757575"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_TOTAL = ("Segoe UI", 14, "bold")

SIN_PROVEEDOR = "(sin proveedor)"


def _fmt(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


class VistaCompras(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self.proveedores = []          # lista de dicts (mismo orden que el combo)
        self.resultados = []           # resultados de la última búsqueda
        self.producto = None           # producto elegido, pendiente de agregar
        self.lineas = []               # [{'producto': dict, 'cantidad', 'costo'}]

        header = tk.Frame(self, bg=BG_HEADER, height=36)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  COMPRAS", bg=BG_HEADER, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=4)
        tk.Label(header, text="entrada de mercancía con proveedor y costo  ", bg=BG_HEADER, fg="#aad4ff",
                 font=FONT_LABEL).pack(side="right")

        style = ttk.Style()
        style.configure("Compras.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Compras.Treeview.Heading", font=FONT_BOLD)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_nueva = tk.Frame(nb, bg=BG_MAIN)
        self.tab_hist = tk.Frame(nb, bg=BG_MAIN)
        nb.add(self.tab_nueva, text="  Nueva compra  ")
        nb.add(self.tab_hist, text="  Historial de compras  ")
        self._construir_nueva(self.tab_nueva)
        self._construir_historial(self.tab_hist)
        self._cargar_proveedores()
        self.e_buscar.focus_set()

    # ── Nueva compra ──────────────────────────────────────────────────────────
    def _construir_nueva(self, tab):
        f1 = tk.Frame(tab, bg=BG_MAIN)
        f1.pack(fill="x", padx=8, pady=(10, 4))
        tk.Label(f1, text="Proveedor:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.cb_prov = ttk.Combobox(f1, state="readonly", width=30, font=FONT_LABEL)
        self.cb_prov.pack(side="left", padx=(6, 4))
        tk.Button(f1, text="＋ Nuevo", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_LABEL, relief="flat", padx=8,
                  cursor="hand2", command=self._nuevo_proveedor).pack(side="left", padx=(0, 18))
        tk.Label(f1, text="Factura / referencia:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.var_ref = tk.StringVar()
        tk.Entry(f1, textvariable=self.var_ref, width=22, font=FONT_LABEL, relief="solid", bd=1
                 ).pack(side="left", padx=6, ipady=2)

        f2 = tk.Frame(tab, bg=BG_MAIN)
        f2.pack(fill="x", padx=8, pady=(8, 2))
        tk.Label(f2, text="Producto (código o nombre):", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.var_buscar = tk.StringVar()
        self.e_buscar = tk.Entry(f2, textvariable=self.var_buscar, width=32, font=FONT_LABEL, relief="solid", bd=1)
        self.e_buscar.pack(side="left", padx=6, ipady=2)
        self.e_buscar.bind("<Return>", lambda e: self._buscar())
        tk.Button(f2, text="Buscar", bg=BTN_BLUE, fg=FG_WHITE, font=FONT_LABEL, relief="flat", padx=10,
                  cursor="hand2", command=self._buscar).pack(side="left")

        self.tree_res = ttk.Treeview(tab, columns=("codigo", "desc", "exist", "costo"), show="headings",
                                     height=4, selectmode="browse", style="Compras.Treeview")
        for col, texto, ancho, anc in (("codigo", "Código", 130, "w"), ("desc", "Descripción", 360, "w"),
                                       ("exist", "Existencia", 90, "e"), ("costo", "Costo actual", 100, "e")):
            self.tree_res.heading(col, text=texto)
            self.tree_res.column(col, width=ancho, anchor=anc)
        self.tree_res.pack(fill="x", padx=8, pady=(4, 2))
        self.tree_res.bind("<Double-1>", lambda e: self._elegir())
        self.tree_res.bind("<Return>", lambda e: self._elegir())

        f3 = tk.Frame(tab, bg=BG_MAIN)
        f3.pack(fill="x", padx=8, pady=(4, 4))
        self.lbl_prod = tk.Label(f3, text="Elige un producto de la lista (doble clic o Enter).", bg=BG_MAIN,
                                 fg=FG_GRAY, font=FONT_LABEL, width=52, anchor="w")
        self.lbl_prod.pack(side="left")
        tk.Label(f3, text="Cantidad:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left", padx=(8, 2))
        self.var_cant = tk.StringVar()
        self.e_cant = tk.Entry(f3, textvariable=self.var_cant, width=8, font=FONT_LABEL, relief="solid", bd=1)
        self.e_cant.pack(side="left", ipady=2)
        tk.Label(f3, text="Costo unitario:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left", padx=(10, 2))
        self.var_costo = tk.StringVar()
        self.e_costo = tk.Entry(f3, textvariable=self.var_costo, width=9, font=FONT_LABEL, relief="solid", bd=1)
        self.e_costo.pack(side="left", ipady=2)
        tk.Button(f3, text="Agregar", bg=BTN_GREEN, fg=FG_WHITE, font=FONT_BOLD, relief="flat", padx=12,
                  cursor="hand2", command=self._agregar).pack(side="left", padx=10)
        self.e_cant.bind("<Return>", lambda e: self.e_costo.focus_set())
        self.e_costo.bind("<Return>", lambda e: self._agregar())

        self.tree = ttk.Treeview(tab, columns=("codigo", "desc", "cant", "costo", "importe"), show="headings",
                                 selectmode="browse", style="Compras.Treeview")
        for col, texto, ancho, anc in (("codigo", "Código", 130, "w"), ("desc", "Descripción", 360, "w"),
                                       ("cant", "Cantidad", 90, "e"), ("costo", "Costo unit.", 100, "e"),
                                       ("importe", "Importe", 110, "e")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anc)
        self.tree.pack(fill="both", expand=True, padx=8, pady=(2, 4))
        self.tree.bind("<Delete>", lambda e: self._quitar())

        f4 = tk.Frame(tab, bg=BG_MAIN)
        f4.pack(fill="x", padx=8, pady=(0, 8))
        tk.Button(f4, text="Quitar renglón", bg="#e53935", fg=FG_WHITE, font=FONT_LABEL, relief="flat", padx=10,
                  cursor="hand2", command=self._quitar).pack(side="left")
        opciones = tk.Frame(f4, bg=BG_MAIN)
        opciones.pack(side="left", padx=20)
        self.var_actualizar = tk.BooleanVar(value=True)
        self.var_recalcular = tk.BooleanVar(value=False)
        tk.Checkbutton(opciones, text="Actualizar el costo del producto", variable=self.var_actualizar,
                       bg=BG_MAIN, font=FONT_LABEL, command=self._sync_opciones).pack(anchor="w")
        self.chk_recalcular = tk.Checkbutton(opciones, text="Recalcular el precio de venta con su % de ganancia",
                                             variable=self.var_recalcular, bg=BG_MAIN, font=FONT_LABEL)
        self.chk_recalcular.pack(anchor="w")
        self.var_caja = tk.BooleanVar(value=True)
        tk.Checkbutton(opciones, text="Pagar con efectivo de la caja (se descuenta como salida)",
                       variable=self.var_caja, bg=BG_MAIN, font=FONT_LABEL).pack(anchor="w")
        tk.Button(f4, text="✔ Registrar compra", bg=BTN_GREEN, fg=FG_WHITE, font=FONT_BOLD, relief="flat",
                  padx=16, pady=6, cursor="hand2", command=self._registrar).pack(side="right")
        self.lbl_total = tk.Label(f4, text="Total: $0.00", bg=BG_MAIN, font=FONT_TOTAL, fg=FG_DARK)
        self.lbl_total.pack(side="right", padx=20)
        self._sync_opciones()

    def _sync_opciones(self):
        if self.var_actualizar.get():
            self.chk_recalcular.config(state="normal")
        else:
            self.var_recalcular.set(False)
            self.chk_recalcular.config(state="disabled")

    def _cargar_proveedores(self, seleccionar=None):
        self.proveedores = c_compras.proveedores()
        self.cb_prov["values"] = [SIN_PROVEEDOR] + [p["nombre"] for p in self.proveedores]
        nombre = seleccionar or SIN_PROVEEDOR
        self.cb_prov.set(nombre)

    def _id_proveedor(self):
        i = self.cb_prov.current()
        return None if i <= 0 else self.proveedores[i - 1]["id_proveedor"]

    def _nuevo_proveedor(self):
        nombre = simpledialog.askstring("Nuevo proveedor", "Nombre del proveedor:", parent=self)
        if nombre is None:
            return
        tel = simpledialog.askstring("Nuevo proveedor", "Teléfono (opcional):", parent=self) or ""
        try:
            c_compras.crear_proveedor(nombre, tel)
        except c_compras.ErrorCompra as e:
            messagebox.showwarning("Proveedor", str(e), parent=self)
            return
        self._cargar_proveedores(seleccionar=" ".join(nombre.split()))

    def _buscar(self):
        texto = self.var_buscar.get().strip()
        if not texto:
            return
        try:
            self.resultados = c_compras.buscar_productos(texto)
        except Exception as e:
            messagebox.showerror("Compras", f"No se pudo buscar: {e}", parent=self)
            return
        self.tree_res.delete(*self.tree_res.get_children())
        for i, p in enumerate(self.resultados):
            self.tree_res.insert("", "end", iid=str(i), values=(
                p["codigo_barras"], p["descripcion"], _fmt(p["existencia_actual"]), formato(p["precio_costo"])))
        if not self.resultados:
            self._poner_producto(None)
            messagebox.showinfo("Compras", "No se encontró ningún producto que maneje inventario con ese "
                                           "código o nombre.", parent=self)
        elif len(self.resultados) == 1:
            self.tree_res.selection_set("0")
            self._elegir()

    def _elegir(self):
        sel = self.tree_res.selection()
        if sel:
            self._poner_producto(self.resultados[int(sel[0])])

    def _poner_producto(self, p):
        self.producto = p
        if p is None:
            self.lbl_prod.config(text="Elige un producto de la lista (doble clic o Enter).", fg=FG_GRAY)
            return
        self.lbl_prod.config(text=f"{p['descripcion']}  (existencia {_fmt(p['existencia_actual'])})",
                             fg=FG_DARK)
        self.var_cant.set("")
        self.var_costo.set(f"{p['precio_costo']:.2f}" if p["precio_costo"] else "")
        self.e_cant.focus_set()

    def _agregar(self):
        if self.producto is None:
            messagebox.showwarning("Compras", "Primero busca y elige un producto.", parent=self)
            return
        try:
            cantidad, costo = c_compras.validar_linea(self.producto, self.var_cant.get(), self.var_costo.get())
        except c_compras.ErrorCompra as e:
            messagebox.showwarning("Compras", str(e), parent=self)
            return
        self.lineas.append({"producto": self.producto, "cantidad": cantidad, "costo": costo})
        self._poner_producto(None)
        self.var_cant.set("")
        self.var_costo.set("")
        self.var_buscar.set("")
        self.tree_res.delete(*self.tree_res.get_children())
        self._refrescar()
        self.e_buscar.focus_set()

    def _quitar(self):
        sel = self.tree.selection()
        if sel:
            del self.lineas[int(sel[0])]
            self._refrescar()

    def _refrescar(self):
        self.tree.delete(*self.tree.get_children())
        total = 0.0
        for i, l in enumerate(self.lineas):
            importe = round(l["cantidad"] * l["costo"], 2)
            total += importe
            self.tree.insert("", "end", iid=str(i), values=(
                l["producto"]["codigo_barras"], l["producto"]["descripcion"], _fmt(l["cantidad"]),
                formato(l["costo"]), formato(importe)))
        self.lbl_total.config(text=f"Total: {formato(round(total, 2))}")

    def _registrar(self):
        if not self.lineas:
            messagebox.showwarning("Compras", "Agrega al menos un producto.", parent=self)
            return
        total = round(sum(l["cantidad"] * l["costo"] for l in self.lineas), 2)
        extra = "\nSe descontará del efectivo de la caja." if self.var_caja.get() else ""
        if self.var_actualizar.get():
            extra = "\nSe actualizará el costo de los productos" + (
                " y se recalculará su precio de venta." if self.var_recalcular.get() else ".")
        if not messagebox.askyesno("Registrar compra",
                                   f"{len(self.lineas)} renglón(es) por {formato(total)}.\n"
                                   f"Las existencias subirán de inmediato.{extra}\n\n¿Registrar la compra?",
                                   parent=self):
            return
        datos = [{"id_producto": l["producto"]["id_producto"], "cantidad": l["cantidad"], "costo": l["costo"]}
                 for l in self.lineas]
        try:
            r = c_compras.registrar_compra(datos, self._id_proveedor(), self.var_ref.get(), "",
                                           self.var_actualizar.get(), self.var_recalcular.get(),
                                           sesion.usuario["id_usuario"], self.var_caja.get())
        except c_compras.ErrorCompra as e:
            messagebox.showwarning("No se pudo registrar", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Compras", f"Error al registrar: {e}", parent=self)
            return
        messagebox.showinfo("Compra registrada", f"Compra #{r['id_compra']} por {formato(r['total'])}.",
                            parent=self)
        self.lineas.clear()
        self._refrescar()
        self.var_ref.set("")
        self._cargar_proveedores()
        self._consultar_historial()
        self.e_buscar.focus_set()

    # ── Historial ─────────────────────────────────────────────────────────────
    def _construir_historial(self, tab):
        f = tk.Frame(tab, bg=BG_MAIN)
        f.pack(fill="x", padx=8, pady=10)
        tk.Label(f, text="Del:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.var_desde = tk.StringVar(value="01" + c_compras.hoy_txt()[2:])
        tk.Entry(f, textvariable=self.var_desde, width=11, font=FONT_LABEL, relief="solid", bd=1
                 ).pack(side="left", padx=(4, 10), ipady=2)
        tk.Label(f, text="Al:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.var_hasta = tk.StringVar(value=c_compras.hoy_txt())
        tk.Entry(f, textvariable=self.var_hasta, width=11, font=FONT_LABEL, relief="solid", bd=1
                 ).pack(side="left", padx=(4, 10), ipady=2)
        tk.Button(f, text="Consultar", bg=BTN_BLUE, fg=FG_WHITE, font=FONT_LABEL, relief="flat", padx=12,
                  cursor="hand2", command=self._consultar_historial).pack(side="left")
        tk.Label(f, text="(día/mes/año)", bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL).pack(side="left", padx=8)
        self.lbl_hist_total = tk.Label(f, text="", bg=BG_MAIN, font=FONT_BOLD)
        self.lbl_hist_total.pack(side="right")

        self.tree_h = ttk.Treeview(tab, columns=("id", "fecha", "prov", "ref", "lineas", "total", "usuario"),
                                   show="headings", height=8, selectmode="browse", style="Compras.Treeview")
        for col, texto, ancho, anc in (("id", "#", 50, "center"), ("fecha", "Fecha", 140, "center"),
                                       ("prov", "Proveedor", 200, "w"), ("ref", "Factura", 110, "w"),
                                       ("lineas", "Renglones", 80, "center"), ("total", "Total", 100, "e"),
                                       ("usuario", "Registró", 140, "w")):
            self.tree_h.heading(col, text=texto)
            self.tree_h.column(col, width=ancho, anchor=anc)
        self.tree_h.pack(fill="x", padx=8)
        self.tree_h.bind("<<TreeviewSelect>>", lambda e: self._ver_detalle())

        self.tree_d = ttk.Treeview(tab, columns=("codigo", "desc", "cant", "costo", "importe", "ant"),
                                   show="headings", selectmode="none", style="Compras.Treeview")
        for col, texto, ancho, anc in (("codigo", "Código", 120, "w"), ("desc", "Descripción", 300, "w"),
                                       ("cant", "Cantidad", 80, "e"), ("costo", "Costo unit.", 90, "e"),
                                       ("importe", "Importe", 100, "e"), ("ant", "Costo anterior", 100, "e")):
            self.tree_d.heading(col, text=texto)
            self.tree_d.column(col, width=ancho, anchor=anc)
        self.tree_d.pack(fill="both", expand=True, padx=8, pady=8)
        self._consultar_historial()

    def _consultar_historial(self):
        try:
            filas, total = c_compras.historial(self.var_desde.get(), self.var_hasta.get())
        except c_compras.ErrorCompra as e:
            messagebox.showwarning("Historial de compras", str(e), parent=self)
            return
        self.tree_h.delete(*self.tree_h.get_children())
        self.tree_d.delete(*self.tree_d.get_children())
        for f in filas:
            self.tree_h.insert("", "end", iid=str(f["id_compra"]), values=(
                f["id_compra"], f["fecha_hora"][:16], f["proveedor"], f["referencia"] or "", f["lineas"],
                formato(f["total"]), f["usuario"]))
        self.lbl_hist_total.config(text=f"{len(filas)} compra(s) · Total {formato(total)}")

    def _ver_detalle(self):
        sel = self.tree_h.selection()
        self.tree_d.delete(*self.tree_d.get_children())
        if not sel:
            return
        for d in c_compras.detalle(int(sel[0])):
            self.tree_d.insert("", "end", values=(
                d["codigo_barras"], d["descripcion"], _fmt(d["cantidad"]), formato(d["costo_unitario"]),
                formato(d["importe"]), formato(d["costo_anterior"])))
