import joblib
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

# Leemos el fichero CSV con los datos limpios
datos = pd.read_csv("historico_limpio.csv")

# Seleccionamos las variables de entrada
X = datos[["id", "dia_semana", "hora"]]

# Seleccionamos la variable que queremos predecir
y = datos["plazas_libres"]

# Separamos los datos de entrenamiento y prueba por fecha
entrenamiento = datos["fecha"] < "2026-09-01"
prueba = datos["fecha"] >= "2026-09-01"

# Creamos los conjuntos de entrenamiento y prueba
X_train = X[entrenamiento]
y_train = y[entrenamiento]

X_test = X[prueba]
y_test = y[prueba]

# Tratamos el ID del aparcamiento como una categoría
transformacion = make_column_transformer(
    (OneHotEncoder(handle_unknown="ignore"), ["id"]), remainder="passthrough"
)

# Creamos el modelo
modelo = make_pipeline(
    transformacion, RandomForestRegressor(n_estimators=30, random_state=42)
)

# Entrenamos el modelo
modelo.fit(X_train, y_train)

# Realizamos predicciones con los datos de prueba
predicciones = modelo.predict(X_test)

# Calculamos las métricas del modelo
mae = mean_absolute_error(y_test, predicciones)
r2 = r2_score(y_test, predicciones)

# Calculamos una predicción sencilla basada en la media por aparcamiento
medias = datos[entrenamiento].groupby("id")["plazas_libres"].mean()
predicciones_media = X_test["id"].map(medias)
mae_media = mean_absolute_error(y_test, predicciones_media)

# Guardamos el modelo entrenado
joblib.dump(modelo, "modelo.joblib")

# Mostramos un resumen final
print("Registros de entrenamiento:", len(X_train))
print("Registros de prueba:", len(X_test))
print("Error medio absoluto:", round(mae, 2))
print("R2:", round(r2, 2))
print("Error utilizando la media:", round(mae_media, 2))
print("Modelo guardado correctamente")
