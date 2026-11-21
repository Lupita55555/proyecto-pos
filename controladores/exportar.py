# controladores/exportar.py - Guardar reportes como CSV (se abre directo en Excel)
import csv


def guardar_csv(ruta, columnas, filas):
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel respeta acentos
        escritor = csv.writer(f)
        escritor.writerow(columnas)
        escritor.writerows(filas)