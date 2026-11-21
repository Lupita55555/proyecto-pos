# vistas/dialogos_historial.py - Ventanitas del Historial de ventas: devolución y cancelación
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import historial as c_hist
from controladores.dinero import formato
from controladores.historial import ErrorHistorial, fmt
from vistas.dialogos_venta import _Base, BG_MAIN, FG_DARK, FG_GRAY, FONT_LABEL, FONT_BOLD

FG_PURPLE = "#4a148c"
FG_RED = "#c62828"


def _a_float(texto):
    try:
        return float(texto.replace(",", "").strip())
    except ValueError:
        return None


class DialogoDevolucion(_Base):
    """Pide cantidad, motivo y si el producto regresa al inventario. Valida antes de cerrar."""

    def __init__(self, master, detalle):
        super().__init__(master, "Devolver artículo", 460)
        self.detalle = detalle
        disponible = round(detalle["cantidad"] - detalle["cantidad_devuelta"], 2)
        cuerpo = self._cuerpo()

        tk.Label(cuerpo, text=detalle["descripcion"], bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD,
                 wraplength=420, justify="left").pack(anchor="w")
        tk.Label(cuerpo, text=f"Vendidos: {fmt(detalle['cantidad'])}   ·   Ya devueltos: "
                              f"{fmt(detalle['cantidad_devuelta'])}   ·   Se pueden devolver: {fmt(disponible)}",
                 bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL).pack(anchor="w", pady=(2, 10))

        grid = tk.Frame(cuerpo, bg=BG_MAIN)
        grid.pack(anchor="w")
        tk.Label(grid, text="Cantidad a devolver:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, width=19,
                 anchor="e").grid(row=0, column=0, sticky="e", pady=4, padx=(0, 8))
        self.cant_var = tk.StringVar(value=fmt(min(1, disponible)) if disponible >= 1 else fmt(disponible))
        self.e_cant = tk.Entry(grid, textvariable=self.cant_var, font=("Segoe UI", 11), width=10,
                               justify="right", relief="solid", bd=1)
        self.e_cant.grid(row=0, column=1, sticky="w", ipady=2)

        tk.Label(grid, text="Motivo:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, width=19,
                 anchor="e").grid(row=1, column=0, sticky="e", pady=4, padx=(0, 8))
        self.motivo_var = tk.StringVar()
        ttk.Combobox(grid, textvariable=self.motivo_var, values=c_hist.MOTIVOS_DEVOLUCION, width=32,
                     font=FONT_LABEL).grid(row=1, column=1, sticky="w", ipady=2)

        self.reintegrar_var = tk.BooleanVar(value=True)
        tk.Checkbutton(cuerpo, text="Regresar el producto al inventario (desmárcalo si está dañado)",
                       variable=self.reintegrar_var, bg=BG_MAIN, font=FONT_LABEL).pack(anchor="w", pady=(8, 0))

        self.monto_var = tk.StringVar()
        tk.Label(cuerpo, textvariable=self.monto_var, bg=BG_MAIN, fg=FG_PURPLE,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 0))
        tk.Label(cuerpo, text="El dinero se entrega al cliente en efectivo y sale de tu caja.", bg=BG_MAIN,
                 fg=FG_GRAY, font=("Segoe UI", 8)).pack(anchor="w")

        self._botones(cuerpo, "Devolver")
        self.cant_var.trace_add("write", lambda *_: self._actualizar_monto())
        self.bind("<Return>", lambda e: self._aceptar())
        self._actualizar_monto()
        self._mostrar(self.e_cant)

    def _actualizar_monto(self):
        n = _a_float(self.cant_var.get())
        if n is None or n <= 0:
            self.monto_var.set("")
        else:
            self.monto_var.set(f"Se devolverán {formato(round(self.detalle['precio_unitario'] * n, 2))} al cliente")

    def _aceptar(self):
        motivo = " ".join(self.motivo_var.get().split())
        try:
            _cantidad, monto, _disp = c_hist.previsualizar_devolucion(self.detalle["id_detalle"], self.cant_var.get())
            if len(motivo) < 3:
                raise ErrorHistorial("Escribe el motivo de la devolución.")
        except ErrorHistorial as e:
            messagebox.showwarning("Devolución", str(e), parent=self)
            return
        self.resultado = {"cantidad": self.cant_var.get(), "motivo": motivo,
                          "reintegrar": self.reintegrar_var.get(), "monto": monto}
        self.destroy()


def pedir_devolucion(master, detalle):
    """Devuelve {'cantidad', 'motivo', 'reintegrar', 'monto'} o None si se canceló."""
    dlg = DialogoDevolucion(master, detalle)
    master.wait_window(dlg)
    return dlg.resultado


class DialogoCancelacion(_Base):
    def __init__(self, master, folio, total):
        super().__init__(master, "Cancelar venta", 440)
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text=f"Cancelar la venta folio {folio}  ({formato(total)})", bg=BG_MAIN, fg=FG_RED,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(cuerpo, text="Se anula toda la venta, deja de contar en el corte y los productos regresan "
                              "al inventario.\nEsta acción no se puede deshacer.", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_LABEL, justify="left", wraplength=400).pack(anchor="w", pady=(4, 10))
        tk.Label(cuerpo, text="Motivo:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK).pack(anchor="w")
        self.motivo_var = tk.StringVar()
        self.cb = ttk.Combobox(cuerpo, textvariable=self.motivo_var, values=c_hist.MOTIVOS_CANCELACION,
                               font=FONT_LABEL)
        self.cb.pack(fill="x", pady=(2, 0), ipady=2)
        self._botones(cuerpo, "Cancelar venta")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(self.cb)

    def _aceptar(self):
        motivo = " ".join(self.motivo_var.get().split())
        if len(motivo) < 3:
            messagebox.showwarning("Cancelar venta", "Escribe el motivo de la cancelación.", parent=self)
            return
        self.resultado = motivo
        self.destroy()


def pedir_cancelacion(master, folio, total):
    """Devuelve el motivo (str) o None si se canceló."""
    dlg = DialogoCancelacion(master, folio, total)
    master.wait_window(dlg)
    return dlg.resultado