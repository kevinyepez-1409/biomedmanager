"""Comprueba el video final: duración, resolución, volumen (LUFS) y que la voz se entienda
(transcripción automática con faster-whisper comparada con el guion)."""
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

import imageio_ffmpeg

AQUI = Path(__file__).parent
VIDEO = AQUI / "salida" / "BioMedManager_vertical.mp4"
FFMPEG = str(next((Path(imageio_ffmpeg.__file__).parent / "binaries").glob("ffmpeg-*.exe")))


def normal(t):
    t = t.lower()
    t = re.sub(r"[^a-záéíóúñü0-9 ]", " ", t)
    return t.split()


def main():
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(VIDEO)], capture_output=True, text=True).stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r)
    seg = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3])
    res = re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", r)
    fps = re.search(r"([\d.]+) fps", r)
    print(f"Duración: {seg:.1f} s  (meta 60–90 s: {'OK' if 60 <= seg <= 90 else 'FUERA'})")
    print(f"Resolución: {res[1]}x{res[2]}  ·  {fps[1]} fps")

    e = subprocess.run([FFMPEG, "-hide_banner", "-i", str(VIDEO), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    resumen = e[e.rfind("Summary:"):]
    i_lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", resumen)[1])
    pico = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", resumen)[1])
    print(f"Volumen integrado: {i_lufs} LUFS (meta -14 ± 1: {'OK' if abs(i_lufs + 14) <= 1 else 'REVISAR'})")
    print(f"Pico real: {pico} dBTP (meta ≤ -1: {'OK' if pico <= -1 else 'REVISAR'})")

    from faster_whisper import WhisperModel
    modelo = WhisperModel(sys.argv[1] if len(sys.argv) > 1 else "small", device="cpu", compute_type="int8")
    segmentos, _ = modelo.transcribe(str(VIDEO), language="es", beam_size=5)
    transcrito = " ".join(s.text.strip() for s in segmentos)
    guion = " ".join(x["texto"] for x in json.loads((AQUI / "audio" / "tiempos.json").read_text(encoding="utf-8")))
    a, b = normal(guion), normal(transcrito)
    parecido = SequenceMatcher(None, a, b).ratio()
    (AQUI / "salida" / "transcripcion.txt").write_text(transcrito, encoding="utf-8")
    print(f"Coincidencia transcripción vs. guion: {parecido * 100:.1f} % (meta ≥ 90 %: {'OK' if parecido >= 0.9 else 'REVISAR'})")
    faltan = [w for w in set(a) - set(b) if len(w) > 3]
    print("Palabras del guion que no reconoció:", ", ".join(sorted(faltan)) or "ninguna")


if __name__ == "__main__":
    main()
