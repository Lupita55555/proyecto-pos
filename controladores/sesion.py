# controladores/sesion.py - Quién está usando el sistema y en qué turno.
# Todo el programa importa `sesion` para saber "Le atiende: ..." y a quién
# se le asigna cada ticket, movimiento de inventario, etc. (RNF-03).


class _Sesion:
    def __init__(self):
        self.limpiar()

    def iniciar(self, usuario, turno, caja, turno_nuevo):
        self.usuario = usuario          # dict: id_usuario, nombre_real, user_login, rol_sistema
        self.turno = turno              # dict de la tabla Turnos
        self.caja = caja                # dict de la tabla Cajas
        self.turno_nuevo = turno_nuevo  # True si se abrió un turno en este acceso

    def limpiar(self):
        self.usuario = None
        self.turno = None
        self.caja = None
        self.turno_nuevo = False

    @property
    def activa(self):
        return self.usuario is not None

    @property
    def es_admin(self):
        return self.activa and self.usuario["rol_sistema"] == "ADMIN"


sesion = _Sesion()