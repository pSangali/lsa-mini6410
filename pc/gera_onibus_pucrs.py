# Gera onibus-pucrs.json a partir do GTFS da EPTC (dadosabertos.poa.br, CC-BY):
# linhas que param no Paradao da PUC (Av. Ipiranga) em cada sentido e quantos minutos o
# onibus leva do inicio da linha ate a parada, por hora de saida (o transito muda isso).
# No GTFS da EPTC so os pontos de controle tem horario: a hora na PUC e interpolada pela
# distancia entre as paradas. A placa junta isso com a tabela horaria do dia (lsa-onibus).
# Uso: python3 gera_onibus_pucrs.py <pasta do gtfs descompactado>
import csv, json, math, os, sys, collections, statistics
g = sys.argv[1]
PARADAS = {"centro": ("2712", "Paradão da PUC", "sentido Centro"),
           "bairro": ("2723", "Paradão da PUC", "sentido Bairro")}
ler = lambda n: csv.DictReader(open(os.path.join(g, n), encoding="utf-8-sig"))
routes = {r["route_id"]: r for r in ler("routes.txt")}
trips = {r["trip_id"]: r for r in ler("trips.txt")}
stops = {r["stop_id"]: (float(r["stop_lat"]), float(r["stop_lon"])) for r in ler("stops.txt")}
alvo = {v[0]: k for k, v in PARADAS.items()}

def mins(h):
    h = h.strip()
    if not h:
        return None
    a, b, c = h.split(":"); return int(a) * 60 + int(b) + int(c) / 60.0

def dist(a, b):
    (la1, lo1), (la2, lo2) = stops[a], stops[b]
    k = math.cos(math.radians((la1 + la2) / 2))
    return math.hypot((lo2 - lo1) * k, la2 - la1) * 111.0

# 1a passada: viagens que passam no Paradao
servem = set(r["trip_id"] for r in ler("stop_times.txt") if r["stop_id"] in alvo)
# 2a passada: so as paradas dessas viagens
viagens = collections.defaultdict(list)
for r in ler("stop_times.txt"):
    if r["trip_id"] in servem:
        viagens[r["trip_id"]].append((int(r["stop_sequence"]), r["stop_id"], mins(r["departure_time"])))
# ponto de partida normal de cada linha/sentido: viagens de reforco que comecam no meio
# (ou na propria PUC) nao batem com o horario de largada da tabela e ficam de fora
partida = collections.defaultdict(collections.Counter)
for t, ps in viagens.items():
    ps.sort()
    tr = trips[t]
    partida[(tr["route_id"], tr["trip_headsign"])][ps[0][1]] += 1
por = collections.defaultdict(lambda: collections.defaultdict(list))
nomes = {}
for t, ps in viagens.items():
    tr = trips[t]
    if ps[0][1] != partida[(tr["route_id"], tr["trip_headsign"])].most_common(1)[0][0]:
        continue
    acum = [0.0]
    for i in range(1, len(ps)):
        acum.append(acum[-1] + dist(ps[i - 1][1], ps[i][1]))
    if ps[0][2] is None:
        continue
    horas = [m for _, _, m in ps if m is not None]
    if max(horas) - ps[0][2] < 10:
        continue                                   # viagem com hora de chegada = saida (erro no GTFS)
    for i, (seq, sid, m) in enumerate(ps):
        if sid not in alvo:
            continue
        if m is None:                              # interpola entre os pontos de controle vizinhos
            a = max((j for j in range(i) if ps[j][2] is not None), default=None)
            b = min((j for j in range(i + 1, len(ps)) if ps[j][2] is not None), default=None)
            if a is None or b is None or acum[b] == acum[a]:
                continue
            m = ps[a][2] + (ps[b][2] - ps[a][2]) * (acum[i] - acum[a]) / (acum[b] - acum[a])
        tr = trips[t]; ro = routes[tr["route_id"]]
        k = (alvo[sid], ro["route_short_name"], tr["trip_headsign"].upper())
        nomes[k] = ro["route_long_name"].strip()
        por[k][int(ps[0][2] // 60) % 24].append(m - ps[0][2])
saida = {}
for lado, (stop, nome, sentido) in PARADAS.items():
    linhas = []
    for k, horas in sorted(por.items()):
        if k[0] != lado:
            continue
        atraso = [None] * 24
        for h, v in horas.items():
            atraso[h] = int(round(statistics.median(v)))
        linhas.append({"linha": k[1], "sentido": k[2], "nome": nomes[k], "atraso": atraso})
    saida[lado] = {"parada": stop, "nome": nome, "sentido": sentido, "linhas": linhas}
json.dump({"fonte": "GTFS EPTC (dadosabertos.poa.br)", "paradas": saida}, open("onibus-pucrs.json", "w"),
          ensure_ascii=False, separators=(",", ":"))
for lado, p in saida.items():
    print(lado, [(l["linha"], l["sentido"][:12], l["atraso"][7], l["atraso"][18]) for l in p["linhas"]])
