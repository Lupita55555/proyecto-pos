# vistas/respaldos.py - Pantalla de Respaldos (solo administrador)
import os
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

from controladores import auth
from controladores import respaldo as c_resp
from controladores.respaldo import ErrorRespaldo
from vistas.dialogos_venta import _Base, _esperar, BG_MAIN as BG_DLG, FG_DARK as FG_DLG, FONT_LABEL as FL, FONT_BOLD as FB

BG_MAIN = "#f5f5f5"
BG_HEADER = "#00695c"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
FG_RED = "#c62828"
FG_GREEN = "#2e7d32"
FG_ORANGE = "#e65100"
BTN_GREEN = "#43a047"
BTN_BLUE = "#1976d2"
BTN_ORANGE = "#e67e22"
BTN_GRAY = "#e0e0e0"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)


def _hace_cuanto(fecha):
    seg = (datetime.now() - fecha).total_seconds()
    if seg < 90:
        return "hace un momento"
    if seg < 3600:
        return f"hace {int(seg // 60)} minutos"
    if seg < 86400:
        return f"hace {int(seg // 3600)} hora(s)"
    return f"hace {int(seg // 86400)} día(s)"


def _abrir_carpeta(ruta):
    try:
        if sys.platform.startswith("win"):
            os.startfile(ruta)                       # noqa: S606 (solo Windows)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", ruta])
        else:
            subprocess.Popen(["xdg-open", ruta])
    except OSError:
        pass


