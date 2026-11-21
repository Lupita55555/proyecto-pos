# vistas/historial.py - Historial de ventas: consulta de tickets, devoluciones, cancelación y copias
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk, messagebox

from controladores import historial as c_hist
from controladores.dinero import formato
from controladores.historial import ErrorHistorial, fmt
from controladores.inventario import hoy_txt
from controladores.sesion import sesion
from controladores.ticket import METODOS, texto_ticket
from vistas import dialogos_venta as dlg
from vistas.dialogo_autorizacion import pedir_autorizacion
from vistas.dialogos_historial import pedir_devolucion, pedir_cancelacion

BG_MAIN = "#f0f4f8"
BG_HEADER = "#1a4f8a"
BG_TABLE = "#ffffff"
BG_SEL = "#1a4f8a"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_BLUE = "#1565c0"
FG_GRAY = "#757575"
FG_RED = "#c62828"
ACCENT_BTN = "#4a90d9"
BTN_RED = "#e53935"
BTN_GRAY = "#e0e0e0"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)
FONT_TICKET = ("Segoe UI", 11, "bold")


class VistaHistorial(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self.top = self.winfo_toplevel()
        self.folio = None
        self.datos = None

        style = ttk.Style()
        style.configure("Hist.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Hist.Treeview.Heading", font=FONT_BOLD)
        style.map("Hist.Treeview", background=[("selected", BG_SEL)], foreground=[("selected", FG_WHITE)])

        self._usuarios = c_hist.usuarios_filtro()
        izq = tk.Frame(self, bg=BG_MAIN, width=400)
        izq.pack(side="left", fill="y", padx=(8, 4), pady=8)
        izq.pack_propagate(False)
        der = tk.Frame(self, bg=BG_MAIN)
        der.pack(side="left", fill="both", expand=True, padx=(4, 8), pady=8)
        self._construir_izquierda(izq)
        self._construir_derecha(der)

        self._refrescar_lista()
        self._limpiar_detalle()

    # ═════════════════════════════════════════════════════════════════════════
    # Panel izquierdo: lista de ventas
    # ═════════════════════════════════════════════════════════════════════════
    def _construir_izquierda(self, p):
        tk.Label(p, text="HISTORIAL DE VENTAS", bg=BG_MAIN, fg=FG_BLUE, font=FONT_TITLE).pack(anchor="w", pady=(0, 4))
        tk.Label(p, text="Puedes buscar por folio o nombre del ticket:", bg=BG_MAIN, font=FONT_LABEL,
                 fg=FG_DARK).pack(anchor="w")
        self.buscar_var = tk.StringVar()
        self.buscar_var.trace_add("write", lambda *_: self._refrescar_lista())
        tk.Entry(p, textvariable=self.buscar_var, font=FONT_LABEL, relief="solid", bd=1).pack(
            fill="x", pady=(4, 8), ipady=5)

        marco = tk.Frame(p, bd=1, relief="solid")
        marco.pack(fill="both", expand=True)
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("folio", "arts", "hora", "total"), show="headings",
                                 style="Hist.Treeview", selectmode="browse", yscrollcommand=vsb.set)
        vsb.config(command=self.tree.yview)
        for col, texto, ancho, anchor in (("folio", "Folio", 60, "center"), ("arts", "Arts", 50, "center"),
                                          ("hora", "Hora", 90, "center"), ("total", "Total", 100, "e")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor, stretch=(col == "total"))
        self.tree.tag_configure("cancelado", foreground="#9e9e9e")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)

        self.resumen_var = tk.StringVar()
        tk.Label(p, textvariable=self.resumen_var, bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD, anchor="w",
                 wraplength=380, justify="left").pack(fill="x", pady=(4, 0))

        filtros = tk.Frame(p, bg=BG_MAIN, pady=6)
        filtros.pack(fill="x")
        fila1 = tk.Frame(filtros, bg=BG_MAIN)
        fila1.pack(fill="x", pady=2)
        tk.Label(fila1, text="Del día:", bg=BG_MAIN, font=FONT_LABEL, width=8, anchor="w").pack(side="left")
        tk.Button(fila1, text="◀", bg=BTN_GRAY, relief="flat", font=FONT_SMALL, cursor="hand2",
                  command=lambda: self._mover_dia(-1)).pack(side="left")
        self.fecha_var = tk.StringVar(value=hoy_txt())
        e = tk.Entry(fila1, textvariable=self.fecha_var, font=FONT_LABEL, width=11, relief="solid", bd=1,
                     justify="center")
        e.pack(side="left", padx=3, ipady=3)
        e.bind("<Return>", lambda ev: self._refrescar_lista())
        tk.Button(fila1, text="▶", bg=BTN_GRAY, relief="flat", font=FONT_SMALL, cursor="hand2",
                  command=lambda: self._mover_dia(1)).pack(side="left")
        tk.Button(fila1, text="Hoy", bg="#9e9e9e", fg=FG_WHITE, font=FONT_SMALL, relief="flat", padx=8, pady=2,
                  cursor="hand2", command=self._hoy).pack(side="left", padx=6)

        fila2 = tk.Frame(filtros, bg=BG_MAIN)
        fila2.pack(fill="x", pady=2)
        tk.Label(fila2, text="Cajero:", bg=BG_MAIN, font=FONT_LABEL, width=8, anchor="w").pack(side="left")
        nombres = ["Todos"] + [u["nombre_real"] for u in self._usuarios]
        self.cajero_cb = ttk.Combobox(fila2, values=nombres, state="readonly", font=FONT_LABEL, width=24)
        if sesion.es_admin:
            self.cajero_cb.current(0)
        else:                                     # el cajero solo ve sus propias ventas
            self.cajero_cb.current(1 + next(i for i, u in enumerate(self._usuarios)
                                            if u["id_usuario"] == sesion.usuario["id_usuario"]))
            self.cajero_cb.config(state="disabled")
        self.cajero_cb.pack(side="left")
        self.cajero_cb.bind("<<ComboboxSelected>>", lambda e: self._refrescar_lista())

    def _id_usuario_filtro(self):
        if not sesion.es_admin:
            return sesion.usuario["id_usuario"]
        idx = self.cajero_cb.current()
        return self._usuarios[idx - 1]["id_usuario"] if idx > 0 else None

    def _hoy(self):
        self.fecha_var.set(hoy_txt())
        self._refrescar_lista()

    def _mover_dia(self, delta):
        try:
            d = datetime.strptime(self.fecha_var.get().strip(), "%d/%m/%Y")
        except ValueError:
            d = datetime.now()
        self.fecha_var.set((d + timedelta(days=delta)).strftime("%d/%m/%Y"))
        self._refrescar_lista()

    def _refrescar_lista(self, conservar=True):
        folio_previo = self.folio if conservar else None
        try:
            filas, res = c_hist.listar_tickets(self.fecha_var.get(), self.buscar_var.get(), self._id_usuario_filtro())
        except ErrorHistorial as e:
            self.resumen_var.set(str(e))
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        for f in filas:
            self.tree.insert("", "end", iid=str(f["folio"]),
                             values=(f["folio"], fmt(f["arts"]), c_hist.hora_12(f["fecha_hora"]), formato(f["total"])),
                             tags=("cancelado",) if f["estado"] == "CANCELADO" else ())
        texto = f"{res['tickets']} venta(s)  ·  {formato(res['total'])}"
        if res["canceladas"]:
            texto += f"   ({res['canceladas']} cancelada(s) no cuentan)"
        self.resumen_var.set(texto if filas else "No hay ventas con esos datos.")
        if folio_previo is not None and self.tree.exists(str(folio_previo)):
            self.tree.selection_set(str(folio_previo))
        elif folio_previo is not None:
            self.folio = None
            self._limpiar_detalle()

    def _al_seleccionar(self, _evento=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.folio = int(sel[0])
        self._cargar_detalle()

    # ═════════════════════════════════════════════════════════════════════════
    # Panel derecho: detalle del ticket
    # ═════════════════════════════════════════════════════════════════════════
    def _construir_derecha(self, p):
        self.titulo_var = tk.StringVar()
        tk.Label(p, textvariable=self.titulo_var, bg=BG_MAIN, fg=FG_BLUE, font=FONT_TICKET).pack(pady=(0, 4))

        self.info_vars = {}
        info = tk.Frame(p, bg=BG_MAIN)
        info.pack(fill="x", padx=4)
        for clave, texto in (("folio", "Folio:"), ("cajero", "Cajero:"), ("cliente", "Cliente:")):
            fila = tk.Frame(info, bg=BG_MAIN)
            fila.pack(anchor="w")
            tk.Label(fila, text=texto, bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, width=8, anchor="w").pack(side="left")
            var = tk.StringVar()
            tk.Label(fila, textvariable=var, bg=BG_MAIN, font=FONT_LABEL, fg=FG_DARK).pack(side="left")
            self.info_vars[clave] = var
        self.fecha_det_var = tk.StringVar()
        tk.Label(p, textvariable=self.fecha_det_var, bg=BG_MAIN, font=FONT_LABEL, fg=FG_DARK).pack(pady=(4, 0))
        self.estado_var = tk.StringVar()
        tk.Label(p, textvariable=self.estado_var, bg=BG_MAIN, font=FONT_BOLD, fg=FG_RED).pack()

        marco = tk.Frame(p, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree_det = ttk.Treeview(marco, columns=("cant", "descripcion", "importe", "dev"), show="headings",
                                     style="Hist.Treeview", selectmode="browse", yscrollcommand=vsb.set)
        vsb.config(command=self.tree_det.yview)
        for col, texto, ancho, anchor, stretch in (("cant", "Cant.", 55, "center", False),
                                                   ("descripcion", "Descripción", 250, "w", True),
                                                   ("importe", "Importe", 90, "e", False),
                                                   ("dev", "Devuelto", 70, "center", False)):
            self.tree_det.heading(col, text=texto)
            self.tree_det.column(col, width=ancho, anchor=anchor, stretch=stretch)
        self.tree_det.tag_configure("devuelto", foreground="#e67e22")
        self.tree_det.pack(side="left", fill="both", expand=True)

        tk.Button(p, text="🔄  Devolver artículo seleccionado", bg=BG_TABLE, fg=FG_DARK, font=FONT_LABEL,
                  relief="solid", bd=1, padx=10, pady=5, cursor="hand2", command=self._devolver
                  ).pack(fill="x", padx=4, pady=(6, 4))

        tot = tk.Frame(p, bg=BG_MAIN)
        tot.pack(fill="x", padx=4, pady=2)
        self.tot_vars = {}
        for clave, texto in (("pagos", "Pagos:"), ("pago_con", "Pago con:"), ("total", "Total:")):
            fila = tk.Frame(tot, bg=BG_MAIN)
            fila.pack(fill="x")
            negrita = clave != "pagos"
            tk.Label(fila, text=texto, bg=BG_MAIN, font=FONT_TICKET if negrita else FONT_LABEL, fg=FG_DARK,
                     anchor="w").pack(side="left")
            var = tk.StringVar()
            tk.Label(fila, textvariable=var, bg=BG_MAIN, font=FONT_TICKET if negrita else FONT_LABEL,
                     fg=FG_DARK if negrita else FG_GRAY, anchor="e").pack(side="right")
            self.tot_vars[clave] = var
        self.notas_var = tk.StringVar()
        tk.Label(p, textvariable=self.notas_var, bg=BG_MAIN, font=FONT_SMALL, fg=FG_GRAY, anchor="w",
                 justify="left", wraplength=520).pack(fill="x", padx=4)

        botones = tk.Frame(p, bg=BG_MAIN)
        botones.pack(fill="x", padx=4, pady=(6, 4))
        tk.Button(botones, text="📝  Notas", bg=BTN_GRAY, fg=FG_DARK, font=FONT_SMALL, relief="flat", padx=8,
                  pady=4, cursor="hand2", command=self._notas).pack(side="left")
        tk.Button(botones, text="⛔  Cancelar Venta", bg=BTN_RED, fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=8, pady=4, cursor="hand2", command=self._cancelar_venta).pack(side="left", padx=(8, 0))
        tk.Button(botones, text="🖨  Imprimir copia", bg=BTN_GRAY, fg=FG_DARK, font=FONT_SMALL, relief="flat",
                  padx=8, pady=4, cursor="hand2", command=self._imprimir_copia).pack(side="right")

    def _limpiar_detalle(self):
        self.datos = None
        self.titulo_var.set("Selecciona una venta de la lista")
        for var in list(self.info_vars.values()) + list(self.tot_vars.values()):
            var.set("")
        for var in (self.fecha_det_var, self.estado_var, self.notas_var):
            var.set("")
        for item in self.tree_det.get_children():
            self.tree_det.delete(item)

    def _cargar_detalle(self):
        try:
            d = c_hist.detalle_ticket(self.folio)
        except ErrorHistorial as e:
            messagebox.showwarning("Historial", str(e), parent=self)
            return
        self.datos = d
        t = d["ticket"]
        self.titulo_var.set(t["nombre_ticket"] or f"Ticket {t['folio']}")
        self.info_vars["folio"].set(str(t["folio"]))
        self.info_vars["cajero"].set(t["cajero"])
        self.info_vars["cliente"].set("Público en general")
        self.fecha_det_var.set(c_hist.fecha_larga(t["fecha_hora"]))
        self.estado_var.set("VENTA CANCELADA" if t["estado"] == "CANCELADO" else "")

        for item in self.tree_det.get_children():
            self.tree_det.delete(item)
        for x in d["detalles"]:
            dev = x["cantidad_devuelta"]
            self.tree_det.insert("", "end", iid=str(x["id_detalle"]),
                                 values=(fmt(x["cantidad"]), x["descripcion"], formato(x["importe"]),
                                         fmt(dev) if dev > 0 else ""),
                                 tags=("devuelto",) if dev > 0 else ())
        self.tot_vars["pagos"].set(", ".join(f"{METODOS.get(p['metodo'], p['metodo'])} {formato(p['monto'])}"
                                             for p in d["pagos"]))
        self.tot_vars["pago_con"].set(formato(t["pago_con"]))
        self.tot_vars["total"].set(formato(t["total"]))
        self.notas_var.set(f"Notas: {t['notas']}" if t["notas"] else "")

    # ═════════════════════════════════════════════════════════════════════════
    # Acciones
    # ═════════════════════════════════════════════════════════════════════════
    def _recargar(self):
        self._refrescar_lista()
        if self.folio is not None:
            self._cargar_detalle()

    def _devolver(self):
        if self.datos is None:
            messagebox.showinfo("Devolver", "Primero selecciona una venta.", parent=self)
            return
        if self.datos["ticket"]["estado"] != "PAGADO":
            messagebox.showinfo("Devolver", "Esta venta está cancelada.", parent=self)
            return
        sel = self.tree_det.selection()
        if not sel:
            messagebox.showinfo("Devolver", "Selecciona el artículo que se devuelve.", parent=self)
            return
        detalle = next(x for x in self.datos["detalles"] if x["id_detalle"] == int(sel[0]))
        res = pedir_devolucion(self.top, detalle)
        if res is None:
            return
        autorizado = None
        if c_hist.DEVOLVER_REQUIERE_ADMIN and not sesion.es_admin:
            autorizado = pedir_autorizacion(
                self.top, f"Devolución de «{detalle['descripcion']}»: {res['cantidad']} pieza(s) por {formato(res['monto'])}")
            if autorizado is None:
                return
        try:
            r = c_hist.devolver_articulo(detalle["id_detalle"], res["cantidad"], res["motivo"], res["reintegrar"],
                                         sesion.usuario["id_usuario"], autorizado)
        except ErrorHistorial as e:
            messagebox.showwarning("Devolución", str(e), parent=self)
            self._recargar()
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo registrar la devolución:\n{e}", parent=self)
            return
        extra = "\nEl producto regresó al inventario." if r["reintegrado"] else ""
        messagebox.showinfo("Devolución registrada",
                            f"Entrega {formato(r['monto'])} en efectivo al cliente.{extra}", parent=self)
        self._recargar()

    def _cancelar_venta(self):
        if self.datos is None:
            messagebox.showinfo("Cancelar venta", "Primero selecciona una venta.", parent=self)
            return
        if self.datos["motivo_no_cancelar"]:
            messagebox.showinfo("No se puede cancelar", self.datos["motivo_no_cancelar"], parent=self)
            return
        t = self.datos["ticket"]
        motivo = pedir_cancelacion(self.top, t["folio"], t["total"])
        if motivo is None:
            return
        autorizado = None
        if c_hist.CANCELAR_REQUIERE_ADMIN and not sesion.es_admin:
            autorizado = pedir_autorizacion(self.top, f"Cancelar la venta folio {t['folio']} por "
                                                      f"{formato(t['total'])}\nMotivo: {motivo}")
            if autorizado is None:
                return
        try:
            c_hist.cancelar_venta(t["folio"], motivo, sesion.usuario["id_usuario"], autorizado)
        except ErrorHistorial as e:
            messagebox.showwarning("Cancelar venta", str(e), parent=self)
            self._recargar()
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cancelar la venta:\n{e}", parent=self)
            return
        messagebox.showinfo("Venta cancelada", "La venta se canceló y los productos regresaron al inventario.",
                            parent=self)
        self._recargar()

    def _notas(self):
        if self.datos is None:
            return
        actual = self.datos["ticket"]["notas"] or ""
        texto = dlg.pedir_notas(self.top, actual)
        if texto is None:
            return
        try:
            c_hist.guardar_notas(self.folio, texto)
        except ErrorHistorial as e:
            messagebox.showwarning("Notas", str(e), parent=self)
            return
        self._cargar_detalle()

    def _imprimir_copia(self):
        if self.datos is None:
            return
        try:
            texto = texto_ticket(self.folio, copia=True)
        except Exception as e:
            messagebox.showerror("Ticket", f"No se pudo generar el ticket:\n{e}", parent=self)
            return
        ventana = dlg.DialogoTicket(self.top, texto)
        self.top.wait_window(ventana)