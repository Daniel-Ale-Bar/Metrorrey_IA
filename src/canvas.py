import customtkinter as ctk

from .mapa import Mapa


class Canvas(ctk.CTkCanvas):

    def __init__(self, master: ctk.CTkFrame, mapa: Mapa):
        super().__init__(master)
        self.mapa = mapa

        self.margen = 20 # Separacion de pintado, para que el mapa no se salga
        self.radio = 7 # Radio del circulo que representa las paradas
        self.ruta: list[str] = None
        self.coords: list[tuple[int, int, str]] = list() # Lista de coordenadas equivalentes en canvas (x,y) y nombres
        self.tramo_no_acc: list[str] = None

        # Con configure, se ejecuta la funcion de act_mapa siempre que se modifique Canvas
        self.bind("<Configure>", lambda ev: self.act_mapa())

        # Motion detecta la posicion del raton, para imprimir el nombre de cada parada
        # Leave detecta cuando no esta dentro del canvas y se borra el nombre
        self.nombrecito = ctk.CTkLabel(self, text="", fg_color="#AAAAAA", corner_radius=8, height=20)
        self.bind("<Motion>", lambda ev: self._mostrar_nombre(ev))
        self.bind("<Leave>", lambda ev: self.nombrecito.place_forget())

    def _mostrar_nombre(self, event) -> None:
        rad = self.radio + 5
        brk = False
        for cor in self.coords:
            cx = cor[0]
            cy = cor[1]
            tam_letra = 12 if self.winfo_toplevel().tam_movil else 20
            if event.x >= cx - rad and event.x <= cx + rad and event.y >= cy - rad and event.y <= cy + rad:
                nom = self.mapa.paradas[cor[2]]
                self.nombrecito.configure(text=nom, font=("Arial", tam_letra))
                # Estas 4 se veian mal por los bordes
                if cor[2] == "talleres":
                    self.nombrecito.place(x=cx, y=cy - 30)
                elif cor[2] == "sendero":
                    self.nombrecito.place(x=cx - 30, y=cy + 10)
                elif cor[2] in ("exposicion", "lerdo de tejada"):
                    self.nombrecito.place(x=cx - 65, y=cy - 30)
                else:
                    self.nombrecito.place(x=cx - 30, y=cy - 30)
                self.nombrecito.lift() # Poner al frente, para que se vea
                brk = True
                break
        if not brk:
            self.nombrecito.place_forget()

    def act_mapa(self) -> None:
        self.delete("all")
        self.coords = list()

        propx = self._proporcion_x()
        propy = self._proporcion_y()

        for ed in self.mapa.grafo.edges:
            id_1 = ed[0].split("_")[0]
            parada_1 = self.mapa.metro_dct[id_1]
            x1 = parada_1["coordx"] * propx[0] + propx[1]
            y1 = parada_1["coordy"] * propy[0] + propy[1]

            id_2 = ed[1].split("_")[0]
            parada_2 = self.mapa.metro_dct[id_2]
            x2 = self.mapa.metro_dct[id_2]["coordx"] * propx[0] + propx[1]
            y2 = self.mapa.metro_dct[id_2]["coordy"] * propy[0] + propy[1]

            lin = parada_1["linea"]
            color = self._get_color(lin[0] if len(lin) == 1 else parada_2["linea"][0])
            self.create_line(x1, y1, x2, y2, width=self.radio / 2, fill=color)

        for parada in self.mapa.metro_dct.values():

            cx = parada["coordx"] * propx[0] + propx[1]
            cy = parada["coordy"] * propy[0] + propy[1]
            self.coords.append(tuple((cx, cy, parada["nombre"])))

            lin = parada["linea"]
            color = self._get_color(lin[0])
            if (len(lin) == 1):
                self.create_aa_circle(cx, cy, self.radio + 1, fill="black")
                self.create_aa_circle(cx, cy, self.radio, fill=color)
            else:
                self.create_arc(cx - self.radio, cy - self.radio, cx + self.radio, cy + self.radio,start=45, extent=180, fill=color, style="chord")
                color = self._get_color(lin[1])
                self.create_arc(cx - self.radio, cy - self.radio, cx + self.radio, cy + self.radio, start=225, extent=180, fill=color, style="chord")

        if self.ruta:
            self.pintar_ruta(self.ruta, self.tramo_no_acc, limpiar=False)

    def pintar_ruta(self, ruta, tramo_no_acc: tuple[list[str], list[str]] | None = None, limpiar: bool = True) -> None:
        self.ruta = ruta
        self.tramo_no_acc = tramo_no_acc
        if limpiar:
            self.act_mapa()
            return

        tramo_orig, tramo_dest = tramo_no_acc if tramo_no_acc else (None, None)

        propx = self._proporcion_x()
        propy = self._proporcion_y()
        rad = self.radio
        color = "#55ccff"

        # Bucle que pinta nodos y aristas de la ruta en color azul clarito
        id = None
        for i in range(len(ruta)):
            id = ruta[i].split("_")[0] if id is None else id_nxt
            parada = self.mapa.metro_dct[id]

            cx = parada["coordx"] * propx[0] + propx[1]
            cy = parada["coordy"] * propy[0] + propy[1]

            # Para las aristas se necesita el nodo siguiente
            if i < len(ruta) - 1:
                id_nxt = ruta[i + 1].split("_")[0]
                parada = self.mapa.metro_dct[id_nxt]
                cx_nxt = parada["coordx"] * propx[0] + propx[1]
                cy_nxt = parada["coordy"] * propy[0] + propy[1]

                self.create_line(cx, cy, cx_nxt, cy_nxt, width=rad - rad // 6, fill=color)

            # Paradas (nodos) de la ruta, el primero y el ultimo mas grandes
            if ((i == 0 and not tramo_orig) or (i == len(ruta) - 1 and not tramo_dest)):
                self.create_aa_circle(cx, cy, rad + rad // 3, fill=color)
                self.create_aa_circle(cx, cy, rad - rad // 2, fill="white")
            else:
                self.create_aa_circle(cx, cy, rad + rad // 6, fill=color)
                self.create_aa_circle(cx, cy, rad - rad // 3, fill="white")

        # Bucle que pinta los nombres de las paradas de las rutas (posterior para pintar encima)
        for i in range(len(ruta)):
            id = ruta[i].split("_")[0]
            parada = self.mapa.metro_dct[id]

            cx = parada["coordx"] * propx[0] + propx[1]
            cy = parada["coordy"] * propy[0] + propy[1]

            # Parametros para controlar la visualizacion
            primer_ulti = (i == 0 and not tramo_orig) or (i == len(ruta) - 1 and not tramo_dest)
            tam = 2 if primer_ulti else 10
            grosor = "bold" if primer_ulti else ""
            sum_y = -15 if "bus" in parada["nombre"] else 15

            self.create_text(cx + 30, cy + sum_y, text=(parada["nombre"].upper()), font=("Arial", rad + rad // tam, grosor), angle="-20")

        # Bucle que pinta los nodos y aristas no accesibles en rojo
        color_no_acc = "#dd1010"
        if tramo_orig and len(tramo_orig) > 1:
            for i in range(len(tramo_orig) - 1):
                id_1 = tramo_orig[i].split("_")[0]
                id_2 = tramo_orig[i + 1].split("_")[0]
                p1 = self.mapa.metro_dct[id_1]
                p2 = self.mapa.metro_dct[id_2]

                x1 = p1["coordx"] * propx[0] + propx[1]
                y1 = p1["coordy"] * propy[0] + propy[1]
                x2 = p2["coordx"] * propx[0] + propx[1]
                y2 = p2["coordy"] * propy[0] + propy[1]

                self.create_line(x1, y1, x2, y2, width=rad - rad // 6, fill=color_no_acc, dash=(6, 4))

                if i > 0:
                    self.create_aa_circle(x1, y1, rad + rad // 6, fill=color_no_acc)
                    self.create_aa_circle(x1, y1, rad - rad // 3, fill="white")

            id_ini = tramo_orig[0].split("_")[0]
            parada_ini = self.mapa.metro_dct[id_ini]
            cx_ini = parada_ini["coordx"] * propx[0] + propx[1]
            cy_ini = parada_ini["coordy"] * propy[0] + propy[1]

            self.create_aa_circle(cx_ini, cy_ini, rad + rad // 3, fill=color_no_acc)
            self.create_aa_circle(cx_ini, cy_ini, rad - rad // 2, fill="white")
            self.create_text(cx_ini + 30, cy_ini + 15, text=f"{parada_ini['nombre'].upper()} (SIN ACCESIBILIDAD)", fill="#bb0000", font=("Arial", rad + rad // 3, "bold"))

        if tramo_dest and len(tramo_dest) > 1:
            for i in range(len(tramo_dest) - 1):
                id_1 = tramo_dest[i].split("_")[0]
                id_2 = tramo_dest[i + 1].split("_")[0]
                p1 = self.mapa.metro_dct[id_1]
                p2 = self.mapa.metro_dct[id_2]

                x1 = p1["coordx"] * propx[0] + propx[1]
                y1 = p1["coordy"] * propy[0] + propy[1]
                x2 = p2["coordx"] * propx[0] + propx[1]
                y2 = p2["coordy"] * propy[0] + propy[1]

                self.create_line(x1, y1, x2, y2, width=rad - rad // 6, fill=color_no_acc, dash=(6, 4))

                if i > 0:
                    self.create_aa_circle(x1, y1, rad + rad // 6, fill=color_no_acc)
                    self.create_aa_circle(x1, y1, rad - rad // 3, fill="white")

            id_fin = tramo_dest[-1].split("_")[0]
            parada_fin = self.mapa.metro_dct[id_fin]
            cx_fin = parada_fin["coordx"] * propx[0] + propx[1]
            cy_fin = parada_fin["coordy"] * propy[0] + propy[1]

            self.create_aa_circle(cx_fin, cy_fin, rad + rad // 3, fill=color_no_acc)
            self.create_aa_circle(cx_fin, cy_fin, rad - rad // 2, fill="white")
            self.create_text(cx_fin + 30, cy_fin + 15, text=f"{parada_fin['nombre'].upper()} (SIN ACCESIBILIDAD)", fill="#bb0000", font=("Arial", rad + rad // 3, "bold"))

    def cambiar_margenes(self, margen: int = -1, radio: int = -1) -> None:
        if margen != -1:
            self.margen = margen
        if radio != -1:
            self.radio = radio

    def _proporcion_x(self) -> tuple[float, float]:
        lst = [at["coordx"] for at in self.mapa.metro_dct.values()]
        m1 = min(lst)
        m2 = max(lst)
        izq = self.margen
        der = self.winfo_width() - self.margen
        x = (der - izq) / (m2 - m1)
        y = izq - m1 * x
        return (x, y)

    def _proporcion_y(self) -> tuple[float, float]:
        lst = [at["coordy"] for at in self.mapa.metro_dct.values()]
        m1 = min(lst)
        m2 = max(lst)
        arr = self.margen
        abj = self.winfo_height() - self.margen
        x = (abj - arr) / (m2 - m1)
        y = arr - m1 * x
        return (x, y)

    def _get_color(self, lin: int) -> str:
        color = "gray"
        match lin:
            case 1: color = "#ffbb00" # amarillo (linea 1)
            case 2: color = "#10dd10" # verde (linea 2)
            case 3: color = "#dd1010" # rojo (linea 3)
            case 4: color = "#0077aa" # azul (bus)
        return color