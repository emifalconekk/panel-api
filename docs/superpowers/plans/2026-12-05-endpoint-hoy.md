# Endpoint GET /hoy · Plan de implementación (tarea 1.5)

> **Para quien ejecute:** usar `superpowers:executing-plans` (lo pide `notas/PLAN.md` para tareas [auto]). Los pasos usan casillas `- [ ]`.

**Meta:** `GET /hoy?lat=&lon=` devuelve el JSON del contrato (sección 7 de `notas/PLAN.md`) juntando métricas de Postgres, clima de Open-Meteo y las reglas de `app/reglas/`.

**Arquitectura:** el dominio es código puro en `app/hoy/` (plan semanal, clima del día, armado de la respuesta). El repositorio gana dos lecturas. `main.py` solo conecta pedido, base y clima. Todo lo externo entra por parámetro o dependencia, así los tests usan datos falsos.

**Stack:** FastAPI, psycopg, pytest (TestClient + `dependency_overrides`).

**Spec:** conversación del 2026-12-05 + `notas/PLAN.md` §7 y §8 + `notas/decisiones.md` (entradas de la 1.3 y la 1.4). No hay documento de diseño aparte.

## Restricciones globales
- Lo que se calcula, se calcula con código; esta tarea no usa IA.
- Clean Code: funciones chicas, nombres del dominio en español, sin código muerto (`uv run vulture` limpio), complejidad ≤ 8 (`ruff` C90).
- Sin ubicación (`lat`/`lon`): zona de `app.config.zona_por_defecto()`.
- "Hoy" se toma de `datetime.now()` local del servidor (todo corre local para la demo; `zoneinfo` en Windows pide instalar `tzdata`, no vale la pena ahora).
- No se modifican assertions de tests existentes.

## Review Focus
- Sin fila de métricas de hoy → `veredicto.nivel == "sin_datos"`, `estado` con valores `null`, sigue respondiendo 200. (Tarea 4)
- Open-Meteo caído → `clima: null`, sin ajuste, 200. (Tarea 5)
- Pasadas las 21:00 no queda hora para correr → `clima.peorHora: null`, sin ajuste. (Tarea 2)
- Día sin running (lunes, martes, viernes) → sin `sesion` de running, veredicto `sin_running`, sin `ajuste`. (Tarea 4)
- `lat` sin `lon` (o al revés) o fuera de rango → 422, no un clima de otro lugar. (Tarea 5)
- Días futuros de la semana → `estado: null`; solo hoy puede ser `pendiente`. (Tarea 4)

## Estructura de archivos
- Crear `app/hoy/__init__.py`, `app/hoy/plan_semanal.py`, `app/hoy/clima_del_dia.py`, `app/hoy/armar.py`
- Modificar `app/datos/repositorio.py` (lecturas), `app/reglas/estado_de_sesion.py` (0 km), `app/main.py` (endpoint)
- Crear `tests/conftest.py` (fixture `conexion` movida desde `tests/test_repositorio.py`)
- Tests nuevos: `tests/test_plan_semanal.py`, `test_clima_del_dia.py`, `test_lecturas_repositorio.py`, `test_armar_hoy.py`, `test_endpoint_hoy.py`

---

### Tarea 1: Plan semanal fijo

**Files:** Create `app/hoy/__init__.py`, `app/hoy/plan_semanal.py`; Test `tests/test_plan_semanal.py`

**Interfaces:**
- Produces: `running_del_dia(fecha: date) -> dict | None` con claves `titulo`, `detalle`, `km` (float), `calidad` (bool), `pasos` (list[str]), `ritmo_rapido_seg` (int | None, solo calidad: 230 = 3:50/km).
- Produces: `gimnasio_del_dia(fecha: date) -> dict | None` con `rutina` (str) y `ejercicios` (list[str]).
- Datos (de la semana real y del prototipo):
  - Running: domingo "Rodaje suave 7 km" `@ 5:20/km`, 7 km. Miércoles "Series 6×800 m", `@ 3:50/km · rec 2' trote · ~9 km`, 9 km, calidad, pasos del prototipo. Jueves "Rodaje suave 7 km", 7 km. Sábado "Running 10 km" `@ 5:05/km`, 10 km. Lunes, martes y viernes: `None`.
  - Gimnasio: domingo y jueves Push (Press banca, Press militar); lunes Pierna (Sentadilla, Peso muerto rumano, Zancadas, Gemelos); martes y viernes Pull (Remo con barra, Dominadas); miércoles y sábado `None`. Solo nombres, sin pesos (el gimnasio no se receta).

