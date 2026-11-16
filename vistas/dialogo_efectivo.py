# vistas/dialogo_efectivo.py - Diálogo para registrar una entrada (F7) o salida (F8) de efectivo
import tkinter as tk
from tkinter import ttk

BG_MAIN = "#f0f0f0"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_RED = "#c62828"
BTN_GRAY = "#d0d0d0"

FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")

# tipo -> (título, color del banner, texto de ayuda)
TIPOS = {
    "ENTRADA": ("ENTRADA DE EFECTIVO", "#2e7d32",
                "Dinero que METES a la caja y no viene de una venta\n(ej. cambio, aportación)."),
    "SALIDA": ("SALIDA DE EFECTIVO", "#c62828",
               "Dinero que SACAS de la caja y no es devolución\n(ej. compra de insumos, pago a proveedor)."),
}


def _leer_monto(texto):
    limpio = texto.strip().replace("$", "").replace(",", "")
    try:
        return float(limpio)
    except ValueError:
        return None


class DialogoMovimiento(tk.Toplevel):
    def __init__(self, parent, tipo):
        super().__init__(parent)
        self.resultado = None
        titulo, color, ayuda = TIPOS[tipo]
        self.title(titulo.title())
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        banner = tk.Frame(self, bg=color, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text=f"  {titulo}", bg=color, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=6)

        tk.Label(self, text=ayuda, bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL,
                 justify="left").pack(anchor="w", padx=14, pady=(10, 6))
        ttk.Separator(self, orient="horizontal").pack(fill="x")

        campos = tk.Frame(self, bg=BG_MAIN, padx=14, pady=8)
        campos.pack(fill="x")
        tk.Label(campos, text="Monto:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK).grid(row=0, column=0, sticky="w")
        self.monto_var = tk.StringVar()
        self.monto_entry = tk.Entry(campos, textvariable=self.monto_var, width=14, font=("Segoe UI", 11),
                                    relief="solid", bd=1, justify="right")
        self.monto_entry.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4, ipady=3)
        tk.Label(campos, text="Concepto:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK).grid(row=1, column=0, sticky="w")
        self.concepto_var = tk.StringVar()
        tk.Entry(campos, textvariable=self.concepto_var, width=34, font=FONT_LABEL, relief="solid",
                 bd=1).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4, ipady=3)

        self.error_lbl = tk.Label(self, text="", bg=BG_MAIN, fg=FG_RED, font=FONT_LABEL)
        self.error_lbl.pack(anchor="w", padx=14)

        botones = tk.Frame(self, bg=BG_MAIN, pady=10)
        botones.pack(fill="x")
        tk.Button(botones, text="Registrar", bg=color, fg=FG_WHITE, font=FONT_BOLD, relief="flat",
                  padx=24, pady=6, cursor="hand2", command=self._aceptar).pack(side="left", padx=(14, 8))
        tk.Button(botones, text="Cancelar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL, relief="flat",
                  padx=24, pady=6, cursor="hand2", command=self.destroy).pack(side="left")

        self.bind("<Return>", lambda e: self._aceptar())
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.monto_entry.focus_set()

    def _aceptar(self):
        monto = _leer_monto(self.monto_var.get())
        if monto is None or monto <= 0:
            self.error_lbl.config(text="Escribe un monto mayor a cero.")
            return
        concepto = self.concepto_var.get().strip()
        if not concepto:
            self.error_lbl.config(text="Escribe el concepto.")
            return
        self.resultado = {"monto": monto, "concepto": concepto}
        self.destroy()


def pedir_movimiento(parent, tipo):
    """Devuelve {'monto': float, 'concepto': str} o None si se cancela. tipo: 'ENTRADA' | 'SALIDA'."""
    d = DialogoMovimiento(parent, tipo)
    parent.wait_window(d)
    return d.resultado
