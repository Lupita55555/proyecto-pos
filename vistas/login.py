# vistas/login.py - Pantalla "Comenzar nuevo turno" (ventana modal)
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import auth
from modelos import usuarios
from vistas.dialogo_fondo import pedir_fondo

BG_MAIN = "#f0f0f0"
FG_DARK = "#1a1a1a"
FG_BLUE = "#1565c0"
FG_TITLE = "#4a148c"
BTN_GRAY = "#d0d0d0"

FONT_TITLE = ("Segoe UI", 14, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_LINK = ("Segoe UI", 9, "underline")


class VentanaLogin(tk.Toplevel):
    """Bloquea el resto del programa hasta que se validen las credenciales.
    Si el usuario cierra o pulsa 'Salir', la sesión queda inactiva."""

    def __init__(self, master):
        super().__init__(master)
        self.title("CopyTec – Comenzar Nuevo Turno")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._salir)

        self._construir()
        self._centrar(400, 270)

        self.bind("<Return>", lambda e: self._acceder())
        self.grab_set()            # modal: nada más recibe clics
        self.focus_force()
        self.pass_entry.focus_set()
        if not self.usuario_cb["values"]:          # instalación nueva: todavía no hay ningún usuario
            self.after(200, self._primer_inicio)

    # ── Interfaz ──────────────────────────────────────────────────────────
    def _construir(self):
        main = tk.Frame(self, bg=BG_MAIN, padx=16, pady=12)
        main.pack(fill="both", expand=True)

        top_row = tk.Frame(main, bg=BG_MAIN)
        top_row.pack(fill="x", pady=(0, 10))
        tk.Label(top_row, text="🔒", bg=BG_MAIN, font=("Segoe UI", 36)).pack(side="left", padx=(0, 12))

        text_block = tk.Frame(top_row, bg=BG_MAIN)
        text_block.pack(side="left", fill="x", expand=True)
        tk.Label(text_block, text="Comenzar nuevo turno", bg=BG_MAIN, fg=FG_TITLE,
                 font=FONT_TITLE, justify="left").pack(anchor="w")
        tk.Label(text_block, text="Por favor ingresa tu usuario y contraseña para\ncontinuar.",
                 bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, justify="left").pack(anchor="w")

        ttk.Separator(main, orient="horizontal").pack(fill="x", pady=(0, 8))

        # Usuario (menú con los usuarios activos de la base de datos)
        tk.Label(main, text="Usuario:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK).pack(anchor="w")
        logins = [u["user_login"] for u in usuarios.listar_activos()]
        self.usuario_var = tk.StringVar(value=logins[0] if logins else "")
        self.usuario_cb = ttk.Combobox(main, textvariable=self.usuario_var, values=logins,
                                       font=FONT_LABEL, state="readonly")
        self.usuario_cb.pack(fill="x", pady=(2, 8), ipady=3)

        # Contraseña
        pass_row = tk.Frame(main, bg=BG_MAIN)
        pass_row.pack(fill="x")
        tk.Label(pass_row, text="Contraseña:", bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK).pack(side="left")
        olvide = tk.Label(pass_row, text="Olvidé mi contraseña", bg=BG_MAIN, fg=FG_BLUE,
                          font=FONT_LINK, cursor="hand2")
        olvide.pack(side="right")
        olvide.bind("<Button-1>", lambda e: self._olvide_contrasena())

        self.pass_entry = tk.Entry(main, show="•", font=FONT_LABEL, relief="solid", bd=1)
        self.pass_entry.pack(fill="x", pady=(2, 12), ipady=4)

        # Botones
        btn_row = tk.Frame(main, bg=BG_MAIN)
        btn_row.pack(fill="x")
        tk.Button(btn_row, text="🔓  Acceder", bg=BTN_GRAY, fg=FG_DARK, font=FONT_BOLD,
                  relief="flat", bd=1, padx=20, pady=5, cursor="hand2",
                  command=self._acceder).pack(side="left", padx=(0, 8))
        tk.Button(btn_row, text="Salir", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=20, pady=5, cursor="hand2",
                  command=self._salir).pack(side="left")

    def _centrar(self, ancho, alto):
        x = (self.winfo_screenwidth() - ancho) // 2
        y = (self.winfo_screenheight() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{x}+{y}")

    # ── Acciones ──────────────────────────────────────────────────────────
    def _acceder(self):
        if not self.usuario_var.get():
            self._primer_inicio()
            return
        try:
            usuario = auth.verificar_credenciales(self.usuario_var.get(), self.pass_entry.get())
        except auth.ErrorLogin as e:
            messagebox.showerror("Acceso denegado", str(e), parent=self)
            self._limpiar_contrasena()
            return
        except Exception as e:       # error de base de datos u otro imprevisto
            messagebox.showerror("Error", f"No se pudo iniciar sesión:\n{e}", parent=self)
            return

        try:
            fondo = 0.0
            if auth.necesita_fondo(usuario):         # turno nuevo: preguntar el fondo de caja
                fondo = pedir_fondo(self, usuario["nombre_real"])
                if fondo is None:                    # canceló: vuelve al login
                    self._limpiar_contrasena()
                    return
            auth.iniciar_sesion(usuario, fondo)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el turno:\n{e}", parent=self)
            return
        self.destroy()               # sesión activa: main.py continúa

    def _limpiar_contrasena(self):
        self.pass_entry.delete(0, "end")
        self.pass_entry.focus_set()

    def _primer_inicio(self):
        """Primera vez en esta computadora: crea la cuenta del administrador."""
        from vistas.primer_inicio import crear_primer_admin
        login = crear_primer_admin(self)
        self.grab_set()                         # el login vuelve a ser la ventana activa
        if login is None:
            return
        logins = [u["user_login"] for u in usuarios.listar_activos()]
        self.usuario_cb["values"] = logins
        self.usuario_var.set(login)
        self.pass_entry.focus_set()

    def _olvide_contrasena(self):
        messagebox.showinfo(
            "Recuperar acceso",
            "Pídele al administrador de la tienda que restablezca tu contraseña "
            "(módulo Usuarios).\n\nSi eres el administrador y la olvidaste, contacta a quien "
            "instaló el sistema.",
            parent=self)

    def _salir(self):
        self.destroy()               # sesión sigue inactiva: main.py cierra el programa