- [ ] **Paso 1: tests que fallan.** `test_miercoles_es_de_calidad` (2026-12-09: `calidad` True, `km == 9`, `ritmo_rapido_seg == 230`), `test_sabado_es_running_de_10_km` (2026-12-12), `test_lunes_no_corre` (2026-12-07 → `running_del_dia is None`), `test_lunes_es_pierna` (`rutina == "Pierna"`), `test_miercoles_no_tiene_gimnasio`, `test_domingo_hay_running_y_gimnasio` (2026-12-06: Rodaje suave y Push).
- [ ] **Paso 2:** `uv run pytest tests/test_plan_semanal.py -v` → FALLA por `ModuleNotFoundError: app.hoy`.
- [ ] **Paso 3:** implementar ambas funciones sobre dos tuplas de 7 elementos indexadas por `fecha.weekday()` (lunes = 0).
- [ ] **Paso 4:** mismo comando → 6 en verde.
- [ ] **Paso 5:** commit `Agrega el plan semanal fijo`.

### Tarea 2: Clima del día y peor hora

**Files:** Create `app/hoy/clima_del_dia.py`; Test `tests/test_clima_del_dia.py`

**Interfaces:**
- Consumes: `HoraClima` de `app.clima.traduccion` (`hora` es texto ISO `"2026-12-05T14:00"`).
- Produces: `clima_del_dia(horas: list[HoraClima], ahora: datetime) -> dict | None`. `None` si `horas` es `None` o vacía. Si no, `{"peorHora": dict | None, "horas": list[dict]}`.
  - `horas`: las horas de la fecha de `ahora`, cada una `{hora, temperatura, sensacion, humedad, probLluvia, viento, uv}` (camelCase del contrato).
  - `peorHora`: la hora con mayor `sensacion` entre la hora de `ahora` y las 21:00 inclusive; `None` si no queda ninguna o si ninguna tiene sensación. Mismo formato que cada elemento de `horas`.
- Produces: `sensacion_peor_hora(clima: dict | None) -> float | None` (la sensación de `peorHora`, o `None`).

- [ ] **Paso 1: tests que fallan** (horas armadas a mano): `test_peor_hora_es_la_de_mayor_sensacion_desde_ahora` (a las 10:00 gana 15:00 con 31; una hora más cálida de las 8:00 no cuenta), `test_horas_solo_incluyen_el_dia_de_hoy`, `test_pasadas_las_21_no_hay_peor_hora` (`peorHora is None`, `horas` sigue con el día), `test_sin_pronostico_devuelve_none` (`None` y lista vacía), `test_ignora_horas_sin_sensacion`, `test_sensacion_peor_hora_sin_clima_es_none`.
- [ ] **Paso 2:** correr el archivo → FALLA por módulo inexistente.
- [ ] **Paso 3:** implementar con `max(..., key=sensacion)` sobre las horas filtradas; constante `HORA_LIMITE = 21`.
- [ ] **Paso 4:** correr → verde.
- [ ] **Paso 5:** commit `Agrega el clima del día con la peor hora para correr`.

### Tarea 3: Lecturas del repositorio

**Files:** Create `tests/conftest.py`; Modify `tests/test_repositorio.py` (solo quitar la fixture `conexion` y su import `uuid`/`psycopg`/`url_postgres` si quedan sin uso; ninguna assertion cambia), `app/datos/repositorio.py`; Test `tests/test_lecturas_repositorio.py`

**Interfaces:**
- Produces: `leer_metricas(conexion, fecha: date) -> dict | None`: la fila de `metricas_diarias` de esa fecha como dict con las columnas (sin `crudo`), o `None`.
- Produces: `km_corridos_por_dia(conexion, desde: date, hasta: date) -> dict[date, float]`: suma de `distancia_km` de actividades cuyo `tipo` termina en `running` (`running`, `treadmill_running`, `trail_running`), entre las dos fechas inclusive. Sin actividad, el día no aparece. `distancia_km` nulo suma 0.

