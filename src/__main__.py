import customtkinter as ctk

from .mapa import Mapa
from .mapa_pant import mapa_pant


class App(ctk.CTk):
    def __init__(self, mapa: Mapa):
        super().__init__()
        self.mapa = mapa
        # Controla el cambio de modo movil <-> pantalla completa
        self.tam_movil = True
        # Dimensiones de la pantalla del dispositivo en uso
        self.width = self.winfo_screenwidth()
        self.height = self.winfo_screenheight()

        self.title("Metrorrey Maps")
        self.cambiar_geometria()

        self.pantalla = mapa_pant(master=self, mapa=mapa)
        self.pantalla.pack(expand=True, fill="both")

    def cambiar_geometria(self) -> None:
        # Calcular los tamanos en funcion de las proporciones del dispositivo
        if self.tam_movil:
            alto = min(850, self.height - 100)
            ancho = int(alto * 0.55)
            pos_x = self.width // 2 - ancho // 2
            pos_y = self.height // 2 - alto // 2
            self.geometry(f"{ancho}x{alto}+{pos_x}+{pos_y}")
        else:
            self.geometry(f"{self.width - 20}x{self.height - 20}+0+0")


if __name__ == "__main__":
    metro_fl = "data/metro_data.json"
    lines_fl = "data/lines_data.json"

    mapa = Mapa(metro_fl)
    mapa.construir_grafo()

    app = App(mapa)
    app.mainloop()
