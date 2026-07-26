#1.Traemos un nido con Python oficial preinstalado sobre un Linux ligero
FROM python:3.11-slim

#2.Definimos la carpeta de trabajo dentro del contenedor
WORKDIR /app

#3.Copiamos la lista de librerías hacia adentro del contenedor
COPY requirements.txt .

#4.Corremos la terminal interna para instalar las librerías
RUN pip install --no-cache-dir -r requirements.txt

#5.Copiamos nuestro código de la API (main.py) adentro
COPY main.py .

#6.Le avisamos a Docker que esta mini-máquina escuchará en el puerto 8000
EXPOSE 8000

#7.El comando final que se ejecutará al encender el contenedor
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
