# vistas/cierre_turno.py - Cierre de turno (arqueo a ciegas) y lista de turnos abiertos de otros
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import pendientes as c_pend

BG_MAIN = "#f0f0f0"
BG_HEADER = "#4a3f9f"   # morado
BG_ROW = "#dce8f5"
BTN_GRAY = "#d0d0d0"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"

FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")


def _leer_monto(texto):
    """'1,234.50' / '$100' -> 1234.5. Devuelve None si no es un número válido."""
    limpio = texto.strip().replace("$", "").replace(",", "")
    if not limpio:
        return None
    try:
        return float(limpio)
    except ValueError:
        return None


class DialogoCierre(tk.Toplevel):
    """Arqueo a ciegas: pide el efectivo contado SIN mostrar ningún número del sistema.
    Uso: monto = DialogoCierre.pedir(parent, turno, nombre_cajero, ajeno=False)
    Devuelve el monto declarado (float) o None si se cancela."""

    def __init__(self, parent, turno, nombre_cajero, ajeno=False):
        super().__init__(parent)
        self.resultado = None
        self._turno = turno
        self.title("Cierre de turno")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)

        banner = tk.Frame(self, bg=BG_HEADER, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  CIERRE DE TURNO", bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_TITLE).pack(side="left", pady=6)

        if ajeno:
            texto = (f"Turno de {nombre_cajero} (iniciado {turno['fecha_inicio']}).\n"
                     "Cuenta el dinero en caja e ingrésalo para cerrar su turno.")
        else:
            texto = "Por favor cuenta el dinero en caja e ingrésalo para proceder\ncon el cierre de turno."
        tk.Label(self, text=texto, bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL,
                 justify="left").pack(anchor="w", padx=12, pady=(10, 8))
        ttk.Separator(self, orient="horizontal").pack(fill="x")

        fila = tk.Frame(self, bg=BG_ROW, pady=10)
        fila.pack(fill="x")
        tk.Label(fila, text="  ¿Cuánto efectivo hay en Caja?", bg=BG_ROW, font=FONT_BOLD,
                 fg=FG_DARK).pack(side="left")
        self.monto_var = tk.StringVar()
        self.entry = tk.Entry(fila, textvariable=self.monto_var, width=12, font=("Segoe UI", 11),
                              relief="solid", bd=1, justify="right")
        self.entry.pack(side="right", padx=12, ipady=4)
        ttk.Separator(self, orient="horizontal").pack(fill="x")

        self.error_lbl = tk.Label(self, text="", bg=BG_MAIN, fg="#c62828", font=FONT_LABEL)
        self.error_lbl.pack(anchor="w", padx=12, pady=(6, 0))

        botones = tk.Frame(self, bg=BG_MAIN, pady=10)
        botones.pack(fill="x")
        tk.Button(botones, text="🔒  Cerrar Turno", bg=BTN_GRAY, fg=FG_DARK, font=FONT_BOLD,
                  relief="flat", bd=1, padx=24, pady=8, cursor="hand2",
                  command=self._aceptar).pack(side="left", padx=(30, 8))
        tk.Button(botones, text="Cancelar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=24, pady=8, cursor="hand2",
                  command=self.destroy).pack(side="left")

        self.bind("<Return>", lambda e: self._aceptar())
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.entry.focus_set()

    def _aceptar(self):
        monto = _leer_monto(self.monto_var.get())
        if monto is None:
            self.error_lbl.config(text="Escribe un monto válido (puede ser 0).")
            return
        if monto < 0:
            self.error_lbl.config(text="El monto no puede ser negativo.")
            return
        try:
            pendientes = c_pend.contar_de_turno(self._turno["id_turno"])
        except Exception:
            pendientes = 0
        aviso = ""
        if pendientes:
            aviso = (f"\n\nHay {pendientes} venta(s) pendiente(s) (F6) de este turno. "
                     "Se descartarán al cerrarlo.")
        if not messagebox.askyesno(
                "Confirmar cierre",
                "Una vez cerrado el turno ya no se puede cambiar el conteo." + aviso +
                "\n\n¿Cerrar el turno?",
                parent=self):
            return
        self.resultado = monto
        self.destroy()

    @classmethod
    def pedir(cls, parent, turno, nombre_cajero, ajeno=False):
        d = cls(parent, turno, nombre_cajero, ajeno)
        parent.wait_window(d)
        return d.resultado


class DialogoTurnosAbiertos(tk.Toplevel):
    """Solo ADMIN: lista los turnos abiertos de otros usuarios y permite cerrarlos."""

    def __init__(self, parent, usuario, caja, cerrar_funcion):
        """cerrar_funcion(turno_dict) hace el arqueo y cierre; devuelve True si se cerró."""
        super().__init__(parent)
        self._usuario, self._caja, self._cerrar = usuario, caja, cerrar_funcion
        self._turnos = {}
        self.title("Turnos abiertos de otros usuarios")
        self.configure(bg=BG_MAIN)
        self.transient(parent)
        self.geometry("520x300")

        banner = tk.Frame(self, bg=BG_HEADER, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  TURNOS ABIERTOS DE OTROS USUARIOS", bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_TITLE).pack(side="left", pady=6)

        self.tree = ttk.Treeview(self, columns=("cajero", "inicio", "fondo"), show="headings",
                                 selectmode="browse", height=6)
        for col, texto, ancho in (("cajero", "Cajero", 180), ("inicio", "Inicio del turno", 170),
                                  ("fondo", "Fondo", 100)):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor="w" if col != "fondo" else "e")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree.bind("<Double-1>", lambda e: self._cerrar_seleccionado())

        self.vacio_lbl = tk.Label(self, text="", bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL)
        self.vacio_lbl.pack()

        botones = tk.Frame(self, bg=BG_MAIN, pady=8)
        botones.pack(fill="x")
        tk.Button(botones, text="🔒  Cerrar turno seleccionado", bg=BTN_GRAY, fg=FG_DARK,
                  font=FONT_BOLD, relief="flat", bd=1, padx=14, pady=6, cursor="hand2",
                  command=self._cerrar_seleccionado).pack(side="left", padx=(12, 8))
        tk.Button(botones, text="Cerrar ventana", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=14, pady=6, cursor="hand2",
                  command=self.destroy).pack(side="left")
        self.bind("<Escape>", lambda e: self.destroy())

        self._cargar()
        self.grab_set()

    def _cargar(self):
        from controladores import turnos as c_turnos
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._turnos = {}
        for t in c_turnos.turnos_ajenos_abiertos(self._usuario, self._caja):
            iid = str(t["id_turno"])
            self._turnos[iid] = t
            self.tree.insert("", "end", iid=iid,
                             values=(t["nombre_real"], t["fecha_inicio"], f"${t['fondo_caja']:,.2f}"))
        self.vacio_lbl.config(text="" if self._turnos else "No hay turnos abiertos de otros usuarios.")

    def _cerrar_seleccionado(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Turnos abiertos", "Selecciona un turno de la lista.", parent=self)
            return
        self._cerrar(self._turnos[sel[0]])
        self._cargar()
