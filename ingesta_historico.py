import json
import time

import requests

# Indicamos la URL para consultar los recursos disponibles
url = "https://datos.emtmadrid.es/api/3/action/package_show"

# Indicamos el conjunto de datos que queremos consultar
params = {"id": "aparcamientos-por-mes-y-anio"}

# Hacemos la petición GET para obtener los datos
respuesta = requests.get(url, params=params, timeout=30)

# Comprobamos si se ha producido algún error HTTP
respuesta.raise_for_status()

# Convertimos la respuesta JSON en un diccionario de Python
datos = respuesta.json()

# Comprobamos si la API nos ha devuelto un error
if not datos["success"]:
    raise ValueError("Error en la consulta a EMT")

# Obtenemos la lista de recursos disponibles
recursos = datos["result"]["resources"]

# Creamos una lista vacía para guardar los recursos seleccionados
recursos_seleccionados = []

# Recorremos todos los recursos disponibles
for recurso in recursos:
    # Extraemos el año y el mes del nombre del fichero
    mes = recurso["name"].replace("parking_places_hourly_", "").replace(".csv", "")

    # Seleccionamos los recursos entre enero de 2025 y octubre de 2026
    if "202501" <= mes <= "202610":
        recursos_seleccionados.append(recurso)

# Mostramos el número de recursos seleccionados
print("Meses seleccionados:", len(recursos_seleccionados))

# Indicamos la URL para consultar los registros
url_historico = "https://datos.emtmadrid.es/api/3/action/datastore_search"

# Creamos una lista para guardar los datos de todos los meses
historico = []

# Indicamos el número de registros por petición
limit = 10000

# Recorremos todos los recursos seleccionados
for recurso in recursos_seleccionados:
    # Reiniciamos el offset para cada mes
    offset = 0

    # Creamos una lista para guardar los registros de cada mes
    registros_mes = []

    # Descargamos todos los registros del mes
    while True:
        params = {
            "resource_id": recurso["id"],
            "limit": limit,
            "offset": offset,
            "sort": "_id asc",
        }

        # Intentamos realizar la petición hasta tres veces
        for intento in range(3):
            try:
                respuesta = requests.get(url_historico, params=params, timeout=60)
                respuesta.raise_for_status()
                break

            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                # Si falla el último intento, lanzamos el error
                if intento == 2:
                    raise

        # Esperamos antes de volver a realizar la petición
        print("Error de conexión, reintentando...")
        time.sleep(5)

        # Convertimos la respuesta en un diccionario
        datos = respuesta.json()

        # Comprobamos si la API nos ha devuelto un error
        if not datos["success"]:
            raise ValueError("Error en la consulta a EMT")

        # Obtenemos los registros y el total disponible
        registros = datos["result"]["records"]
        total = datos["result"]["total"]

        # Añadimos los registros descargados
        registros_mes.extend(registros)

        # Comprobamos si hemos descargado todos los registros del mes
        if len(registros_mes) == total:
            break

        # Comprobamos que seguimos recibiendo registros
        if not registros:
            raise ValueError("La descarga está incompleta")

        # Actualizamos el offset
        offset = offset + len(registros)

    # Añadimos los registros del mes al histórico completo
    historico.extend(registros_mes)

    # Guardamos el histórico acumulado después de cada mes
    with open("historico_aparcamientos.json", "w", encoding="utf-8") as fichero:
        json.dump(historico, fichero)

    # Mostramos el resultado de cada mes
    print(recurso["name"], "- Registros descargados:", len(registros_mes))

# Mostramos el total de registros descargados
print("Total de registros históricos:", len(historico))
