# Gera mapa-rs.png (250x190): RS e SC em volta de Porto Alegre, a partir do Natural Earth 10m (dominio publico).
# Uso: python3 gera_mapa_rs.py <pasta com ne_10m_land/lakes/admin_1_states_provinces_lines .geojson>
# Os limites aqui tem que ser os mesmos de MAPA_RS_* no lsa.py.
import json, math, os, sys, pygame
W, H, K = 250, 190, 4
LON_O, LON_L = -56.0, -46.0
LAT_C = -29.6
PX_LON = W / (LON_L - LON_O)
PX_LAT = PX_LON / math.cos(math.radians(LAT_C))
LAT_N = LAT_C + H / PX_LAT / 2
LAT_S = LAT_C - H / PX_LAT / 2
print("lat %.3f .. %.3f" % (LAT_N, LAT_S))
OCEANO, TERRA, COSTA, AGUA, DIVISA = (8, 14, 28), (30, 44, 70), (64, 92, 136), (12, 22, 42), (52, 70, 104)
def xy(lon, lat):
    return ((lon - LON_O) * PX_LON * K, (LAT_N - lat) * PX_LAT * K)
def dentro(coords):
    lons = [c[0] for c in coords]; lats = [c[1] for c in coords]
    return max(lons) > LON_O - 1 and min(lons) < LON_L + 1 and max(lats) > LAT_S - 1 and min(lats) < LAT_N + 1
def aneis(g):
    if not g:
        return []
    if g["type"] == "Polygon":
        return [g["coordinates"]]
    if g["type"] == "MultiPolygon":
        return g["coordinates"]
    return []
def linhas(g):
    if not g:
        return []
    if g["type"] == "LineString":
        return [g["coordinates"]]
    if g["type"] == "MultiLineString":
        return g["coordinates"]
    return []
pygame.init()
s = pygame.Surface((W * K, H * K)); s.fill(OCEANO)
pasta = sys.argv[1]
for f in json.load(open(os.path.join(pasta, "ne_10m_land.geojson")))["features"]:
    for p in aneis(f["geometry"]):
        if dentro(p[0]):
            pts = [xy(*c[:2]) for c in p[0]]
            pygame.draw.polygon(s, TERRA, pts)
            pygame.draw.lines(s, COSTA, True, pts, K)
for f in json.load(open(os.path.join(pasta, "ne_10m_lakes.geojson")))["features"]:
    for p in aneis(f["geometry"]):
        if dentro(p[0]):
            pts = [xy(*c[:2]) for c in p[0]]
            pygame.draw.polygon(s, AGUA, pts)
            pygame.draw.lines(s, COSTA, True, pts, max(1, K // 2))
for f in json.load(open(os.path.join(pasta, "ne_10m_admin_1_states_provinces_lines.geojson")))["features"]:
    for l in linhas(f["geometry"]):
        if dentro(l):
            pygame.draw.lines(s, DIVISA, False, [xy(*c[:2]) for c in l], max(1, K // 2))
pygame.image.save(pygame.transform.smoothscale(s, (W, H)), "mapa-rs.png")
print("ok")
