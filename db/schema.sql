-- =====================================================================
-- CopyTec POS - Esquema de base de datos (SQLite)
-- =====================================================================
PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- Catalogos basicos
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Usuarios (
    id_usuario       INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_real      TEXT NOT NULL,
    user_login       TEXT NOT NULL UNIQUE,
    contrasenia_hash TEXT NOT NULL,                       -- bcrypt
    rol_sistema      TEXT NOT NULL DEFAULT 'CAJERO' CHECK (rol_sistema IN ('ADMIN','CAJERO')),
    activo           INTEGER NOT NULL DEFAULT 1           -- 1 = activo, 0 = desactivado
);

CREATE TABLE IF NOT EXISTS Cajas (
    id_caja INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre  TEXT NOT NULL UNIQUE                          -- ej. 'Caja Principal'
);

CREATE TABLE IF NOT EXISTS Departamentos (
    id_departamento INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Proveedores (
    id_proveedor INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre       TEXT NOT NULL UNIQUE,
    telefono     TEXT
);

-- ---------------------------------------------------------------------
-- Productos e inventario
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Productos (
    id_producto         INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_barras       TEXT NOT NULL UNIQUE,
    descripcion         TEXT NOT NULL,
    id_departamento     INTEGER REFERENCES Departamentos(id_departamento),
    id_proveedor        INTEGER REFERENCES Proveedores(id_proveedor),
    tipo_venta          TEXT NOT NULL DEFAULT 'UNIDAD_PIEZA'
                        CHECK (tipo_venta IN ('UNIDAD_PIEZA','A_GRANEL','PAQUETE_KIT')),
    precio_costo        REAL NOT NULL DEFAULT 0,
    porcentaje_ganancia REAL NOT NULL DEFAULT 20.0,
    precio_venta        REAL NOT NULL DEFAULT 0,
    precio_mayoreo      REAL,
    aplica_iva          INTEGER NOT NULL DEFAULT 1,
    utiliza_inventario  INTEGER NOT NULL DEFAULT 1,
    existencia_actual   REAL NOT NULL DEFAULT 0,
    stock_minimo        REAL NOT NULL DEFAULT 0,
    stock_maximo        REAL NOT NULL DEFAULT 0,
    activo              INTEGER NOT NULL DEFAULT 1        -- "eliminar" = desactivar
);

CREATE TABLE IF NOT EXISTS Kit_Componentes (
    id_kit        INTEGER NOT NULL REFERENCES Productos(id_producto),
    id_componente INTEGER NOT NULL REFERENCES Productos(id_producto),
    cantidad      REAL NOT NULL DEFAULT 1,
    PRIMARY KEY (id_kit, id_componente)
);

-- Kardex / Reporte de movimientos
CREATE TABLE IF NOT EXISTS Movimientos_Inventario (
    id_movimiento  INTEGER PRIMARY KEY AUTOINCREMENT,
    id_producto    INTEGER NOT NULL REFERENCES Productos(id_producto),
    fecha_hora     TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    tipo           TEXT NOT NULL CHECK (tipo IN
                   ('ENTRADA','AJUSTE_ENTRADA','AJUSTE_SALIDA','VENTA','DEVOLUCION','CANCELACION')),
    cantidad       REAL NOT NULL,                         -- siempre positiva; el tipo define el signo
    saldo_despues  REAL NOT NULL,
    motivo         TEXT,
    id_usuario     INTEGER NOT NULL REFERENCES Usuarios(id_usuario),
    folio_ticket   INTEGER
);

-- ---------------------------------------------------------------------
-- Turnos y corte
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Turnos (
    id_turno           INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario         INTEGER NOT NULL REFERENCES Usuarios(id_usuario),
    id_caja            INTEGER NOT NULL REFERENCES Cajas(id_caja),
    fecha_inicio       TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    fecha_fin          TEXT,
    fondo_caja         REAL NOT NULL DEFAULT 0,
    efectivo_declarado REAL,                              -- arqueo a ciegas
    efectivo_esperado  REAL,
    diferencia         REAL,                              -- declarado - esperado
    estado             TEXT NOT NULL DEFAULT 'ABIERTO' CHECK (estado IN ('ABIERTO','CERRADO'))
);

-- ---------------------------------------------------------------------
-- Ventas
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Ticket (
    folio         INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_ticket TEXT,
    fecha_hora    TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    id_usuario    INTEGER NOT NULL REFERENCES Usuarios(id_usuario),
    id_turno      INTEGER NOT NULL REFERENCES Turnos(id_turno),
    subtotal      REAL NOT NULL DEFAULT 0,
    iva           REAL NOT NULL DEFAULT 0,
    total         REAL NOT NULL DEFAULT 0,
    pago_con      REAL NOT NULL DEFAULT 0,
    cambio        REAL NOT NULL DEFAULT 0,
    estado        TEXT NOT NULL DEFAULT 'ACTIVO'
                  CHECK (estado IN ('ACTIVO','PENDIENTE','PAGADO','CANCELADO')),
    notas         TEXT
);

CREATE TABLE IF NOT EXISTS Detalle_Ticket (
    id_detalle        INTEGER PRIMARY KEY AUTOINCREMENT,
    folio             INTEGER NOT NULL REFERENCES Ticket(folio),
    id_producto       INTEGER REFERENCES Productos(id_producto),   -- NULL = articulo comun
    descripcion       TEXT NOT NULL,
    precio_unitario   REAL NOT NULL,
    precio_costo      REAL NOT NULL DEFAULT 0,
    cantidad          REAL NOT NULL,
    importe           REAL NOT NULL,
    aplica_iva        INTEGER NOT NULL DEFAULT 1,
    cantidad_devuelta REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Pagos_Ticket (
    id_pago INTEGER PRIMARY KEY AUTOINCREMENT,
    folio   INTEGER NOT NULL REFERENCES Ticket(folio),
    metodo  TEXT NOT NULL CHECK (metodo IN ('EFECTIVO','TARJETA','TRANSFERENCIA')),
    monto   REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS Devoluciones (
    id_devolucion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_detalle    INTEGER NOT NULL REFERENCES Detalle_Ticket(id_detalle),
    fecha_hora    TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    cantidad      REAL NOT NULL,
    monto         REAL NOT NULL,
    id_usuario    INTEGER NOT NULL REFERENCES Usuarios(id_usuario)
);

-- F7 Entradas / F8 Salidas de efectivo
CREATE TABLE IF NOT EXISTS Movimientos_Efectivo (
    id_mov_efectivo INTEGER PRIMARY KEY AUTOINCREMENT,
    id_turno        INTEGER NOT NULL REFERENCES Turnos(id_turno),
    fecha_hora      TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    tipo            TEXT NOT NULL CHECK (tipo IN ('ENTRADA','SALIDA')),
    monto           REAL NOT NULL,
    concepto        TEXT NOT NULL,
    id_usuario      INTEGER NOT NULL REFERENCES Usuarios(id_usuario)
);

CREATE TABLE IF NOT EXISTS Corte_De_Caja (
    id_corte       INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo           TEXT NOT NULL CHECK (tipo IN ('CAJERO','DIA')),
    fecha          TEXT NOT NULL,
    hora_inicio    TEXT NOT NULL,
    hora_fin       TEXT NOT NULL,
    id_usuario     INTEGER NOT NULL REFERENCES Usuarios(id_usuario),
    id_caja        INTEGER NOT NULL REFERENCES Cajas(id_caja),
    id_turno       INTEGER REFERENCES Turnos(id_turno),
    total_ventas   REAL NOT NULL,
    total_ganancia REAL NOT NULL,
    iva_cobrado    REAL NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_ticket_fecha ON Ticket(fecha_hora);
CREATE INDEX IF NOT EXISTS idx_mov_producto ON Movimientos_Inventario(id_producto, fecha_hora);
CREATE INDEX IF NOT EXISTS idx_detalle_folio ON Detalle_Ticket(folio);

-- ---------------------------------------------------------------------
-- Datos iniciales (los usuarios se crean desde Python para generar el hash bcrypt)
-- ---------------------------------------------------------------------
INSERT OR IGNORE INTO Cajas (nombre) VALUES ('Caja Principal');
INSERT OR IGNORE INTO Departamentos (nombre) VALUES ('Papelería'), ('Electrónica'), ('Copias y servicios');