from fastapi.testclient import TestClient

import main
from main import app

# Creamos un cliente para realizar peticiones a nuestra API
cliente = TestClient(app)


# Comprobamos que nuestra API está funcionando
def test_health():
    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json()["status"] == "ok"
    assert respuesta.json()["modelo_cargado"] is True


# Comprobamos que devuelve los 10 primeros aparcamientos
def test_listar_aparcamientos():
    respuesta = cliente.get("/v1/aparcamientos")

    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 10


# Comprobamos que la paginación funciona
def test_paginacion():
    respuesta = cliente.get("/v1/aparcamientos?limit=5")

    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 5


# Comprobamos que no se permite un límite igual a cero
def test_limite_invalido():
    respuesta = cliente.get("/v1/aparcamientos?limit=0")

    assert respuesta.status_code == 422


# Comprobamos que podemos consultar un aparcamiento por su ID
def test_buscar_aparcamiento():
    respuesta = cliente.get("/v1/aparcamientos/5")

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == 5


# Comprobamos el error cuando el aparcamiento no existe
def test_aparcamiento_inexistente():
    respuesta = cliente.get("/v1/aparcamientos/99999")

    assert respuesta.status_code == 404


# Comprobamos que el modelo devuelve una predicción
def test_prediccion_valida():
    respuesta = cliente.post(
        "/predict",
        json={"id": 5, "dia_semana": 5, "hora": 18},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == 5
    assert respuesta.json()["plazas_libres_estimadas"] >= 0


# Comprobamos que no se permite una hora incorrecta
def test_hora_invalida():
    respuesta = cliente.post(
        "/predict",
        json={"id": 5, "dia_semana": 5, "hora": 25},
    )

    assert respuesta.status_code == 422


# Comprobamos que no se permite un día incorrecto
def test_dia_invalido():
    respuesta = cliente.post(
        "/predict",
        json={"id": 5, "dia_semana": 8, "hora": 18},
    )

    assert respuesta.status_code == 422


# Comprobamos el error cuando no podemos realizar la predicción
def test_prediccion_no_disponible():
    respuesta = cliente.post(
        "/predict",
        json={"id": 99999, "dia_semana": 5, "hora": 18},
    )

    assert respuesta.status_code == 400


# Usamos monkeypatch para modificar temporalmente las variables
# durante el test y recuperar sus valores originales al terminar.
# Comprobamos que no podemos crear un aparcamiento sin clave
def test_sin_clave(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "clave-prueba")

    respuesta = cliente.post(
        "/v1/aparcamientos",
        json={
            "nombre": "Parking de prueba",
            "direccion": "Calle de prueba",
            "plazas": 100,
        },
    )

    assert respuesta.status_code == 401


# Comprobamos que no se permite una clave incorrecta
def test_clave_incorrecta(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "clave-prueba")

    respuesta = cliente.post(
        "/v1/aparcamientos",
        headers={"X-API-Key": "incorrecta"},
        json={
            "nombre": "Parking de prueba",
            "direccion": "Calle de prueba",
            "plazas": 100,
        },
    )

    assert respuesta.status_code == 401


# Comprobamos que podemos crear un aparcamiento con la clave correcta
def test_clave_correcta(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "clave-prueba")
    monkeypatch.setattr(main, "aparcamientos", main.aparcamientos.copy())

    respuesta = cliente.post(
        "/v1/aparcamientos",
        headers={"X-API-Key": "clave-prueba"},
        json={
            "nombre": "Parking de prueba",
            "direccion": "Calle de prueba",
            "plazas": 100,
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Parking de prueba"


# Simulamos una caída de la API externa de EMT
def test_emt_no_disponible(monkeypatch):
    # Cambiamos temporalmente la URL de EMT para simular un fallo de conexión
    monkeypatch.setattr(main, "URL_EMT", "http://127.0.0.1:9")

    respuesta = cliente.get("/v1/emt/estado")

    assert respuesta.status_code == 503


# Comprobamos que la predicción por nombre funciona correctamente
def test_predecir_por_nombre():
    respuesta = cliente.post(
        "/predict/nombre",
        params={
            "nombre": "Almagro",
            "dia_semana": "lunes",
            "hora": "10:00",
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "Almagro"
    assert respuesta.json()["id"] == 12
    assert "plazas_libres_estimadas" in respuesta.json()


# Comprobamos que ambas formas de predecir dan el mismo resultado
def test_comparar_predicciones():
    por_id = cliente.post(
        "/predict",
        json={"id": 12, "dia_semana": 0, "hora": 10},
    )

    por_nombre = cliente.post(
        "/predict/nombre",
        params={
            "nombre": "Almagro",
            "dia_semana": "lunes",
            "hora": "10:00",
        },
    )

    assert por_id.status_code == 200
    assert por_nombre.status_code == 200
    assert (
        por_id.json()["plazas_libres_estimadas"]
        == por_nombre.json()["plazas_libres_estimadas"]
    )


# Comprobamos que no se acepta un aparcamiento inexistente
def test_prediccion_nombre_incorrecto():
    respuesta = cliente.post(
        "/predict/nombre",
        params={
            "nombre": "Inventado",
            "dia_semana": "lunes",
            "hora": "10:00",
        },
    )

    assert respuesta.status_code == 422


# Comprobamos que no se acepta un día incorrecto
def test_prediccion_dia_incorrecto():
    respuesta = cliente.post(
        "/predict/nombre",
        params={
            "nombre": "Almagro",
            "dia_semana": "inventado",
            "hora": "10:00",
        },
    )

    assert respuesta.status_code == 422


# Comprobamos que no se acepta una hora incorrecta
def test_prediccion_hora_incorrecta():
    respuesta = cliente.post(
        "/predict/nombre",
        params={
            "nombre": "Almagro",
            "dia_semana": "lunes",
            "hora": "25:00",
        },
    )

    assert respuesta.status_code == 422
