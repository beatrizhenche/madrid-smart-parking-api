import json
import logging
import os
import secrets
from enum import Enum
from typing import Annotated, Literal

import joblib
import pandas as pd
import requests
from fastapi import Depends, FastAPI, HTTPException, Query, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

# Configuramos el registro de errores de nuestra API
logger = logging.getLogger("uvicorn.error")

# Indicamos la URL de la API externa de EMT
URL_EMT = "https://datos.emtmadrid.es/api/action/datastore_search"

# Obtenemos la clave de la variable de entorno para proteger el endpoint de creación de aparcamientos
API_KEY = os.getenv("API_KEY")

# Definimos la cabecera donde el usuario enviará la clave
cabecera = APIKeyHeader(name="X-API-Key", auto_error=False)


# Definimos la estructura de los datos de un aparcamiento
class Aparcamiento(BaseModel):
    id: int
    nombre: str
    direccion: str
    plazas: int


# Definimos los datos necesarios para crear un aparcamiento
class NuevoAparcamiento(BaseModel):
    nombre: str = Field(min_length=1)
    direccion: str = Field(min_length=1)
    plazas: int = Field(gt=0)


# Definimos los datos necesarios para realizar una predicción
class DatosPrediccion(BaseModel):
    id: int
    dia_semana: int = Field(ge=0, le=6)
    hora: int = Field(ge=0, le=23)


# Definimos la estructura de la respuesta de la predicción
class RespuestaPrediccion(BaseModel):
    id: int
    plazas_libres_estimadas: int


# Definimos los datos necesarios para realizar una predicción por nombre
class DatosPrediccionNombre(BaseModel):
    nombre: str = Field(min_length=1)
    dia_semana: int = Field(ge=0, le=6)
    hora: int = Field(ge=0, le=23)


# Definimos la respuesta de la predicción por nombre
class RespuestaPrediccionNombre(BaseModel):
    id: int
    nombre: str
    plazas_libres_estimadas: int


# Creamos nuestra API
app = FastAPI(
    title="Madrid Smart Parking API",
    description="API de consulta de aparcamientos de Madrid y predicción de plazas libres.",
    version="1.0.0",
)

# Leemos el fichero JSON y guardamos los datos en una lista
with open("aparcamientos.json", "r", encoding="utf-8") as fichero:
    aparcamientos = json.load(fichero)

# Cargamos el modelo entrenado
modelo = joblib.load("modelo.joblib")

# Indicamos los aparcamientos con los que hemos entrenado el modelo
ids_prediccion = {
    5,
    7,
    9,
    12,
    15,
    22,
    25,
    27,
    49,
    52,
    53,
    55,
    57,
    67,
    71,
    74,
    76,
    79,
    80,
    81,
}

# Creamos un desplegable con los aparcamientos que permiten predicciones
NombresAparcamientos = Enum(
    "NombresAparcamientos",
    {
        f"parking_{a['id']}": a["nombre"]
        for a in aparcamientos
        if a["id"] in ids_prediccion
    },
    type=str,
)

# Creamos un desplegable con las 24 horas del día
Horas = Enum(
    "Horas",
    {f"hora_{h}": f"{h:02d}:00" for h in range(24)},
    type=str,
)


# Comprobamos que la clave para permitir la creación de un nuevo aparcamiento
def verificar_clave(clave: str | None = Security(cabecera)):
    if API_KEY is None:
        raise HTTPException(status_code=500, detail="API key no configurada")

    if clave is None or not secrets.compare_digest(clave, API_KEY):
        raise HTTPException(
            status_code=401, detail="API key incorrecta o no proporcionada"
        )


# Creamos un endpoint para comprobar que la API funciona
@app.get("/health")
def health():
    return {
        "status": "ok",
        "aparcamientos": len(aparcamientos),
        "modelo_cargado": modelo is not None,
    }


# Creamos un endpoint para consultar y filtrar los aparcamientos
@app.get("/v1/aparcamientos", response_model=list[Aparcamiento])
def listar_aparcamientos(
    nombre: str = "",
    limit: int = Query(default=10, ge=1),
    offset: int = Query(default=0, ge=0),
):

    # Creamos una lista vacía para guardar los resultados
    resultados = []

    # Recorremos todos los aparcamientos
    for aparcamiento in aparcamientos:
        # Comprobamos si el nombre contiene el texto buscado
        if nombre.lower() in aparcamiento["nombre"].lower():
            resultados.append(aparcamiento)

    # Devolvemos los resultados paginados
    return resultados[offset : offset + limit]


