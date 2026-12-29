"""Capítulo 2: las funciones de series del módulo común (lastValue, yoy), la media de 3 años de la pantalla de compra,
el redondeo de defaultsFor() y la suma 'solo filas de total provincial' de unsoldNational(), reescritos con la biblioteca estándar.
Los valores se copian de los datos que muestran las pantallas de septiembre de 2026."""

def last_value(months, values):                      # lastValue de common_kr.js: salta las celdas vacías del final
    for i in range(len(values) - 1, -1, -1):
        if values[i] is not None: return values[i], months[i], i
    return None

def yoy(months, values):                             # último valor contra 12 celdas antes
    l = last_value(months, values)
    if not l: return None
    prev = values[l[2] - 12] if l[2] - 12 >= 0 else None
    return (l[0] / prev - 1) * 100 if prev else None

def avg3(months, values):                            # purchase.html: tasa anual compuesta contra 36 celdas antes
    l = last_value(months, values); back = values[l[2] - 36] if l[2] - 36 >= 0 else None
    return (pow(l[0] / back, 1 / 3) - 1) * 100 if back else None

def krw(won):                                        # la pantalla redondea a unidades de KRW 10,000; aquí en millones
    man = round(won / 1e4)
    return "KRW " + f"{man / 100:,.2f}".rstrip("0").rstrip(".") + " millones"

# 1) Columna hecha a mano: 41 meses desde junio de 2022, sube 0.3% al mes, el último (octubre de 2025) sin publicar
months = [f"{2022 + (5 + k) // 12}{(5 + k) % 12 + 1:02d}" for k in range(41)]
values = [round(100 * 1.003 ** k, 3) for k in range(40)] + [None]
v, ym, i = last_value(months, values)
print(f"Columna hecha a mano: último valor {v} ({ym[:4]}-{ym[4:]}, celda {i}), {values.count(None)} celda vacía omitida")
print(f"  variación de 1 año {yoy(months, values):+.2f}%, media de 3 años {avg3(months, values):+.2f}% (= 1.003^12 - 1 = {(1.003 ** 12 - 1) * 100:.2f}%)")

# 2) Tres puntos del índice de precios de venta de Seúl (septiembre de 2026, 12 y 36 meses antes)
seoul = {"last": 103.091805552936, "m12": 92.2761532422324, "m36": 83.1256832107918}
y1 = (seoul["last"] / seoul["m12"] - 1) * 100; g3 = (pow(seoul["last"] / seoul["m36"], 1 / 3) - 1) * 100
print(f"\nSeúl: variación de 1 año {y1:+.2f}% / media de 3 años {g3:+.1f}% (valor pasado, no un pronóstico)")

# 3) defaultsFor: precio mediano (miles de KRW) x 1000, jeonse = round(precio x razón / 100), casillas en pasos de KRW 1 millón
for name, med, ratio in (("Todo el país", 329000, 69.2674893000341), ("Seúl", 1086000, 51.3413743149171)):
    price = med * 1000; jeonse = round(price * ratio / 100)
    P, J = round(price / 1e4 / 100) * 100, round(jeonse / 1e4 / 100) * 100
    print(f"{name}: precio {krw(price)}, jeonse {krw(jeonse)} -> casillas {P:,} / {J:,} (KRW 10,000)"
          f" · razón en la línea de nota {J / P * 100:.1f}% (estadística {ratio:.1f}%)")

# 4) Viviendas sin vender: sumar solo las filas de total provincial. Gwangju y Jeonnam comparten una fila
unsold = {"Seoul>total": 996, "Gyeonggi>total": 13802, "Incheon>total": 3259, "Busan>total": 6928, "Daegu>total": 3889, "Daejeon>total": 2329, "Ulsan>total": 1728,
          "Sejong>total": 43, "Gangwon>total": 2743, "Chungbuk>total": 1158, "Chungnam>total": 9209, "Jeonbuk>total": 1611, "Gyeongbuk>total": 5722, "Gyeongnam>total": 5819,
          "Jeju>total": 3251, "Jeonnam-Gwangju>total": 3454, "Seoul>Gangnam area": 300, "Gyeonggi>Gyeongbu1>total": 1200}   # las dos últimas filas son valores inventados para mostrar el filtro
rows = [(k, x) for k, x in unsold.items() if k.endswith(">total") and len(k.split(">")) == 2]
print(f"\nViviendas sin vender en el país (suma de {len(rows)} filas de total provincial) {sum(x for _, x in rows):,}")
table17 = sum(x for k, x in rows if k != "Jeonnam-Gwangju>total") + 3454 * 2
print(f"Sumando tal cual las 17 celdas de sin vender de la tabla provincial del inicio: {table17:,} (los 3,454 de Gwangju y Jeonnam contados dos veces)")

# 5) Panel 06 del tablero: precio de compra x (índice actual / índice del mes de compra)
buy, i0, i1 = 5e8, 107.491307348004, 101.180855259961
now = buy * i1 / i0
print(f"\nKRW 500 millones en octubre de 2022 -> según el índice nacional, hoy unos {krw(now)} ({(now / buy - 1) * 100:+.1f}%)")
