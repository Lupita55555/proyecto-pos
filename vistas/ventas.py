# vistas/ventas.py - Pantalla principal de Ventas
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import efectivo as c_efectivo
from controladores import pendientes as c_pend
from controladores import venta as c_venta
from controladores.dinero import formato
from controladores.sesion import sesion
from vistas import dialogos_venta as dlg
from vistas.cobro import VentanaCobro
from vistas.dialogo_efectivo import pedir_movimiento
from vistas.dialogo_pendientes import elegir_pendiente, pedir_nombre_ticket, pedir_referencia

BG_MAIN = "#f0f4f8"
BG_ACTIONS = "#eef4fb"
BG_TABLE = "#ffffff"
BG_FOOTER = "#f5f5f5"
BG_TAB_OFF = "#c5d9f0"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_BLUE = "#1565c0"
FG_GREEN = "#2e7d32"
FG_RED = "#c62828"
FG_GRAY = "#757575"
ACCENT_BTN = "#4a90d9"
BTN_GRAY = "#757575"

FONT_TITLE = ("Segoe UI", 11, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)
FONT_COUNT = ("Segoe UI", 13, "bold")


def _fmt_cant(x):
    return str(int(x)) if x == int(x) else f"{x:.2f}"


class VistaVentas(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self._top = self.winfo_toplevel()
        self._bindings = []
        self._msg_job = None
        self.carrito = sesion.carritos[sesion.ticket_activo]

        self._construir()
        self._enlazar_teclas()
        self._cambiar_ticket(sesion.ticket_activo)
        self._mostrar_ultima_venta()
        self._actualizar_pendientes()
        self.entry.focus_set()

    # ═════════════════════════════════════════════════════════════════════════
    # Interfaz
    # ═════════════════════════════════════════════════════════════════════════
    def _construir(self):
        barra = tk.Frame(self, bg="#2979c8", height=28)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        self.titulo_var = tk.StringVar()
        tk.Label(barra, textvariable=self.titulo_var, bg="#2979c8", fg=FG_WHITE, font=FONT_TITLE,
                 padx=10).pack(side="left", pady=4)

        # Código del producto
        busq = tk.Frame(self, bg=BG_MAIN, pady=6)
        busq.pack(fill="x", padx=8)
        tk.Label(busq, text="Código del Producto:", bg=BG_MAIN, font=FONT_LABEL, fg=FG_DARK).pack(side="left")
        self.codigo_var = tk.StringVar()
        self.entry = tk.Entry(busq, textvariable=self.codigo_var, width=42, font=FONT_LABEL, relief="solid", bd=1)
        self.entry.pack(side="left", padx=(4, 8), ipady=4)
        self.entry.bind("<Return>", lambda e: self._agregar())
        tk.Button(busq, text="ENTER – Agregar Producto", bg=ACCENT_BTN, fg=FG_WHITE, font=FONT_BOLD,
                  relief="flat", padx=10, pady=4, cursor="hand2", command=self._agregar).pack(side="left")
        tk.Label(busq, text="Escanea o escribe el código.  Varias piezas: 3*código", bg=BG_MAIN,
                 fg=FG_GRAY, font=FONT_SMALL).pack(side="left", padx=10)

        # Botones de funciones especiales
        acciones = tk.Frame(self, bg=BG_ACTIONS, pady=4)
        acciones.pack(fill="x", padx=8)
        for texto, color, cmd in (("CTRL+P Art. Común", BTN_GRAY, self._articulo_comun),
                                  ("F10 Buscar", ACCENT_BTN, self._buscar),
                                  ("F11 Mayoreo", "#e67e22", self._mayoreo),
                                  ("F7 Entradas", FG_GREEN, self._entrada_efectivo),
                                  ("F8 Salidas", FG_RED, self._salida_efectivo)):
            tk.Button(acciones, text=texto, bg=color, fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                      padx=7, pady=3, cursor="hand2", command=cmd).pack(side="left", padx=2)
        self.btn_pend = tk.Button(acciones, text="Pendientes (0)", bg="#8e24aa", fg=FG_WHITE,
                                  font=FONT_SMALL, relief="flat", padx=7, pady=3, cursor="hand2",
                                  command=self._ver_pendientes)
        self.btn_pend.pack(side="left", padx=2)
        self.msg_lbl = tk.Label(acciones, text="", bg=BG_ACTIONS, font=FONT_BOLD, fg=FG_GREEN)
        self.msg_lbl.pack(side="left", padx=14)

        # Pestañas de ticket + tabla
        centro = tk.Frame(self, bg=BG_MAIN)
        centro.pack(fill="both", expand=True, padx=8, pady=(4, 0))
        self.tab_bar = tk.Frame(centro, bg=BG_TAB_OFF)
        self.tab_bar.pack(fill="x")

        style = ttk.Style()
        style.configure("Pos.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Pos.Treeview.Heading", font=FONT_BOLD)
        marco = tk.Frame(centro, bg=BG_TABLE, bd=1, relief="solid")
        marco.pack(fill="both", expand=True)
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        columnas = ("codigo", "descripcion", "precio", "cant", "importe", "existencia")
        self.tree = ttk.Treeview(marco, columns=columnas, show="headings", style="Pos.Treeview",
                                 selectmode="browse", yscrollcommand=vsb.set)
        vsb.config(command=self.tree.yview)
        for col, texto, ancho, anchor in (("codigo", "Código de Barras", 130, "w"),
                                          ("descripcion", "Descripción del Producto", 330, "w"),
                                          ("precio", "Precio Venta", 100, "center"),
                                          ("cant", "Cant.", 70, "center"),
                                          ("importe", "Importe", 100, "center"),
                                          ("existencia", "Existencia", 90, "center")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor, stretch=(col == "descripcion"))
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self._cambiar_cantidad())
        for tecla in ("<plus>", "<KP_Add>"):
            self.tree.bind(tecla, lambda e: self._sumar(1))
        for tecla in ("<minus>", "<KP_Subtract>"):
            self.tree.bind(tecla, lambda e: self._sumar(-1))
        self.tree.bind("<Delete>", lambda e: self._eliminar())

        # Pie
        pie = tk.Frame(self, bg=BG_FOOTER, pady=6)
        pie.pack(fill="x", side="bottom")

        izq = tk.Frame(pie, bg=BG_FOOTER)
        izq.pack(side="left", padx=8)
        cont = tk.Frame(izq, bg=BG_FOOTER)
        cont.pack(anchor="w")
        self.contador_var = tk.StringVar(value="0")
        tk.Label(cont, textvariable=self.contador_var, bg=BG_FOOTER, fg=FG_BLUE, font=FONT_COUNT).pack(side="left")
        tk.Label(cont, text="  Productos en la venta actual.", bg=BG_FOOTER, font=FONT_LABEL,
                 fg=FG_DARK).pack(side="left")
        botones = tk.Frame(izq, bg=BG_FOOTER)
        botones.pack(anchor="w", pady=(4, 0))
        tk.Button(botones, text="F5 Cambiar", bg=ACCENT_BTN, fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=8, pady=3, cursor="hand2", command=self._cambiar_nombre).pack(side="left", padx=2)
        tk.Button(botones, text="F6 Pendiente", bg="#8e24aa", fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=8, pady=3, cursor="hand2", command=self._pausar).pack(side="left", padx=2)
        tk.Button(botones, text="Eliminar", bg="#e53935", fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=8, pady=3, cursor="hand2", command=self._eliminar).pack(side="left", padx=2)
        tk.Label(botones, text="  F5 = nombre del ticket    Doble clic = cambiar cantidad    + / − = sumar o restar 1",
                 bg=BG_FOOTER, fg=FG_GRAY, font=FONT_SMALL).pack(side="left")

        medio = tk.Frame(pie, bg=BG_FOOTER)
        medio.pack(side="left", padx=30)
        self.ult_vars = {}
        for clave, texto in (("total", "Total:"), ("pago", "Pagó Con:"), ("cambio", "Cambio:")):
            fila = tk.Frame(medio, bg=BG_FOOTER)
            fila.pack(anchor="w")
            tk.Label(fila, text=texto, bg=BG_FOOTER, font=FONT_BOLD, fg=FG_DARK, width=10, anchor="w").pack(side="left")
            var = tk.StringVar()
            tk.Label(fila, textvariable=var, bg=BG_FOOTER, font=FONT_LABEL, fg=FG_DARK, width=14,
                     anchor="w").pack(side="left")
            self.ult_vars[clave] = var

        der = tk.Frame(pie, bg=BG_FOOTER)
        der.pack(side="right", padx=12)
        tk.Button(der, text="Reimprimir Último Ticket", bg="#e0e0e0", fg=FG_DARK, font=FONT_SMALL,
                  relief="flat", padx=6, pady=3, cursor="hand2",
                  command=self._reimprimir).pack(side="left", padx=(0, 14))
        tk.Button(der, text="⚙  F12 – Cobrar", bg=ACCENT_BTN, fg=FG_WHITE, font=("Segoe UI", 11, "bold"),
                  relief="flat", padx=20, pady=8, cursor="hand2",
                  command=self._cobrar).pack(side="left", padx=(0, 16))
        self.total_var = tk.StringVar(value="$0.00")
        tk.Label(der, textvariable=self.total_var, bg=BG_FOOTER, fg="#1a6abf",
                 font=("Segoe UI", 26, "bold")).pack(side="left")

    def _enlazar_teclas(self):
        """Atajos de teclado (se quitan al salir de la pantalla, ver destroy)."""
        def enlazar(secuencia, funcion):
            fid = self._top.bind(secuencia, lambda e: (funcion(), "break")[1], add="+")
            self._bindings.append((secuencia, fid))
        enlazar("<F5>", self._cambiar_nombre)
        enlazar("<F6>", self._pausar)
        enlazar("<F7>", self._entrada_efectivo)
        enlazar("<F8>", self._salida_efectivo)
        enlazar("<F10>", self._buscar)
        enlazar("<F11>", self._mayoreo)
        enlazar("<F12>", self._cobrar)
        enlazar("<Control-p>", self._articulo_comun)
        enlazar("<Control-P>", self._articulo_comun)

    def destroy(self):
        for secuencia, fid in self._bindings:
            try:
                self._top.unbind(secuencia, fid)
            except tk.TclError:
                pass
        if self._msg_job is not None:
            try:
                self.after_cancel(self._msg_job)
            except tk.TclError:
                pass
        super().destroy()

    # ═════════════════════════════════════════════════════════════════════════
    # Utilidades de pantalla
    # ═════════════════════════════════════════════════════════════════════════
    def _mensaje(self, texto, error=False):
        self.msg_lbl.config(text=texto, fg=FG_RED if error else FG_GREEN)
        if error:
            self.bell()
        if self._msg_job is not None:
            self.after_cancel(self._msg_job)
        self._msg_job = self.after(5000, lambda: self.msg_lbl.config(text=""))

    def _dibujar_pestanas(self):
        """Pestañas de ticket: nombre + ✕ para cerrar (menos el Ticket 1) y un ＋ al final."""
        for w in self.tab_bar.winfo_children():
            w.destroy()
        for i, carrito in enumerate(sesion.carritos):
            activo = i == sesion.ticket_activo
            bg = BG_TABLE if activo else BG_TAB_OFF
            fg = FG_DARK if activo else "#555555"
            tab = tk.Frame(self.tab_bar, bg=bg, cursor="hand2")
            tab.pack(side="left", padx=(0, 1))
            lbl = tk.Label(tab, text=carrito.nombre, bg=bg, fg=fg, font=FONT_BOLD,
                           padx=12 if i > 0 else 14, pady=4)
            lbl.pack(side="left")
            for w in (tab, lbl):
                w.bind("<Button-1>", lambda e, i=i: self._cambiar_ticket(i))
            if i > 0:                                  # el Ticket 1 nunca se cierra
                cerrar = tk.Label(tab, text="✕", bg=bg, fg="#999999", font=FONT_SMALL,
                                  padx=5, cursor="hand2")
                cerrar.pack(side="left", padx=(0, 6))
                cerrar.bind("<Button-1>", lambda e, i=i: self._cerrar_ticket(i))
                cerrar.bind("<Enter>", lambda e, w=cerrar: w.config(fg=FG_RED))
                cerrar.bind("<Leave>", lambda e, w=cerrar: w.config(fg="#999999"))
        mas = tk.Label(self.tab_bar, text="＋", bg=BG_TAB_OFF, fg=FG_BLUE, font=("Segoe UI", 11, "bold"),
                       padx=10, pady=2, cursor="hand2")
        mas.pack(side="left")
        mas.bind("<Button-1>", lambda e: self._nuevo_ticket())

    def _nuevo_ticket(self):
        try:
            c_venta.nuevo_ticket(sesion.carritos)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            return
        self._cambiar_ticket(len(sesion.carritos) - 1)

    def _cerrar_ticket(self, indice):
        carrito = sesion.carritos[indice]
        if not carrito.vacio:
            if not messagebox.askyesno(
                    f"Cerrar {carrito.nombre}",
                    f"{carrito.nombre} tiene {_fmt_cant(carrito.cantidad_total)} producto(s) "
                    f"por {formato(carrito.total)}.\n\n¿Cerrarlo sin cobrar? Se perderá su contenido.\n"
                    f"(Si quieres conservarlo, cancela y usa F6 Pendiente.)",
                    parent=self):
                return
        try:
            c_venta.cerrar_ticket(sesion.carritos, indice)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            return
        activo = sesion.ticket_activo
        if activo == indice:
            activo = indice - 1                        # pasa al ticket anterior
        elif activo > indice:
            activo -= 1                                # sigue en el mismo, que se recorrió
        self._cambiar_ticket(activo)

    def _cambiar_ticket(self, indice):
        sesion.ticket_activo = indice
        self.carrito = sesion.carritos[indice]
        self._dibujar_pestanas()
        self.titulo_var.set(f"VENTA – {self.carrito.nombre}")
        self._refrescar_tabla()
        self.entry.focus_set()

    def _refrescar_tabla(self, seleccionar=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, l in enumerate(self.carrito.lineas):
            existencia = _fmt_cant(l["existencia"]) if l["utiliza_inventario"] else "—"
            descripcion = l["descripcion"] + ("   [Mayoreo]" if l["mayoreo"] else "")
            self.tree.insert("", "end", iid=str(i),
                             values=(l["codigo_barras"], descripcion, formato(l["precio_unitario"]),
                                     _fmt_cant(l["cantidad"]), formato(l["importe"]), existencia))
        if seleccionar is not None and 0 <= seleccionar < len(self.carrito.lineas):
            self.tree.selection_set(str(seleccionar))
            self.tree.see(str(seleccionar))
        self.total_var.set(formato(self.carrito.total))
        self.contador_var.set(_fmt_cant(self.carrito.cantidad_total))

    def _mostrar_ultima_venta(self):
        v = sesion.ultima_venta
        self.ult_vars["total"].set(formato(v["total"]) if v else "")
        self.ult_vars["pago"].set(formato(v["pago_con"]) if v else "")
        self.ult_vars["cambio"].set(formato(v["cambio"]) if v else "")

    def _indice_seleccionado(self):
        sel = self.tree.selection()
        if not sel:
            self._mensaje("Selecciona un renglón de la lista.", error=True)
            return None
        return int(sel[0])

    # ═════════════════════════════════════════════════════════════════════════
    # Acciones
    # ═════════════════════════════════════════════════════════════════════════
    def _agregar(self):
        texto = self.codigo_var.get().strip()
        if not texto:
            return
        try:
            cantidad, codigo = c_venta.parsear_entrada(texto)
            producto = c_venta.buscar_producto(codigo)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            self.codigo_var.set("")
            return
        self.codigo_var.set("")
        self._agregar_producto(producto, cantidad)

    def _agregar_producto(self, producto, cantidad=None):
        try:
            if cantidad is None:
                cantidad = 1.0
                if producto["tipo_venta"] == c_venta.GRANEL:      # a granel: preguntar cuánto
                    cantidad = dlg.pedir_cantidad(self._top, producto["descripcion"], 1.0, granel=True)
                    if cantidad is None:
                        self.entry.focus_set()
                        return
            indice = c_venta.agregar_producto(self.carrito, producto, cantidad)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            self.entry.focus_set()
            return
        self._refrescar_tabla(seleccionar=indice)
        self._mensaje(f"Agregado: {producto['descripcion']}")
        self.entry.focus_set()

    def _buscar(self):
        producto = dlg.buscar_producto(self._top, self.codigo_var.get().strip())
        self.codigo_var.set("")
        if producto is None:
            self.entry.focus_set()
            return
        self._agregar_producto(producto)

    def _articulo_comun(self):
        datos = dlg.articulo_comun(self._top)
        if datos is None:
            self.entry.focus_set()
            return
        try:
            indice = c_venta.agregar_articulo_comun(self.carrito, datos["descripcion"],
                                                    datos["precio"], datos["cantidad"])
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            return
        self._refrescar_tabla(seleccionar=indice)
        self._mensaje(f"Agregado: {datos['descripcion']}")
        self.entry.focus_set()

    def _cambiar_cantidad(self):
        indice = self._indice_seleccionado()
        if indice is None:
            return
        linea = self.carrito.lineas[indice]
        nueva = dlg.pedir_cantidad(self._top, linea["descripcion"], linea["cantidad"],
                                   granel=linea["tipo_venta"] != c_venta.UNIDAD)
        if nueva is None:
            return
        try:
            c_venta.cambiar_cantidad(self.carrito, indice, nueva)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
        self._refrescar_tabla(seleccionar=indice)

    def _sumar(self, delta):
        sel = self.tree.selection()
        if not sel:
            return
        indice = int(sel[0])
        nueva = round(self.carrito.lineas[indice]["cantidad"] + delta, 2)
        if nueva <= 0:
            self._mensaje("Para quitar el producto usa Eliminar.", error=True)
            return
        try:
            c_venta.cambiar_cantidad(self.carrito, indice, nueva)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
        self._refrescar_tabla(seleccionar=indice)

    def _eliminar(self):
        indice = self._indice_seleccionado()
        if indice is None:
            return
        c_venta.quitar(self.carrito, indice)
        self._refrescar_tabla(seleccionar=min(indice, len(self.carrito.lineas) - 1))
        self.entry.focus_set()

    def _mayoreo(self):
        indice = self._indice_seleccionado()
        if indice is None:
            return
        try:
            activo = c_venta.alternar_mayoreo(self.carrito, indice)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            return
        self._refrescar_tabla(seleccionar=indice)
        self._mensaje("Precio de mayoreo aplicado." if activo else "Precio normal restaurado.")

    def _cobrar(self):
        if self.carrito.vacio:
            self._mensaje("No hay productos en la venta.", error=True)
            return
        resultado = VentanaCobro.pedir(self._top, self.carrito)
        if resultado is None:
            self.entry.focus_set()
            return
        sesion.ultima_venta = resultado
        indice = sesion.ticket_activo
        if indice == 0:                                # el Ticket 1 solo se vacía
            self.carrito.vaciar()
            self._refrescar_tabla()
        else:                                          # los demás se cierran al cobrarse
            c_venta.cerrar_ticket(sesion.carritos, indice)
            self._cambiar_ticket(indice - 1)
        self._mostrar_ultima_venta()
        self._mensaje(f"Venta guardada. Folio {resultado['folio']}")
        if resultado.get("imprimir"):
            dlg.imprimir_ticket(self._top, resultado["folio"])
        self.entry.focus_set()

    def _cambiar_nombre(self):
        """F5 Cambiar: le pone nombre al ticket actual (se guarda al cobrar y el Historial lo busca)."""
        resumen = f"Ticket actual: {self.carrito.nombre}"
        nombre = pedir_nombre_ticket(self._top, resumen, self.carrito.nombre
                                     if self.carrito.nombre != f"Ticket {self.carrito.numero}" else "")
        if nombre is not None:
            try:
                c_venta.renombrar_ticket(self.carrito, nombre)
            except c_venta.ErrorVenta as e:
                self._mensaje(str(e), error=True)
            else:
                self._cambiar_ticket(sesion.ticket_activo)     # redibuja pestañas y título
        self.entry.focus_set()

    # ── Ventas pendientes (F6) ────────────────────────────────────────────────
    def _actualizar_pendientes(self):
        try:
            n = c_pend.contar()
        except Exception:
            return
        self.btn_pend.config(text=f"Pendientes ({n})")

    def _pausar(self):
        """F6: deja el ticket actual pendiente (se guarda) y libera la pestaña."""
        if self.carrito.vacio:
            self._mensaje("No hay productos para dejar pendientes.", error=True)
            return
        resumen = (f"{self.carrito.nombre}: {_fmt_cant(self.carrito.cantidad_total)} producto(s) "
                   f"por {formato(self.carrito.total)}.")
        referencia = pedir_referencia(self._top, resumen)
        if referencia is None:                          # canceló
            self.entry.focus_set()
            return
        try:
            c_pend.pausar(self.carrito, sesion.usuario["id_usuario"], sesion.turno["id_turno"],
                          referencia)
        except c_venta.ErrorVenta as e:
            self._mensaje(str(e), error=True)
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo dejar la venta pendiente:\n{e}", parent=self)
            return
        indice = sesion.ticket_activo                   # se libera igual que al cobrar
        if indice == 0:
            self.carrito.vaciar()
            self._refrescar_tabla()
        else:
            c_venta.cerrar_ticket(sesion.carritos, indice)
            self._cambiar_ticket(indice - 1)
        self._actualizar_pendientes()
        self._mensaje("Venta dejada pendiente.")
        self.entry.focus_set()

    def _ver_pendientes(self):
        """Lista las ventas pendientes y retoma la elegida en un ticket vacío (o uno nuevo)."""
        id_pendiente = elegir_pendiente(self._top)
        self._actualizar_pendientes()                   # pudo descartar alguna
        if id_pendiente is None:
            self.entry.focus_set()
            return
        abrio_nuevo = False
        if not self.carrito.vacio:                      # el ticket actual está en uso: abrir otro
            try:
                c_venta.nuevo_ticket(sesion.carritos)
            except c_venta.ErrorVenta as e:
                self._mensaje(str(e) + " Cierra o cobra uno para retomar la venta.", error=True)
                return
            abrio_nuevo = True
            self._cambiar_ticket(len(sesion.carritos) - 1)
        try:
            resultado = c_pend.retomar(id_pendiente, self.carrito)
        except c_venta.ErrorVenta as e:
            if abrio_nuevo:                             # deshacer la pestaña que se abrió
                c_venta.cerrar_ticket(sesion.carritos, len(sesion.carritos) - 1)
                self._cambiar_ticket(len(sesion.carritos) - 1)
            messagebox.showwarning("No se pudo retomar", str(e), parent=self)
            self._actualizar_pendientes()
            return
        self._refrescar_tabla()
        self._actualizar_pendientes()
        self._mensaje(f"Venta retomada: {_fmt_cant(self.carrito.cantidad_total)} producto(s).")
        if resultado["avisos"]:
            messagebox.showwarning("Revisa la venta retomada",
                                   "Algo cambió desde que se dejó pendiente:\n\n• " +
                                   "\n• ".join(resultado["avisos"]), parent=self)
        self.entry.focus_set()

    def _entrada_efectivo(self):
        self._movimiento_efectivo(c_efectivo.ENTRADA)

    def _salida_efectivo(self):
        self._movimiento_efectivo(c_efectivo.SALIDA)

    def _movimiento_efectivo(self, tipo):
        """F7 / F8: dinero que entra o sale de la caja sin ser una venta."""
        datos = pedir_movimiento(self._top, tipo)
        if datos is None:
            self.entry.focus_set()
            return
        try:
            c_efectivo.registrar(tipo, datos["monto"], datos["concepto"], sesion.usuario, sesion.turno)
        except c_efectivo.ErrorEfectivo as e:
            self._mensaje(str(e), error=True)
            self.entry.focus_set()
            return
        nombre = "Entrada" if tipo == c_efectivo.ENTRADA else "Salida"
        self._mensaje(f"{nombre} de efectivo registrada: {formato(datos['monto'])}")
        self.entry.focus_set()

    def _reimprimir(self):
        if sesion.ultima_venta is None:
            self._mensaje("Todavía no hay ventas en esta sesión.", error=True)
            return
        dlg.ver_ticket(self._top, sesion.ultima_venta["folio"])