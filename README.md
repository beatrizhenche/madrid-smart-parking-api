# Madrid Smart Parking API

Proyecto individual del módulo de APIs y Servicios de Datos del Máster en Data Engineering, MLOps y Arquitectura Cloud (PontIA).

## 1. Objetivo del proyecto

El objetivo de este proyecto es desarrollar una API que permita consultar información sobre los aparcamientos de Madrid y estimar cuántas plazas libres habrá en un aparcamiento determinado según el día de la semana y la hora.

Para ello, se utilizan datos abiertos de EMT Madrid y un modelo de Machine Learning entrenado con datos históricos de ocupación. La API permite consultar los aparcamientos por nombre o identificador y realizar predicciones desde Swagger sin necesidad de conocer el funcionamiento interno del modelo.

Las predicciones son estimaciones basadas en datos históricos, no información de disponibilidad en tiempo real.

## 2. Tecnologías utilizadas

- **Python 3.13.5:** lenguaje principal del proyecto.
- **Requests:** peticiones a la API de EMT Madrid.
- **Pandas:** tratamiento y preparación de los datos.
- **Scikit-learn:** entrenamiento y evaluación del modelo predictivo.
- **Joblib:** almacenamiento y carga del modelo entrenado.
- **FastAPI y Pydantic:** desarrollo de la API y validación de datos.
- **Uvicorn:** servidor utilizado para ejecutar la API.
- **Pytest y TestClient:** pruebas automatizadas de los endpoints.
- **Docker:** ejecución de la aplicación en un entorno independiente.
- **Git y GitHub:** control de versiones y publicación del código.
- **uv:** gestión del entorno virtual y las dependencias en local.

## 3. Estructura del proyecto

```text
proyecto_aparcamientos/
├── ingesta.py
├── ingesta_historico.py
├── limpieza_historico.py
├── entrenamiento.py
├── main.py
├── aparcamientos.json
├── historico_limpio.csv
├── modelo.joblib
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
├── README.md
└── tests/
    └── test_api.py
```

El fichero `historico_aparcamientos.json` se genera durante la ingesta histórica, pero no se incluye en el repositorio debido a su tamaño. Se conserva el CSV limpio para poder reproducir el entrenamiento y el modelo entrenado para ejecutar la API directamente.

## 4. Ingesta y preparación de los datos

