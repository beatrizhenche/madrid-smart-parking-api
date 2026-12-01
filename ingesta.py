import json

import requests

# Indicamos la URL de la API de EMT
url = "https://datos.emtmadrid.es/api/action/datastore_search"

# Indicamos el recurso que queremos consultar y el número de registros
params = {"resource_id": "97bcf990-3bb2-4a58-aa50-fcc2992182c8", "limit": 100}

# Hacemos la petición GET para obtener los datos
respuesta = requests.get(url, params=params, timeout=10)

# Convertimos la respuesta JSON en un diccionario de python
datos = respuesta.json()

# Comprobamos si se ha producido algún error HTTP
respuesta.raise_for_status()

# Comprobamos si la API nos ha devuelto un error
if not datos["success"]:
    raise ValueError("Error en la consulta a EMT")

# Accedemos a la lista que contiene los aparcamientos
aparcamientos = datos["result"]["records"]

# Obtenemos el total de aparcamientos disponibles
total = datos["result"]["total"]

# Comprobamos que hemos descargado todos los aparcamientos
if len(aparcamientos) != total:
    raise ValueError("No se han descargado todos los aparcamientos")

# Creamos una lista vacía para guardar los datos transformados
aparcamientos_limpios = []

# Recorremos los aparcamientos uno a uno
for aparcamiento in aparcamientos:
    # Creamos un nuevo diccionario con los campos que nos interesan
    mis_parkings = {
        "id": aparcamiento["id"],
        "nombre": aparcamiento["name"],
        "direccion": aparcamiento["address"],
        "plazas": aparcamiento["Plazas_standard"],
    }

    # Añadimos cada aparcamiento transformado a nuestra lista
    aparcamientos_limpios.append(mis_parkings)


# Guardamos los aparcamientos transformados en un fichero JSON
with open("aparcamientos.json", "w", encoding="utf-8") as fichero:
    json.dump(aparcamientos_limpios, fichero)