# Creamos un endpoint para consultar un aparcamiento por su ID
@app.get("/v1/aparcamientos/{id}", response_model=Aparcamiento)
def buscar_aparcamiento(id: int):

    # Recorremos la lista de aparcamientos
    for aparcamiento in aparcamientos:
        # Comprobamos si coincide con el ID solicitado
        if aparcamiento["id"] == id:
            return aparcamiento

    # Si no encontramos el aparcamiento, devolvemos un error
    raise HTTPException(status_code=404, detail="Aparcamiento no encontrado")


# Creamos un endpoint para predecir las plazas libres
@app.post("/predict", response_model=RespuestaPrediccion)
def predecir(datos: DatosPrediccion):

    # Comprobamos si podemos realizar predicciones para ese aparcamiento
    if datos.id not in ids_prediccion:
        raise HTTPException(
            status_code=400,
            detail="No hay datos históricos suficientes para este aparcamiento",
        )

    # Preparamos los datos para el modelo
    entrada = pd.DataFrame(
        {"id": [datos.id], "dia_semana": [datos.dia_semana], "hora": [datos.hora]}
    )

    # Realizamos la predicción
    prediccion = modelo.predict(entrada)

    # Devolvemos el número estimado de plazas libres
    return {"id": datos.id, "plazas_libres_estimadas": round(prediccion[0])}



# Creamos un endpoint para predecir las plazas libres por nombre
# Como los desplegables de aparcamientos y horas se generan
# automáticamente, Pylance no reconoce sus tipos.
# Usamos pyright: ignore para evitar este aviso del editor,
@app.post("/predict/nombre", response_model=RespuestaPrediccionNombre)
def predecir_por_nombre(
    nombre: Annotated[
        NombresAparcamientos,  # pyright: ignore[reportInvalidTypeForm]
        Query(),
    ],
    dia_semana: Annotated[
        Literal[
            "lunes",
            "martes",
            "miércoles",
            "jueves",
            "viernes",
            "sábado",
            "domingo",
        ],
        Query(),
    ],
    hora: Annotated[
        Horas,  # pyright: ignore[reportInvalidTypeForm]
        Query(),
    ],
):
    # Definimos los días de la semana en orden
    dias = [
        "lunes",
        "martes",
        "miércoles",
        "jueves",
        "viernes",
        "sábado",
        "domingo",
    ]

    # Convertimos el día y la hora en números para el modelo
    numero_dia = dias.index(dia_semana)
    numero_hora = int(hora.value[:2])

    # Buscamos el aparcamiento seleccionado
    for aparcamiento in aparcamientos:
        if nombre.value == aparcamiento["nombre"]:
            # Preparamos los datos necesarios para la predicción
            entrada = DatosPrediccion(
                id=aparcamiento["id"],
                dia_semana=numero_dia,
                hora=numero_hora,
            )

            # Reutilizamos nuestra función de predicción por ID
            resultado = predecir(entrada)

            # Añadimos el nombre del aparcamiento a la respuesta
            resultado["nombre"] = aparcamiento["nombre"]

            return resultado

    # Si no encontramos el aparcamiento, devolvemos un error
    raise HTTPException(
        status_code=404,
        detail="Aparcamiento no encontrado",
    )


# Creamos un endpoint para añadir un nuevo aparcamiento
@app.post(
    "/v1/aparcamientos",
    response_model=Aparcamiento,
    status_code=201,
    dependencies=[Depends(verificar_clave)],
)
def crear_aparcamiento(datos: NuevoAparcamiento):

    # Creamos un nuevo ID para el aparcamiento
    nuevo_id = max(a["id"] for a in aparcamientos) + 1

    # Creamos un diccionario con los datos del nuevo aparcamiento
    nuevo_aparcamiento = {
        "id": nuevo_id,
        "nombre": datos.nombre,
        "direccion": datos.direccion,
        "plazas": datos.plazas,
    }

    # Añadimos el nuevo aparcamiento a la lista
    aparcamientos.append(nuevo_aparcamiento)

    # Devolvemos el nuevo aparcamiento
    return nuevo_aparcamiento


# Creamos un endpoint para comprobar la disponibilidad de la API de EMT
@app.get("/v1/emt/estado")
def estado_emt():

    params = {
        "resource_id": "97bcf990-3bb2-4a58-aa50-fcc2992182c8",
        "limit": 1,
    }

    try:
        # Realizamos una petición a la API de EMT
        respuesta = requests.get(URL_EMT, params=params, timeout=10)
        respuesta.raise_for_status()

        # Comprobamos que la consulta se ha realizado correctamente
        datos = respuesta.json()

        if not datos["success"]:
            raise ValueError("Error en la consulta a EMT")

        return {"estado_emt": "disponible"}

    except (requests.RequestException, ValueError, KeyError) as error:
        # Registramos el error en los logs
        logger.error(f"Error en la consulta a EMT: {error}")

        # Informamos al usuario de que el servicio no está disponible
        raise HTTPException(
            status_code=503,
            detail="La API de EMT no está disponible",
        )
