# vistas/dialogo_autorizacion.py - Pide usuario y contraseña de un ADMIN para autorizar una acción
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import inventario as c_inv
from vistas.dialogos_venta import _Base, BG_MAIN, FG_DARK, FG_GRAY, FONT_LABEL, FONT_BOLD


class DialogoAutorizacion(_Base):
    def __init__(self, master, resumen):
        super().__init__(master, "Autorización de administrador", 400)
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="🔒  Esta acción requiere autorización", bg=BG_MAIN, fg=FG_DARK,
                 font=FONT_BOLD).pack(anchor="w")
        tk.Label(cuerpo, text=resumen, bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL, wraplength=360,
                 justify="left").pack(anchor="w", pady=(4, 10))

        tk.Label(cuerpo, text="Administrador:", bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD).pack(anchor="w")
        logins = [a["user_login"] for a in c_inv.listar_admins()]
        self.usuario_var = tk.StringVar(value=logins[0] if logins else "")
        ttk.Combobox(cuerpo, textvariable=self.usuario_var, values=logins, state="readonly",
                     font=FONT_LABEL).pack(fill="x", pady=(2, 8), ipady=2)

        tk.Label(cuerpo, text="Contraseña:", bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD).pack(anchor="w")
        self.entry = tk.Entry(cuerpo, show="•", font=FONT_LABEL, relief="solid", bd=1)
        self.entry.pack(fill="x", pady=(2, 0), ipady=4)

        self._botones(cuerpo, "Autorizar")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(self.entry)

    def _aceptar(self):
        try:
            admin = c_inv.autorizar_admin(self.usuario_var.get(), self.entry.get())
        except c_inv.ErrorInventario as e:
            messagebox.showerror("No autorizado", str(e), parent=self)
            self.entry.delete(0, "end")
            self.entry.focus_set()
            return
        self.resultado = admin
        self.destroy()


def pedir_autorizacion(master, resumen):
    """Devuelve el dict del administrador que autorizó, o None si se canceló."""
    dlg = DialogoAutorizacion(master, resumen)
    master.wait_window(dlg)
    return dlg.resultado