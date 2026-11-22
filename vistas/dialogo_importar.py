# vistas/dialogo_importar.py - Importar productos desde Excel: resumen antes de cargar + plantilla
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from controladores import importar as c_imp

BG_MAIN = "#f5f5f5"
BG_HEADER = "#c8860a"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
FG_GREEN = "#2e7d32"
FG_RED = "#c62828"
FG_ORANGE = "#b8730a"
BTN_GREEN = "#4caf50"
BTN_GRAY = "#9e9e9e"
BTN_BLUE = "#1976d2"

FONT_TITLE = ("Segoe UI", 12, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)

TIPOS_EXCEL = [("Libro de Excel (*.xlsx)", "*.xlsx")]


def _lista(nombres, limite=6):
    if len(nombres) <= limite:
        return ", ".join(nombres)
    return ", ".join(nombres[:limite]) + f" … (+{len(nombres) - limite} más)"


class DialogoResumen(tk.Toplevel):
    """Muestra qué se va a importar y qué filas tienen problemas. Nada se guarda hasta
    pulsar el botón verde."""

    def __init__(self, parent, analisis, id_usuario):
        super().__init__(parent)
        self.analisis = analisis
        self.id_usuario = id_usuario
        self.importado = False
        self.title("Importar desde Excel")
        self.configure(bg=BG_MAIN)
        self.transient(parent)
        self.geometry("760x520")
        self.minsize(640, 420)

        banner = tk.Frame(self, bg=BG_HEADER, height=34)
        banner.pack(fill="x")
        banner.pack_propagate(False)
        tk.Label(banner, text="  IMPORTAR DESDE EXCEL", bg=BG_HEADER, fg=FG_WHITE,
                 font=FONT_TITLE).pack(side="left", pady=6)

        a = analisis
        tk.Label(self, text=f"Archivo: {a['archivo']}   (hoja «{a['hoja']}», {a['total']} filas con datos)",
                 bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL).pack(anchor="w", padx=14, pady=(10, 4))

        cifras = tk.Frame(self, bg=BG_MAIN)
        cifras.pack(fill="x", padx=14)
        for texto, valor, color in (("Listas para importar", a["validas"], FG_GREEN),
                                    ("Con error (no se cargan)", a["errores"], FG_RED),
                                    ("Ya existen (se omiten)", a["omitidas"], FG_ORANGE)):
            caja = tk.Frame(cifras, bg="#ffffff", bd=1, relief="solid", padx=14, pady=6)
            caja.pack(side="left", padx=(0, 8))
            tk.Label(caja, text=str(valor), bg="#ffffff", fg=color, font=("Segoe UI", 16, "bold")).pack()
            tk.Label(caja, text=texto, bg="#ffffff", fg=FG_DARK, font=FONT_SMALL).pack()

        if a["departamentos_nuevos"]:
            tk.Label(self, text="Se crearán departamentos: " + _lista(a["departamentos_nuevos"]),
                     bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, wraplength=720, justify="left"
                     ).pack(anchor="w", padx=14, pady=(8, 0))
        if a["proveedores_nuevos"]:
            tk.Label(self, text="Se crearán proveedores: " + _lista(a["proveedores_nuevos"]),
                     bg=BG_MAIN, fg=FG_DARK, font=FONT_LABEL, wraplength=720, justify="left"
                     ).pack(anchor="w", padx=14, pady=(2, 0))
        for aviso in a["avisos"]:
            tk.Label(self, text="⚠ " + aviso, bg=BG_MAIN, fg=FG_ORANGE, font=FONT_LABEL,
                     wraplength=720, justify="left").pack(anchor="w", padx=14, pady=(4, 0))

        problemas = [f for f in a["filas"] if f["estado"] != c_imp.OK]
        tk.Label(self, text="Filas con problemas:" if problemas else "No hay filas con problemas.",
                 bg=BG_MAIN, fg=FG_DARK, font=FONT_BOLD).pack(anchor="w", padx=14, pady=(10, 2))

        marco = tk.Frame(self, bd=1, relief="solid")
        marco.pack(fill="both", expand=True, padx=14)
        vsb = ttk.Scrollbar(marco, orient="vertical")
        vsb.pack(side="right", fill="y")
        self.tree = ttk.Treeview(marco, columns=("fila", "codigo", "estado", "motivo"), show="headings",
                                 height=7, yscrollcommand=vsb.set, selectmode="browse")
        vsb.config(command=self.tree.yview)
        for col, texto, ancho, anchor in (("fila", "Fila", 50, "center"), ("codigo", "Código", 130, "w"),
                                          ("estado", "Estado", 70, "center"), ("motivo", "Motivo", 440, "w")):
            self.tree.heading(col, text=texto)
            self.tree.column(col, width=ancho, anchor=anchor, stretch=(col == "motivo"))
        self.tree.tag_configure("ERROR", foreground=FG_RED)
        self.tree.tag_configure("OMITIDA", foreground=FG_ORANGE)
        for f in problemas:
            self.tree.insert("", "end", values=(f["fila"], f["codigo"],
                                                "Error" if f["estado"] == c_imp.ERROR else "Omitida",
                                                f["mensaje"]), tags=(f["estado"],))
        self.tree.pack(side="left", fill="both", expand=True)

        tk.Label(self, text="Los números de fila son los del Excel. Corrige las filas con error y "
                            "vuelve a importar el archivo: las que ya se cargaron se omiten solas.",
                 bg=BG_MAIN, fg=FG_GRAY, font=FONT_SMALL, wraplength=720, justify="left"
                 ).pack(anchor="w", padx=14, pady=(4, 0))

        botones = tk.Frame(self, bg=BG_MAIN, pady=10)
        botones.pack(fill="x", padx=14)
        self.btn_importar = tk.Button(
            botones, text=f"Importar {a['validas']} producto(s)", bg=BTN_GREEN, fg=FG_WHITE,
            font=FONT_BOLD, relief="flat", padx=16, pady=6, cursor="hand2", command=self._importar,
            state="normal" if a["validas"] else "disabled")
        self.btn_importar.pack(side="left", padx=(0, 8))
        if problemas:
            tk.Button(botones, text="Guardar lista de problemas (CSV)", bg=BTN_BLUE, fg=FG_WHITE,
                      font=FONT_SMALL, relief="flat", padx=10, pady=6, cursor="hand2",
                      command=self._guardar_problemas).pack(side="left", padx=(0, 8))
        tk.Button(botones, text="Cancelar", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_SMALL, relief="flat",
                  padx=14, pady=6, cursor="hand2", command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - self.winfo_width()) // 2, 0)
        y = parent.winfo_rooty() + max((parent.winfo_height() - self.winfo_height()) // 4, 0)
        self.geometry(f"+{x}+{y}")
        self.grab_set()

    def _guardar_problemas(self):
        ruta = filedialog.asksaveasfilename(parent=self, title="Guardar lista de problemas",
                                            defaultextension=".csv", initialfile="problemas_importacion.csv",
                                            filetypes=[("CSV (se abre en Excel)", "*.csv")])
        if not ruta:
            return
        try:
            c_imp.guardar_problemas_csv(ruta, self.analisis)
        except OSError as e:
            messagebox.showerror("No se pudo guardar", f"{e}\n\nSi el archivo está abierto en Excel, "
                                                       "ciérralo e inténtalo de nuevo.", parent=self)
            return
        messagebox.showinfo("Listo", "Lista guardada.", parent=self)

    def _importar(self):
        self.btn_importar.config(state="disabled")
        self.update_idletasks()
        try:
            res = c_imp.importar(self.analisis, self.id_usuario)
        except c_imp.ErrorImportacion as e:
            messagebox.showerror("No se pudo importar", str(e), parent=self)
            self.btn_importar.config(state="normal")
            return
        partes = [f"Productos importados: {res['importados']}",
                  f"Con existencia inicial en el Kardex: {res['con_existencia']}"]
        if res["departamentos_creados"]:
            partes.append(f"Departamentos creados: {res['departamentos_creados']}")
        if res["proveedores_creados"]:
            partes.append(f"Proveedores creados: {res['proveedores_creados']}")
        if res["omitidos"]:
            partes.append(f"Omitidos (ya existían): {res['omitidos']}")
        messagebox.showinfo("Importación terminada", "\n".join(partes), parent=self)
        self.importado = True
        self.destroy()


def importar_excel(parent, id_usuario):
    """Pide el archivo, lo analiza y muestra el resumen. Devuelve True si se importó algo."""
    ruta = filedialog.askopenfilename(parent=parent, title="Elige el Excel con tus productos",
                                      filetypes=TIPOS_EXCEL)
    if not ruta:
        return False
    parent.config(cursor="watch")
    parent.update_idletasks()
    try:
        analisis = c_imp.analizar(ruta)
    except c_imp.ErrorImportacion as e:
        messagebox.showwarning("No se pudo leer el archivo", str(e), parent=parent)
        return False
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo leer el archivo:\n{e}", parent=parent)
        return False
    finally:
        parent.config(cursor="")
    if analisis["total"] == 0:
        messagebox.showinfo("Archivo vacío", "No encontré productos en el archivo.\n"
                                             "Llena la plantilla desde la fila 2.", parent=parent)
        return False
    dlg = DialogoResumen(parent, analisis, id_usuario)
    parent.wait_window(dlg)
    return dlg.importado


def descargar_plantilla(parent):
    """Guarda una copia de la plantilla de Excel donde el usuario elija."""
    destino = filedialog.asksaveasfilename(parent=parent, title="Guardar plantilla de productos",
                                           defaultextension=".xlsx",
                                           initialfile="plantilla_inventario_copytec.xlsx",
                                           filetypes=TIPOS_EXCEL)
    if not destino:
        return
    try:
        c_imp.copiar_plantilla(destino)
    except c_imp.ErrorImportacion as e:
        messagebox.showwarning("Plantilla", str(e), parent=parent)
        return
    except OSError as e:
        messagebox.showerror("No se pudo guardar", f"{e}\n\nSi el archivo está abierto en Excel, "
                                                   "ciérralo e inténtalo de nuevo.", parent=parent)
        return
    messagebox.showinfo("Plantilla guardada", "Llénala (un producto por fila, desde la fila 2) y luego "
                                              "usa «Importar Excel».", parent=parent)
