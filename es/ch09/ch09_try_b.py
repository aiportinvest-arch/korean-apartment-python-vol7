"""Complemento del capítulo 9: algunas filas de las estadísticas Onbid por uso que lee la pantalla de venta pública
(año 2025 completo, bienes embargados vendidos por KAMCO), para ver en qué difiere la 'proporción media de adjudicación'
(media de las proporciones por bien) de la 'razón de totales' (suma de precios de adjudicación / suma de avalúos).
Los valores son filas del archivo del sitio kr_onbid_stats.json (a octubre de 2026), copiadas sin cambios."""
from decimal import Decimal, ROUND_HALF_UP


def p1(v):
    """Redondear a un decimal como la pantalla (toLocaleString) (62.55 -> 62.6)."""
    return str(Decimal(str(v)).quantize(Decimal("0.1"), ROUND_HALF_UP))

# uso: (lotes, ofertas, vendidos, % vendido, ofertas por venta, % medio sobre avalúo, % medio sobre mínimo,
#       suma de avalúos, suma de mínimos, suma de precios de adjudicación)
ROWS = {
    "Todos":                    (14314, 18122, 8793, 61.43, 2.06, 57.09, 111.23, 1790438884914, 614570872000, 675571821005),
    "Edificios residenciales":  (2770, 4149, 1564, 56.46, 2.65, 64.26, 110.67, 405262074841, 221314694000, 237695480474),
    "Apartamento":              (852, 2025, 523, 61.38, 3.87, 76.44, 107.32, 163084656350, 123066149000, 130587145676),
    "Adosadas y multiplex":     (682, 777, 375, 54.99, 2.07, 60.74, 112.55, 83221262000, 34342671000, 37875387471),
    "Unifamiliar y multifam.":  (414, 471, 279, 67.39, 1.69, 55.62, 111.35, 69108373736, 27721428000, 29997919960),
    "Comercio y oficinas":      (77, 43, 31, 40.26, 1.39, 48.54, 106.88, 2892100000, 586456000, 669899730),
    "Terreno edificable":       (857, 1360, 655, 76.43, 2.08, 62.55, 111.08, 376295635208, 93682293000, 103001942096),
}

print("| Uso | Vendidos | Proporción media | Razón de totales | Mínimos/avalúos | Control % vendido | Control ofertas/venta |")
print("|---|---:|---:|---:|---:|---:|---:|")
for name, (listed, bids, won, rate, comp, avg_a, avg_l, a_sum, l_sum, w_sum) in ROWS.items():
    tag = " (muestra chica)" if won < 30 else ""  # misma regla que la línea 59 de pubauction.html
    print(f"| {name} | {won:,}{tag} | {p1(avg_a)}% | {w_sum / a_sum * 100:.1f}% | {l_sum / a_sum * 100:.1f}% "
          f"| {won / listed * 100:.2f}% | {bids / won:.2f} |")

tot = ROWS["Todos"]
print(f"\nTodos: proporción media {tot[5]:.2f}%, pero precios de adjudicación / avalúos = {tot[9] / tot[7] * 100:.2f}%")
print(f"Todos: media sobre el mínimo {tot[6]:.2f}% / precios de adjudicación / mínimos = {tot[9] / tot[8] * 100:.2f}%")
print("-> Cuanto más baja la proporción a la que se venden los bienes grandes, más cae la razón de totales bajo la media.")

# Un punto del gráfico diagonal = (mínimos/avalúos, proporción media): los dos ejes se definen de forma distinta.
apt = ROWS["Apartamento"]
x, y = apt[8] / apt[7] * 100, apt[5]
print(f"\nPunto de apartamentos: x = {x:.1f}% (razón de totales), y = {p1(y)}% (media por bien) -> misma definición: y = {apt[9] / apt[7] * 100:.1f}%")

# Tres bienes inventados reproducen la diferencia entre las dos medidas (valores de ejemplo)
items = [(10e8, 4.0e8), (2e8, 1.6e8), (1e8, 0.9e8)]   # (avalúo, precio de adjudicación)
avg = sum(w / a for a, w in items) / len(items) * 100
agg = sum(w for _, w in items) / sum(a for a, _ in items) * 100
print(f"\n[3 bienes de ejemplo] proporciones {[round(w / a * 100) for a, w in items]}% -> media {avg:.1f}%, razón de totales {agg:.1f}%")
