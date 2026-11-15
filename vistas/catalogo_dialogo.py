# vistas/catalogo_dialogo.py - Ventana para administrar Departamentos o Proveedores
import tkinter as tk
from tkinter import ttk, messagebox

from controladores import catalogos as c_cat

BG_MAIN = "#f0f0f0"
FG_DARK = "#1a1a1a"
BTN_GRAY = "#d0d0d0"

FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")


class DialogoCatalogo(tk.Toplevel):
    def __init__(self, master, tipo, titulo):
        super().__init__(master)
        self.tipo = tipo
        self.title(titulo)
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(master)

        tk.Label(self, text=titulo, bg=BG_MAIN, fg=FG_DARK, font=("Segoe UI", 11, "bold")
                 ).pack(anchor="w", padx=12, pady=(10, 4))

        marco = tk.Frame(self, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=12)
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("nombre",), show="headings", height=10,
                                 yscrollcommand=vsb.set, selectmode="browse")
        vsb.config(command=self.tree.yview)
        self.tree.heading("nombre", text="Nombre")
        self.tree.column("nombre", width=320, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)

        fila = tk.Frame(self, bg=BG_MAIN)
        fila.pack(fill="x", padx=12, pady=(8, 0))
        self.nombre_var = tk.StringVar()
        self.entry = tk.Entry(fila, textvariable=self.nombre_var, font=FONT_LABEL,
                              relief="solid", bd=1)
        self.entry.pack(fill="x", ipady=4)

        botones = tk.Frame(self, bg=BG_MAIN)
        botones.pack(fill="x", padx=12, pady=10)
        for texto, cmd in (("Agregar", self._agregar), ("Renombrar", self._renombrar),
                           ("Eliminar", self._eliminar)):
            tk.Button(botones, text=texto, bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                      relief="flat", bd=1, padx=12, pady=4, cursor="hand2",
                      command=cmd).pack(side="left", padx=(0, 6))
        tk.Button(botones, text="Cerrar", bg=BTN_GRAY, fg=FG_DARK, font=FONT_LABEL,
                  relief="flat", bd=1, padx=12, pady=4, cursor="hand2",
                  command=self.destroy).pack(side="right")

        self.bind("<Return>", lambda e: self._agregar())
        self.bind("<Escape>", lambda e: self.destroy())
        self._refrescar()

        self.update_idletasks()
        ancho, alto = 380, self.winfo_reqheight()
        x = master.winfo_rootx() + (master.winfo_width() - ancho) // 2
        y = master.winfo_rooty() + (master.winfo_height() - alto) // 2
        self.geometry(f"{ancho}x{alto}+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.entry.focus_set()

    def _refrescar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for fila in c_cat.listar(self.tipo):
            self.tree.insert("", "end", iid=str(fila["id"]), values=(fila["nombre"],))

    def _al_seleccionar(self, _evento=None):
        sel = self.tree.selection()
        if sel:
            self.nombre_var.set(self.tree.item(sel[0], "values")[0])

    def _id_seleccionado(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Selecciona", "Primero selecciona un elemento de la lista.", parent=self)
            return None
        return int(sel[0])

    def _agregar(self):
        try:
            c_cat.agregar(self.tipo, self.nombre_var.get())
        except c_cat.ErrorCatalogo as e:
            messagebox.showwarning("Revisa el nombre", str(e), parent=self)
            return
        self.nombre_var.set("")
        self._refrescar()

    def _renombrar(self):
        id_ = self._id_seleccionado()
        if id_ is None:
            return
        try:
            c_cat.renombrar(self.tipo, id_, self.nombre_var.get())
        except c_cat.ErrorCatalogo as e:
            messagebox.showwarning("Revisa el nombre", str(e), parent=self)
            return
        self._refrescar()

    def _eliminar(self):
        id_ = self._id_seleccionado()
        if id_ is None:
            return
        if not messagebox.askyesno("Eliminar", "¿Eliminar el elemento seleccionado?", parent=self):
            return
        try:
            c_cat.eliminar(self.tipo, id_)
        except c_cat.ErrorCatalogo as e:
            messagebox.showwarning("No se puede eliminar", str(e), parent=self)
            return
        self.nombre_var.set("")
        self._refrescar()