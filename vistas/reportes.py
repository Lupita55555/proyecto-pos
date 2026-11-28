# vistas/reportes.py - Reportes administrativos: ventas por periodo, más vendidos, por cajero y compras
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date

from controladores import reportes as c_rep

BG_MAIN = "#f0f4f8"
BG_HEADER = "#1a4f8a"
BG_TOTAL = "#e3edf7"
FG_WHITE = "#ffffff"
FG_DARK = "#1a1a1a"
FG_GRAY = "#757575"
BTN_BLUE = "#1565c0"
BTN_GREEN = "#2e7d32"
BTN_GRAY = "#757575"

FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_LABEL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 9, "bold")


class _Pestana:
    """Una pestaña: tabla + línea de resumen + botón de exportar."""
    def __init__(self, nb, titulo, funcion):
        self.funcion = funcion
        self.reporte = None
        self.frame = tk.Frame(nb, bg=BG_MAIN)
        nb.add(self.frame, text=f"  {titulo}  ")
        self.tree = None
        self.cont = tk.Frame(self.frame, bg=BG_MAIN)
        self.cont.pack(fill="both", expand=True, padx=8, pady=(8, 2))
        self.lbl_resumen = tk.Label(self.frame, text="", bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL,
                                    anchor="w", justify="left", wraplength=900)
        self.lbl_resumen.pack(fill="x", padx=10, pady=(0, 2))
        barra = tk.Frame(self.frame, bg=BG_MAIN)
        barra.pack(fill="x", padx=8, pady=(0, 8))
        tk.Button(barra, text="📤 Exportar a Excel (CSV)", bg=BTN_GREEN, fg=FG_WHITE, font=FONT_LABEL,
                  relief="flat", padx=10, cursor="hand2", command=self.exportar).pack(side="left")

    def mostrar(self, desde, hasta):
        self.reporte = self.funcion(desde, hasta)
        for w in self.cont.winfo_children():       # tabla y barra de desplazamiento anteriores
            w.destroy()
        cols = [f"c{i}" for i in range(len(self.reporte["columnas"]))]
        self.tree = ttk.Treeview(self.cont, columns=cols, show="headings", style="Rep.Treeview")
        for col, (titulo, ancho, anc) in zip(cols, self.reporte["columnas"]):
            self.tree.heading(col, text=titulo)
            self.tree.column(col, width=ancho, anchor=anc, minwidth=60)
        sb = ttk.Scrollbar(self.cont, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.tag_configure("total", background=BG_TOTAL, font=FONT_BOLD)
        filas = c_rep.a_texto(self.reporte)
        n_datos = len(self.reporte["filas"])
        for i, fila in enumerate(filas):
            self.tree.insert("", "end", values=fila, tags=("total",) if i >= n_datos else ())
        extra = "" if n_datos else "Sin datos en este periodo.  "
        self.lbl_resumen.config(text=extra + self.reporte["resumen"])

    def exportar(self):
        if not self.reporte or not self.reporte["filas"]:
            messagebox.showinfo("Exportar", "No hay datos que exportar. Genera el reporte primero.",
                                parent=self.frame)
            return
        ruta = filedialog.asksaveasfilename(
            parent=self.frame, title="Guardar reporte", defaultextension=".csv",
            filetypes=[("CSV (Excel)", "*.csv")], initialfile=f"reporte_{date.today():%Y%m%d}.csv")
        if not ruta:
            return
        try:
            c_rep.guardar_csv(ruta, self.reporte)
        except OSError as e:
            messagebox.showerror("Exportar", f"No se pudo guardar el archivo:\n{e}", parent=self.frame)
            return
        messagebox.showinfo("Exportar", f"Reporte guardado en:\n{ruta}", parent=self.frame)


class VistaReportes(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_MAIN)
        header = tk.Frame(self, bg=BG_HEADER, height=36)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="  REPORTES", bg=BG_HEADER, fg=FG_WHITE, font=FONT_TITLE).pack(side="left", pady=4)

        style = ttk.Style()
        style.configure("Rep.Treeview", rowheight=24, font=FONT_LABEL)
        style.configure("Rep.Treeview.Heading", font=FONT_BOLD)

        barra = tk.Frame(self, bg=BG_MAIN)
        barra.pack(fill="x", padx=8, pady=(10, 2))
        tk.Label(barra, text="Del:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.var_desde = tk.StringVar(value=c_rep.inicio_mes_txt())
        e1 = tk.Entry(barra, textvariable=self.var_desde, width=11, font=FONT_LABEL, relief="solid", bd=1)
        e1.pack(side="left", padx=(4, 10), ipady=2)
        tk.Label(barra, text="Al:", bg=BG_MAIN, font=FONT_BOLD).pack(side="left")
        self.var_hasta = tk.StringVar(value=c_rep.hoy_txt())
        e2 = tk.Entry(barra, textvariable=self.var_hasta, width=11, font=FONT_LABEL, relief="solid", bd=1)
        e2.pack(side="left", padx=(4, 10), ipady=2)
        for e in (e1, e2):
            e.bind("<Return>", lambda ev: self.generar())
        tk.Button(barra, text="Generar", bg=BTN_BLUE, fg=FG_WHITE, font=FONT_BOLD, relief="flat", padx=14,
                  cursor="hand2", command=self.generar).pack(side="left")
        tk.Button(barra, text="Hoy", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_LABEL, relief="flat", padx=8,
                  cursor="hand2", command=self._hoy).pack(side="left", padx=(14, 4))
        tk.Button(barra, text="Este mes", bg=BTN_GRAY, fg=FG_WHITE, font=FONT_LABEL, relief="flat", padx=8,
                  cursor="hand2", command=self._mes).pack(side="left")
        tk.Label(barra, text="(día/mes/año)", bg=BG_MAIN, fg=FG_GRAY, font=FONT_LABEL).pack(side="left", padx=10)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.pestanas = [_Pestana(self.nb, titulo, f) for titulo, f in c_rep.REPORTES]
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._al_cambiar_pestana())
        self.generar()

    def _hoy(self):
        self.var_desde.set(c_rep.hoy_txt())
        self.var_hasta.set(c_rep.hoy_txt())
        self.generar()

    def _mes(self):
        self.var_desde.set(c_rep.inicio_mes_txt())
        self.var_hasta.set(c_rep.hoy_txt())
        self.generar()

    def _actual(self):
        return self.pestanas[self.nb.index(self.nb.select())]

    def _al_cambiar_pestana(self):
        # Cada pestaña se calcula cuando se abre, con las fechas que estén escritas.
        try:
            self._actual().mostrar(*self._fechas())
        except c_rep.ErrorReporte:
            pass

    def _fechas(self):
        return self.var_desde.get(), self.var_hasta.get()

    def generar(self):
        try:
            c_rep.periodo(*self._fechas())               # valida antes de dibujar
            self._actual().mostrar(*self._fechas())
        except c_rep.ErrorReporte as e:
            messagebox.showwarning("Reportes", str(e), parent=self)
        except Exception as e:
            messagebox.showerror("Reportes", f"No se pudo generar el reporte:\n{e}", parent=self)
