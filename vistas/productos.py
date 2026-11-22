# vistas/productos.py - Pantalla de Productos (catálogo): lista + formulario
import math
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import productos as c_prod
from controladores.dinero import formato
from controladores.sesion import sesion
from modelos import productos as m_prod, catalogos as m_cat
from vistas.catalogo_dialogo import DialogoCatalogo
from vistas.dialogo_importar import importar_excel, descargar_plantilla

# ── Paleta ────────────────────────────────────────────────────────────────────
BG_MAIN = "#f5f5f5"
BG_HEADER = "#c8860a"
BG_WHITE = "#ffffff"
BG_INVENTARIO = "#f0f0f0"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GOLD = "#b8730a"
FG_GRAY = "#757575"
FG_RED = "#c62828"
BTN_GREEN = "#4caf50"
BTN_ORANGE = "#e67e22"
BTN_RED = "#e53935"
BTN_BLUE = "#1976d2"
SIDE_BAR = "#f0a500"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)
FONT_SECTION = ("Segoe UI", 11, "bold")

SIN_DEPTO = "- Sin Departamento -"
SIN_PROV = "- Sin Proveedor -"


def _a_float(texto):
    """Número del texto, o None si todavía no es válido (el usuario sigue escribiendo)."""
    try:
        v = float(texto.replace("$", "").replace(",", "").strip())
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def _fmt_cant(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


class VistaProductos(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self.id_editando = None        # None = producto nuevo
        self._calculando = False       # evita que los cálculos automáticos se disparen en cadena
        self._deps = []
        self._provs = []

        self._construir_encabezado()
        cuerpo = tk.Frame(self, bg=BG_MAIN)
        cuerpo.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._construir_lista(cuerpo)
        self._construir_formulario(cuerpo)

        self._cargar_catalogos()
        self._refrescar_lista()
        self._modo_nuevo()

    # ═════════════════════════════════════════════════════════════════════════
    # Construcción de la interfaz
    # ═════════════════════════════════════════════════════════════════════════
    def _construir_encabezado(self):
        header = tk.Frame(self, bg=BG_HEADER, height=34)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  PRODUCTOS", bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_TITLE).pack(side="left", pady=4)

        barra = tk.Frame(self, bg=BG_MAIN, pady=6)
        barra.pack(fill="x", padx=8)
        botones = [
            ("➕ Nuevo", BTN_GREEN, self._modo_nuevo),
            ("🔧 Modificar", BTN_ORANGE, self._modificar),
            ("🗑 Eliminar", BTN_RED, self._eliminar),
            ("🏢 Departamentos", BTN_BLUE, lambda: self._abrir_catalogo("departamentos", "Departamentos")),
            ("🚚 Proveedores", BTN_BLUE, lambda: self._abrir_catalogo("proveedores", "Proveedores")),
            ("📥 Importar Excel", BTN_GREEN, self._importar_excel),
            ("📄 Plantilla", BTN_BLUE, lambda: descargar_plantilla(self.winfo_toplevel())),
        ]
        for texto, color, cmd in botones:
            tk.Button(barra, text=texto, bg=color, fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                      padx=8, pady=4, cursor="hand2", command=cmd).pack(side="left", padx=2)

    def _construir_lista(self, padre):
        izq = tk.Frame(padre, bg=BG_MAIN, width=440)
        izq.pack(side="left", fill="y", padx=(0, 8))
        izq.pack_propagate(False)

        tk.Label(izq, text="Buscar (código o descripción):", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_LABEL).pack(anchor="w")
        self.buscar_var = tk.StringVar()
        self.buscar_var.trace_add("write", lambda *_: self._refrescar_lista())
        tk.Entry(izq, textvariable=self.buscar_var, font=FONT_LABEL, relief="solid", bd=1
                 ).pack(fill="x", pady=(2, 6), ipady=4)

        style = ttk.Style()
        style.configure("Prod.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Prod.Treeview.Heading", font=FONT_BOLD)

        marco = tk.Frame(izq, bd=1, relief="solid")
        marco.pack(fill="both", expand=True)
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("codigo", "descripcion", "precio", "existencia"),
                                 show="headings", style="Prod.Treeview", selectmode="browse",
                                 yscrollcommand=vsb.set)
        vsb.config(command=self.tree.yview)
        for col, texto, ancho, anchor in (("codigo", "Código", 105, "w"),
                                          ("descripcion", "Descripción", 195, "w"),
                                          ("precio", "Precio", 70, "e"),
                                          ("existencia", "Exist.", 55, "center")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor, stretch=(col == "descripcion"))
        self.tree.tag_configure("bajo", foreground=FG_RED)
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self._modificar())

        tk.Label(izq, text="Doble clic para modificar. En rojo: existencia en el mínimo o menos.",
                 bg=BG_MAIN, fg=FG_GRAY, font=FONT_SMALL, wraplength=420, justify="left"
                 ).pack(anchor="w", pady=(4, 0))

    def _construir_formulario(self, padre):
        der = tk.Frame(padre, bg=BG_MAIN)
        der.pack(side="left", fill="both", expand=True)

        self.titulo_var = tk.StringVar()
        tk.Label(der, textvariable=self.titulo_var, bg=BG_MAIN, fg=FG_GOLD,
                 font=FONT_SECTION).pack(anchor="w", pady=(0, 4))

        marco = tk.Frame(der, bg=BG_WHITE, bd=1, relief="solid")
        marco.pack(fill="both", expand=True)
        form = tk.Frame(marco, bg=BG_WHITE, padx=14, pady=10)
        form.pack(fill="x")

        self.v = {k: tk.StringVar() for k in
                  ("codigo", "descripcion", "costo", "ganancia", "venta", "mayoreo",
                   "existencia", "minimo", "maximo")}
        self.tipo_var = tk.StringVar(value=c_prod.UNIDAD)
        self.iva_var = tk.BooleanVar(value=True)
        self.inv_var = tk.BooleanVar(value=True)

        def etiqueta(fila, texto):
            tk.Label(form, text=texto, bg=BG_WHITE, font=FONT_LABEL, fg=FG_DARK, anchor="e",
                     width=16).grid(row=fila, column=0, sticky="e", pady=4, padx=(0, 8))

        def campo(fila, texto, clave, ancho):
            etiqueta(fila, texto)
            e = tk.Entry(form, textvariable=self.v[clave], font=FONT_LABEL, width=ancho,
                         relief="solid", bd=1)
            e.grid(row=fila, column=1, sticky="w", pady=4)
            return e

        self.e_codigo = campo(0, "Código de Barras", "codigo", 30)
        self.e_descripcion = campo(1, "Descripción", "descripcion", 40)
        self.e_codigo.bind("<Return>", lambda e: self.e_descripcion.focus_set())  # escáner + Enter

        etiqueta(2, "Se vende")
        fila_tipo = tk.Frame(form, bg=BG_WHITE)
        fila_tipo.grid(row=2, column=1, sticky="w", pady=4)
        for valor, texto, estado in ((c_prod.UNIDAD, "Por Unidad/Pza", "normal"),
                                     (c_prod.GRANEL, "A Granel (Usa Decimales)", "normal"),
                                     (c_prod.KIT, "Como paquete (kit)", "disabled")):
            tk.Radiobutton(fila_tipo, text=texto, variable=self.tipo_var, value=valor,
                           bg=BG_WHITE, font=FONT_LABEL, state=estado).pack(side="left", padx=(0, 8))

        campo(3, "Precio Costo", "costo", 14)
        etiqueta(4, "Ganancia")
        fila_gan = tk.Frame(form, bg=BG_WHITE)
        fila_gan.grid(row=4, column=1, sticky="w", pady=4)
        tk.Entry(fila_gan, textvariable=self.v["ganancia"], font=FONT_LABEL, width=8,
                 relief="solid", bd=1).pack(side="left")
        tk.Label(fila_gan, text="%", bg=BG_WHITE, font=FONT_LABEL).pack(side="left", padx=4)
        campo(5, "Precio Venta", "venta", 14)
        campo(6, "Precio Mayoreo", "mayoreo", 14)

        etiqueta(7, "Departamento")
        self.dep_cb = ttk.Combobox(form, font=FONT_LABEL, width=28, state="readonly")
        self.dep_cb.grid(row=7, column=1, sticky="w", pady=4)
        etiqueta(8, "Proveedor")
        self.prov_cb = ttk.Combobox(form, font=FONT_LABEL, width=28, state="readonly")
        self.prov_cb.grid(row=8, column=1, sticky="w", pady=4)

        tk.Checkbutton(form, text="El precio incluye IVA (16%)", variable=self.iva_var,
                       bg=BG_WHITE, font=FONT_LABEL).grid(row=9, column=1, sticky="w", pady=4)

        # Cálculos automáticos: costo/ganancia -> venta, y venta -> ganancia
        self.v["costo"].trace_add("write", self._recalcular_venta)
        self.v["ganancia"].trace_add("write", self._recalcular_venta)
        self.v["venta"].trace_add("write", self._recalcular_ganancia)

        # ── Sección Inventario (barra lateral amarilla, como la maqueta) ──────
        inv_outer = tk.Frame(marco, bg=BG_WHITE)
        inv_outer.pack(fill="x", padx=14, pady=(4, 8))
        barra = tk.Frame(inv_outer, bg=SIDE_BAR, width=18)
        barra.pack(side="left", fill="y")
        tk.Label(barra, text="I\nn\nv\ne\nn\nt\na\nr\ni\no", bg=SIDE_BAR, fg=FG_WHITE,
                 font=("Segoe UI", 7, "bold"), justify="center").pack(expand=True)

        inv = tk.Frame(inv_outer, bg=BG_INVENTARIO, padx=12, pady=8)
        inv.pack(side="left", fill="both", expand=True)
        tk.Checkbutton(inv, text="Este producto SI utiliza inventario.", variable=self.inv_var,
                       bg=BG_INVENTARIO, font=FONT_LABEL, command=self._actualizar_estado_inventario
                       ).grid(row=0, column=0, columnspan=3, sticky="w", pady=2)

        def fila_inv(fila, antes, clave, despues=""):
            tk.Label(inv, text=antes, bg=BG_INVENTARIO, font=FONT_LABEL).grid(
                row=fila, column=0, sticky="e", padx=(0, 4), pady=4)
            e = tk.Entry(inv, textvariable=self.v[clave], font=FONT_LABEL, width=10,
                         relief="solid", bd=1)
            e.grid(row=fila, column=1, sticky="w", pady=4)
            if despues:
                tk.Label(inv, text=despues, bg=BG_INVENTARIO, font=FONT_LABEL).grid(
                    row=fila, column=2, sticky="w", padx=6)
            return e

        self.e_existencia = fila_inv(1, "Hay", "existencia", "en este momento.")
        self.e_minimo = fila_inv(2, "Mínimo", "minimo")
        self.e_maximo = fila_inv(3, "Máximo", "maximo")
        self.nota_existencia = tk.Label(inv, text="", bg=BG_INVENTARIO, fg=FG_GRAY, font=FONT_SMALL,
                                        wraplength=300, justify="left")
        self.nota_existencia.grid(row=4, column=0, columnspan=3, sticky="w")

        # ── Botón inferior ────────────────────────────────────────────────────
        self.boton_guardar = tk.Button(der, text="Crear artículo", bg=BTN_GREEN, fg=FG_WHITE,
                                       font=FONT_BOLD, relief="flat", padx=18, pady=6,
                                       cursor="hand2", command=self._guardar)
        self.boton_guardar.pack(anchor="w", pady=8)

    # ═════════════════════════════════════════════════════════════════════════
    # Datos de apoyo
    # ═════════════════════════════════════════════════════════════════════════
    def _cargar_catalogos(self):
        """Llena (o vuelve a llenar) los menús de departamento y proveedor, conservando la selección."""
        id_dep = self._id_combo(self.dep_cb, self._deps)
        id_prov = self._id_combo(self.prov_cb, self._provs)
        self._deps = m_cat.listar("departamentos")
        self._provs = m_cat.listar("proveedores")
        self.dep_cb["values"] = [SIN_DEPTO] + [d["nombre"] for d in self._deps]
        self.prov_cb["values"] = [SIN_PROV] + [p["nombre"] for p in self._provs]
        self._seleccionar_combo(self.dep_cb, self._deps, id_dep)
        self._seleccionar_combo(self.prov_cb, self._provs, id_prov)

    @staticmethod
    def _id_combo(combo, lista):
        idx = combo.current()
        return lista[idx - 1]["id"] if idx > 0 else None

    @staticmethod
    def _seleccionar_combo(combo, lista, id_):
        for i, fila in enumerate(lista, start=1):
            if fila["id"] == id_:
                combo.current(i)
                return
        combo.current(0)

    def _importar_excel(self):
        if importar_excel(self.winfo_toplevel(), sesion.usuario["id_usuario"]):
            self._cargar_catalogos()          # pueden haberse creado departamentos y proveedores
            self._refrescar_lista()

    def _abrir_catalogo(self, tipo, titulo):
        dlg = DialogoCatalogo(self.winfo_toplevel(), tipo, titulo)
        self.winfo_toplevel().wait_window(dlg)
        self._cargar_catalogos()
        self._refrescar_lista()

    # ═════════════════════════════════════════════════════════════════════════
    # Lista
    # ═════════════════════════════════════════════════════════════════════════
    def _refrescar_lista(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for p in m_prod.buscar(self.buscar_var.get()):
            usa = bool(p["utiliza_inventario"])
            existencia = _fmt_cant(p["existencia_actual"]) if usa else "—"
            bajo = usa and p["existencia_actual"] <= p["stock_minimo"] and p["stock_minimo"] > 0
            self.tree.insert("", "end", iid=str(p["id_producto"]),
                             values=(p["codigo_barras"], p["descripcion"],
                                     formato(p["precio_venta"]), existencia),
                             tags=("bajo",) if bajo else ())

    def _seleccionado(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    # ═════════════════════════════════════════════════════════════════════════
    # Cálculos automáticos de precio
    # ═════════════════════════════════════════════════════════════════════════
    def _recalcular_venta(self, *_):
        if self._calculando:
            return
        costo = _a_float(self.v["costo"].get())
        ganancia = _a_float(self.v["ganancia"].get())
        if costo is None or ganancia is None:
            return
        self._calculando = True
        self.v["venta"].set(f"{c_prod.calcular_precio_venta(costo, ganancia):.2f}")
        self._calculando = False

    def _recalcular_ganancia(self, *_):
        if self._calculando:
            return
        costo = _a_float(self.v["costo"].get())
        venta = _a_float(self.v["venta"].get())
        if costo is None or venta is None:
            return
        ganancia = c_prod.calcular_ganancia(costo, venta)
        if ganancia is None:
            return
        self._calculando = True
        self.v["ganancia"].set(f"{ganancia:.2f}")
        self._calculando = False

    # ═════════════════════════════════════════════════════════════════════════
    # Modos del formulario
    # ═════════════════════════════════════════════════════════════════════════
    def _actualizar_estado_inventario(self):
        usa = self.inv_var.get()
        nuevo = self.id_editando is None
        self.e_existencia.config(state="normal" if (usa and nuevo) else "disabled")
        self.e_minimo.config(state="normal" if usa else "disabled")
        self.e_maximo.config(state="normal" if usa else "disabled")
        if not usa:
            self.nota_existencia.config(text="Sin inventario: no se descuenta stock al vender (servicios, copias...).")
        elif not nuevo:
            self.nota_existencia.config(
                text="Para cambiar la existencia usa Inventario → Ajustes (así queda registrada).")
        else:
            self.nota_existencia.config(text="Esta existencia se registra como inventario inicial.")

    def _modo_nuevo(self):
        self.id_editando = None
        self.titulo_var.set("NUEVO PRODUCTO")
        self.boton_guardar.config(text="Crear artículo")
        self._calculando = True
        for clave in self.v:
            self.v[clave].set("")
        self.v["ganancia"].set("20.00")
        self._calculando = False
        self.tipo_var.set(c_prod.UNIDAD)
        self.iva_var.set(True)
        self.inv_var.set(True)
        self.dep_cb.current(0)
        self.prov_cb.current(0)
        self._actualizar_estado_inventario()
        seleccion = self.tree.selection()
        if seleccion:
            self.tree.selection_remove(*seleccion)
        self.e_codigo.focus_set()

    def _modificar(self):
        id_ = self._seleccionado()
        if id_ is None:
            messagebox.showinfo("Modificar", "Selecciona un producto de la lista.", parent=self)
            return
        p = m_prod.obtener(id_)
        if p is None:                       # lo eliminaron mientras tanto
            self._refrescar_lista()
            return
        self.id_editando = id_
        self.titulo_var.set("MODIFICAR PRODUCTO")
        self.boton_guardar.config(text="Guardar cambios")

        self._calculando = True             # cargar valores sin que se recalculen
        self.v["codigo"].set(p["codigo_barras"])
        self.v["descripcion"].set(p["descripcion"])
        self.v["costo"].set(f"{p['precio_costo']:.2f}")
        self.v["ganancia"].set(f"{p['porcentaje_ganancia']:.2f}")
        self.v["venta"].set(f"{p['precio_venta']:.2f}")
        self.v["mayoreo"].set("" if p["precio_mayoreo"] is None else f"{p['precio_mayoreo']:.2f}")
        self.v["existencia"].set(_fmt_cant(p["existencia_actual"]))
        self.v["minimo"].set(_fmt_cant(p["stock_minimo"]))
        self.v["maximo"].set(_fmt_cant(p["stock_maximo"]))
        self._calculando = False

        self.tipo_var.set(p["tipo_venta"])
        self.iva_var.set(bool(p["aplica_iva"]))
        self.inv_var.set(bool(p["utiliza_inventario"]))
        self._seleccionar_combo(self.dep_cb, self._deps, p["id_departamento"])
        self._seleccionar_combo(self.prov_cb, self._provs, p["id_proveedor"])
        self._actualizar_estado_inventario()
        self.e_descripcion.focus_set()

    # ═════════════════════════════════════════════════════════════════════════
    # Guardar / eliminar
    # ═════════════════════════════════════════════════════════════════════════
    def _leer_formulario(self):
        return {
            "codigo_barras": self.v["codigo"].get(),
            "descripcion": self.v["descripcion"].get(),
            "tipo_venta": self.tipo_var.get(),
            "precio_costo": self.v["costo"].get(),
            "porcentaje_ganancia": self.v["ganancia"].get(),
            "precio_venta": self.v["venta"].get(),
            "precio_mayoreo": self.v["mayoreo"].get(),
            "id_departamento": self._id_combo(self.dep_cb, self._deps),
            "id_proveedor": self._id_combo(self.prov_cb, self._provs),
            "aplica_iva": self.iva_var.get(),
            "utiliza_inventario": self.inv_var.get(),
            "existencia_actual": self.v["existencia"].get(),
            "stock_minimo": self.v["minimo"].get(),
            "stock_maximo": self.v["maximo"].get(),
        }

    def _guardar(self):
        datos = self._leer_formulario()
        try:
            if self.id_editando is None:
                c_prod.crear(datos, sesion.usuario["id_usuario"])
            else:
                c_prod.actualizar(self.id_editando, datos)
        except c_prod.CodigoDesactivado as e:
            p = e.producto
            if not messagebox.askyesno(
                    "Producto eliminado anteriormente",
                    f"Ese código perteneció a «{p['descripcion']}», que fue eliminado.\n\n"
                    f"¿Quieres reactivarlo con los datos que escribiste?\n"
                    f"Se conservará su existencia actual ({_fmt_cant(p['existencia_actual'])}).",
                    parent=self):
                return
            try:
                c_prod.reactivar(p["id_producto"], datos)
            except c_prod.ErrorProducto as e2:
                messagebox.showwarning("Revisa los datos", str(e2), parent=self)
                return
        except c_prod.ErrorProducto as e:
            messagebox.showwarning("Revisa los datos", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el producto:\n{e}", parent=self)
            return

        messagebox.showinfo("Producto guardado", "Producto guardado con éxito.", parent=self)
        self._modo_nuevo()
        self._refrescar_lista()

    def _eliminar(self):
        id_ = self._seleccionado()
        if id_ is None:
            messagebox.showinfo("Eliminar", "Selecciona un producto de la lista.", parent=self)
            return
        nombre = self.tree.item(str(id_), "values")[1]
        if not messagebox.askyesno(
                "Eliminar producto",
                f"¿Eliminar «{nombre}»?\n\nDejará de aparecer en ventas e inventario, "
                f"pero las ventas anteriores se conservan.", parent=self):
            return
        try:
            c_prod.eliminar(id_)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar:\n{e}", parent=self)
            return
        if self.id_editando == id_:
            self._modo_nuevo()
        self._refrescar_lista()