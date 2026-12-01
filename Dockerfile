# Utilizamos una imagen de Python
FROM python:3.13.5-slim

# Definimos la carpeta de trabajo del contenedor
WORKDIR /app

# Copiamos e instalamos las dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos los archivos necesarios para ejecutar la API
COPY main.py .
COPY aparcamientos.json .
COPY modelo.joblib .

# Indicamos el puerto que utiliza nuestra API
EXPOSE 8000

# Arrancamos la API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]