class DialogoConfirmarTexto(_Base):
    """Para acciones peligrosas: hay que escribir una palabra para continuar."""

    def __init__(self, master, mensaje, palabra):
        super().__init__(master, "Confirmar", 480)
        self.palabra = palabra
        cuerpo = self._cuerpo()
        tk.Label(cuerpo, text="⚠  Acción delicada", bg=BG_DLG, fg=FG_RED, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(cuerpo, text=mensaje, bg=BG_DLG, fg=FG_DLG, font=FL, wraplength=440, justify="left"
                 ).pack(anchor="w", pady=(4, 8))
        tk.Label(cuerpo, text=f"Para continuar escribe  {palabra}", bg=BG_DLG, fg=FG_DLG, font=FB).pack(anchor="w")
        self.entry = tk.Entry(cuerpo, font=("Segoe UI", 11), relief="solid", bd=1)
        self.entry.pack(fill="x", pady=(2, 0), ipady=3)
        self._botones(cuerpo, "Continuar")
        self.bind("<Return>", lambda e: self._aceptar())
        self._mostrar(self.entry)

    def _aceptar(self):
        if self.entry.get().strip().upper() != self.palabra:
            messagebox.showwarning("Confirmar", f"Escribe exactamente {self.palabra} para continuar.", parent=self)
            return
        self.resultado = True
        self.destroy()


class VistaRespaldos(tk.Frame):
    def __init__(self, master, ventana):
        """`ventana` = la VentanaPrincipal (para volver al login después de restaurar)."""
        super().__init__(master, bg=BG_MAIN)
        self.top = self.winfo_toplevel()
        self.ventana = ventana
        self.copias = {}
        self._construir()
        self._refrescar()

    def _construir(self):
        header = tk.Frame(self, bg=BG_HEADER, height=34)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  RESPALDOS", bg=BG_HEADER, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=4)

        info = tk.Frame(self, bg=BG_MAIN, padx=12, pady=8)
        info.pack(fill="x")
        self.ultima_var = tk.StringVar()
        self.local_var = tk.StringVar(value=c_resp.carpeta_local())
        self.extra_var = tk.StringVar()

        def fila(n, titulo, var, color=FG_DARK):
            tk.Label(info, text=titulo, bg=BG_MAIN, font=FONT_BOLD, fg=FG_DARK, anchor="e", width=28
                     ).grid(row=n, column=0, sticky="e", pady=3, padx=(0, 8))
            lbl = tk.Label(info, textvariable=var, bg=BG_MAIN, font=FONT_LABEL, fg=color, anchor="w")
            lbl.grid(row=n, column=1, sticky="w")
            return lbl

        self.lbl_ultima = fila(0, "Última copia:", self.ultima_var)
        fila(1, "Carpeta en este equipo:", self.local_var)
        tk.Button(info, text="📂 Abrir", bg=BTN_GRAY, font=FONT_SMALL, relief="flat", padx=6, cursor="hand2",
                  command=lambda: _abrir_carpeta(c_resp.carpeta_local())).grid(row=1, column=2, padx=8)
        self.lbl_extra = fila(2, "Copia adicional (USB o nube):", self.extra_var)
        botones_extra = tk.Frame(info, bg=BG_MAIN)
        botones_extra.grid(row=2, column=2, padx=8)
        tk.Button(botones_extra, text="Elegir carpeta…", bg=BTN_BLUE, fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=6, cursor="hand2", command=self._elegir_extra).pack(side="left")
        tk.Button(botones_extra, text="Quitar", bg=BTN_GRAY, font=FONT_SMALL, relief="flat", padx=6, cursor="hand2",
                  command=self._quitar_extra).pack(side="left", padx=4)

        self.auto_var = tk.BooleanVar(value=c_resp.leer_ajustes()["automatico"])
        tk.Checkbutton(info, text="Respaldar automáticamente al cerrar turno, al salir y al abrir el programa",
                       variable=self.auto_var, bg=BG_MAIN, font=FONT_LABEL, command=self._cambiar_auto
                       ).grid(row=3, column=1, sticky="w", pady=(4, 0))
        self.aviso_var = tk.StringVar()
        tk.Label(info, textvariable=self.aviso_var, bg=BG_MAIN, font=FONT_BOLD, fg=FG_ORANGE, anchor="w",
                 justify="left", wraplength=800).grid(row=4, column=1, columnspan=2, sticky="w", pady=(6, 0))

        barra = tk.Frame(self, bg=BG_MAIN, padx=12)
        barra.pack(fill="x", pady=(4, 6))
        for texto, color, cmd in (("💾 Respaldar ahora", BTN_GREEN, self._respaldar_ahora),
                                  ("📤 Guardar una copia en…", BTN_BLUE, self._guardar_en),
                                  ("♻ Restaurar la copia seleccionada", BTN_ORANGE, self._restaurar_seleccion),
                                  ("📥 Restaurar desde un archivo…", BTN_ORANGE, self._restaurar_archivo)):
            tk.Button(barra, text=texto, bg=color, fg=FG_WHITE, font=FONT_SMALL, relief="flat", padx=8, pady=4,
                      cursor="hand2", command=cmd).pack(side="left", padx=(0, 6))

        style = ttk.Style()
        style.configure("Resp.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Resp.Treeview.Heading", font=FONT_BOLD)
        marco = tk.Frame(self, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=12, pady=(0, 4))
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("fecha", "motivo", "tamano", "archivo"), show="headings",
                                 style="Resp.Treeview", selectmode="browse", yscrollcommand=vsb.set)
        vsb.config(command=self.tree.yview)
        for col, texto, ancho in (("fecha", "Fecha y hora", 160), ("motivo", "Motivo", 160),
                                  ("tamano", "Tamaño", 90), ("archivo", "Archivo", 380)):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)

        tk.Label(self, text="Se conservan las copias más recientes y las viejas se borran solas. Una copia es un "
                            "archivo completo de toda la información (productos, ventas, usuarios...). Para no perder "
                            "nada si falla la computadora, configura una copia adicional en una USB o en una carpeta "
                            "de OneDrive / Google Drive.", bg=BG_MAIN, fg=FG_GRAY, font=FONT_SMALL, wraplength=900,
                 justify="left").pack(anchor="w", padx=14, pady=(0, 8))

    # ── Datos en pantalla ─────────────────────────────────────────────────────
    def _refrescar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.copias = {}
        for i, c in enumerate(c_resp.listar()):
            self.copias[str(i)] = c
            self.tree.insert("", "end", iid=str(i),
                             values=(c["fecha"].strftime("%d/%m/%Y %H:%M:%S"), c["motivo"],
                                     c_resp.tamano_legible(c["tamano"]), c["nombre"]))
        ultimo = c_resp.ultimo_respaldo()
        if ultimo:
            self.ultima_var.set(f"{ultimo['fecha'].strftime('%d/%m/%Y %H:%M')}  ({_hace_cuanto(ultimo['fecha'])})")
            viejo = (datetime.now() - ultimo["fecha"]).days >= 7
            self.lbl_ultima.config(fg=FG_RED if viejo else FG_GREEN)
        else:
            self.ultima_var.set("Todavía no hay ninguna copia")
            self.lbl_ultima.config(fg=FG_RED)
        extra = c_resp.carpeta_extra()
        self.extra_var.set(extra or "No configurada")
        self.lbl_extra.config(fg=FG_DARK if extra else FG_RED)
        avisos = []
        if not extra:
            avisos.append("⚠ Las copias solo están en esta computadora: si el disco falla, se pierden también. "
                          "Elige una USB o una carpeta de la nube.")
        if ultimo and (datetime.now() - ultimo["fecha"]).days >= 7:
            avisos.append("⚠ La última copia tiene 7 días o más. Haz una ahora.")
        self.aviso_var.set("\n".join(avisos))

    def _cambiar_auto(self):
        c_resp.guardar_ajustes(automatico=self.auto_var.get())

    # ── Acciones ──────────────────────────────────────────────────────────────
    def _elegir_extra(self):
        ruta = filedialog.askdirectory(parent=self, title="Elige la carpeta (USB, OneDrive, Google Drive...)")
        if not ruta:
            return
        try:
            c_resp.configurar_carpeta_extra(os.path.normpath(ruta))
        except ErrorRespaldo as e:
            messagebox.showwarning("Carpeta adicional", str(e), parent=self)
            return
        self._refrescar()
        if messagebox.askyesno("Carpeta adicional", "Carpeta guardada.\n\n¿Quieres hacer una copia ahora mismo "
                                                    "para comprobar que funciona?", parent=self):
            self._respaldar_ahora()

    def _quitar_extra(self):
        if c_resp.carpeta_extra() and messagebox.askyesno(
                "Quitar carpeta adicional", "Las copias nuevas solo se guardarán en esta computadora.\n¿Quitarla?",
                parent=self):
            c_resp.configurar_carpeta_extra(None)
            self._refrescar()

    def _respaldar_ahora(self):
        try:
            res = c_resp.hacer_respaldo("manual")
        except ErrorRespaldo as e:
            messagebox.showerror("Respaldo", str(e), parent=self)
            return
        texto = f"Copia creada:\n{res['archivo']}"
        if res["extra"]:
            texto += f"\n\nTambién se guardó en:\n{res['extra']}"
        if res["errores"]:
            messagebox.showwarning("Respaldo", texto + "\n\n" + "\n".join(res["errores"]), parent=self)
        else:
            messagebox.showinfo("Respaldo listo", texto, parent=self)
        self._refrescar()

    def _guardar_en(self):
        ruta = filedialog.asksaveasfilename(
            parent=self, title="Guardar copia de la base de datos", defaultextension=".db",
            initialfile=f"copytec_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.db",
            filetypes=[("Copia de CopyTec", "*.db")])
        if not ruta:
            return
        try:
            c_resp.guardar_copia_en(ruta)
        except ErrorRespaldo as e:
            messagebox.showerror("Guardar copia", str(e), parent=self)
            return
        messagebox.showinfo("Copia guardada", f"Se guardó en:\n{ruta}", parent=self)

    def _restaurar_seleccion(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Restaurar", "Primero selecciona una copia de la lista.", parent=self)
            return
        self._restaurar(self.copias[sel[0]]["ruta"])

    def _restaurar_archivo(self):
        ruta = filedialog.askopenfilename(parent=self, title="Elige la copia (archivo .db)",
                                          filetypes=[("Copia de CopyTec", "*.db"), ("Todos", "*.*")])
        if ruta:
            self._restaurar(os.path.normpath(ruta))

    def _restaurar(self, ruta):
        try:
            fecha = c_resp.validar_archivo(ruta)
        except ErrorRespaldo as e:
            messagebox.showerror("Restaurar", str(e), parent=self)
            return
        mensaje = (f"Vas a REEMPLAZAR toda la información actual (productos, existencias, ventas, usuarios) "
                   f"por la de esta copia:\n\n{os.path.basename(ruta)}\nModificada: "
                   f"{fecha.strftime('%d/%m/%Y %H:%M')}\n\nTodo lo hecho después de esa fecha se perderá. "
                   f"Antes se guardará una copia del estado actual, por si te arrepientes.")
        if not _esperar(self.top, DialogoConfirmarTexto(self.top, mensaje, "RESTAURAR")):
            return
        try:
            c_resp.restaurar(ruta)
        except ErrorRespaldo as e:
            messagebox.showerror("Restaurar", str(e), parent=self)
            return
        messagebox.showinfo("Copia restaurada",
                            "Listo. La información se restauró.\n\nEl programa volverá al inicio de sesión "
                            "(los usuarios y contraseñas son los de la copia).", parent=self.top)
        auth.cerrar_sesion()
        self.ventana.volver_al_login = True
        self.ventana.root.quit()