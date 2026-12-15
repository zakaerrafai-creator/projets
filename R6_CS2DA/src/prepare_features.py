"""Reproduce the EEG differential-entropy feature extraction for R6.

The raw EEG/PERCLOS data remain in the supplied VLA_VRW directory. This script
only writes derived feature files into this reproduction folder.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import mne
import numpy as np
from scipy.io import loadmat
from scipy.signal import butter, periodogram, sosfiltfilt
from scipy.ndimage import uniform_filter1d


ELECTRODES = [
    "Fp1", "Fp2", "F7", "F3", "F4", "Fz", "F8", "T3", "C3",
    "C4", "Cz", "T4", "T5", "P3", "P4", "T6", "O1", "O2",
]
BANDS = [(1, 3), (4, 7), (8, 13), (14, 30), (31, 50)]
WINDOW_SECONDS = 8
INITIAL_SECONDS = 24
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def default_data_root() -> Path:
    configured = os.environ.get("R6_DATA_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    # Default layout: Documents/ChatGPT/labiod/R6_CS2DA and
    # Documents/Labidprojet/VLA_VRW.
    return Path(__file__).resolve().parents[4] / "Labidprojet" / "VLA_VRW"


def channel_names(raw: mne.io.BaseRaw) -> list[str]:
    result: list[str] = []
    for electrode in ELECTRODES:
        matches = [
            name for name in raw.ch_names
            if name.strip().upper().startswith(f"EEG {electrode} ".upper())
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected exactly one EEG channel for {electrode}; got {matches}"
            )
        result.append(matches[0])
    return result


def load_perclos(path: Path) -> np.ndarray:
    contents = loadmat(path)
    if "perclos" not in contents:
        raise KeyError(f"No 'perclos' variable in {path}")
    values = np.asarray(contents["perclos"], dtype=np.float64).ravel()
    values = values[np.isfinite(values)]
    if values.size == 0:
        raise ValueError(f"No finite PERCLOS values in {path}")
    return values


def differential_entropy(windows: np.ndarray, sample_rate: float) -> np.ndarray:
    """Return one row per window and 18 x 5 features per row."""
    frequencies, psd = periodogram(
        windows,
        fs=sample_rate,
        window="hann",
        detrend="constant",
        scaling="density",
        axis=-1,
    )
    band_features = []
    for low, high in BANDS:
        mask = (frequencies >= low) & (frequencies <= high)
        if mask.sum() < 2:
            raise ValueError(f"Insufficient spectral bins in {low}-{high} Hz")
        power = np.trapezoid(psd[..., mask], frequencies[mask], axis=-1)
        de = 0.5 * np.log(2.0 * np.pi * np.e * np.maximum(power, 1e-12))
        band_features.append(de)
    return np.concatenate(band_features, axis=1).astype(np.float32)


def process_recording(
    eeg_path: Path,
    perclos_path: Path,
    output_path: Path,
    smoothing_windows: int,
    filter_order: int,
) -> int:
    perclos = load_perclos(perclos_path)
    skip_labels = INITIAL_SECONDS // WINDOW_SECONDS
    if INITIAL_SECONDS % WINDOW_SECONDS:
        raise ValueError("Initial discard must be a whole number of EEG windows")
    if perclos.size <= skip_labels:
        raise ValueError(f"Too few PERCLOS labels in {perclos_path}")
    perclos = perclos[skip_labels:]
    if smoothing_windows > 1:
        perclos = uniform_filter1d(
            perclos, size=smoothing_windows, mode="nearest"
        )

    raw = mne.io.read_raw_edf(eeg_path, preload=False, verbose="ERROR")
    fs = float(raw.info["sfreq"])
    if fs <= 2 * 70:
        raise ValueError(f"Sampling rate {fs} Hz cannot support a 70 Hz cutoff")

    channels = channel_names(raw)
    first_sample = int(round(INITIAL_SECONDS * fs))
    samples_per_window = int(round(WINDOW_SECONDS * fs))
    available_windows = max(0, (raw.n_times - first_sample) // samples_per_window)
    n_windows = min(available_windows, perclos.size)
    if n_windows == 0:
        raise ValueError(f"No synchronized windows in {eeg_path.name}")

    stop_sample = first_sample + n_windows * samples_per_window
    eeg = raw.get_data(
        picks=channels,
        start=first_sample,
        stop=stop_sample,
        reject_by_annotation="NaN",
    )
    if not np.isfinite(eeg).all():
        raise ValueError(f"Non-finite samples in {eeg_path}")

    sos = butter(
        filter_order,
        [0.1, 70.0],
        btype="bandpass",
        fs=fs,
        output="sos",
    )
    eeg = sosfiltfilt(sos, eeg, axis=-1)
    windows = (
        eeg.reshape(len(ELECTRODES), n_windows, samples_per_window)
        .transpose(1, 0, 2)
    )
    features = differential_entropy(windows, fs)
    labels = perclos[:n_windows].astype(np.float32)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_path, X=features, y=labels)
    return n_windows


def numeric_edf_files(folder: Path) -> list[Path]:
    files = list(folder.glob("*.edf"))
    return sorted(files, key=lambda p: int(p.stem))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=default_data_root())
    parser.add_argument(
        "--output-dir", type=Path, default=PROJECT_ROOT / "results" / "features"
    )
    parser.add_argument(
        "--smooth-windows",
        type=int,
        default=1,
        help=(
            "Moving-average width in 8-second PERCLOS samples; 1 disables "
            "smoothing. The paper does not specify the smoothing width."
        ),
    )
    parser.add_argument("--filter-order", type=int, default=4)
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Reuse feature files that already exist in the output directory.",
    )
    args = parser.parse_args()

    if args.smooth_windows < 1:
        parser.error("--smooth-windows must be at least 1")
    data_root = args.data_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    if not data_root.is_dir():
        raise FileNotFoundError(
            f"Dataset folder not found: {data_root}. Set --data-root or R6_DATA_ROOT."
        )

    manifest: dict[str, object] = {
        "data_root": str(data_root),
        "initial_discard_seconds": INITIAL_SECONDS,
        "window_seconds": WINDOW_SECONDS,
        "sample_rate_hz_expected": 300,
        "channels": ELECTRODES,
        "bands_hz": BANDS,
        "filter": {"type": "Butterworth band-pass", "hz": [0.1, 70], "order": args.filter_order},
        "psd": {"method": "Hann periodogram", "scaling": "density"},
        "perclos_smoothing_windows": args.smooth_windows,
        "subjects": {},
    }

    for scenario in ("lab", "real"):
        eeg_folder = data_root / scenario / "EEG"
        perclos_folder = data_root / scenario / "perclos"
        files = numeric_edf_files(eeg_folder)
        if not files:
            raise FileNotFoundError(f"No EDF files in {eeg_folder}")
        scenario_counts = {}
        for eeg_path in files:
            perclos_path = perclos_folder / f"{eeg_path.stem}.mat"
            if not perclos_path.exists():
                raise FileNotFoundError(f"Missing paired PERCLOS file: {perclos_path}")
            out = output_dir / f"features_{scenario}_{eeg_path.stem}.npz"
            if args.skip_existing and out.exists():
                with np.load(out) as existing:
                    n_windows = int(len(existing["y"]))
            else:
                n_windows = process_recording(
                    eeg_path,
                    perclos_path,
                    out,
                    args.smooth_windows,
                    args.filter_order,
                )
            scenario_counts[eeg_path.stem] = int(n_windows)
            print(f"{scenario} {eeg_path.stem}: {n_windows} fenêtres, 90 features")
        manifest["subjects"][scenario] = scenario_counts

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Manifest saved: {output_dir / 'manifest.json'}")


if __name__ == "__main__":
    main()