La fuente de datos es el [Portal de Datos Abiertos de EMT Madrid](https://datos.emtmadrid.es/). Las consultas se realizan a través de su API CKAN:

```text
https://datos.emtmadrid.es/api/action/datastore_search
```

### Ingesta del catálogo de aparcamientos

El script `ingesta.py` obtiene el catálogo de aparcamientos y selecciona los campos necesarios para el proyecto: identificador, nombre, dirección y número de plazas. Los datos se guardan en `aparcamientos.json`.

Se obtuvieron 33 aparcamientos en el catálogo inicial.

### Ingesta y limpieza del histórico

El script `ingesta_historico.py` descarga los datos históricos de ocupación. A partir de estos datos, `limpieza_historico.py` prepara el fichero `historico_limpio.csv` con los registros utilizados para entrenar el modelo.

| Datos | Cantidad |
| --- | ---: |
| Meses de histórico descargados | 15 |
| Registros históricos originales | 728.003 |
| Registros después de la limpieza | 168.741 |
| Aparcamientos incluidos en el modelo | 20 |

No todos los aparcamientos del catálogo se utilizan para realizar predicciones. Se han seleccionado aquellos que cumplen los criterios de disponibilidad y calidad de datos del proyecto.

## 5. Modelo predictivo

Se utiliza un `RandomForestRegressor` porque el objetivo es predecir un valor numérico: el número de plazas libres de un aparcamiento.

Las variables de entrada son:

| Variable | Descripción |
| --- | --- |
| `id` | Identificador del aparcamiento. |
| `dia_semana` | Día de la semana, del 0 (lunes) al 6 (domingo). |
| `hora` | Hora del día, de 0 a 23. |

La variable objetivo es `plazas_libres`.

El ID se trata como una variable categórica mediante `OneHotEncoder`, ya que su valor numérico identifica al aparcamiento y no representa una cantidad ni un orden. La transformación y el modelo se integran en un pipeline de Scikit-learn.

El modelo se configura con 30 árboles (`n_estimators=30`) y una semilla fija (`random_state=42`) para facilitar la reproducibilidad.

### Entrenamiento y evaluación

La separación de los datos se realiza por fecha y no de manera aleatoria, para evaluar el modelo con registros posteriores a los utilizados durante el entrenamiento.

| Conjunto | Periodo | Registros |
| --- | --- | ---: |
| Entrenamiento | Antes del 01/09/2026 | 141.018 |
| Prueba | Desde el 01/09/2026 | 27.723 |

Se utilizan dos métricas para evaluar el modelo:

- **MAE (error medio absoluto):** indica cuántas plazas se desvía la predicción del valor real, de media.
- **R² (coeficiente de determinación):** mide la proporción de variabilidad de la variable objetivo explicada por el modelo respecto a la referencia de la media del conjunto evaluado.

También se calcula una predicción de referencia utilizando la media histórica de plazas libres de cada aparcamiento, calculada exclusivamente con los datos de entrenamiento.

| Métrica | Resultado |
| --- | ---: |
| MAE del Random Forest | 47,45 plazas |
| R² del Random Forest | 0,90 |
| MAE de la media histórica por aparcamiento | 67,95 plazas |

El Random Forest reduce el error medio absoluto aproximadamente un 30,2 % respecto a la predicción basada en la media histórica. Aunque mejora esta referencia, todavía existe un margen de error considerable y el resultado no garantiza que haya plazas disponibles en un momento determinado.

El modelo entrenado se guarda en `modelo.joblib` y se carga al iniciar la API, sin necesidad de volver a entrenarlo en cada petición.

## 6. Endpoints de la API

La API se desarrolla con FastAPI y utiliza modelos Pydantic para validar datos y definir la estructura de las respuestas principales.

La documentación interactiva se encuentra en `/docs` y la especificación OpenAPI en `/openapi.json`.

| Método | Endpoint | Descripción |
| --- | --- | --- |
| GET | `/health` | Comprueba el estado de la API y si el modelo está cargado. |
| GET | `/v1/aparcamientos` | Devuelve el listado de aparcamientos con filtro por nombre y paginación. |
| GET | `/v1/aparcamientos/{id}` | Consulta un aparcamiento por su identificador. |
| POST | `/v1/aparcamientos` | Crea un aparcamiento temporal. Requiere API key. |
| GET | `/v1/emt/estado` | Comprueba la disponibilidad de la API externa de EMT. |
| POST | `/predict` | Estima las plazas libres a partir del ID, día y hora. |
| POST | `/predict/nombre` | Estima las plazas libres seleccionando el nombre, día y hora. |

### Consulta de aparcamientos

El listado admite tres parámetros de consulta:

- `nombre`: filtro opcional por nombre (admite coincidencias parciales e ignora mayúsculas y minúsculas).
- `limit`: número máximo de resultados, 10 por defecto.
- `offset`: número de registros que se omiten, 0 por defecto.

Ejemplo de consulta:

```http
GET /v1/aparcamientos?nombre=Almagro&limit=5&offset=0
```

Ejemplo de consulta por identificador:

```http
GET /v1/aparcamientos/12
```

Si el aparcamiento no existe, la API devuelve un error `404 Not Found`.

### Predicción por identificador

El endpoint `POST /predict` recibe un JSON con los datos necesarios para realizar la predicción:

```json
{
  "id": 12,
  "dia_semana": 0,
  "hora": 10
}
```

Pydantic valida que el día esté entre 0 y 6 y la hora entre 0 y 23. Si los parámetros no son válidos, se devuelve un error `422`. Si el ID no está incluido entre los aparcamientos admitidos por el modelo, se devuelve un error `400`.

### Predicción por nombre

Para facilitar el uso de la API desde Swagger, se ha añadido el endpoint `POST /predict/nombre`. Dispone de tres desplegables:

- Nombre del aparcamiento: solo aparecen aquellos para los que se pueden realizar predicciones.
- Día de la semana: de lunes a domingo.
- Hora: de 00:00 a 23:00.

Los nombres y las horas se generan automáticamente mediante `Enum`, y los días se definen mediante `Literal`. Internamente se obtienen el ID y los valores numéricos que necesita el modelo, reutilizando la función de predicción original.

Ejemplo de petición desde la terminal:

```bash
curl -X POST 'http://localhost:8000/predict/nombre?nombre=Almagro&dia_semana=lunes&hora=10%3A00'
```

Ejemplo de respuesta:

```json
{
  "id": 12,
  "nombre": "Almagro",
  "plazas_libres_estimadas": 137
}
```

El resultado representa una estimación del modelo para los parámetros seleccionados.

## 7. Seguridad mediante API key

El endpoint de creación de aparcamientos está protegido mediante una API key que se envía en la cabecera `X-API-Key`.

La clave se obtiene de una variable de entorno llamada `API_KEY`, evitando guardarla directamente en el código o en el repositorio.

Si no se proporciona la clave o es incorrecta, la API devuelve un error `401 Unauthorized`.

Los endpoints de consulta y predicción son públicos y no necesitan autenticación.

Los nuevos aparcamientos se almacenan en memoria durante la ejecución de la API. No se guardan en el JSON original y desaparecen al reiniciar el servicio. Tampoco se incorporan al desplegable de predicciones, ya que el modelo no ha sido entrenado con sus datos históricos.

## 8. Gestión de errores y logging

El endpoint `/v1/emt/estado` comprueba la conexión con la API externa de EMT Madrid.

Se controlan los errores de conexión, las respuestas HTTP incorrectas y determinados errores al interpretar los datos recibidos. Cuando falla la consulta, se registra el error mediante logging y se devuelve un código `503 Service Unavailable`.

Las consultas al catálogo local y las predicciones no dependen de que la API de EMT esté disponible en ese momento, ya que utilizan los datos y el modelo guardados previamente.

Principales códigos de respuesta utilizados:

| Código | Significado |
| --- | --- |
| 200 | Petición realizada correctamente. |
| 201 | Aparcamiento creado correctamente. |
| 400 | Predicción no disponible para el ID solicitado. |
| 401 | API key ausente o incorrecta. |
| 404 | Aparcamiento no encontrado en la consulta por ID. |
| 422 | Parámetros o datos de entrada no válidos. |
| 503 | Error al consultar el servicio externo de EMT. |

## 9. Pruebas automatizadas

Se han implementado 19 tests utilizando Pytest y TestClient de FastAPI. Se comprueba el estado de la API, el listado y la paginación, la consulta por identificador, las predicciones válidas y las entradas incorrectas, la autenticación y la gestión de errores de EMT.

También se comprueba que la predicción por nombre coincide con la predicción por ID para un mismo aparcamiento, día y hora.

Se utiliza `monkeypatch` para modificar temporalmente variables durante las pruebas y recuperar sus valores originales al terminar.

Resultado de la última ejecución local: **19 tests superados y ningún test fallido**. Aparece un aviso de obsolescencia de `httpx` en Starlette que no impide la ejecución de las pruebas.

## 10. Instalación y ejecución en local

Es necesario disponer de Python 3.13.5 y uv. Desde la carpeta raíz del proyecto, ejecutar:

```bash
uv venv --python 3.13.5
source .venv/bin/activate
uv pip install -r requirements-dev.txt
```

Configurar una clave exclusivamente para las pruebas locales y arrancar la API:

```bash
export API_KEY="clave-prueba-local"
uvicorn main:app --reload
```

Direcciones disponibles:

- Swagger: http://localhost:8000/docs
- Estado de la API: http://localhost:8000/health

Para ejecutar los tests:

```bash
python -m pytest -v
```

### Reproducir la ingesta y el entrenamiento

El repositorio incluye el catálogo, el histórico limpio y el modelo entrenado, por lo que este paso no es necesario para ejecutar la API.

Si se quiere repetir el proceso completo, ejecutar los scripts en este orden:

```bash
python ingesta.py
python ingesta_historico.py
python limpieza_historico.py
python entrenamiento.py
```

La descarga del histórico requiere acceso a la API externa de EMT. Los resultados pueden variar si la fuente actualiza los datos disponibles. Para volver a entrenar únicamente con el CSV incluido en el repositorio, basta con ejecutar `python entrenamiento.py`.

## 11. Ejecución mediante Docker

El proyecto incluye un `Dockerfile` basado en la imagen `python:3.13.5-slim`. La imagen instala las dependencias necesarias y copia la API, el catálogo y el modelo ya entrenado.

El `.dockerignore` excluye el entorno virtual, las cachés, los ficheros de variables de entorno y otros archivos que no son necesarios para ejecutar la API.

Construir la imagen:

```bash
docker build -t madrid-smart-parking .
```

Ejecutar el contenedor:

```bash
export API_KEY="clave-prueba-local"
docker run --rm --name parking-api -p 8000:8000 -e API_KEY madrid-smart-parking
```

Abrir http://localhost:8000/docs para consultar los endpoints. Para detener el contenedor, pulsar `Ctrl+C`.

Se ha comprobado el funcionamiento de la API y de la predicción por nombre dentro del contenedor Docker.

## 12. Despliegue en Render

La API está desplegada en Render mediante Docker, utilizando
el repositorio de GitHub como fuente del código.

### Enlaces de acceso

- [Documentación interactiva Swagger](https://madrid-smart-parking-api.onrender.com/docs)
- [Estado del servicio](https://madrid-smart-parking-api.onrender.com/health)
- [Listado de aparcamientos](https://madrid-smart-parking-api.onrender.com/v1/aparcamientos)

### Configuración del despliegue

- Plataforma: Render.
- Entorno de ejecución: Docker.
- Rama: main.
- Puerto: 8000.
- Health Check: /health.
- Plan: gratuito.
- Despliegue automático al actualizar el repositorio.

La API key se ha generado y configurado como variable de
entorno en Render, evitando almacenar credenciales en el
código o en el repositorio.

La clave se facilitará de forma privada al profesor para
que pueda comprobar el endpoint protegido.

Al utilizar el plan gratuito de Render, el servicio puede
entrar en reposo tras un periodo de inactividad. Por este
motivo, la primera petición puede tardar más de lo habitual.

## 13. Limitaciones y posibles mejoras

- Las predicciones se basan en patrones históricos y no representan la ocupación real en directo.
- Solo se pueden realizar predicciones para los 20 aparcamientos incluidos en el modelo.
- No se tienen en cuenta factores como festivos, eventos, condiciones meteorológicas o cambios puntuales en la movilidad.
- Los aparcamientos creados a través de la API no se almacenan de forma permanente. Como mejora, se podría utilizar una base de datos.
- Se podría automatizar la actualización de los datos históricos y el reentrenamiento del modelo.
- Se podría desarrollar una interfaz web específica para usuarios finales, manteniendo Swagger como documentación técnica.

## 14. Conclusión

Con este proyecto he puesto en práctica el proceso completo de obtención y tratamiento de datos de una API externa, el entrenamiento y evaluación de un modelo de Machine Learning y su integración en una API propia.

Además, he incorporado validación de datos, autenticación mediante API key, gestión de errores, pruebas automatizadas y Docker, con el objetivo de que la aplicación sea sencilla de ejecutar, utilizar y mantener.
