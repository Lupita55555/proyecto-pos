# vistas/ventana_principal.py - Ventana principal: barra superior + módulos intercambiables
import tkinter as tk
from tkinter import messagebox

from controladores import auth
from controladores import turnos as c_turnos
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
# Los módulos de administración (Usuarios, Respaldos) no llevan botón en la barra: van en el menú "⚙ Cuenta".
EN_MENU = {"usuarios", "respaldos"}

MODULOS = [
    ("ventas", "F1 Ventas", "<F1>", False),
    ("productos", "F2 Productos", "<F2>", True),
    ("inventario", "F3 Inventario", "<F3>", False),
    ("compras", "Compras", None, True),
    ("corte", "Corte", None, False),
    ("historial", "Historial", None, False),
    ("reportes", "Reportes", None, True),
    ("usuarios", "Usuarios", None, True),
    ("respaldos", "Respaldos", None, True),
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
        self.volver_al_login = False     # True cuando se cerró el turno (main.py muestra el login)

        root.title("CopyTec® Punto de Venta")
        root.geometry("1100x680")
        root.minsize(900, 560)
        try:
            root.state("zoomed")         # abre maximizada (Windows); si no se puede, queda 1100x680
        except tk.TclError:
            pass
        root.configure(bg=BG_MAIN)
        root.protocol("WM_DELETE_WINDOW", self.salir)

        self._construir_barra()
        self.contenido = tk.Frame(root, bg=BG_MAIN)
        self.contenido.pack(fill="both", expand=True)

        for clave, _texto, atajo, _admin in MODULOS:
            if atajo:
                root.bind(atajo, lambda e, c=clave: self.mostrar(c))

        self.mostrar("ventas")
        from controladores import respaldo
        root.after(3000, respaldo.respaldo_si_toca)   # red de seguridad: respalda si la última copia tiene más de 24 h
        root.after(400, self._avisar_turnos_ajenos)   # con la ventana ya visible

    def desmontar(self):
        """Quita esta ventana del root para poder mostrar el login otra vez (tras cerrar turno)."""
        if self.vista is not None:
            self.vista.destroy()             # quita también los atajos F10/F11/F12 de Ventas
            self.vista = None
        for _clave, _texto, atajo, _admin in MODULOS:
            if atajo:
                self.root.unbind(atajo)
        for w in self.root.winfo_children():
            w.destroy()

    def _avisar_turnos_ajenos(self):
        """Al entrar: avisa si otro usuario dejó un turno abierto en la caja (no bloquea)."""
        try:
            ajenos = c_turnos.turnos_ajenos_abiertos(sesion.usuario, sesion.caja)
        except Exception:
            return
        if not ajenos:
            return
        nombres = "\n".join(f"  • {t['nombre_real']} (desde {t['fecha_inicio']})" for t in ajenos)
        if sesion.es_admin:
            consejo = "Puedes cerrarlos desde el menú «⚙ Cuenta» → «Turnos abiertos»."
        else:
            consejo = "Avisa al administrador para que los cierre."
        messagebox.showwarning("Turnos abiertos de otros usuarios",
                               f"Hay turnos que quedaron abiertos en esta caja:\n\n{nombres}\n\n{consejo}",
                               parent=self.root)

    def _construir_barra(self):
        top = tk.Frame(self.root, bg=BG_HEADER, height=48)
        top.pack(fill="x", side="top")
        top.pack_propagate(False)

        tk.Label(top, text="CopyTec®  PUNTO DE VENTA", bg=BG_HEADER, fg=FG_WHITE,
                 font=("Segoe UI", 13, "bold"), padx=12).pack(side="left", pady=8)

        marco = tk.Frame(top, bg=BG_TOOLBAR)
        marco.pack(side="left", fill="y", padx=4)
        for clave, texto, _atajo, _admin in MODULOS:
            if clave in EN_MENU:
                continue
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
        menu_btn = tk.Menubutton(interior, text="⚙ Cuenta ▾", bg="#546e7a", fg=FG_WHITE, font=FONT_SMALL,
                                 relief="flat", padx=6, cursor="hand2", activebackground="#455a64",
                                 activeforeground=FG_WHITE)
        menu = tk.Menu(menu_btn, tearoff=0, font=("Segoe UI", 9))
        if sesion.es_admin:
            menu.add_command(label="Usuarios", command=lambda: self.mostrar("usuarios"))
            menu.add_command(label="Respaldos", command=lambda: self.mostrar("respaldos"))
            menu.add_command(label="Turnos abiertos", command=self.turnos_abiertos)
            menu.add_separator()
        menu.add_command(label="🖨 Configuración de impresora…", command=self.configurar_impresora)
        menu.add_command(label="🔑 Mi contraseña", command=self.cambiar_mi_contrasena)
        menu_btn.config(menu=menu)
        menu_btn.pack(side="left", padx=(0, 6))
        tk.Button(interior, text="🔒 Cerrar turno", bg="#4a3f9f", fg=FG_WHITE, font=FONT_SMALL,
                  relief="flat", padx=6, cursor="hand2",
                  command=self.cerrar_turno).pack(side="left", padx=(0, 6))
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
            b.config(bg=BG_ACTIVO if c == clave else BG_TOOLBAR)   # usuarios/respaldos no tienen botón

    def _crear_vista(self, clave, texto_boton):
        titulo = texto_boton.replace("F1 ", "").replace("F2 ", "").replace("F3 ", "")
        if clave == "productos":
            from vistas.productos import VistaProductos
            return VistaProductos(self.contenido)
        if clave == "ventas":
            from vistas.ventas import VistaVentas
            return VistaVentas(self.contenido)
        if clave == "corte":
            from vistas.corte import VistaCorte
            return VistaCorte(self.contenido)
        if clave == "compras":
            from vistas.compras import VistaCompras
            return VistaCompras(self.contenido)
        if clave == "reportes":
            from vistas.reportes import VistaReportes
            return VistaReportes(self.contenido)
        if clave == "inventario":
            from vistas.inventario import VistaInventario
            return VistaInventario(self.contenido)
        if clave == "historial":
            from vistas.historial import VistaHistorial
            return VistaHistorial(self.contenido)
        if clave == "usuarios":
            from vistas.usuarios import VistaUsuarios
            return VistaUsuarios(self.contenido)
        if clave == "respaldos":
            from vistas.respaldos import VistaRespaldos
            return VistaRespaldos(self.contenido, self)
        return VistaProvisional(self.contenido, titulo)
    
    def configurar_impresora(self):
        from vistas.dialogo_impresora import configurar_impresora
        configurar_impresora(self.root)
    
    def cambiar_mi_contrasena(self):
        from vistas.dialogos_usuarios import cambiar_mi_password
        cambiar_mi_password(self.root)

    # ── Cierre de turno ───────────────────────────────────────────────────────
    def cerrar_turno(self):
        """Cierra el turno del usuario actual (arqueo a ciegas) y termina la sesión."""
        from vistas.cierre_turno import DialogoCierre

        con_productos = [c for c in sesion.carritos if not c.vacio]
        if con_productos:
            nombres = ", ".join(c.nombre for c in con_productos)
            if not messagebox.askyesno(
                    "Tickets sin cobrar",
                    f"Hay tickets con productos sin cobrar ({nombres}).\n"
                    "Si cierras el turno se perderán.\n\n¿Continuar con el cierre?",
                    parent=self.root):
                return

        declarado = DialogoCierre.pedir(self.root, sesion.turno, sesion.usuario["nombre_real"])
        if declarado is None:
            return
        try:
            resultado = c_turnos.cerrar_turno(sesion.turno["id_turno"], declarado, sesion.usuario)
        except c_turnos.ErrorTurno as e:
            messagebox.showerror("No se pudo cerrar el turno", str(e), parent=self.root)
            return

        if sesion.es_admin:                  # el cajero NO ve la diferencia (arqueo a ciegas)
            messagebox.showinfo("Turno cerrado", self._texto_resultado(resultado), parent=self.root)
        else:
            messagebox.showinfo("Turno cerrado", "Tu turno se cerró correctamente.", parent=self.root)
        from controladores import respaldo
        aviso = respaldo.respaldo_automatico("cierre_turno", forzar=True)
        if aviso:
            messagebox.showwarning("Respaldo", aviso, parent=self.root)
        auth.cerrar_sesion()
        self.volver_al_login = True
        self.root.quit()         # sale del mainloop; main.py vuelve a mostrar el login

    def turnos_abiertos(self):
        """Solo ADMIN: ver y cerrar los turnos que otros usuarios dejaron abiertos."""
        from vistas.cierre_turno import DialogoCierre, DialogoTurnosAbiertos
        if not sesion.es_admin:
            messagebox.showwarning("Acceso restringido",
                                   "Solo el administrador puede cerrar turnos de otros.",
                                   parent=self.root)
            return

        def cerrar_ajeno(turno):
            declarado = DialogoCierre.pedir(self.root, turno, turno["nombre_real"], ajeno=True)
            if declarado is None:
                return False
            try:
                resultado = c_turnos.cerrar_turno(turno["id_turno"], declarado, sesion.usuario)
            except c_turnos.ErrorTurno as e:
                messagebox.showerror("No se pudo cerrar el turno", str(e), parent=self.root)
                return False
            messagebox.showinfo(f"Turno de {turno['nombre_real']} cerrado",
                                self._texto_resultado(resultado), parent=self.root)
            return True

        DialogoTurnosAbiertos(self.root, sesion.usuario, sesion.caja, cerrar_ajeno)

    @staticmethod
    def _texto_resultado(r):
        if r["diferencia"] == 0:
            estado = "Caja cuadrada."
        elif r["diferencia"] < 0:
            estado = f"FALTANTE de {formato(-r['diferencia'])}."
        else:
            estado = f"SOBRANTE de {formato(r['diferencia'])}."
        return (f"Declarado: {formato(r['declarado'])}\n"
                f"Esperado:  {formato(r['esperado'])}\n\n{estado}")

    def salir(self):
        if messagebox.askyesno("Salir", "¿Salir y volver al inicio de sesión?\n"
                                        "Tu turno seguirá abierto hasta que hagas el cierre de turno.",
                               parent=self.root):
            from controladores import respaldo
            aviso = respaldo.respaldo_automatico("salida")
            if aviso:
                messagebox.showwarning("Respaldo", aviso, parent=self.root)
            auth.cerrar_sesion()
            self.volver_al_login = True
            self.root.quit()         # main.py muestra el login; ahí el botón Salir cierra el programa
