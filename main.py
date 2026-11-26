import time
import sounddevice as sd
import numpy as np
from scipy import signal

# ==========================================================
# CLASA 1: Filtru hibrid (Butterworth + Substractie Spectrala FFT)
# ==========================================================
class FiltruZgomot:
    def __init__(self, f_joasa, f_inalta, rata_esantionare, dimensiune_galeata=1024, agresivitate=2.5):
        self.hop = dimensiune_galeata
        self.n_fft = dimensiune_galeata * 2
        self.agresivitate = agresivitate

        # 1. Filtru Butterworth trece-banda (300 - 3400 Hz)
        frecventa_nyquist = rata_esantionare / 2
        banda = [f_joasa / frecventa_nyquist, f_inalta / frecventa_nyquist]
        self.sos = signal.butter(N=4, Wn=banda, btype='band', output='sos')
        self.memorie_butter = np.zeros((self.sos.shape[0], 2))

        # 2. Componente pentru procesarea pe frecvente (STFT cu Overlap-Add 50%)
        self.fereastra = np.sqrt(signal.windows.hann(self.n_fft, sym=False))
        self.buffer_intrare = np.zeros(self.hop)
        self.buffer_iesire = np.zeros(self.hop)

        # Profilul zgomotului (invatat la calibrare)
        self.profil_zgomot = np.zeros(self.n_fft // 2 + 1)
        self.gain_anterior = np.ones(self.n_fft // 2 + 1)

    def calibreaza(self, semnal_zgomot):
        # Trecem zgomotul inregistrat prin filtrul Butterworth
        filtrat = signal.sosfilt(self.sos, semnal_zgomot)

        # Calculam spectrul mediu al zgomotului pe ferestre suprapuse
        spectre = []
        for i in range(0, len(filtrat) - self.n_fft + 1, self.hop):
            cadru = filtrat[i : i + self.n_fft] * self.fereastra
            spectre.append(np.abs(np.fft.rfft(cadru)))

        self.profil_zgomot = np.mean(spectre, axis=0)

    def curata_sunet(self, galeata_sunet):
        # Pasul A: Filtrare Butterworth pe intervalul vocii
        filtrat, self.memorie_butter = signal.sosfilt(
            self.sos, galeata_sunet, zi=self.memorie_butter
        )

        # Pasul B: Trecere in domeniul frecventa (FFT)
        cadru = np.concatenate((self.buffer_intrare, filtrat))
        self.buffer_intrare = filtrat.copy()

        spectru = np.fft.rfft(cadru * self.fereastra)
        amplitudine = np.abs(spectru)

        # Pasul C: Atenuarea frecventelor care apartin zgomotului (masca Wiener)
        prag = self.profil_zgomot * self.agresivitate
        gain = np.maximum(1.0 - (prag / (amplitudine + 1e-10)) ** 2, 0.005)

        # Netezire in timp ca sa evitam sunetul robotic ("musical noise")
        self.gain_anterior = 0.4 * self.gain_anterior + 0.6 * gain
        spectru_curat = spectru * self.gain_anterior

        # Pasul D: Reconstructie in domeniul timp (IFFT + Overlap-Add)
        reconstruit = np.fft.irfft(spectru_curat, n=self.n_fft) * self.fereastra
        iesire = self.buffer_iesire + reconstruit[:self.hop]
        self.buffer_iesire = reconstruit[self.hop:]

        return iesire


# ==========================================================
# CLASA 2: Procesorul Audio in Timp Real
# ==========================================================
class MotorAudio:
    def __init__(self, filtru, rata_esantionare=44100, dimensiune_galeata=1024, amplificare=2.0):
        self.filtru = filtru
        self.rata_esantionare = rata_esantionare
        self.dimensiune_galeata = dimensiune_galeata
        self.amplificare = amplificare
        self.filtru_activ = False

    def munceste(self, date_intrare, date_iesire, cadre, timp, status):
        sunet_murdar = date_intrare[:, 0]
        sunet_curat = self.filtru.curata_sunet(sunet_murdar)

        iesire = sunet_curat if self.filtru_activ else sunet_murdar
        iesire = np.clip(iesire * self.amplificare, -1.0, 1.0)

        date_iesire[:, 0] = iesire
        date_iesire[:, 1] = iesire

    def porneste(self):
        print("========================================================")
        print(" PASUL 1: CALIBRARE ZGOMOT DE FUNDAL")
        print(" -> Porneste white noise-ul pe telefon si NU vorbi.")
        print("========================================================")
        input("Apasa ENTER cand zgomotul merge si esti gata de calibrare (2 sec)...")

        time.sleep(0.3)  # Lasam sunetul tastei ENTER sa treaca
        print("Calibrez zgomotul... (stai in liniste 2 secunde)")
        zgomot = sd.rec(
            int(2 * self.rata_esantionare),
            samplerate=self.rata_esantionare,
            channels=1,
            dtype='float32'
        )
        sd.wait()
        self.filtru.calibreaza(zgomot[:, 0])
        print("Calibrare terminata!\n")

        print("========================================================")
        print(" DEMO PORNIT! (Asigura-te ca ai CASTILE conectate)")
        print(" -> Apasa ENTER pentru a ACTIVA / DEZACTIVA filtrul")
        print(" -> Scrie 'q' si apasa ENTER pentru a OPRI")
        print("========================================================")

        with sd.Stream(samplerate=self.rata_esantionare,
                       blocksize=self.dimensiune_galeata,
                       channels=(1, 2),
                       dtype='float32',
                       callback=self.munceste):
            while True:
                stare = "ACTIVAT (Butterworth + FFT)" if self.filtru_activ else "DEZACTIVAT (Sunet brut)"
                comanda = input(f"\n[Stare: Filtru {stare}] -> Apasa ENTER pentru a schimba: ")
                if comanda.lower() == 'q':
                    break
                self.filtru_activ = not self.filtru_activ


if __name__ == "__main__":
    RATA_ESANTIONARE = 44100
    DIMENSIUNE_GALEATA = 1024
    FRECVENTA_JOASA = 300
    FRECVENTA_INALTA = 3400
    AGRESIVITATE = 2.5   # Mareste la 3.0 - 3.5 daca mai trece zgomot; scade la 1.8 daca vocea pare robotica
    AMPLIFICARE = 2.0    # Volumul general

    filtru_meu = FiltruZgomot(
        FRECVENTA_JOASA,
        FRECVENTA_INALTA,
        RATA_ESANTIONARE,
        DIMENSIUNE_GALEATA,
        AGRESIVITATE
    )
    motor = MotorAudio(filtru_meu, RATA_ESANTIONARE, DIMENSIUNE_GALEATA, AMPLIFICARE)

    try:
        motor.porneste()
    except KeyboardInterrupt:
        print("\nProiect oprit cu succes!")