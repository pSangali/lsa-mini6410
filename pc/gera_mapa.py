# Gera mapa-mundo.png (480x187, equiretangular, lat 82N..58S) a partir do Natural Earth 110m (dominio publico).
# Uso: python3 gera_mapa.py land.geojson
import json, sys, pygame
W, H, LAT_N, LAT_S, K = 480, 187, 82.0, -58.0, 4
OCEANO, GRADE, TERRA, COSTA = (8, 14, 28), (16, 26, 46), (30, 44, 70), (64, 92, 136)
def xy(lon, lat):
    return ((lon + 180) / 360.0 * W * K, (LAT_N - lat) / (LAT_N - LAT_S) * H * K)
pygame.init()
s = pygame.Surface((W * K, H * K)); s.fill(OCEANO)
for lon in range(-180, 181, 30):
    pygame.draw.line(s, GRADE, xy(lon, LAT_N), xy(lon, LAT_S), K)
for lat in range(-30, 81, 30):
    pygame.draw.line(s, GRADE, xy(-180, lat), xy(180, lat), K)
pygame.draw.line(s, (22, 36, 62), xy(-180, 0), xy(180, 0), K)   # equador um pouco mais forte
for f in json.load(open(sys.argv[1]))["features"]:
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for p in polys:
        anel = [xy(lon, lat) for lon, lat in p[0]]
        if len(anel) > 2:
            pygame.draw.polygon(s, TERRA, anel)
            pygame.draw.lines(s, COSTA, True, anel, K)
pygame.image.save(pygame.transform.smoothscale(s, (W, H)), "mapa-mundo.png")
print("ok")
