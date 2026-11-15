# vistas/ventana_principal.py - Ventana principal: barra superior + módulos intercambiables
import tkinter as tk
from tkinter import messagebox

from controladores import auth
from controladores.dinero import formato
from controladores.sesion import sesion

BG_MAIN = "#f0f4f8"
BG_HEADER = "#1a4f8a"
BG_TOOLBAR = "#dce8f5"
BG_ACTIVO = "#b0c8e8"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"

FONT_SMALL = ("Segoe UI", 8)
FONT_BOLD = ("Segoe UI", 9, "bold")

# (clave, texto del botón, tecla de atajo, solo administrador)
MODULOS = [
    ("ventas", "F1 Ventas", "<F1>", False),
    ("productos", "F2 Productos", "<F2>", True),
    ("inventario", "F3 Inventario", "<F3>", False),
    ("compras", "Compras", None, True),
    ("corte", "Corte", None, False),
    ("historial", "Historial de ventas", None, False),
]


class VistaProvisional(tk.Frame):
    """Marcador de lugar para los módulos que todavía no están construidos."""
    def __init__(self, master, titulo, detalle=""):
        super().__init__(master, bg=BG_MAIN)
        tk.Label(self, text=titulo, bg=BG_MAIN, fg=FG_DARK, font=("Segoe UI", 16, "bold")
                 ).pack(pady=(80, 4))
        tk.Label(self, text="Módulo en construcción", bg=BG_MAIN, fg=FG_GRAY,
                 font=("Segoe UI", 10)).pack()
        if detalle:
            tk.Label(self, text=detalle, bg=BG_MAIN, fg=FG_GRAY, font=("Segoe UI", 9)).pack(pady=8)


class VentanaPrincipal:
    def __init__(self, root):
        self.root = root
        self.botones = {}
        self.clave_actual = None
        self.vista = None

        root.title("CopyTec® Punto de Venta")
        root.geometry("1100x680")
        root.minsize(900, 560)
        root.configure(bg=BG_MAIN)
        root.protocol("WM_DELETE_WINDOW", self.salir)

        self._construir_barra()
        self.contenido = tk.Frame(root, bg=BG_MAIN)
        self.contenido.pack(fill="both", expand=True)

        for clave, _texto, atajo, _admin in MODULOS:
            if atajo:
                root.bind(atajo, lambda e, c=clave: self.mostrar(c))

        self.mostrar("ventas")

    def _construir_barra(self):
        top = tk.Frame(self.root, bg=BG_HEADER, height=48)
        top.pack(fill="x", side="top")
        top.pack_propagate(False)

        tk.Label(top, text="CopyTec®  PUNTO DE VENTA", bg=BG_HEADER, fg=FG_WHITE,
                 font=("Segoe UI", 13, "bold"), padx=12).pack(side="left", pady=8)

        marco = tk.Frame(top, bg=BG_TOOLBAR)
        marco.pack(side="left", fill="y", padx=4)
        for clave, texto, _atajo, _admin in MODULOS:
            b = tk.Button(marco, text=texto, bg=BG_TOOLBAR, fg=FG_DARK, font=FONT_SMALL,
                          relief="flat", padx=6, pady=2, activebackground="#c5d9f0",
                          cursor="hand2", command=lambda c=clave: self.mostrar(c))
            b.pack(side="left", padx=1, pady=4)
            self.botones[clave] = b

        usuario = tk.Frame(top, bg=BG_HEADER)
        usuario.pack(side="right", padx=8)
        interior = tk.Frame(usuario, bg=BG_HEADER)
        interior.pack(expand=True)
        texto = tk.Frame(interior, bg=BG_HEADER)
        texto.pack(side="left", padx=(0, 12))
        tk.Label(texto, text="Le atiende:", bg=BG_HEADER, fg="#aad4ff", font=FONT_SMALL).pack(anchor="e")
        tk.Label(texto, text=sesion.usuario["nombre_real"], bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_BOLD).pack(anchor="e")
        tk.Button(interior, text="Salir", bg="#c62828", fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=6, cursor="hand2", command=self.salir).pack(side="left")

    # ── Navegación ────────────────────────────────────────────────────────────
    def mostrar(self, clave):
        info = next(m for m in MODULOS if m[0] == clave)
        if info[3] and not sesion.es_admin:
            messagebox.showwarning("Acceso restringido",
                                   "Este módulo es solo para el administrador.", parent=self.root)
            return
        if clave == self.clave_actual:
            return

        if self.vista is not None:
            self.vista.destroy()
        self.vista = self._crear_vista(clave, info[1])
        self.vista.pack(fill="both", expand=True)
        self.clave_actual = clave

        for c, b in self.botones.items():
            b.config(bg=BG_ACTIVO if c == clave else BG_TOOLBAR)

    def _crear_vista(self, clave, texto_boton):
        titulo = texto_boton.replace("F1 ", "").replace("F2 ", "").replace("F3 ", "")
        if clave == "productos":
            from vistas.productos import VistaProductos
            return VistaProductos(self.contenido)
        if clave == "ventas":
            turno = sesion.turno
            detalle = (f"Turno #{turno['id_turno']} – {sesion.caja['nombre']} – "
                       f"fondo de caja {formato(turno['fondo_caja'])}")
            return VistaProvisional(self.contenido, titulo, detalle)
        return VistaProvisional(self.contenido, titulo)

    def salir(self):
        if messagebox.askyesno("Salir", "¿Salir del programa?\n"
                                        "Tu turno seguirá abierto hasta que hagas el corte.",
                               parent=self.root):
            auth.cerrar_sesion()
            self.root.destroy()