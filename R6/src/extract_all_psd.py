from pathlib import Path
import mne
import numpy as np
from scipy.io import loadmat
from scipy.signal import butter, sosfiltfilt, periodogram

base = Path(r"C:\Users\ettaz\OneDrive\Documents\Labidprojet\VLA_VRW")
sortie = Path("results/processed_psd")
sortie.mkdir(parents=True, exist_ok=True)

electrodes = [
    "Fp1", "Fp2", "F7", "F3", "F4", "Fz", "F8", "T3", "C3",
    "C4", "Cz", "T4", "T5", "P3", "P4", "T6", "O1", "O2"
]

bandes = [
    (1, 3), (4, 7), (8, 13), (14, 30), (31, 50)
]

for scenario in ("lab", "real"):
    fichiers = sorted(
        (base / scenario / "EEG").glob("*.edf"),
        key=lambda p: int(p.stem)
    )

    for fichier_eeg in fichiers:
        fichier_mat = base / scenario / "perclos" / f"{fichier_eeg.stem}.mat"
        if not fichier_mat.exists():
            print("PERCLOS manquant :", scenario, fichier_eeg.stem)
            continue

        raw = mne.io.read_raw_edf(
            fichier_eeg, preload=False, verbose="ERROR"
        )

        canaux = [
            nom for nom in raw.ch_names
            if any(f"EEG {e} " in nom for e in electrodes)
        ]
        if len(canaux) != 18:
            print("Canaux inattendus :", scenario, fichier_eeg.stem)
            continue

        perclos = np.asarray(
            loadmat(fichier_mat)["perclos"]
        ).ravel()[3:]

        fs = raw.info["sfreq"]
        debut = int(24 * fs)
        taille = int(8 * fs)
        nb = min((raw.n_times - debut) // taille, len(perclos))

        signal = raw.get_data(
            picks=canaux,
            start=debut,
            stop=debut + nb * taille
        )

        filtre = butter(
            4, [0.1, 70], btype="bandpass", fs=fs, output="sos"
        )
        signal = sosfiltfilt(filtre, signal, axis=1)
        fenetres = signal.reshape(18, nb, taille).transpose(1, 0, 2)

        frequences, psd = periodogram(
            fenetres,
            fs=fs,
            window="hann",
            axis=-1,
            detrend="constant",
            scaling="density"
        )

        features = []
        for bas, haut in bandes:
            masque = (frequences >= bas) & (frequences <= haut)
            puissance = np.trapezoid(
                psd[..., masque], frequences[masque], axis=-1
            )
            de = 0.5 * np.log(2 * np.pi * np.e * puissance)
            features.append(de)

        X = np.concatenate(features, axis=1)
        y = perclos[:nb]

        nom = sortie / f"features_{scenario}_{fichier_eeg.stem}.npz"
        np.savez(nom, X=X, y=y)
        print(scenario, fichier_eeg.stem, "fenêtres :", nb, "forme :", X.shape)
