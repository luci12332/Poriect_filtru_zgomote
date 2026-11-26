# Reducere de Zgomot de Fundal in Timp Real (Python)

Aplicatie Python pentru reducerea zgomotului ambiental in timp real, folosind filtrare pe intervale de frecventa (filtru digital Butterworth trece-banda) combinata cu substractie spectrala in domeniul frecventa (FFT / filtru Wiener).

## Functionalitati
* **Filtru Butterworth trece-banda (300 - 3400 Hz):** elimina zgomotele de joasa frecventa (huruit, bazait de retea/ventilator) si fasaitul de inalta frecventa, pastrand spectrul vocii umane.
* **Calibrare zgomot si substractie spectrala (STFT / Overlap-Add):** invata profilul spectral al zgomotului de fundal in 2 secunde si il atenueaza live, inclusiv in interiorul benzii vocii.
* **Procesare audio cu latenta redusa:** captare si redare in timp real prin callback (`sounddevice`), cu buffer de 1024 de esantioane la 44.1 kHz.
* **Interfata grafica (`gui.py`) si mod consola (`main.py`):** comutare live ON/OFF pentru comparatie instantanee si reglaj in timp real pentru agresivitatea filtrarii si volum.

## Structura proiectului
* `main.py` - implementarea clasei `FiltruZgomot` (Butterworth + FFT) si a modului de rulare din terminal.
* `gui.py` - interfata grafica realizata cu `tkinter` pentru calibrare, control ON/OFF si ajustarea parametrilor live.
* `requirements.txt` - pachetele Python necesare.

## Instalare si rulare

1. Cloneaza repository-ul si intra in folder:
   ```bash
   git clone https://github.com/luci12332/Poriect_filtru_zgomote
   cd Poriect_filtru_zgomote

   ```

2. Instaleaza dependentele:
   ```bash
   pip install -r requirements.txt
   ```

3. **Conecteaza castile** (necesare pentru a evita microfonia dintre difuzor si microfon).

4. Ruleaza aplicatia cu interfata grafica:
   ```bash
   python gui.py
   ```

## Cum se foloseste (Demo)
1. Porneste o sursa de zgomot constant (ex. *white noise* sau zgomot de ventilator).
2. Apasa **1. Calibreaza Zgomotul de Fundal (2 sec)** si pastreaza linistea 2 secunde.
3. Apasa **2. Porneste Microfonul (Live)**.
4. Comuta butonul **FILTRU** intre *DEZACTIVAT* si *ACTIVAT* pentru a auzi diferenta in timp real.