import os
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from psycopg2 import pool, OperationalError
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()

Instrumentator().instrument(app).expose(app)

class LogEsquema(BaseModel):
    componente: str
    descripcion: str
    nivel: int = 1

DB_HOST = os.getenv("POSTGRES_HOST")
DB_NAME = os.getenv("POSTGRES_DB")
DB_USER = os.getenv("POSTGRES_USER")
DB_PASS = os.getenv("POSTGRES_PASSWORD")

postgreSQL_pool = None

def inicializar_tabla():
    conn = postgreSQL_pool.getconn()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bitacora_servidor (
                    id SERIAL PRIMARY KEY,
                    componente VARCHAR(100) NOT NULL,
                    descripcion TEXT NOT NULL,
                    severidad INTEGER DEFAULT 1,
                    nivel INT
                );
            """)
        conn.commit()
        print("Tabla bitacora_servidor verificada/creada con éxito.")
    finally:
        postgreSQL_pool.putconn(conn)

def inicializar_pool():
    global postgreSQL_pool
    reintentos = 5
    espera = 2
    if os.getenv("TESTING") != "1":
        for intento in range(reintentos):
            try:
                postgreSQL_pool = pool.SimpleConnectionPool(
                    1, 10,
                    user=DB_USER,
                    password=DB_PASS,
                    host=DB_HOST,
                    port="5432",
                    database=DB_NAME
                )
                print("Pool de conexiones con PostgreSQL iniciado con éxito.")
                inicializar_tabla()
                return
            except OperationalError:
                print(f"Postgres no responde. Intento {intento + 1}/{reintentos}. Esperando {espera}s...")
                time.sleep(espera)

        print("No se pudo conectar a la base de datos tras varios reintentos.")

inicializar_pool()

def obtener_db():
    if not postgreSQL_pool:
        raise HTTPException(status_code=500, detail="Base de datos no disponible")
    return postgreSQL_pool.getconn()

def liberar_db(conexion):
    if postgreSQL_pool and conexion:
        postgreSQL_pool.putconn(conexion)

@app.get("/logs")
def ver_logs():
    db = obtener_db()
    try:
        cursor = db.cursor()
        cursor.execute("SELECT id, componente, descripcion, severidad FROM bitacora_servidor;")
        logs = cursor.fetchall()
        return [{"id": l[0], "componente": l[1], "descripcion": l[2], "severidad": l[3]} for l in logs]
    finally:
        liberar_db(db)

@app.post("/logs")
def crear_log(log: LogEsquema):
    db = obtener_db()
    try:
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO bitacora_servidor (componente, descripcion) VALUES (%s, %s);",
            (log.componente, log.descripcion)
        )
        db.commit()
        return {"mensaje": "Log registrado exitosamente"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error al guardar log: {str(e)}")
    finally:
        liberar_db(db)
