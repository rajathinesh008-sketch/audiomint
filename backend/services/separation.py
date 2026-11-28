"""Source separation with optional HT-Demucs and a DSP fallback."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from ..config import Settings
from .audio import bandpass, highpass, lowpass, write_wav


def _save_stems(
    job_id: int,
    stems: dict[str, np.ndarray],
    sample_rate: int,
    output_root: Path,
) -> list[dict[str, Any]]:
    directory = output_root / str(job_id)
    directory.mkdir(parents=True, exist_ok=True)
    records = []
    for name, samples in stems.items():
        filename = f"{name}.wav"
        path = write_wav(directory / filename, samples, sample_rate)
        records.append(
            {
                "name": name,
                "filename": filename,
                "path": str(path),
                "url": f"/separated/{job_id}/{filename}",
                "duration_seconds": round(samples.size / float(sample_rate), 2),
                "size_bytes": path.stat().st_size,
            }
        )
    return records


def _demucs(
    path: str,
    settings: Settings,
    output_root: Path,
    job_id: int,
) -> dict[str, Any] | None:
    try:
        import torch  # type: ignore
        from demucs.apply import apply_model  # type: ignore
        from demucs.pretrained import get_model  # type: ignore
        import soundfile as sf  # type: ignore

        data, sample_rate = sf.read(path, dtype="float32", always_2d=True)
        mono = np.mean(data, axis=1, dtype=np.float32)
        model = get_model(settings.demucs_model)
        model.eval()
        tensor = torch.from_numpy(mono).reshape(1, 1, -1)
        with torch.no_grad():
            separated = apply_model(model, tensor, device="cpu", progress=False)[0]
        names = list(model.sources)
        stems = {
            name: separated[index].mean(dim=0).cpu().numpy().astype(np.float32)
            for index, name in enumerate(names)
        }
        records = _save_stems(job_id, stems, sample_rate, output_root)
        return {
            "mode": "4stem" if len(records) == 4 else "2stem",
            "engine": "htdemucs",
            "stems": records,
            "note": "Separated with HT-Demucs.",
        }
    except Exception:
        return None


def separate(
    job_id: int,
    path: str,
    samples: np.ndarray,
    sample_rate: int,
    settings: Settings,
    output_root: Path,
    mode: str = "4stem",
) -> dict[str, Any]:
    if settings.ai_mode in {"auto", "real"}:
        result = _demucs(path, settings, output_root, job_id)
        if result:
            return result

    vocals = bandpass(samples, sample_rate, 250.0, 4000.0)
    if mode == "2stem":
        accompaniment = samples - vocals
        stems = {"vocals": vocals, "accompaniment": accompaniment}
    else:
        bass = lowpass(samples, sample_rate, 250.0)
        drums = highpass(samples, sample_rate, 4000.0)
        other = samples - (vocals + bass + drums)
        stems = {"vocals": vocals, "drums": drums, "bass": bass, "other": other}
    records = _save_stems(job_id, stems, sample_rate, output_root)
    return {
        "mode": mode,
        "engine": "dsp-filter-fallback",
        "stems": records,
        "note": (
            "HT-Demucs was unavailable, so stems were produced with a deterministic "
            "filter-based fallback. These stems are useful for inspection but are not "
            "a substitute for learned source separation."
        ),
    }
