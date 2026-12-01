import csv
import json
from datetime import datetime

# Leemos los datos históricos
with open("historico_aparcamientos.json", "r", encoding="utf-8") as fichero:
    historico = json.load(fichero)

# Leemos el catálogo de aparcamientos
with open("aparcamientos.json", "r", encoding="utf-8") as fichero:
    aparcamientos = json.load(fichero)

# Obtenemos los ID del catálogo
ids_catalogo = set()

for aparcamiento in aparcamientos:
    ids_catalogo.add(aparcamiento["id"])

# Creamos una lista para guardar los registros válidos
historico_limpio = []

# Comprobamos la calidad de los datos
for registro in historico:
    if (
        registro["freeParking"] >= 0
        and registro["parkingSpaces"] > 0
        and registro["freeParking"] <= registro["parkingSpaces"]
        and 0 <= registro["hour"] <= 23
    ):
        historico_limpio.append(registro)

# Creamos un diccionario para guardar los registros sin duplicados
claves = {}
claves_conflictivas = set()

# Seleccionamos los aparcamientos del catálogo y comprobamos los duplicados
for registro in historico_limpio:
    if registro["idParking"] in ids_catalogo:
        clave = (
            registro["idParking"],
            registro["dateServ"],
            registro["hour"],
        )

        valores = (
            registro["freeParking"],
            registro["parkingSpaces"],
        )

        # Detectamos registros con información contradictoria
        if clave in claves:
            if claves[clave] != valores:
                claves_conflictivas.add(clave)
        else:
            claves[clave] = valores

# Eliminamos los registros conflictivos
for clave in claves_conflictivas:
    del claves[clave]

# Creamos una lista para guardar los datos preparados para el modelo
datos_modelo = []

# Transformamos los registros definitivos
for clave, valores in claves.items():
    id_aparcamiento, fecha, hora = clave
    plazas_libres, plazas_totales = valores

    # Convertimos la fecha de texto a datetime
    fecha = datetime.fromisoformat(fecha)

    registro = {
        "id": id_aparcamiento,
        "fecha": fecha.date().isoformat(),
        "mes": fecha.month,
        "dia_semana": fecha.weekday(),
        "hora": hora,
        "plazas_totales": plazas_totales,
        "plazas_libres": plazas_libres,
    }

    datos_modelo.append(registro)

# Indicamos las columnas del CSV
columnas = [
    "id",
    "fecha",
    "mes",
    "dia_semana",
    "hora",
    "plazas_totales",
    "plazas_libres",
]

# Guardamos los datos preparados para el modelo
with open("historico_limpio.csv", "w", encoding="utf-8", newline="") as fichero:
    escritor = csv.DictWriter(fichero, fieldnames=columnas)
    escritor.writeheader()
    escritor.writerows(datos_modelo)

# Mostramos un resumen de la limpieza
print("Registros originales:", len(historico))
print("Registros válidos:", len(historico_limpio))
print("Claves conflictivas eliminadas:", len(claves_conflictivas))
print("Registros guardados en CSV:", len(datos_modelo))