- [ ] **Paso 1:** mover la fixture `conexion` a `tests/conftest.py` sin cambiarla. Correr `uv run --env-file .env pytest tests/test_repositorio.py` → los mismos tests de antes en verde (esto prueba el movimiento).
- [ ] **Paso 2: tests que fallan** (con la fixture, usando `guardar_metricas`/`guardar_actividad` y las filas de `tests/fixtures/garmin`): `test_lee_las_metricas_del_dia`, `test_dia_sin_metricas_devuelve_none`, `test_suma_los_km_de_running_del_mismo_dia` (dos carreras el mismo día), `test_no_cuenta_caminatas_ni_otras_actividades`, `test_respeta_el_rango_de_fechas`.
- [ ] **Paso 3:** correr → FALLA por `ImportError`.
- [ ] **Paso 4:** implementar con consultas SQL parametrizadas y `row_factory=dict_row` (`psycopg.rows`) para `leer_metricas`.
- [ ] **Paso 5:** correr con `--env-file .env` → verde.
- [ ] **Paso 6:** commit `Agrega las lecturas de métricas y kilómetros corridos`.

### Tarea 4: Armar la respuesta de /hoy (+ arreglo de 0 km)

**Files:** Create `app/hoy/armar.py`; Modify `app/reglas/estado_de_sesion.py`; Test `tests/test_armar_hoy.py`, `tests/test_estado_de_sesion.py` (se agrega un test, no se toca ninguno)

**Interfaces:**
- Consumes: `running_del_dia`, `gimnasio_del_dia` (T1), `clima_del_dia`, `sensacion_peor_hora` (T2), `segundos_extra_por_calor`, `veredicto`, `estado_de_sesion` (reglas 1.4).
- Produces: `armar_hoy(*, ahora: datetime, metricas: dict | None, km_por_dia: dict[date, float], horas_clima: list[HoraClima] | None) -> dict`. `km_por_dia` cubre lunes de esta semana → hoy.
- Forma de la respuesta (las decisiones de forma son mías, dentro del contrato):
  - `fecha`: ISO de hoy.
  - `estado`: `{sueno: {puntaje, segundos}, hrv, hrvRango: [bajo, alto], bateria, readiness, pasos}`; todo `null` si `metricas is None`. `bateria` = `bateria_al_despertar`.
  - `veredicto`: salida de `veredicto(metricas, corre_hoy=..., segundos_calor=...)`. `segundos_calor` = segundos por calor solo si la sesión de hoy es de calidad; si no, 0.
  - `sesion`: `{titulo, detalle, pasos}` del running de hoy, o `null` si hoy no corre. Si hay calor y es calidad: `ajuste = {segundosPorKm, ritmoOriginal: "3:50", ritmoAjustado: "3:54"}`; sin calor, la clave `ajuste` no aparece.
  - `gimnasio`: `{rutina, ejercicios}` o `null`.
  - `semana`: 7 elementos lunes→domingo `{dia: "lun".."dom", tipo: "doble"|"running"|"gimnasio"|"libre", estado}`. `estado` = `estado_de_sesion(...)` para días de running desde el lunes hasta hoy (`es_hoy` para hoy); `null` para días futuros y sin running.
  - `clima`: salida de `clima_del_dia` (puede ser `null`).

- [ ] **Paso 1: arreglo 0 km.** Test nuevo en `test_estado_de_sesion.py`: `test_sin_km_planeados_no_divide_por_cero` (`km_planeados=0, km_hechos=3, es_hoy=False` → `"cumplida"`). Correr → FALLA con `ZeroDivisionError`. Guarda mínima en `estado_de_sesion`. Correr el archivo completo → verde. Commit `Evita dividir por cero con 0 km planeados`.
- [ ] **Paso 2: tests que fallan** de `armar_hoy` con datos a mano:
  - `test_miercoles_con_calor_ajusta_el_ritmo` (sensación 30 °C → por la fórmula de 1.4, (30−15)×2 = 30 s: `segundosPorKm == 30`, `ritmoOriginal == "3:50"`, `ritmoAjustado == "4:20"`).
  - `test_miercoles_sin_calor_no_trae_ajuste`.
  - `test_domingo_suave_con_calor_no_ajusta_ritmo_ni_veredicto` (calor solo cuenta en calidad).
  - `test_lunes_sin_running_trae_gimnasio_y_veredicto_sin_running`.
  - `test_sin_metricas_da_veredicto_sin_datos_y_estado_nulo`.
  - `test_semana_marca_cumplida_salteada_y_pendiente` (jueves 2026-12-10 como hoy: domingo con 7 km → `cumplida`; miércoles sin km → `salteada`; jueves → `pendiente`; sábado → `null`).
  - `test_semana_tiene_siete_dias_de_lunes_a_domingo` y `test_tipo_doble_el_domingo`.
  - `test_sin_clima_devuelve_clima_nulo_y_sin_ajuste`.
