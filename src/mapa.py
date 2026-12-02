import json
import unicodedata
import networkx as nx
from typing import Any


class ParadaInexistente(Exception):
    pass


def norm_palabra(palabra: str) -> str:

    # Normalizar palabra, entera en minusculas y quitando tildes
    palabra = palabra.strip().lower()
    nfd = unicodedata.normalize("NFD", palabra)
    return nfd.encode("ascii", "ignore").decode("utf-8")


class Mapa():

    def __init__(self, metro_fl: str = "", lines_fl: str = "") -> None:

        self.metro_fl = metro_fl if metro_fl else "data/metro_data.json"
        self.lines_fl = lines_fl if lines_fl else "data/lines_data.json"

        self.grafo: nx.Graph = None
        self.metro_dct: dict[str, Any] = None
        self.lines_dct: dict[str, Any] = None
        self.paradas: dict[str, str] = dict()

    def calcular_distancia(self, nodo_1: str, nodo_2: str) -> float:

        # Conversion de grados (coordenadas reales) a km
        x1 = self.grafo.nodes[nodo_1]["pos"][0] * 100
        y1 = self.grafo.nodes[nodo_1]["pos"][1] * 111.1
        x2 = self.grafo.nodes[nodo_2]["pos"][0] * 100
        y2 = self.grafo.nodes[nodo_2]["pos"][1] * 111.1

        # Formula de la distancia (modulo de un vector)
        return ((x2 - x1)**2 + (y2 - y1)**2) ** 0.5

    def calcular_peso(self, nodo_1: str, nodo_2: str, hora: str, dia: str, adicional: dict[str, bool]) -> float:

        hh = int(hora.split(":")[0])
        mm=int (hora.split(":")[1])
        dd_norm = norm_palabra(dia)
        if adicional["festivo"]:
            dd = "domingo"
        else:
            dd = dd_norm if dd_norm in ("sabado", "domingo") else "semana"

        id_1 = nodo_1.split("_")[0]
        id_2 = nodo_2.split("_")[0]
        parada_1 = self.metro_dct[id_1]
        parada_2 = self.metro_dct[id_2]

        if self.adicional["disab"] and (not parada_1["accesible"] or not parada_2["accesible"]):
            if id_1 == id_2 or (4 in parada_1["linea"]) != (4 in parada_2["linea"]):
                return 999

        # Intercambio bus - metro
        if 4 in parada_1["linea"] and 4 not in parada_2["linea"]:
            tiempo_frecuencia = self.lines_dct["frecuencias"][str(parada_2["linea"][0])][dd][hh]
            tiempo_frecuencia = tiempo_frecuencia-(mm%tiempo_frecuencia)
            return parada_1["transbordo"]+tiempo_frecuencia
        # Intercambio metro - bus
        if 4 not in parada_1["linea"] and 4 in parada_2["linea"]:
            return parada_2["transbordo"]

        # Viaje entre 2 buses
        if 4 in parada_1["linea"] and 4 in parada_2["linea"]:
            tiempo_frecuencia = self.lines_dct["frecuencias"]["4"][dd][hh]
            tiempo_frecuencia -= mm % tiempo_frecuencia
            tiempo_frecuencia*=1.5 if adicional["lluvia"] else 1 # Si llueve los buses tardan más
            return tiempo_frecuencia + min(self.lines_dct["viaje_bus"][id_1]*(1.3 if adicional["lluvia"] else 1), self.lines_dct["viaje_bus"][id_2]*(1.3 if adicional["lluvia"] else 1))

        # Intercambio de metro
        if id_1==id_2:
            tiempo_frecuencia= self.lines_dct["frecuencias"][nodo_2.split("_")[1]][dd][hh]
            tiempo_frecuencia= tiempo_frecuencia-(mm%tiempo_frecuencia)
            return tiempo_frecuencia+parada_1["transbordo"]

        # Transicion normal de 2 paradas de metro
        distancia = self.calcular_distancia(nodo_1, nodo_2)
        velocidad = 30
        peso = (distancia / velocidad) * 60
        return peso

    def heuristica(self, nodo: str, destino: str) -> float:

        # Calculo de la distancia desde el nodo actual al destino final
        distancia = self.calcular_distancia(nodo, destino)
        velocidad = 40
        return (distancia / velocidad) * 60

    def _resolver_parada_accesible(self, pid: str) -> str:
        atrib = self.metro_dct[pid]
        if atrib["accesible"]:
            return pid

        #Si tiene una parada de bus accesible
        for conx_id in atrib["conexiones"]:
            conx = self.metro_dct[str(conx_id)]
            if 4 in conx["linea"] and conx["accesible"]:
                return str(conx_id)

        #Si no tiene bus asociado
        x1 = atrib["coordx"] * 111.1
        y1 = atrib["coordy"] * 100
        accesibles = [k for k, v in self.metro_dct.items() if v["accesible"]]

        return min(
            accesibles,
            key=lambda k: ((self.metro_dct[k]["coordx"] * 111.1 - x1) ** 2
                           + (self.metro_dct[k]["coordy"] * 100 - y1) ** 2) ** 0.5
        )

    def a_estrella(self, origen: str, destino: str, hora: str, dia: str, adicional: dict[str, bool]) -> tuple[list[str], float, tuple[list[str], list[str]]]:
        self.adicional=adicional
        origen = norm_palabra(origen)
        destino = norm_palabra(destino)

        # Por la forma del grafo, puede haber varios origenes o destinos compatibles (para paradas
        # con transbordo de metro o de bus)
        posib_origenes = list()
        posib_destinos = list()
        id_orig_orig = None
        id_dest_orig = None
        for id, atrib in self.metro_dct.items():
            name = atrib["nombre"]

            if name == origen:
                id_orig_orig = id
                id_real = self._resolver_parada_accesible(id) if adicional["disab"] else id
                atrib_real = self.metro_dct[id_real]
                posib_origenes = (
                    [f"{id_real}_{lin}" for lin in atrib_real["linea"]]
                    if len(atrib_real["linea"]) > 1 else [id_real]
                )
            if name == destino:
                id_dest_orig = id
                id_real = self._resolver_parada_accesible(id) if adicional["disab"] else id
                atrib_real = self.metro_dct[id_real]
                posib_destinos = (
                    [f"{id_real}_{lin}" for lin in atrib_real["linea"]]
                    if len(atrib_real["linea"]) > 1 else [id_real]
                )
            if posib_origenes and posib_destinos:
                break

        if not posib_origenes:
            raise ParadaInexistente(f"Parada de origen '{origen}' no existe")
        if not posib_destinos:
            raise ParadaInexistente(f"Parada de destino '{destino}' no existe")

        # Se calculan todas las posibles rutas
        res = list()
        for orig in posib_origenes:
            for dest in posib_destinos:
                # La funcion astar recibe una funcion heuristica y peso, asi que
                # f(x) = g(x) + h(x) se calcula en cada iteracion
                ruta = nx.astar_path(self.grafo, orig, dest, heuristic=self.heuristica,
                                     weight=lambda n1, n2, d: self.calcular_peso(n1, n2, hora, dia, adicional))
                # Para calcular el tiempo hay que recalcular los pesos de cada par de nodos (i, i+1)
                # (zip consigue que no haya desbordamiento aunque ruta[1:] es 1 elem mas corto)
                tiempo = sum(self.calcular_peso(n1, n2, hora, dia, adicional) for n1, n2 in zip(ruta, ruta[1:]))
                res.append((ruta, tiempo))

        # Se retorna la ruta mas corta de entre todas las calculadas
        ruta_opt, tiempo_opt = min(res, key=lambda x: x[1])

        tramo_orig: list[str] = list()
        if adicional["disab"] and id_orig_orig and id_orig_orig != ruta_opt[0].split("_")[0]:
            atrib_orig = self.metro_dct[id_orig_orig]
            nodo_orig_orig = (
                f"{id_orig_orig}_{atrib_orig['linea'][0]}"
                if len(atrib_orig["linea"]) > 1 else id_orig_orig
            )
            tramo_orig = nx.shortest_path(self.grafo, nodo_orig_orig, ruta_opt[0])

        tramo_dest: list[str] = list()
        if adicional["disab"] and id_dest_orig and id_dest_orig != ruta_opt[-1].split("_")[0]:
            atrib_dest = self.metro_dct[id_dest_orig]
            nodo_dest_orig = (
                f"{id_dest_orig}_{atrib_dest['linea'][0]}"
                if len(atrib_dest["linea"]) > 1 else id_dest_orig
            )
            tramo_dest = nx.shortest_path(self.grafo, ruta_opt[-1], nodo_dest_orig)

        return ruta_opt, tiempo_opt, (tramo_orig, tramo_dest)

    def construir_grafo(self) -> None:

        # Cargar el dict de datos en la clase
        with open(self.metro_fl) as fl:
            self.metro_dct = json.load(fl)
        # Cargar el dict de frecuencias en la clase
        with open(self.lines_fl) as fl:
            self.lines_dct = json.load(fl)

        self.grafo = nx.Graph()
        for parada in self.metro_dct.values():
            parada_norm = norm_palabra(parada["nombre"])
            self.paradas[parada_norm] = parada["nombre"]
            parada["nombre"] = parada_norm


        # Añadir todas las paradas como nodos (y aristas de transbordos)
        for pid, parada in self.metro_dct.items():
            coord = (parada["coordx"], parada["coordy"])
            # Si tiene mas de una linea -> es un transbordo
            if len(parada["linea"]) > 1:
                # Añadir un nodo de la forma: "id_numlinea" por cada linea
                for lin in parada["linea"]:
                    nom = f"{pid}_{lin}"
                    self.grafo.add_node(nom, pos=coord)
                # Añadir las conexiones (transbordos) entre los nodos
                for i in range(len(parada["linea"])):
                    nom0 = f"{pid}_{parada["linea"][i]}"
                    for j in range(i + 1, len(parada["linea"])):
                        nom1 = f"{pid}_{parada["linea"][j]}"
                        self.grafo.add_edge(nom0, nom1)
            # Si no, parada normal
            else:
                self.grafo.add_node(str(pid), pos=coord)

        # Añadir todas las conexiones entre paradas como aristas
        for pid, parada in self.metro_dct.items():
            # var que guarda si la parada 1 es transbordo
            es_tras = len(parada["linea"]) > 1
            for conx_id in parada["conexiones"]:
                conx_parada = self.metro_dct[str(conx_id)]
                # var que guarda si la parada 2 es transbordo
                conx_es_tras = len(conx_parada["linea"]) > 1

                # Si alguno es transbordo, enlazar los nodos correspondientes,
                # sino un solo enlaze normal
                if es_tras or conx_es_tras:
                    for lin_1 in parada["linea"]:
                        nom0 = f"{pid}_{lin_1}" if es_tras else str(pid)
                        for lin_2 in conx_parada["linea"]:
                            if lin_1 != lin_2:
                                continue
                            nom1 = f"{conx_id}_{lin_2}" if conx_es_tras else str(conx_id)
                            self.grafo.add_edge(nom0, nom1)
                else:
                    self.grafo.add_edge(str(pid), str(conx_id))

