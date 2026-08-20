def crear_tablas(cursor):
    """Crea la estructura de tablas e índices en la base de datos si no existen."""
    cursor.execute(
        """ CREATE TABLE IF NOT EXISTS instancias(
            id_instancia INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo_problema TEXT,
            nombre TEXT,
            optimo REAL,
            param TEXT
        )"""
    )

    cursor.execute(
        """ CREATE TABLE IF NOT EXISTS experimentos(
            id_experimento INTEGER PRIMARY KEY AUTOINCREMENT,
            experimento TEXT,
            MH TEXT,
            binarizacion TEXT,
            paramMH TEXT,
            ML TEXT,
            paramML TEXT,
            ML_FS TEXT,
            paramML_FS TEXT,
            estado TEXT,
            fk_id_instancia INTEGER,
            batch_id TEXT,
            ts_inicio TEXT,
            ts_fin TEXT,
            FOREIGN KEY (fk_id_instancia) REFERENCES instancias (id_instancia)
        )"""
    )

    cursor.execute(
        """ CREATE TABLE IF NOT EXISTS resultados(
            id_resultado INTEGER PRIMARY KEY AUTOINCREMENT,
            fitness REAL,
            tiempoEjecucion REAL,
            solucion TEXT,
            fk_id_experimento INTEGER,
            FOREIGN KEY (fk_id_experimento) REFERENCES experimentos (id_experimento)
        )"""
    )

    cursor.execute(
        """ CREATE TABLE IF NOT EXISTS iteraciones(
            id_archivo INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT,
            archivo BLOB,
            fk_id_experimento INTEGER,
            FOREIGN KEY (fk_id_experimento) REFERENCES experimentos (id_experimento)
        )"""
    )

    # Crear índices para optimizar consultas frecuentes
    cursor.execute(
        """CREATE INDEX IF NOT EXISTS idx_estado ON experimentos(estado)"""
    )
    cursor.execute(
        """CREATE INDEX IF NOT EXISTS idx_instancia_nombre ON instancias(nombre)"""
    )
    cursor.execute(
        """CREATE INDEX IF NOT EXISTS idx_iteraciones_fk ON iteraciones(fk_id_experimento)"""
    )
    cursor.execute(
        """CREATE INDEX IF NOT EXISTS idx_resultados_fk ON resultados(fk_id_experimento)"""
    )
    # fk_id_instancia no tenía índice pese a ser el JOIN de obtenerArchivos()/
    # obtenerBinarizaciones() (usados por Scripts/analisis.py) — con muchos
    # experimentos, ese JOIN escaneaba 'experimentos' entero por cada consulta.
    cursor.execute(
        """CREATE INDEX IF NOT EXISTS idx_experimentos_instancia ON experimentos(fk_id_instancia)"""
    )
