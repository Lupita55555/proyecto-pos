# vistas/inventario_operaciones.py - Inventario: pantallas "Agregar" y "Ajustes"
import math
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import inventario as c_inv
from controladores.inventario import ErrorInventario, fmt
from controladores.sesion import sesion
from modelos import productos as m_prod
from vistas import dialogos_venta as dlg
from vistas.dialogo_autorizacion import pedir_autorizacion

BG_WHITE = "#ffffff"
BTN_GRAY = "#e2e8f0"
FG_PURPLE = "#4a148c"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
FG_GREEN = "#2e7d32"
FG_RED = "#c62828"
BG_PANEL = "#f4f6f9"
BTN_MORADO = "#4a3f9f"

FONT_SECTION = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)


def _a_float(texto):
    try:
        v = float(texto.replace(",", "").strip())
    except ValueError:
        return None
    return v if math.isfinite(v) else None


class _BasePantalla(tk.Frame):
    """Código del producto + datos del producto cargado. Las subclases ponen el formulario."""
    TITULO = ""

    def __init__(self, master):
        super().__init__(master, bg=BG_WHITE)
        self.top = self.winfo_toplevel()
        self.producto = None
        self.existencia = 0.0
        self._msg_job = None

        tk.Label(self, text=self.TITULO, bg=BG_WHITE, fg=FG_PURPLE, font=FONT_SECTION
                 ).pack(anchor="w", padx=12, pady=(10, 8))

        fila = tk.Frame(self, bg=BG_WHITE)
        fila.pack(anchor="w", padx=12)
        tk.Label(fila, text="Código del Producto", bg=BG_WHITE, fg=FG_DARK, font=FONT_LABEL
                 ).pack(side="left", padx=(0, 8))
        marco = tk.Frame(fila, bg=BTN_GRAY, bd=1, relief="solid")
        marco.pack(side="left")
        tk.Label(marco, text="▦", bg=BTN_GRAY, font=("Segoe UI", 10)).pack(side="left", padx=4)
        self.codigo_var = tk.StringVar()
        self.entry = tk.Entry(marco, textvariable=self.codigo_var, font=FONT_LABEL, width=30, relief="flat")
        self.entry.pack(side="left", ipady=4, padx=(0, 2))
        self.entry.bind("<Return>", lambda e: self._cargar_codigo())
        tk.Button(fila, text="Buscar por nombre…", bg=BTN_GRAY, fg=FG_DARK, font=FONT_SMALL, relief="flat",
                  padx=8, pady=3, cursor="hand2", command=self._buscar_lista).pack(side="left", padx=8)
        tk.Label(fila, text="Escanea el código y presiona Enter", bg=BG_WHITE, fg=FG_GRAY,
                 font=FONT_SMALL).pack(side="left", padx=4)

        self.msg_lbl = tk.Label(self, text="", bg=BG_WHITE, font=FONT_BOLD, fg=FG_GREEN, anchor="w",
                                wraplength=900, justify="left")
        self.msg_lbl.pack(fill="x", padx=12, pady=(8, 0))

        # Panel del producto (aparece al cargar uno)
        self.panel = tk.Frame(self, bg=BG_PANEL, bd=1, relief="solid", padx=16, pady=12)
        self.info_desc = tk.Label(self.panel, text="", bg=BG_PANEL, fg=FG_DARK, font=("Segoe UI", 12, "bold"),
                                  anchor="w")
        self.info_desc.pack(fill="x")
        self.info_datos = tk.Label(self.panel, text="", bg=BG_PANEL, fg=FG_GRAY, font=FONT_LABEL, anchor="w")
        self.info_datos.pack(fill="x", pady=(2, 10))
        self.cuerpo = tk.Frame(self.panel, bg=BG_PANEL)
        self.cuerpo.pack(fill="x")
        self._construir_cuerpo(self.cuerpo)

        self.entry.focus_set()

    # ── a completar por las subclases ──
    def _construir_cuerpo(self, cuerpo):
        raise NotImplementedError

    def _al_cargar(self):
        pass

    # ── utilidades ──
    def _mensaje(self, texto, error=False):
        self.msg_lbl.config(text=texto, fg=FG_RED if error else FG_GREEN)
        if self._msg_job is not None:
            self.after_cancel(self._msg_job)
        self._msg_job = self.after(8000, lambda: self.msg_lbl.config(text=""))

    def destroy(self):
        if self._msg_job is not None:
            try:
                self.after_cancel(self._msg_job)
            except tk.TclError:
                pass
        super().destroy()

    def _cargar_codigo(self):
        try:
            producto = c_inv.buscar_producto(self.codigo_var.get())
        except ErrorInventario as e:
            self._mensaje(str(e), error=True)
            self.codigo_var.set("")
            return
        self._mostrar_producto(producto)

    def _buscar_lista(self):
        elegido = dlg.buscar_producto(self.top, self.codigo_var.get().strip())
        if elegido is None:
            self.entry.focus_set()
            return
        try:
            producto = c_inv.validar_para_inventario(elegido)
        except ErrorInventario as e:
            self._mensaje(str(e), error=True)
            return
        self._mostrar_producto(producto)

    def _mostrar_producto(self, producto):
        self.producto = producto
        self.msg_lbl.config(text="")
        self._refrescar_info()
        if self.producto is None:
            return
        self.panel.pack(anchor="w", fill="x", padx=12, pady=10)
        self._al_cargar()

    def _refrescar_info(self):
        """Muestra los datos con la existencia FRESCA de la base."""
        fresco = m_prod.obtener(self.producto["id_producto"])
        if fresco is None:
            self._limpiar()
            return
        self.producto = fresco
        self.existencia = fresco["existencia_actual"]
        self.info_desc.config(text=fresco["descripcion"])
        maximo = f"   ·   Máximo: {fmt(fresco['stock_maximo'])}" if fresco["stock_maximo"] > 0 else ""
        self.info_datos.config(
            text=f"Código: {fresco['codigo_barras']}   ·   Existencia actual: {fmt(self.existencia)}"
                 f"   ·   Mínimo: {fmt(fresco['stock_minimo'])}{maximo}")

    def _limpiar(self):
        self.producto = None
        self.panel.pack_forget()
        self.codigo_var.set("")
        self.entry.focus_set()


