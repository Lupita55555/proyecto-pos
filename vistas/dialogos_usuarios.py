# vistas/dialogos_usuarios.py - Ventanitas de administración de usuarios
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import usuarios as c_usr
from controladores.sesion import sesion
from vistas.dialogos_venta import _Base, _esperar, BG_MAIN, FG_DARK, FG_GRAY, FONT_LABEL, FONT_BOLD

FG_PURPLE = "#4a148c"


def _campo(grid, fila, texto, var, ancho=30, show=None, estado="normal"):
    tk.Label(grid, text=texto, bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, width=18, anchor="e"
             ).grid(row=fila, column=0, sticky="e", pady=4, padx=(0, 8))
    e = tk.Entry(grid, textvariable=var, font=FONT_LABEL, width=ancho, relief="solid", bd=1,
                 show=show or "", state=estado)
    e.grid(row=fila, column=1, sticky="w", ipady=3)
    return e


class _ConGuardado(_Base):
    """Base: llama a `guardar(datos)`; si lanza ErrorUsuario, avisa y NO cierra (no se pierde lo escrito)."""

    def _intentar(self, datos):
        try:
            self.guardar(datos)
        except c_usr.ErrorUsuario as e:
            messagebox.showwarning("Revisa los datos", str(e), parent=self)
            return False
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar:\n{e}", parent=self)
            return False
        self.resultado = True
        self.destroy()
        return True

    @staticmethod
    def _mostrar_pw(entradas, var):
        for e in entradas:
            e.config(show="" if var.get() else "•")


# ═════════════════════════════════════════════════════════════════════════════
class DialogoUsuario(_ConGuardado):
    """Alta (usuario=None) o edición de nombre y rol."""

    def __init__(self, master, usuario, guardar):
        super().__init__(master, "Nuevo usuario" if usuario is None else "Editar usuario", 460)
        self.usuario = usuario
        self.guardar = guardar
        cuerpo = self._cuerpo()
        grid = tk.Frame(cuerpo, bg=BG_MAIN)
        grid.pack(anchor="w")

        self.nombre_var = tk.StringVar(value="" if usuario is None else usuario["nombre_real"])
        self.login_var = tk.StringVar(value="" if usuario is None else usuario["user_login"])
        self.pw_var = tk.StringVar()
        self.pw2_var = tk.StringVar()
        self.rol_cb = None

        e_nombre = _campo(grid, 0, "Nombre:", self.nombre_var, 32)
        _campo(grid, 1, "Usuario (para entrar):", self.login_var, 22,
               estado="normal" if usuario is None else "disabled")

        tk.Label(grid, text="Rol:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, width=18, anchor="e"
                 ).grid(row=2, column=0, sticky="e", pady=4, padx=(0, 8))
        self.rol_cb = ttk.Combobox(grid, state="readonly", font=FONT_LABEL, width=20,
                                   values=[c_usr.NOMBRE_ROL["CAJERO"], c_usr.NOMBRE_ROL["ADMIN"]])
        self.rol_cb.current(1 if usuario is not None and usuario["rol_sistema"] == "ADMIN" else 0)
        self.rol_cb.grid(row=2, column=1, sticky="w", ipady=2)

        self.entradas_pw = []
        if usuario is None:
            self.entradas_pw.append(_campo(grid, 3, "Contraseña:", self.pw_var, 22, show="•"))
            self.entradas_pw.append(_campo(grid, 4, "Repite la contraseña:", self.pw2_var, 22, show="•"))
            self.ver_var = tk.BooleanVar(value=False)
            tk.Checkbutton(grid, text="Mostrar contraseña", variable=self.ver_var, bg=BG_MAIN, font=FONT_LABEL,
                           command=lambda: self._mostrar_pw(self.entradas_pw, self.ver_var)
                           ).grid(row=5, column=1, sticky="w")
            ayuda = (f"Mínimo {c_usr.MIN_PASSWORD} caracteres. El usuario no se podrá cambiar después; "
                     f"el nombre y el rol sí.")
        else:
            ayuda = ("El usuario de acceso no se puede cambiar (así el historial queda claro).\n"
                     "Para cambiar su contraseña usa «Restablecer contraseña».")
        tk.Label(cuerpo, text=ayuda, bg=BG_MAIN, fg=FG_GRAY, font=("Segoe UI", 8), justify="left",
                 wraplength=420).pack(anchor="w", pady=(6, 0))

        self._botones(cuerpo, "Crear usuario" if usuario is None else "Guardar cambios")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(e_nombre)

    def _aceptar(self):
        rol = "ADMIN" if self.rol_cb.current() == 1 else "CAJERO"
        self._intentar({"nombre": self.nombre_var.get(), "login": self.login_var.get(), "rol": rol,
                        "password": self.pw_var.get(), "confirmar": self.pw2_var.get()})


