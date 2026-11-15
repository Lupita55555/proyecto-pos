# vistas/dialogo_fondo.py - Pregunta con cuánto efectivo se inicia el turno (fondo de caja)
import tkinter as tk
from tkinter import messagebox

from controladores.dinero import parsear_monto

BG_MAIN = "#f0f0f0"
BG_HEADER = "#4a3f9f"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
BTN_GRAY = "#d0d0d0"

FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)
FONT_ENTRY = ("Segoe UI", 14)


class _DialogoFondo(tk.Toplevel):
    def __init__(self, master, nombre_usuario):
        super().__init__(master)
        self.resultado = None            # monto (float) o None si cancela
        self.title("Fondo de caja")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

        banner = tk.Frame(self, bg=BG_HEADER, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  INICIO DE TURNO", bg=BG_HEADER, fg="white",
                 font=FONT_TITLE).pack(side="left")

        cuerpo = tk.Frame(self, bg=BG_MAIN, padx=16, pady=10)
        cuerpo.pack(fill="both", expand=True)
        tk.Label(cuerpo, text=f"Hola, {nombre_usuario}.", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_BOLD).pack(anchor="w")
        tk.Label(cuerpo, text="¿Con cuánto efectivo inicias la caja (fondo de caja)?",
                 bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL).pack(anchor="w", pady=(4, 8))

        fila = tk.Frame(cuerpo, bg=BG_MAIN)
        fila.pack(anchor="w")
        tk.Label(fila, text="$", bg=BG_MAIN, font=FONT_ENTRY).pack(side="left")
        self.entry = tk.Entry(fila, font=FONT_ENTRY, width=12, justify="right",
                              relief="solid", bd=1)
        self.entry.insert(0, "0.00")
        self.entry.pack(side="left", padx=(4, 0), ipady=3)

        tk.Label(cuerpo, text="Si no se deja fondo, déjalo en 0.", bg=BG_MAIN, fg=FG_GRAY,
                 font=FONT_SMALL).pack(anchor="w", pady=(6, 10))

        botones = tk.Frame(cuerpo, bg=BG_MAIN)
        botones.pack(anchor="w")
        tk.Button(botones, text="Iniciar turno", bg=BTN_GRAY, fg=FG_DARK, font=FONT_BOLD,
                  relief="flat", bd=1, padx=18, pady=5, cursor="hand2",
                  command=self._aceptar).pack(side="left", padx=(0, 8))
        tk.Button(botones, text="Cancelar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=18, pady=5, cursor="hand2",
                  command=self._cancelar).pack(side="left")

        self.bind("<Return>", lambda e: self._aceptar())
        self.bind("<Escape>", lambda e: self._cancelar())

        # centrar sobre la ventana padre
        self.update_idletasks()
        ancho, alto = 360, self.winfo_reqheight()
        x = master.winfo_rootx() + (master.winfo_width() - ancho) // 2
        y = master.winfo_rooty() + (master.winfo_height() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{max(x, 0)}+{max(y, 0)}")

        self.grab_set()
        self.entry.focus_set()
        self.entry.select_range(0, "end")

    def _aceptar(self):
        try:
            self.resultado = parsear_monto(self.entry.get())
        except ValueError as e:
            messagebox.showwarning("Fondo de caja", str(e), parent=self)
            self.entry.focus_set()
            self.entry.select_range(0, "end")
            return
        self.destroy()

    def _cancelar(self):
        self.resultado = None
        self.destroy()


def pedir_fondo(master, nombre_usuario):
    """Muestra el diálogo y devuelve el fondo (float, puede ser 0) o None si se canceló."""
    dlg = _DialogoFondo(master, nombre_usuario)
    master.wait_window(dlg)
    return dlg.resultado