# ═════════════════════════════════════════════════════════════════════════════
# AGREGAR (entrada de mercancía)
# ═════════════════════════════════════════════════════════════════════════════
class PantallaAgregar(_BasePantalla):
    TITULO = "AGREGAR INVENTARIO"

    def _construir_cuerpo(self, cuerpo):
        self.cant_var = tk.StringVar()
        self.nota_var = tk.StringVar()
        self.prev_var = tk.StringVar()

        tk.Label(cuerpo, text="Cantidad que entra:", bg=BG_PANEL, font=FONT_BOLD, fg=FG_DARK, width=20,
                 anchor="e").grid(row=0, column=0, sticky="e", pady=5, padx=(0, 8))
        self.e_cant = tk.Entry(cuerpo, textvariable=self.cant_var, font=("Segoe UI", 12), width=12,
                               justify="right", relief="solid", bd=1)
        self.e_cant.grid(row=0, column=1, sticky="w", ipady=3)
        tk.Label(cuerpo, textvariable=self.prev_var, bg=BG_PANEL, fg=FG_PURPLE, font=FONT_BOLD
                 ).grid(row=0, column=2, sticky="w", padx=14)

        tk.Label(cuerpo, text="Nota (opcional):", bg=BG_PANEL, font=FONT_LABEL, fg=FG_DARK, width=20,
                 anchor="e").grid(row=1, column=0, sticky="e", pady=5, padx=(0, 8))
        self.e_nota = tk.Entry(cuerpo, textvariable=self.nota_var, font=FONT_LABEL, width=45, relief="solid", bd=1)
        self.e_nota.grid(row=1, column=1, columnspan=2, sticky="w", ipady=3)
        tk.Label(cuerpo, text="Ej. «Compra a Papelera del Centro», factura, etc.", bg=BG_PANEL, fg=FG_GRAY,
                 font=("Segoe UI", 8)).grid(row=2, column=1, columnspan=2, sticky="w")

        tk.Button(cuerpo, text="➕  Agregar al inventario", bg=BTN_MORADO, fg="white", font=FONT_BOLD,
                  relief="flat", padx=16, pady=6, cursor="hand2", command=self._guardar
                  ).grid(row=3, column=1, sticky="w", pady=(12, 0))

        self.cant_var.trace_add("write", lambda *_: self._previsualizar())
        self.e_cant.bind("<Return>", lambda e: self._guardar())
        self.e_nota.bind("<Return>", lambda e: self._guardar())

    def _al_cargar(self):
        self.cant_var.set("")
        self.nota_var.set("")
        self.prev_var.set("")
        self.e_cant.focus_set()

    def _previsualizar(self):
        n = _a_float(self.cant_var.get())
        if self.producto is None or n is None or n <= 0:
            self.prev_var.set("")
        else:
            self.prev_var.set(f"Quedará en: {fmt(round(self.existencia + n, 2))}")

    def _guardar(self):
        if self.producto is None:
            return
        try:
            r = c_inv.agregar_entrada(self.producto["id_producto"], self.cant_var.get(),
                                      self.nota_var.get(), sesion.usuario["id_usuario"])
        except ErrorInventario as e:
            messagebox.showwarning("Agregar inventario", str(e), parent=self)
            self.e_cant.focus_set()
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar:\n{e}", parent=self)
            return
        self._mensaje(f"✔ Se agregaron {fmt(r['cantidad'])} a «{r['descripcion']}».  "
                      f"Existencia: {fmt(r['anterior'])} → {fmt(r['nueva'])}")
        self._limpiar()


