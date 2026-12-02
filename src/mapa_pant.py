from datetime import datetime, timedelta
import customtkinter as ctk
from PIL import Image
import math

from .mapa import Mapa, ParadaInexistente, norm_palabra
from .canvas import Canvas

DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


class mapa_pant(ctk.CTkFrame):

    def __init__(self, master: ctk.CTkFrame, mapa: Mapa):
        super().__init__(master)
        self._cargar_icono()
        self.mapa = mapa
        self.ruta: list[str] = None
        self.dia_semana: str | None = None
        self.ruta: list[str] = None
        self.ruta_str: str = ""
        self.tramo_no_acc: list[str] = []
        self.dia_semana: str | None = None

        self.tmp_txt=None

        # FILA SUPERIOR: Opciones adicionales y pantalla completa
        self.frame_superior = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_superior.pack(fill="x", padx=5, pady=5)
        self.frame_superior.grid_columnconfigure(0, weight=1, uniform="top_checks")
        self.frame_superior.grid_columnconfigure(1, weight=1, uniform="top_checks")
        self.frame_superior.grid_columnconfigure(2, weight=1, uniform="top_checks")
        self.frame_superior.grid_columnconfigure(3, weight=0)

        # Opcion para discapacitados:
        self.frame_disab = ctk.CTkFrame(self.frame_superior, fg_color="transparent")
        self.frame_disab.grid(row=0, column=0, padx=(20, 5))
        self.check_disab = ctk.CTkCheckBox(self.frame_disab,text="",width=24)
        self.check_disab.pack(side="left")
        self.lbl_disab = ctk.CTkLabel(self.frame_disab, text="", image=self.icon_disab)
        self.lbl_disab.pack(side="left", padx=(0, 0))
        self.lbl_disab.bind("<Button-1>", lambda ev: self.check_disab.toggle())

        # Opcion para lluvia:
        self.frame_lluvia = ctk.CTkFrame(self.frame_superior, fg_color="transparent")
        self.frame_lluvia.grid(row=0, column=1, padx=(10, 5))
        self.check_lluvia = ctk.CTkCheckBox(self.frame_lluvia, text="",width=24)
        self.check_lluvia.pack(side="left")
        self.lbl_lluvia = ctk.CTkLabel(self.frame_lluvia, text="", image=self.icon_lluvia)
        self.lbl_lluvia.pack(side="left", padx=(6, 0))
        self.lbl_lluvia.bind("<Button-1>", lambda ev: self.check_lluvia.toggle())

        # Opcion para festivo:
        self.frame_festivo = ctk.CTkFrame(self.frame_superior, fg_color="transparent")
        self.frame_festivo.grid(row=0, column=2)
        self.check_festivo = ctk.CTkCheckBox(self.frame_festivo, text="",width=24)
        self.check_festivo.pack(side="left")
        self.lbl_festivo = ctk.CTkLabel(self.frame_festivo, text="", image=self.icon_festivo)
        self.lbl_festivo.pack(side="left", padx=(6, 0))
        self.lbl_festivo.bind("<Button-1>", lambda ev: self.check_festivo.toggle())

        # Boton: pantalla completa
        self.cambiar_tam = ctk.CTkButton(self.frame_superior, text="<>", width=20, command=self._cambiar_resol)
        self.cambiar_tam.grid(row=0, column=3, sticky="e")

        # Contenedor 2x2 simétrico
        self.frame_buscadores = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_buscadores.pack(fill="x", padx=5, pady=5)
        self.frame_buscadores.grid_columnconfigure(0, weight=1, uniform="buscadores")
        self.frame_buscadores.grid_columnconfigure(1, weight=1, uniform="buscadores")

        # FILA 0: Buscadores
        self.bar_orig = ctk.CTkEntry(self.frame_buscadores, placeholder_text="Desde...", height=40)
        self.bar_orig.grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=(0, 5))
        self.bar_orig.bind("<KeyRelease>", lambda ev: self._sugerencias(ev, bar=self.bar_orig))

        self.bar_dest = ctk.CTkEntry(self.frame_buscadores, placeholder_text="Hasta...", height=40)
        self.bar_dest.grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=(0, 5))
        self.bar_dest.bind("<KeyRelease>", lambda ev: self._sugerencias(ev, bar=self.bar_dest))

        # FILA 1: Fecha (izquierda) y Hora (derecha)
        self.bar_fecha = ctk.CTkEntry(self.frame_buscadores, placeholder_text="Fecha (DD/MM/AAAA)", height=40)
        self.bar_fecha.grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=(5, 0))
        self._rellenar_actual(self.bar_fecha, "%d/%m/%Y")
        # self.bar_fecha.bind("<Button-1>", lambda ev: self._rellenar_actual(self.bar_fecha, "%d/%m/%Y"))
        self.bar_fecha.bind("<KeyRelease>", self._formatear_fecha)

        self.bar_hora = ctk.CTkEntry(self.frame_buscadores, placeholder_text="Hora (HH:MM)", height=40)
        self.bar_hora.grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=(5, 0))
        self._rellenar_actual(self.bar_hora, "%H:%M")
        # self.bar_hora.bind("<Button-1>", lambda ev: self._rellenar_actual(self.bar_hora, "%H:%M"))
        self.bar_hora.bind("<KeyRelease>", self._formatear_hora)

        self._borde_default = self.bar_fecha.cget("border_color")

        # Incrementador y decrementador de minutos dentro del borde derecho de bar_hora
        self.btn_min_up = ctk.CTkButton(
            self.bar_hora, text="▲", width=22, height=15, corner_radius=4,
            font=("Arial", 8), fg_color="transparent", text_color=("gray30", "gray80"),
            hover_color=("gray85", "gray25"), command=lambda: self._ajustar_minutos(1)
        )
        self.btn_min_up.place(relx=1.0, rely=0.5, x=-5, y=-1, anchor="se")

        self.btn_min_down = ctk.CTkButton(
            self.bar_hora, text="▼", width=22, height=15, corner_radius=4,
            font=("Arial", 8), fg_color="transparent", text_color=("gray30", "gray80"),
            hover_color=("gray85", "gray25"), command=lambda: self._ajustar_minutos(-1)
        )
        self.btn_min_down.place(relx=1.0, rely=0.5, x=-5, y=1, anchor="ne")

        # Barra de sugerencias para las busquedas
        self.suger = ctk.CTkScrollableFrame(self, height=100, fg_color="white")
        self.winfo_toplevel().bind_all("<Button-1>", self._cerrar_sug)

        # Boton: iniciar busqueda
        self.busqueda = ctk.CTkButton(self, text="Como llegar", height=40, command=self._calcular_ruta)
        self.busqueda.pack(fill="both", padx=5, pady=5)

        # FILA FONDO: mapa y resultado de la ruta (variable pantalla movil y completa)
        self.frame_mapa = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_mapa.pack(fill="both", expand=True, padx=5, pady=10)

        # Canvas: mapa
        self.canvas_mapa = Canvas(self.frame_mapa, mapa)
        self.canvas_mapa.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # Frame: resultado de la ruta
        self.result = ctk.CTkFrame(self.frame_mapa, fg_color="#BBBBBB")
        self.result.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.res_txt = ctk.CTkLabel(self.result, text="NINGUNA RUTA ESTABLECIDA")
        self.res_txt.pack(padx=5, pady=5)

        self._pack_mapa()

    def _cambiar_resol(self) -> None:

            master = self.master
            if master.tam_movil:
                marg = 60
                rad = 14
                master.tam_movil = False
            else:
                marg = 20
                rad = 7
                master.tam_movil = True

            master.cambiar_geometria()
            self.canvas_mapa.cambiar_margenes(marg, rad) # Cambiar escalado segun tamano
            self._pack_mapa() # Cambiar distribucion (mapa y resultado)
            if self.ruta:
                self._destruir_ruta()
                self._mostrar_ruta(self.ruta_str, self.tiempo, master.tam_movil)

    def _pack_mapa(self) -> None:

        if self.master.tam_movil:
            self.frame_mapa.grid_columnconfigure(0, weight=1)
            self.frame_mapa.grid_columnconfigure(1, weight=0)
            self.frame_mapa.grid_rowconfigure(0, weight=1)
            self.frame_mapa.grid_rowconfigure(1, weight=0)

            # Mapa arriba, resultado abajo
            self.canvas_mapa.grid_configure(row=0, column=0, sticky="nsew", padx=5, pady=5)
            self.result.grid_configure(row=1, column=0, sticky="ew", padx=5, pady=5)
        else:
            self.frame_mapa.grid_columnconfigure(0, weight=2)
            self.frame_mapa.grid_columnconfigure(1, weight=1)
            self.frame_mapa.grid_rowconfigure(0, weight=1)
            self.frame_mapa.grid_rowconfigure(1, weight=0)

            # Mapa izquierda, resultado derecha
            self.canvas_mapa.grid_configure(row=0, column=0, sticky="nsew", padx=5, pady=5)
            self.result.grid_configure(row=0, column=1, sticky="nsew", padx=5, pady=5)

    def _cargar_icono(self):
        ruta_disab="data/disability.png"
        ruta_lluvia="data/rain.png"
        ruta_festivo="data/calendar.png"

        img = Image.open(ruta_disab)
        self.icon_disab= ctk.CTkImage(light_image=img, dark_image=img, size=[32,32])

        img = Image.open(ruta_lluvia)
        self.icon_lluvia= ctk.CTkImage(light_image=img, dark_image=img, size=[32,32])

        img = Image.open(ruta_festivo)
        self.icon_festivo= ctk.CTkImage(light_image=img, dark_image=img, size=[32,32])

    def _rellenar_actual(self, bar: ctk.CTkEntry, formato: str) -> None:
        def _insertar() -> None:
            if not bar.get().strip():
                bar.insert(0, datetime.now().strftime(formato))

        self.after(1, _insertar)

    def _formatear_fecha(self, event) -> None:
        if event.keysym in ("BackSpace", "Delete", "Left", "Right", "Tab"):
            return

        digitos = "".join(c for c in self.bar_fecha.get() if c.isdigit())[:8]
        if len(digitos) >= 4:
            nuevo = f"{digitos[:2]}/{digitos[2:4]}/{digitos[4:]}"
        elif len(digitos) >= 2:
            nuevo = f"{digitos[:2]}/{digitos[2:]}"
        else:
            nuevo = digitos

        if self.bar_fecha.get() != nuevo:
            self.bar_fecha.delete(0, "end")
            self.bar_fecha.insert(0, nuevo)

    def _formatear_hora(self, event) -> None:
        if event.keysym in ("BackSpace", "Delete", "Left", "Right", "Tab"):
            return

        digitos = "".join(c for c in self.bar_hora.get() if c.isdigit())[:4]
        if len(digitos) >= 2:
            nuevo = f"{digitos[:2]}:{digitos[2:]}"
        else:
            nuevo = digitos

        if self.bar_hora.get() != nuevo:
            self.bar_hora.delete(0, "end")
            self.bar_hora.insert(0, nuevo)

    def _ajustar_minutos(self, delta: int) -> None:
        texto = self.bar_hora.get().strip()
        try:
            hora_dt = datetime.strptime(texto, "%H:%M") if texto else datetime.now()
        except ValueError:
            hora_dt = datetime.now()

        nueva_hora = (hora_dt + timedelta(minutes=delta)).strftime("%H:%M")
        self.bar_hora.focus()
        self.bar_hora.delete(0, "end")
        self.bar_hora.insert(0, nueva_hora)

    def _sugerencias(self, event, bar: ctk.CTkEntry) -> None:
        def _seleccionar_parada(parada: str) -> None:
            bar.delete(0, "end")
            bar.insert(0, parada)
            self.suger.place_forget()

        for widget in self.suger.winfo_children():
            widget.destroy()

        busq = norm_palabra(bar.get())
        if not busq:
            self.suger.place_forget()
            return

        coincidencias = [el for el in self.mapa.paradas if busq in norm_palabra(el)]
        coincidencias.sort(key=lambda parada: (norm_palabra(parada).find(busq), norm_palabra(parada)))
        if not coincidencias:
            self.suger.place_forget()
            return

        for coin in coincidencias:
            sug = ctk.CTkButton(self.suger, text=coin, text_color="gray", fg_color="white",
                                command=lambda p=coin: _seleccionar_parada(p))
            sug.pack(fill="x")

        self.suger.place(in_=bar, relx=0, rely=1, relwidth=1)
        self.suger.lift()

    def _cerrar_sug(self, event) -> None:
        widget = str(event.widget)
        if str(self.suger) not in widget:
            self.suger.place_forget()

    def _mostrar_ruta(self, ruta: str, tiempo: float, tam_movil: bool) -> None:

        self.res_txt.destroy()

        # Formato segun el tamano
        if tam_movil:
            tam_letra = 25
            orient = "horizontal"
            height = 40
            fill = "x"
            expand = False
        else:
            tam_letra = 60
            orient = "vertical"
            height = self.result.winfo_height()
            fill = "both"
            expand = True
            ruta = "\n|\nV\n".join(ruta.split(" -> "))

        # Mostrar tiempo estimado
        if (tiempo != -1):
            self.tmp_txt = ctk.CTkLabel(self.result, text=f"{math.ceil(tiempo)} min", font=("Arial", tam_letra, "bold"))
            self.tmp_txt.pack(padx=5, pady=5)

        # Mostrar ruta (deslizable)
        self.ruta_scroll = ctk.CTkScrollableFrame(self.result, orientation=orient, height=height)
        self.ruta_scroll.pack(fill=fill, expand=expand, padx=5, pady=5)
        self.ruta_txt = ctk.CTkLabel(self.ruta_scroll, text=ruta, font=("Arial", int(tam_letra / 1.5)))
        self.ruta_txt.pack(padx=5, pady=5)

    def _destruir_ruta(self) -> None:
        try:
            if (self.tmp_txt):
                self.tmp_txt.destroy()
            self.ruta_scroll.destroy()
            self.ruta_txt.destroy()
        except Exception:
            pass

    def _calcular_ruta(self) -> None:
        ahora = datetime.now()
        self.bar_fecha.configure(border_color=self._borde_default)
        self.bar_hora.configure(border_color=self._borde_default)

        fecha = self.bar_fecha.get().strip() or ahora.strftime("%d/%m/%Y")
        hora = self.bar_hora.get().strip() or ahora.strftime("%H:%M")

        # Comprobacion hora
        try:
            if len(hora) != 5:
                raise ValueError
            datetime.strptime(hora, "%H:%M")
        except ValueError:
            self.bar_hora.configure(border_color="red")
            self._destruir_ruta()
            self._mostrar_ruta("[ERROR] Hora fuera de rango o incompleta (debe ser HH:MM entre 00:00 y 23:59)", -1, self.master.tam_movil)
            # print("[ERROR] Hora fuera de rango o incompleta (debe ser HH:MM entre 00:00 y 23:59)")
            return

        # Comprobacion fecha
        try:
            if len(fecha) != 10:
                raise ValueError
            salida_dt = datetime.strptime(f"{fecha} {hora}", "%d/%m/%Y %H:%M")
        except ValueError:
            self.bar_fecha.configure(border_color="red")
            self._destruir_ruta()
            self._mostrar_ruta("[ERROR] Fecha invalida (debe ser DD/MM/AAAA)", -1, self.master.tam_movil)
            # self.res_txt.configure(text="[ERROR] Fecha invalida (debe ser DD/MM/AAAA)")
            return
        if 1 <= salida_dt.hour < 5:
            self.bar_hora.configure(border_color="red")
            self._destruir_ruta()
            self._mostrar_ruta("[ERROR] No se puede comprobar la ruta: ya no pasan trenes (01:00 - 05:00)", -1, self.master.tam_movil)
            # self.res_txt.configure(text="[ERROR] No se puede comprobar la ruta: ya no pasan trenes (01:00 - 05:00)")
            return

        try:
            limite_pasado = ahora.replace(year=ahora.year - 5, second=0, microsecond=0)
        except ValueError:
            limite_pasado = ahora.replace(year=ahora.year - 5, day=28, second=0, microsecond=0)

        if salida_dt < limite_pasado:
            self.bar_fecha.configure(border_color="red")
            self._destruir_ruta()
            self._mostrar_ruta(f"[ERROR] La fecha no puede ser anterior a hace 5 años ({limite_pasado.strftime('%d/%m/%Y')})", -1, self.master.tam_movil)
            # self.res_txt.configure(text=f"[ERROR] La fecha no puede ser anterior a hace 5 años ({limite_pasado.strftime('%d/%m/%Y')})")
            return

        dia_semana = DIAS_SEMANA[salida_dt.weekday()]
        self.dia_semana = dia_semana

        origen = self.bar_orig.get()
        destino = self.bar_dest.get()

        adicional = {
            "lluvia": bool(self.check_lluvia.get()),
            "festivo":bool(self.check_festivo.get()),
            "disab": bool(self.check_disab.get())
        }

        try:
            self.ruta, self.tiempo, self.tramo_no_acc = self.mapa.a_estrella(origen, destino, hora, dia_semana, adicional)
            print("\nRuta: " + str(self.ruta))
            self.canvas_mapa.pintar_ruta(self.ruta, self.tramo_no_acc)
        except ParadaInexistente as er:
            self._destruir_ruta()
            self._mostrar_ruta(f"\n[ERROR] {er}. No se calcula el camino", -1, self.master.tam_movil)
            return

        print(f"Salida: {dia_semana} {fecha} a las {hora}")
        self.ruta_str = ""
        for par in self.ruta:
            if self.ruta_str:
                self.ruta_str += " -> "
            par = par.split("_")[0]
            nombre_norm = self.mapa.metro_dct[par]["nombre"]
            self.ruta_str += self.mapa.paradas[nombre_norm]
        print(self.ruta_str)
        print(f"tiempo total = {self.tiempo}")

        self._destruir_ruta()
        self._mostrar_ruta(self.ruta_str, self.tiempo, self.master.tam_movil)

