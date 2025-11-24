# app/database_manager.py
import sqlite3
import datetime
import pandas as pd
from contextlib import contextmanager
import os
import hashlib  # ¡Importante para la seguridad!

class DatabaseManager:
    """Maneja toda la comunicación con la base de datos SQLite."""

    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()

    @contextmanager
    def crear_conexion(self):
        """Context manager para manejar la conexión a la base de datos de forma segura."""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path, timeout=10)
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()

    def init_db(self):
        """Crea las tablas necesarias si no existen."""
        try:
            with self.crear_conexion() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               CREATE TABLE IF NOT EXISTS caja_principal
                               (id INTEGER PRIMARY KEY, fecha TEXT, concepto TEXT,
                                monto REAL, fuente TEXT NOT NULL DEFAULT 'Banco')
                               """)
                cursor.execute("""
                               CREATE TABLE IF NOT EXISTS viaticos
                               (id INTEGER PRIMARY KEY, fecha_creacion TEXT, nombre_viatico TEXT UNIQUE,
                                persona_asignada TEXT, presupuesto_asignado REAL, fecha_salida TEXT,
                                fecha_regreso TEXT, estado TEXT NOT NULL DEFAULT 'ABIERTO',
                                fuente_presupuesto TEXT NOT NULL DEFAULT 'Banco')
                               """)
                cursor.execute("""
                               CREATE TABLE IF NOT EXISTS gastos_viaticos
                               (id INTEGER PRIMARY KEY, id_viatico INTEGER, fecha TEXT, concepto TEXT,
                                monto REAL, metodo_pago TEXT, facturado TEXT, ruta_factura TEXT,
                                FOREIGN KEY(id_viatico) REFERENCES viaticos (id) ON DELETE CASCADE)
                               """)
                cursor.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT)")
                cursor.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('admin_name', 'Administrador')")

                # --- NUEVA TABLA DE USUARIOS ---
                cursor.execute("""
                               CREATE TABLE IF NOT EXISTS usuarios
                               (id INTEGER PRIMARY KEY,
                                usuario TEXT UNIQUE NOT NULL,
                                hash_password TEXT NOT NULL,
                                rol TEXT NOT NULL DEFAULT 'user')
                               """)
        except Exception as e:
            raise Exception(f"No se pudo inicializar la base de datos: {e}")

    # --- NUEVAS FUNCIONES DE USUARIO ---
    def _hash_password(self, password):
        """Genera un hash SHA-256 de la contraseña."""
        return hashlib.sha256(password.encode('utf-8')).hexdigest()

    def registrar_usuarios_iniciales(self):
        """Añade usuarios admin y user por defecto SÓLO si no existen."""
        try:
            with self.crear_conexion() as conn:
                cursor = conn.cursor()

                # Intentar insertar admin
                try:
                    hash_admin = self._hash_password("admin123")
                    cursor.execute("INSERT OR IGNORE INTO usuarios (usuario, hash_password, rol) VALUES (?, ?, ?)",
                                   ("admin", hash_admin, "admin"))
                except sqlite3.IntegrityError:
                    pass # El usuario admin ya existe

                # Intentar insertar user
                try:
                    hash_user = self._hash_password("user123")
                    cursor.execute("INSERT OR IGNORE INTO usuarios (usuario, hash_password, rol) VALUES (?, ?, ?)",
                                   ("user", hash_user, "user"))
                except sqlite3.IntegrityError:
                    pass # El usuario user ya existe

        except Exception as e:
            print(f"Error al registrar usuarios iniciales: {e}")

    def verificar_login(self, usuario, password):
        """Verifica el login contra la base de datos. Devuelve el rol si es exitoso, None si falla."""
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            hash_ingresado = self._hash_password(password)

            cursor.execute("SELECT rol, hash_password FROM usuarios WHERE usuario = ?", (usuario,))
            result = cursor.fetchone()

            if result:
                rol_db, hash_db = result
                if hash_db == hash_ingresado:
                    return rol_db # Éxito: devuelve 'admin' o 'user'

            return None # Falla: usuario no existe o contraseña incorrecta

    # --- MÉTODOS CRUD Y CONSULTAS ---
    # ... (El resto del archivo es idéntico, no lo pego por brevedad) ...
    # (Pega el resto de tu database_manager.py aquí,
    # desde 'get_config' hasta el final)

    # Configuración
    def get_config(self):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM config WHERE key = 'admin_name'")
            result = cursor.fetchone()
            return result[0] if result else "Administrador"

    def save_config(self, new_name):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE config SET value = ? WHERE key = 'admin_name'", (new_name,))

    # Fondos e Ingresos
    def registrar_ingreso(self, fecha, concepto, monto, fuente):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO caja_principal (fecha, concepto, monto, fuente) VALUES (?, ?, ?, ?)",
                           (fecha, concepto, monto, fuente))

    def get_ingreso_for_edit(self, ingreso_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT concepto, monto, fuente FROM caja_principal WHERE id = ?", (ingreso_id,))
            return cursor.fetchone()

    def update_ingreso(self, ingreso_id, concepto, monto, fuente):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE caja_principal SET concepto = ?, monto = ?, fuente = ? WHERE id = ?",
                           (concepto, monto, fuente, ingreso_id))

    def delete_ingreso(self, ingreso_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM caja_principal WHERE id = ?", (ingreso_id,))

    # Dashboard y Viáticos
    def get_dashboard_data(self):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT fuente, SUM(monto) FROM caja_principal GROUP BY fuente")
            ingresos_por_fuente = dict(cursor.fetchall())
            cursor.execute(
                "SELECT fuente_presupuesto, SUM(presupuesto_asignado) FROM viaticos GROUP BY fuente_presupuesto")
            egresos_por_fuente = dict(cursor.fetchall())
            cursor.execute("SELECT SUM(presupuesto_asignado) FROM viaticos WHERE estado = 'ABIERTO'")
            total_asignado_abierto = cursor.fetchone()[0] or 0.0
            cursor.execute("SELECT COUNT(id) FROM viaticos WHERE estado = 'ABIERTO'")
            count_viaticos_abiertos = cursor.fetchone()[0] or 0
            cursor.execute(
                "SELECT fecha_salida, fecha_regreso, nombre_viatico, persona_asignada, presupuesto_asignado FROM viaticos WHERE estado = 'ABIERTO' ORDER BY fecha_salida ASC")
            rows_agenda = cursor.fetchall()

        ingresos_banco = ingresos_por_fuente.get('Banco', 0.0)
        ingresos_efectivo = ingresos_por_fuente.get('Efectivo', 0.0)
        egresos_banco = egresos_por_fuente.get('Banco', 0.0)
        egresos_efectivo = egresos_por_fuente.get('Efectivo', 0.0)

        return {
            "saldo_neto_banco": ingresos_banco - egresos_banco,
            "saldo_neto_efectivo": ingresos_efectivo - egresos_efectivo,
            "total_asignado_abierto": total_asignado_abierto,
            "count_viaticos_abiertos": count_viaticos_abiertos,
            "rows_agenda": rows_agenda
        }

    def crear_viatico(self, fecha_creacion, nombre, persona, presupuesto, salida, regreso, fuente):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO viaticos (fecha_creacion, nombre_viatico, persona_asignada, presupuesto_asignado, fecha_salida, fecha_regreso, estado, fuente_presupuesto) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (fecha_creacion, nombre, persona, presupuesto, salida, regreso, "ABIERTO", fuente))

    def get_viatico_for_edit(self, viatico_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT nombre_viatico, persona_asignada, presupuesto_asignado, fecha_salida, fecha_regreso, fuente_presupuesto FROM viaticos WHERE id = ?",
                (viatico_id,))
            return cursor.fetchone()

    def update_viatico(self, viatico_id, nombre, persona, presupuesto, salida, regreso, fuente):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE viaticos SET nombre_viatico = ?, persona_asignada = ?, presupuesto_asignado = ?, fecha_salida = ?, fecha_regreso = ?, fuente_presupuesto = ? WHERE id = ?",
                (nombre, persona, presupuesto, salida, regreso, fuente, viatico_id))

    def delete_viatico(self, viatico_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM viaticos WHERE id = ?", (viatico_id,))

    def get_reembolso_data(self, viatico_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT presupuesto_asignado, fuente_presupuesto FROM viaticos WHERE id = ?", (viatico_id,))
            viatico_info = cursor.fetchone()
            if not viatico_info: return None
            cursor.execute("SELECT SUM(monto) FROM gastos_viaticos WHERE id_viatico = ?", (viatico_id,))
            gastado = cursor.fetchone()[0] or 0.0
            return {"presupuesto": viatico_info[0], "fuente": viatico_info[1], "gastado": gastado}

    def procesar_reembolso(self, viatico_id, concepto, monto_reembolsado, fuente_reembolso, fecha):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE viaticos SET estado = 'CERRADO' WHERE id = ?", (viatico_id,))
            cursor.execute("INSERT INTO caja_principal (fecha, concepto, monto, fuente) VALUES (?, ?, ?, ?)",
                           (fecha, concepto, monto_reembolsado, fuente_reembolso))

    # Gastos
    def registrar_gasto(self, id_viatico, fecha, concepto, monto, metodo_pago, facturado, ruta_factura_db):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO gastos_viaticos (id_viatico, fecha, concepto, monto, metodo_pago, facturado, ruta_factura) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (id_viatico, fecha, concepto, monto, metodo_pago, facturado, ruta_factura_db))

    def get_gasto_for_edit(self, gasto_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT concepto, monto, metodo_pago, facturado, ruta_factura FROM gastos_viaticos WHERE id = ?",
                (gasto_id,))
            return cursor.fetchone()

    def update_gasto(self, gasto_id, concepto, monto, metodo, facturado, ruta_factura):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE gastos_viaticos SET concepto = ?, monto = ?, metodo_pago = ?, facturado = ?, ruta_factura = ? WHERE id = ?",
                (concepto, monto, metodo, facturado, ruta_factura, gasto_id))

    def delete_gasto(self, gasto_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ruta_factura FROM gastos_viaticos WHERE id = ?", (gasto_id,))
            ruta_factura_row = cursor.fetchone()
            cursor.execute("DELETE FROM gastos_viaticos WHERE id = ?", (gasto_id,))
            return ruta_factura_row[0] if ruta_factura_row else None

    # Consultas de UI y Reportes
    def get_viaticos_dropdown_data(self, mostrar_cerrados=True):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            query_visualizar = "SELECT id, nombre_viatico FROM viaticos "
            if not mostrar_cerrados: query_visualizar += "WHERE estado = 'ABIERTO' "
            query_visualizar += "ORDER BY fecha_creacion DESC"
            cursor.execute(query_visualizar)
            viaticos_visualizar = cursor.fetchall()
            cursor.execute(
                "SELECT id, nombre_viatico FROM viaticos WHERE estado = 'ABIERTO' ORDER BY fecha_creacion DESC")
            viaticos_abiertos_solo = cursor.fetchall()
            cursor.execute("SELECT id, nombre_viatico FROM viaticos ORDER BY fecha_creacion DESC")
            viaticos_todos = cursor.fetchall()
            return {"visualizar": viaticos_visualizar, "abiertos_solo": viaticos_abiertos_solo, "todos": viaticos_todos}

    def get_admin_tablas_data(self):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, fecha, concepto, monto, fuente FROM caja_principal ORDER BY fecha DESC")
            rows_ingresos = cursor.fetchall()
            cursor.execute(
                "SELECT id, nombre_viatico, persona_asignada, presupuesto_asignado, fuente_presupuesto, estado FROM viaticos ORDER BY fecha_creacion DESC")
            rows_viaticos = cursor.fetchall()
            return {"ingresos": rows_ingresos, "viaticos": rows_viaticos}

    def get_gastos_data(self, id_viatico, filtro_concepto, filtro_fecha_inicio, filtro_fecha_fin):
        query = "SELECT id, fecha, concepto, monto, metodo_pago, facturado, ruta_factura FROM gastos_viaticos WHERE id_viatico = ?"
        params = [id_viatico]
        if filtro_concepto: query += " AND concepto LIKE ?"; params.append(f"%{filtro_concepto}%")
        try:
            if filtro_fecha_inicio: query += " AND date(fecha) >= ?"; params.append(filtro_fecha_inicio)
            if filtro_fecha_fin: query += " AND date(fecha) <= ?"; params.append(filtro_fecha_fin)
        except Exception:
            pass
        query += " ORDER BY fecha ASC"

        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT nombre_viatico, persona_asignada, presupuesto_asignado, estado FROM viaticos WHERE id = ?",
                (id_viatico,))
            info_viatico = cursor.fetchone()
            if not info_viatico: return None, None
            cursor.execute(query, tuple(params))
            rows_gastos = cursor.fetchall()
            return info_viatico, rows_gastos

    def get_factura_path(self, gasto_id):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ruta_factura FROM gastos_viaticos WHERE id = ?", (gasto_id,))
            return cursor.fetchone()

    def get_grafica_data(self, tipo_grafica):
        with self.crear_conexion() as conn:
            if tipo_grafica == "Gasto Total por Viático":
                return pd.read_sql_query(
                    "SELECT v.nombre_viatico, g.monto FROM gastos_viaticos g JOIN viaticos v ON g.id_viatico = v.id",
                    conn)
            elif tipo_grafica == "Gasto Total por Persona":
                return pd.read_sql_query(
                    "SELECT v.persona_asignada, g.monto FROM gastos_viaticos g JOIN viaticos v ON g.id_viatico = v.id",
                    conn)
            elif tipo_grafica == "Gasto por Método de Pago":
                return pd.read_sql_query("SELECT metodo_pago, monto FROM gastos_viaticos", conn)
            elif tipo_grafica == "Gasto Total por Mes":
                return pd.read_sql_query("SELECT fecha, monto FROM gastos_viaticos", conn)
            return pd.DataFrame()

    def get_excel_export_data(self):
        with self.crear_conexion() as conn:
            df_ingresos = pd.read_sql_query("SELECT id, fecha, concepto, monto, fuente FROM caja_principal", conn)
            df_viaticos = pd.read_sql_query(
                "SELECT id, fecha_creacion, nombre_viatico, persona_asignada, presupuesto_asignado, fuente_presupuesto, fecha_salida, fecha_regreso, estado FROM viaticos",
                conn)
            df_gastos = pd.read_sql_query(
                "SELECT g.id, v.nombre_viatico, g.fecha, g.concepto, g.monto, g.metodo_pago, g.facturado FROM gastos_viaticos g JOIN viaticos v ON g.id_viatico = v.id",
                conn)
            return df_ingresos, df_viaticos, df_gastos

    def get_comprobante_pdf_data(self, id_viatico):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT nombre_viatico, persona_asignada, presupuesto_asignado FROM viaticos WHERE id = ?",
                (id_viatico,))
            info_viatico = cursor.fetchone()
            if not info_viatico: return None, None
            cursor.execute(
                "SELECT fecha, concepto, monto, ruta_factura FROM gastos_viaticos WHERE id_viatico = ? ORDER BY fecha ASC",
                (id_viatico,))
            rows_gastos = cursor.fetchall()
            return info_viatico, rows_gastos

    def get_admin_pdf_data(self):
        with self.crear_conexion() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT fecha, concepto, monto FROM caja_principal ORDER BY fecha ASC")
            rows_ingresos = cursor.fetchall()
            cursor.execute(
                "SELECT fecha_creacion, nombre_viatico, persona_asignada, presupuesto_asignado FROM viaticos ORDER BY fecha_creacion ASC")
            rows_viaticos = cursor.fetchall()

            total_ingresos = sum(row[2] for row in rows_ingresos)
            total_asignado = sum(row[3] for row in rows_viaticos)
            saldo_final_admin = total_ingresos - total_asignado

            saldos = {
                "total_ingresos": total_ingresos,
                "total_asignado": total_asignado,
                "saldo_final": saldo_final_admin
            }
            return rows_ingresos, rows_viaticos, saldos