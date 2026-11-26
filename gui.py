import threading
import time
import tkinter as tk
import numpy as np
import sounddevice as sd
from main import FiltruZgomot


class InterfataReducereZgomot:
    def __init__(self, root):
        self.root = root
        self.root.title("Reducere Zgomot în Timp Real")
        self.root.geometry("460x430")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        # Parametri audio
        self.fs = 44100
        self.blocksize = 1024
        self.amplificare = 2.0
        self.filtru_activ = False
        self.audio_pornit = False
        self.calibrat = False
        self.stream = None

        # Reutilizam exact clasa din main.py
        self.filtru = FiltruZgomot(300, 3400, self.fs, self.blocksize, agresivitate=2.5)

        self.construieste_interfata()
        self.root.protocol("WM_DELETE_WINDOW", self.la_inchidere)

    def construieste_interfata(self):
        # Titlu
        tk.Label(
            self.root,
            text="Reducere Zgomot în Timp Real",
            font=("Segoe UI", 16, "bold"),
            bg="#1e1e2e",
            fg="#cdd6f4",
        ).pack(pady=(18, 4))

        tk.Label(
            self.root,
            text="Filtru Butterworth (300–3400 Hz) + Substracție Spectrală FFT",
            font=("Segoe UI", 9),
            bg="#1e1e2e",
            fg="#a6adc8",
        ).pack(pady=(0, 14))

        # Status
        self.lbl_status = tk.Label(
            self.root,
            text="Status: Oprit | Pune-ți căștile înainte de a porni",
            font=("Segoe UI", 10),
            bg="#313244",
            fg="#f9e2af",
            pady=8,
            width=48,
        )
        self.lbl_status.pack(pady=(0, 15))

        # Buton 1: Calibrare zgomot
        self.btn_calibrare = tk.Button(
            self.root,
            text="1. Calibrează Zgomotul de Fundal (2 sec)",
            font=("Segoe UI", 10, "bold"),
            bg="#89b4fa",
            fg="#11111b",
            activebackground="#74c7ec",
            relief="flat",
            width=36,
            pady=7,
            cursor="hand2",
            command=self.porneste_calibrare,
        )
        self.btn_calibrare.pack(pady=6)

        # Buton 2: Porneste / Opreste Audio
        self.btn_audio = tk.Button(
            self.root,
            text="2. Pornește Microfonul (Live)",
            font=("Segoe UI", 10, "bold"),
            bg="#45475a",
            fg="#cdd6f4",
            activebackground="#585b70",
            relief="flat",
            width=36,
            pady=7,
            cursor="hand2",
            command=self.comuta_audio,
        )
        self.btn_audio.pack(pady=6)

        # Buton 3: Toggle Filtru ON / OFF
        self.btn_filtru = tk.Button(
            self.root,
            text="FILTRU: DEZACTIVAT (Sunet Brut)",
            font=("Segoe UI", 11, "bold"),
            bg="#f38ba8",
            fg="#11111b",
            activebackground="#eba0ac",
            relief="flat",
            width=34,
            pady=10,
            cursor="hand2",
            command=self.comuta_filtru,
        )
        self.btn_filtru.pack(pady=(12, 16))

        # Slidere pentru reglaj live
        frame_slidere = tk.Frame(self.root, bg="#1e1e2e")
        frame_slidere.pack(fill="x", padx=35)

        tk.Label(
            frame_slidere,
            text="Agresivitate reducere zgomot:",
            font=("Segoe UI", 9),
            bg="#1e1e2e",
            fg="#cdd6f4",
        ).grid(row=0, column=0, sticky="w")

        self.slider_agresivitate = tk.Scale(
            frame_slidere,
            from_=1.0,
            to=4.0,
            resolution=0.1,
            orient="horizontal",
            length=190,
            bg="#1e1e2e",
            fg="#cdd6f4",
            highlightthickness=0,
            troughcolor="#313244",
            command=self.actualizeaza_agresivitate,
        )
        self.slider_agresivitate.set(2.5)
        self.slider_agresivitate.grid(row=0, column=1, padx=(10, 0))

        tk.Label(
            frame_slidere,
            text="Amplificare volum voce:",
            font=("Segoe UI", 9),
            bg="#1e1e2e",
            fg="#cdd6f4",
        ).grid(row=1, column=0, sticky="w", pady=(8, 0))

        self.slider_volum = tk.Scale(
            frame_slidere,
            from_=0.5,
            to=4.0,
            resolution=0.1,
            orient="horizontal",
            length=190,
            bg="#1e1e2e",
            fg="#cdd6f4",
            highlightthickness=0,
            troughcolor="#313244",
            command=self.actualizeaza_volum,
        )
        self.slider_volum.set(2.0)
        self.slider_volum.grid(row=1, column=1, padx=(10, 0), pady=(8, 0))

    def callback_audio(self, indata, outdata, frames, time_info, status):
        sunet_murdar = indata[:, 0]
        sunet_curat = self.filtru.curata_sunet(sunet_murdar)

        iesire = sunet_curat if self.filtru_activ else sunet_murdar
        iesire = np.clip(iesire * self.amplificare, -1.0, 1.0)

        outdata[:, 0] = iesire
        outdata[:, 1] = iesire

    def porneste_calibrare(self):
        era_pornit = self.audio_pornit
        if era_pornit:
            self.opreste_stream()

        self.btn_calibrare.config(state="disabled")
        self.btn_audio.config(state="disabled")
        self.lbl_status.config(
            text="Calibrez zgomotul... (nu vorbi 2 secunde)", fg="#89b4fa"
        )

        # Rulăm calibrarea pe un thread separat ca să nu înghețe fereastra
        threading.Thread(
            target=self.executa_calibrare, args=(era_pornit,), daemon=True
        ).start()

    def executa_calibrare(self, reporneste_audio):
        time.sleep(0.25)
        zgomot = sd.rec(
            int(2 * self.fs), samplerate=self.fs, channels=1, dtype="float32"
        )
        sd.wait()
        self.filtru.calibreaza(zgomot[:, 0])
        self.calibrat = True

        self.root.after(0, lambda: self.finalizare_calibrare(reporneste_audio))

    def finalizare_calibrare(self, reporneste_audio):
        self.btn_calibrare.config(state="normal")
        self.btn_audio.config(state="normal")
        self.lbl_status.config(
            text="Calibrare reușită! Apasă 'Pornește Microfonul'", fg="#a6e3a1"
        )
        if reporneste_audio:
            self.porneste_stream()

    def porneste_stream(self):
        self.stream = sd.Stream(
            samplerate=self.fs,
            blocksize=self.blocksize,
            channels=(1, 2),
            dtype="float32",
            callback=self.callback_audio,
        )
        self.stream.start()
        self.audio_pornit = True
        self.btn_audio.config(text="2. Oprește Microfonul", bg="#fab387", fg="#11111b")
        tip = "Butterworth + FFT" if self.calibrat else "doar Butterworth (necalibrat)"
        self.lbl_status.config(text=f"Live în căști | Mod disponibil: {tip}", fg="#a6e3a1")

    def opreste_stream(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        self.audio_pornit = False
        self.btn_audio.config(
            text="2. Pornește Microfonul (Live)", bg="#45475a", fg="#cdd6f4"
        )
        self.lbl_status.config(text="Status: Audio oprit", fg="#f9e2af")

    def comuta_audio(self):
        if self.audio_pornit:
            self.opreste_stream()
        else:
            self.porneste_stream()

    def comuta_filtru(self):
        self.filtru_activ = not self.filtru_activ
        if self.filtru_activ:
            self.btn_filtru.config(
                text="FILTRU: ACTIVAT (Zgomot Redus)", bg="#a6e3a1"
            )
        else:
            self.btn_filtru.config(
                text="FILTRU: DEZACTIVAT (Sunet Brut)", bg="#f38ba8"
            )

    def actualizeaza_agresivitate(self, val):
        self.filtru.agresivitate = float(val)

    def actualizeaza_volum(self, val):
        self.amplificare = float(val)

    def la_inchidere(self):
        self.opreste_stream()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = InterfataReducereZgomot(root)
    root.mainloop()