# ═════════════════════════════════════════════════════════════════════════════
# AJUSTES (mermas, robos, conteos)
# ═════════════════════════════════════════════════════════════════════════════
class PantallaAjustes(_BasePantalla):
    TITULO = "AJUSTAR INVENTARIO"

    ETIQUETAS = {
        c_inv.MODO_SALIDA: "Cantidad que sale:",
        c_inv.MODO_ENTRADA: "Cantidad que entra:",
        c_inv.MODO_CONTEO: "Cantidad contada (real):",
    }

    def _construir_cuerpo(self, cuerpo):
        self.modo_var = tk.StringVar(value=c_inv.MODO_SALIDA)
        self.cant_var = tk.StringVar()
        self.motivo_var = tk.StringVar()
        self.prev_var = tk.StringVar()
        self.etq_var = tk.StringVar(value=self.ETIQUETAS[c_inv.MODO_SALIDA])

        tk.Label(cuerpo, text="Tipo de ajuste:", bg=BG_PANEL, font=FONT_BOLD, fg=FG_DARK, width=20,
                 anchor="e").grid(row=0, column=0, sticky="ne", pady=5, padx=(0, 8))
        opciones = tk.Frame(cuerpo, bg=BG_PANEL)
        opciones.grid(row=0, column=1, columnspan=2, sticky="w")
        for valor, texto in ((c_inv.MODO_SALIDA, "Salida por merma, robo o daño"),
                             (c_inv.MODO_ENTRADA, "Entrada por ajuste"),
                             (c_inv.MODO_CONTEO, "Conteo físico (fijar la existencia real)")):
            tk.Radiobutton(opciones, text=texto, variable=self.modo_var, value=valor, bg=BG_PANEL,
                           font=FONT_LABEL, anchor="w", command=self._cambio_modo).pack(anchor="w")

        tk.Label(cuerpo, textvariable=self.etq_var, bg=BG_PANEL, font=FONT_BOLD, fg=FG_DARK, width=20,
                 anchor="e").grid(row=1, column=0, sticky="e", pady=5, padx=(0, 8))
        self.e_cant = tk.Entry(cuerpo, textvariable=self.cant_var, font=("Segoe UI", 12), width=12,
                               justify="right", relief="solid", bd=1)
        self.e_cant.grid(row=1, column=1, sticky="w", ipady=3)
        tk.Label(cuerpo, textvariable=self.prev_var, bg=BG_PANEL, fg=FG_PURPLE, font=FONT_BOLD
                 ).grid(row=1, column=2, sticky="w", padx=14)

        tk.Label(cuerpo, text="Motivo:", bg=BG_PANEL, font=FONT_BOLD, fg=FG_DARK, width=20,
                 anchor="e").grid(row=2, column=0, sticky="e", pady=5, padx=(0, 8))
        self.cb_motivo = ttk.Combobox(cuerpo, textvariable=self.motivo_var, values=c_inv.MOTIVOS_AJUSTE,
                                      font=FONT_LABEL, width=40)
        self.cb_motivo.grid(row=2, column=1, columnspan=2, sticky="w", ipady=2)
        tk.Label(cuerpo, text="Elige uno o escribe el tuyo. Queda guardado en el Kardex.", bg=BG_PANEL,
                 fg=FG_GRAY, font=("Segoe UI", 8)).grid(row=3, column=1, columnspan=2, sticky="w")

        texto_aut = "" if sesion.es_admin else "🔒 Como cajero, necesitarás la autorización de un administrador."
        tk.Label(cuerpo, text=texto_aut, bg=BG_PANEL, fg=FG_GRAY, font=("Segoe UI", 9)
                 ).grid(row=4, column=1, columnspan=2, sticky="w", pady=(8, 0))
        tk.Button(cuerpo, text="✏  Aplicar ajuste", bg=BTN_MORADO, fg="white", font=FONT_BOLD, relief="flat",
                  padx=16, pady=6, cursor="hand2", command=self._aplicar
                  ).grid(row=5, column=1, sticky="w", pady=(8, 0))

        self.cant_var.trace_add("write", lambda *_: self._previsualizar())
        self.e_cant.bind("<Return>", lambda e: self.cb_motivo.focus_set())

    def _al_cargar(self):
        self.modo_var.set(c_inv.MODO_SALIDA)
        self.cant_var.set("")
        self.motivo_var.set("")
        self._cambio_modo()
        self.e_cant.focus_set()

    def _cambio_modo(self):
        self.etq_var.set(self.ETIQUETAS[self.modo_var.get()])
        self._previsualizar()

    def _previsualizar(self):
        n = _a_float(self.cant_var.get())
        modo = self.modo_var.get()
        if self.producto is None or n is None or n < 0:
            self.prev_var.set("")
            return
        if modo == c_inv.MODO_SALIDA:
            nueva = self.existencia - n
        elif modo == c_inv.MODO_ENTRADA:
            nueva = self.existencia + n
        else:
            nueva = n
        nueva = round(nueva, 2)
        if nueva < 0:
            self.prev_var.set("⚠ No hay tanta existencia")
        elif modo == c_inv.MODO_CONTEO:
            dif = round(nueva - self.existencia, 2)
            signo = "+" if dif > 0 else ""
            self.prev_var.set(f"Diferencia: {signo}{fmt(dif)}  →  quedará en {fmt(nueva)}")
        else:
            self.prev_var.set(f"Quedará en: {fmt(nueva)}")

    def _aplicar(self):
        if self.producto is None:
            return
        id_producto = self.producto["id_producto"]
        modo, texto, motivo = self.modo_var.get(), self.cant_var.get(), self.motivo_var.get()
        try:
            prev = c_inv.previsualizar_ajuste(id_producto, modo, texto, motivo)   # valida sin guardar
        except ErrorInventario as e:
            messagebox.showwarning("Ajuste de inventario", str(e), parent=self)
            return

        signo = "+" if prev["delta"] > 0 else ""
        resumen = (f"«{prev['descripcion']}»\nExistencia: {fmt(prev['anterior'])} → {fmt(prev['nueva'])} "
                   f"({signo}{fmt(prev['delta'])})\nMotivo: {' '.join(motivo.split())}")
        autorizado = None
        if sesion.es_admin:
            if not messagebox.askyesno("Confirmar ajuste", f"{resumen}\n\n¿Aplicar el ajuste?", parent=self):
                return
        else:
            autorizado = pedir_autorizacion(self.top, resumen)
            if autorizado is None:
                return
        try:
            r = c_inv.aplicar_ajuste(id_producto, modo, texto, motivo, sesion.usuario["id_usuario"], autorizado)
        except ErrorInventario as e:
            messagebox.showwarning("Ajuste de inventario", str(e), parent=self)
            self._refrescar_info()
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el ajuste:\n{e}", parent=self)
            return
        self._mensaje(f"✔ Ajuste guardado en «{r['descripcion']}»: {fmt(r['anterior'])} → {fmt(r['nueva'])}")
        self._limpiar()