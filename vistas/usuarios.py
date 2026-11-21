# vistas/usuarios.py - Administración de usuarios (solo administrador)
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import usuarios as c_usr
from controladores.sesion import sesion
from vistas import dialogos_usuarios as dlg

BG_MAIN = "#f5f5f5"
BG_HEADER = "#455a64"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
BTN_GREEN = "#4caf50"
BTN_ORANGE = "#e67e22"
BTN_BLUE = "#1976d2"
BTN_RED = "#e53935"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)


class VistaUsuarios(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        self.top = self.winfo_toplevel()
        self.filas = {}

        header = tk.Frame(self, bg=BG_HEADER, height=34)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  USUARIOS", bg=BG_HEADER, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=4)

        barra = tk.Frame(self, bg=BG_MAIN, pady=6)
        barra.pack(fill="x", padx=8)
        for texto, color, cmd in (("➕ Nuevo usuario", BTN_GREEN, self._nuevo),
                                  ("🔧 Editar", BTN_ORANGE, self._editar),
                                  ("🔑 Restablecer contraseña", BTN_BLUE, self._restablecer)):
            tk.Button(barra, text=texto, bg=color, fg=FG_WHITE, font=FONT_SMALL, relief="flat", padx=8, pady=4,
                      cursor="hand2", command=cmd).pack(side="left", padx=2)
        self.btn_estado = tk.Button(barra, text="⛔ Desactivar", bg=BTN_RED, fg=FG_WHITE, font=FONT_SMALL,
                                    relief="flat", padx=8, pady=4, cursor="hand2", command=self._cambiar_estado)
        self.btn_estado.pack(side="left", padx=2)

        style = ttk.Style()
        style.configure("Usr.Treeview", rowheight=26, font=FONT_LABEL)
        style.configure("Usr.Treeview.Heading", font=FONT_BOLD)
        marco = tk.Frame(self, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("usuario", "nombre", "rol", "estado", "turno"), show="headings",
                                 style="Usr.Treeview", selectmode="browse", yscrollcommand=vsb.set)
        vsb.config(command=self.tree.yview)
        for col, texto, ancho in (("usuario", "Usuario", 140), ("nombre", "Nombre", 280), ("rol", "Rol", 130),
                                  ("estado", "Estado", 110), ("turno", "Turno", 110)):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor="w")
        self.tree.tag_configure("inactivo", foreground="#9e9e9e")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._actualizar_boton_estado())
        self.tree.bind("<Double-1>", lambda e: self._editar())

        tk.Label(self, text="Los usuarios no se borran: se desactivan, para conservar el historial de ventas y "
                            "movimientos. Un usuario desactivado ya no puede entrar. Siempre debe quedar al menos "
                            "un administrador activo.", bg=BG_MAIN, fg=FG_GRAY, font=FONT_SMALL, wraplength=900,
                 justify="left").pack(anchor="w", padx=10, pady=(0, 8))
        self._refrescar()

    # ── Lista ─────────────────────────────────────────────────────────────────
    def _refrescar(self, seleccionar=None):
        seleccionar = seleccionar if seleccionar is not None else self._id_seleccionado()
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.filas = {}
        for u in c_usr.listar():
            self.filas[u["id_usuario"]] = u
            marca = "  (tú)" if u["id_usuario"] == sesion.usuario["id_usuario"] else ""
            self.tree.insert("", "end", iid=str(u["id_usuario"]),
                             values=(u["user_login"], u["nombre_real"] + marca, c_usr.NOMBRE_ROL[u["rol_sistema"]],
                                     "Activo" if u["activo"] else "Desactivado",
                                     "Abierto" if u["turno_abierto"] else ""),
                             tags=() if u["activo"] else ("inactivo",))
        if seleccionar in self.filas:
            self.tree.selection_set(str(seleccionar))
        self._actualizar_boton_estado()

    def _id_seleccionado(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _usuario_seleccionado(self):
        id_ = self._id_seleccionado()
        if id_ is None or id_ not in self.filas:
            messagebox.showinfo("Usuarios", "Primero selecciona un usuario de la lista.", parent=self)
            return None
        return self.filas[id_]

    def _actualizar_boton_estado(self):
        id_ = self._id_seleccionado()
        if id_ in self.filas and not self.filas[id_]["activo"]:
            self.btn_estado.config(text="✅ Reactivar", bg=BTN_GREEN)
        else:
            self.btn_estado.config(text="⛔ Desactivar", bg=BTN_RED)

    # ── Acciones ──────────────────────────────────────────────────────────────
    def _nuevo(self):
        def guardar(d):
            c_usr.crear(d["nombre"], d["login"], d["rol"], d["password"], d["confirmar"])
        if dlg.pedir_usuario(self.top, None, guardar):
            self._refrescar()

    def _editar(self):
        u = self._usuario_seleccionado()
        if u is None:
            return
        def guardar(d):
            c_usr.actualizar(u["id_usuario"], d["nombre"], d["rol"], sesion.usuario["id_usuario"])
        if dlg.pedir_usuario(self.top, u, guardar):
            self._refrescar(u["id_usuario"])

    def _restablecer(self):
        u = self._usuario_seleccionado()
        if u is not None:
            dlg.restablecer_password(self.top, u)

    def _cambiar_estado(self):
        u = self._usuario_seleccionado()
        if u is None:
            return
        try:
            if u["activo"]:
                if not messagebox.askyesno(
                        "Desactivar usuario",
                        f"¿Desactivar a {u['nombre_real']}?\n\nYa no podrá entrar al sistema. Sus ventas y movimientos "
                        f"se conservan. Puedes reactivarlo cuando quieras.", parent=self):
                    return
                c_usr.desactivar(u["id_usuario"], sesion.usuario["id_usuario"])
            else:
                c_usr.reactivar(u["id_usuario"])
        except c_usr.ErrorUsuario as e:
            messagebox.showwarning("Usuarios", str(e), parent=self)
            return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo completar la acción:\n{e}", parent=self)
            return
        self._refrescar(u["id_usuario"])