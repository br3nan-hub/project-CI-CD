import os
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from psycopg2 import pool, OperationalError
from prometheus_fastapi_instrumentator import Instrumentator

#Crear la aplicación de FastAPI
app = FastAPI()

#Inicializar el instrumentador para que exponga el endpoint /metrics
Instrumentator().instrument(app).expose(app)

#Esquema de validación con Pydantic
class LogEsquema(BaseModel):
    componente: str
    descripcion: str
    nivel: int = 1

#Datos de conexión a PostgreSQL desde el entorno
DB_HOST = os.getenv("POSTGRES_HOST", "base-datos")
DB_NAME = os.getenv("POSTGRES_DB", "laboratorio_db")
DB_USER = os.getenv("POSTGRES_USER", "axel_admin")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "olaqhace") # <-- Cambia esto por tu contraseña de Postgres

postgreSQL_pool = None

#Función para crear el Pool de conexiones con Reintentos
def inicializar_pool():
    global postgreSQL_pool
    reintentos = 5
    espera = 2 
    
    for intento in range(reintentos):
        try:
            postgreSQL_pool = pool.SimpleConnectionPool(
                1, 10,  # Mínimo 1, máximo 10 tuberías abiertas
                user=DB_USER,
                password=DB_PASS,
                host=DB_HOST,
                port="5432",
                database=DB_NAME
            )
            print("Pool de conexiones con PostgreSQL iniciado con éxito.")
            return
        except OperationalError:
            print(f"Postgres no responde. Intento {intento + 1}/{reintentos}. Esperando {espera}s...")
            time.sleep(espera)
            
    print("No se pudo conectar a la base de datos tras varios reintentos.")

#Inicializar el pool al arrancar el servidor
inicializar_pool()

#Funciones auxiliares para pedir y devolver conexiones al Pool
def obtener_db():
    if not postgreSQL_pool:
        raise HTTPException(status_code=500, detail="Base de datos no disponible")
    return postgreSQL_pool.getconn()

def liberar_db(conexion):
    if postgreSQL_pool and conexion:
        postgreSQL_pool.putconn(conexion)

#Endpoint para LEER logs (GET)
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

#Endpoint para CREAR logs (POST)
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