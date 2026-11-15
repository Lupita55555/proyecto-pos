# crear_usuarios.py - Se corre UNA vez para crear los usuarios iniciales.
# Uso:  python crear_usuarios.py
import getpass
import bcrypt
from db.conexion import inicializar_db, consultar_uno, ejecutar

USUARIOS = [
    # (nombre_real, user_login, rol)
    ("Administrador De La Tienda", "admin", "ADMIN"),
    ("Cajero", "cajero", "CAJERO"),
]


def main():
    inicializar_db()
    for nombre, login, rol in USUARIOS:
        if consultar_uno("SELECT id_usuario FROM Usuarios WHERE user_login = ?", (login,)):
            print(f"- '{login}' ya existe, se omite.")
            continue

        pw = getpass.getpass(f"Contraseña para '{login}' ({nombre}): ")
        if not pw:
            print("  Contraseña vacía, se omite.")
            continue

        hash_ = bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        ejecutar(
            "INSERT INTO Usuarios (nombre_real, user_login, contrasenia_hash, rol_sistema) "
            "VALUES (?, ?, ?, ?)",
            (nombre, login, hash_, rol),
        )
        print(f"  Usuario '{login}' creado.")

    print("Listo.")


if __name__ == "__main__":
    main()