- [ ] **Paso 3:** correr → FALLA por módulo inexistente.
- [ ] **Paso 4:** implementar `armar_hoy` repartido en funciones chicas (`_estado`, `_sesion`, `_semana`, `_ajuste_de_ritmo`), cada una ≤ 8 de complejidad. Formato de ritmo `m:ss` con un helper.
- [ ] **Paso 5:** `uv run pytest -v` → verde; simplificar y volver a correr.
- [ ] **Paso 6:** commit `Arma la respuesta de /hoy con reglas, plan y clima`.

### Tarea 5: Endpoint

**Files:** Modify `app/main.py`; Test `tests/test_endpoint_hoy.py`

**Interfaces:**
- Consumes: `armar_hoy` (T4), `leer_metricas`, `km_corridos_por_dia` (T3), `ClimaOpenMeteo`, `ErrorClima`, `zona_por_defecto`, `url_postgres`.
- Produces: `GET /hoy?lat=<float -90..90>&lon=<float -180..180>`. Ambos o ninguno; si viene solo uno → 422. Dependencias reemplazables en tests: `obtener_conexion()`, `obtener_clima()` (devuelve cliente con `pronostico_por_hora`) y `obtener_ahora() -> datetime`.
- Si `ErrorClima` → se arma con `horas_clima=None`. Cualquier otro error (base caída) no se atrapa.

- [ ] **Paso 1: tests que fallan** con `TestClient` y `app.dependency_overrides` (conexión a la fixture de schema temporal, clima falso, ahora fijo): `test_hoy_devuelve_el_contrato` (claves `fecha, estado, veredicto, sesion, gimnasio, semana, clima`), `test_sin_ubicacion_usa_la_zona_por_defecto` (el clima falso recibe las coordenadas del `.env`), `test_usa_lat_y_lon_del_pedido`, `test_lat_sin_lon_da_422`, `test_lat_fuera_de_rango_da_422`, `test_clima_caido_responde_200_con_clima_nulo`, `test_sin_metricas_responde_200_sin_datos`.
- [ ] **Paso 2:** correr → FALLA con 404 (la ruta no existe).
- [ ] **Paso 3:** implementar la ruta con `fastapi.Depends`; la conexión se abre y cierra por pedido. Los tests de base se saltan sin `DATABASE_URL`, como los de 1.2.
- [ ] **Paso 4:** `uv run --env-file .env pytest`, `uv run ruff check`, `uv run vulture` → todo verde. Probar a mano: `uv run --env-file .env uvicorn app.main:app` y `curl 127.0.0.1:8000/hoy` contra la base real sincronizada.
- [ ] **Paso 5:** commit `Agrega el endpoint GET /hoy`.

### Tarea 6: Cierre

- [ ] Correr `/revisar` y corregir los bloqueantes.
- [ ] Actualizar `notas/PLAN.md` (1.5 ✅ con evidencia, próximo paso) y `notas/decisiones.md` (peor hora del día, forma de `estado`/`semana`/`ajuste`, `datetime.now()` local, fixture movida a `conftest.py`, 0 km resuelto).
- [ ] Issue y PR en `panel-api` con la plantilla de `.github/`; pegar la salida de los controles.

## Autorrevisión
- Cobertura: contrato de §7 (`/hoy`), `?lat&lon`, plan semanal fijo, reglas 1.4, peor hora, fallo de clima y de datos, arreglo de 0 km. Cada punto tiene tarea.
- Consistencia de nombres: `clima_del_dia` / `sensacion_peor_hora` (T2) los usa `armar_hoy` (T4); `leer_metricas` y `km_corridos_por_dia` (T3) los usa el endpoint (T5).
- Fuera de alcance: openGym real, `estado` del gimnasio, plan semanal en base.
