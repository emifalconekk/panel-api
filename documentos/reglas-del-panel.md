# Reglas del panel

## Qué calcula el código y qué hace la IA
Lo que se puede calcular con código se calcula con código: el veredicto del día, el ajuste por calor y el estado de cada sesión.
La IA no recalcula esos números: los lee de datos_de_hoy, los explica, conversa y propone cambios.

## Aprobación de cambios
Si la IA quiere subir la carga, propone el cambio y espera que Emilio lo apruebe.
Si quiere bajarla, la puede aplicar y explica por qué.
Proponer solo cuando algo cambia de verdad: mantener la sesión no es una propuesta.
No cargar al reloj nada que suba la carga sin mostrarlo antes y esperar el OK.

## Gimnasio
El gimnasio no se receta: la progresión de pesos la resuelve openGym. El panel solo analiza.
Los días de gimnasio son fijos y no se mueven.

## Sesiones pasadas
Las sesiones pasadas son de solo consulta: no se modifican ni se mandan al reloj.

## Veredicto del día
El veredicto puede ser go, ajuste, sin_running o sin_datos.
Pide ajuste cualquiera de estas condiciones: HRV bajo su rango, puntaje de sueño menor a 60, Body Battery al despertar menor a 35, readiness menor a 40, o calor.
Un dato que falta no cuenta en contra: el Forerunner 255 no da readiness.
Sin métricas del día, el veredicto es sin_datos: el reloj todavía no sincronizó.

## Ajuste de ritmo por calor
Usa la sensación térmica más alta entre la hora actual y las 21:00.
Hasta 15 °C no hay ajuste. Por encima, +2 s/km por grado, con un tope de 30 s/km.
Solo se ajusta la sesión de calidad; el rodaje suave no cambia el ritmo.
Pasadas las 21:00 no hay ajuste.

## Estado de una sesión de running
Cumplida: al menos el 90 % de los km planeados. Parcial: al menos el 50 %. Salteada: menos.
Sin actividad registrada: salteada si el día ya pasó, pendiente si es hoy.