def pedir_usuario(master, usuario, guardar):
    """True si se guardó, None si se canceló."""
    return _esperar(master, DialogoUsuario(master, usuario, guardar))


# ═════════════════════════════════════════════════════════════════════════════
class DialogoPassword(_ConGuardado):
    """Contraseña nueva (con o sin pedir la actual)."""

    def __init__(self, master, titulo, nombre_usuario, pedir_actual, guardar):
        super().__init__(master, titulo, 440)
        self.pedir_actual = pedir_actual
        self.guardar = guardar
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text=nombre_usuario, bg=BG_MAIN, fg=FG_PURPLE, font=("Segoe UI", 11, "bold")
                 ).pack(anchor="w", pady=(0, 6))
        grid = tk.Frame(cuerpo, bg=BG_MAIN)
        grid.pack(anchor="w")
        self.actual_var, self.nueva_var, self.conf_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.entradas = []
        fila = 0
        primero = None
        if pedir_actual:
            primero = _campo(grid, fila, "Contraseña actual:", self.actual_var, 24, show="•")
            self.entradas.append(primero)
            fila += 1
        e1 = _campo(grid, fila, "Contraseña nueva:", self.nueva_var, 24, show="•")
        e2 = _campo(grid, fila + 1, "Repite la nueva:", self.conf_var, 24, show="•")
        self.entradas += [e1, e2]
        self.ver_var = tk.BooleanVar(value=False)
        tk.Checkbutton(grid, text="Mostrar contraseñas", variable=self.ver_var, bg=BG_MAIN, font=FONT_LABEL,
                       command=lambda: self._mostrar_pw(self.entradas, self.ver_var)
                       ).grid(row=fila + 2, column=1, sticky="w")
        tk.Label(cuerpo, text=f"Mínimo {c_usr.MIN_PASSWORD} caracteres.", bg=BG_MAIN, fg=FG_GRAY,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(6, 0))
        self._botones(cuerpo, "Cambiar contraseña")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(primero or e1)

    def _aceptar(self):
        self._intentar({"actual": self.actual_var.get(), "nueva": self.nueva_var.get(),
                        "confirmar": self.conf_var.get()})


def cambiar_mi_password(master):
    """Flujo completo para que CUALQUIER usuario cambie su propia contraseña."""
    u = sesion.usuario
    def guardar(d):
        c_usr.cambiar_mi_password(u["id_usuario"], d["actual"], d["nueva"], d["confirmar"])
    if _esperar(master, DialogoPassword(master, "Cambiar mi contraseña", u["nombre_real"], True, guardar)):
        messagebox.showinfo("Contraseña", "Tu contraseña se cambió correctamente.", parent=master)


def restablecer_password(master, usuario):
    """El administrador pone una contraseña nueva a otro usuario."""
    def guardar(d):
        c_usr.restablecer_password(usuario["id_usuario"], d["nueva"], d["confirmar"])
    titulo = f"Restablecer contraseña"
    if _esperar(master, DialogoPassword(master, titulo, f"{usuario['nombre_real']}  ({usuario['user_login']})",
                                        False, guardar)):
        messagebox.showinfo("Contraseña", f"Listo. {usuario['nombre_real']} ya puede entrar con la contraseña nueva.",
                            parent=master)