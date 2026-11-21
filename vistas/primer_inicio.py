# vistas/primer_inicio.py - Primera ejecución en una computadora nueva: crear al administrador
import tkinter as tk
from tkinter import messagebox

from controladores import usuarios as c_usr
from vistas.dialogos_usuarios import _ConGuardado, _campo
from vistas.dialogos_venta import _esperar, BG_MAIN, FG_DARK, FG_GRAY, FONT_LABEL, FONT_BOLD

FG_PURPLE = "#4a148c"


class DialogoPrimerAdmin(_ConGuardado):
    def __init__(self, master):
        super().__init__(master, "Bienvenido a CopyTec", 480)
        self.guardar = self._guardar
        self.login_creado = None
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="¡Bienvenido a CopyTec Punto de Venta!", bg=BG_MAIN, fg=FG_PURPLE,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(cuerpo, text="Antes de empezar, crea la cuenta del administrador de la tienda. Con ella "
                              "podrás dar de alta a los cajeros y administrar todo el sistema.",
                 bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, wraplength=440, justify="left").pack(anchor="w", pady=(4, 10))
        grid = tk.Frame(cuerpo, bg=BG_MAIN)
        grid.pack(anchor="w")
        self.nombre_var = tk.StringVar(value="Administrador de la tienda")
        self.login_var = tk.StringVar(value="admin")
        self.pw_var, self.pw2_var = tk.StringVar(), tk.StringVar()
        e_nombre = _campo(grid, 0, "Tu nombre:", self.nombre_var, 32)
        _campo(grid, 1, "Usuario (para entrar):", self.login_var, 22)
        self.entradas_pw = [_campo(grid, 2, "Contraseña:", self.pw_var, 22, show="•"),
                            _campo(grid, 3, "Repite la contraseña:", self.pw2_var, 22, show="•")]
        self.ver_var = tk.BooleanVar(value=False)
        tk.Checkbutton(grid, text="Mostrar contraseña", variable=self.ver_var, bg=BG_MAIN, font=FONT_LABEL,
                       command=lambda: self._mostrar_pw(self.entradas_pw, self.ver_var)
                       ).grid(row=4, column=1, sticky="w")
        tk.Label(cuerpo, text=f"Anótala en un lugar seguro. Mínimo {c_usr.MIN_PASSWORD} caracteres.",
                 bg=BG_MAIN, fg=FG_GRAY, font=("Segoe UI", 8)).pack(anchor="w", pady=(6, 0))
        self._botones(cuerpo, "Crear administrador")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(e_nombre)

    def _guardar(self, datos):
        self.login_creado = c_usr.crear_primer_admin(datos["nombre"], datos["login"], datos["password"],
                                                     datos["confirmar"])

    def _aceptar(self):
        if self._intentar({"nombre": self.nombre_var.get(), "login": self.login_var.get(),
                           "password": self.pw_var.get(), "confirmar": self.pw2_var.get()}):
            self.resultado = self.login_creado


def crear_primer_admin(master):
    """Devuelve el usuario creado (str) o None si se canceló."""
    return _esperar(master, DialogoPrimerAdmin(master))