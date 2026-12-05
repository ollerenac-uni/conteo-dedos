#!/usr/bin/env python3
"""Prueba las cámaras de la computadora y dice cuál conviene usar.

Abre cada cámara (0, 1 y 2) con cada método de captura, mide qué tan
clara y nítida sale la imagen y guarda una foto de cada prueba en la
carpeta "prueba_camara". No envía nada a ningún lado: todo queda en tu
computadora.

Correr en Windows:  doble clic en probar_camara.bat
Correr en Linux:    .venv/bin/python probar_camara.py
"""

import os
import platform
import sys
import time
from pathlib import Path

# Oculta los avisos internos de OpenCV al probar cámaras que no existen.
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

import cv2  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "prueba_camara"

if sys.platform == "win32":
    METHODS = [("dshow", cv2.CAP_DSHOW), ("msmf", cv2.CAP_MSMF)]
elif sys.platform.startswith("linux"):
    METHODS = [("auto", cv2.CAP_V4L2)]
else:
    METHODS = [("auto", cv2.CAP_ANY)]

DARK_LEVEL = 8      # brillo medio (0 a 255) por debajo del cual se ve negra
GRAY_LEVEL = 3      # diferencia entre colores por debajo de la cual se ve gris
BLUR_LEVEL = 30     # nitidez por debajo de la cual se ve borrosa


def test(index, name, backend):
    """Abre una cámara con un método y devuelve lo que midió."""
    r = {"camara": index, "metodo": name, "abre": False}
    t0 = time.monotonic()
    cap = cv2.VideoCapture(index, backend)
    if not cap.isOpened():
        cap.release()
        return r
    r["abre"] = True
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    r["seg_abrir"] = time.monotonic() - t0

    frame, got = None, 0
    t1 = time.monotonic()
    for _ in range(30):            # las primeras imágenes ajustan la luz
        ok, f = cap.read()
        if ok:
            frame, got = f, got + 1
    r["fps"] = got / max(time.monotonic() - t1, 1e-6)
    cap.release()
    if frame is None:
        r["imagenes"] = 0
        return r

    r["imagenes"] = got
    r["tamano"] = f"{frame.shape[1]}x{frame.shape[0]}"
    r["brillo"] = float(frame.mean())
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    r["nitidez"] = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    b, g, rd = cv2.split(frame.astype("int16"))
    r["color"] = float((abs(b - g).mean() + abs(g - rd).mean()) / 2)

    # La foto se guarda con Python y no con cv2.imwrite, que en Windows
    # falla cuando la carpeta tiene tildes o ñ.
    ok, jpg = cv2.imencode(".jpg", frame)
    if ok:
        photo = OUT / f"camara{index}_{name}.jpg"
        photo.write_bytes(jpg.tobytes())
        r["foto"] = photo.name
    return r


def verdict(r):
    if not r["abre"]:
        return "no abre"
    if not r.get("imagenes"):
        return "abre pero no entrega imagenes"
    if r["brillo"] <= DARK_LEVEL:
        return "NEGRA"
    notes = []
    if r["color"] < GRAY_LEVEL:
        notes.append("gris (puede ser infrarroja)")
    if r["nitidez"] < BLUR_LEVEL:
        notes.append("borrosa")
    if r["brillo"] < 40:
        notes.append("oscura")
    return ", ".join(notes) if notes else "bien"


def main():
    OUT.mkdir(exist_ok=True)
    lines = [
        "Prueba de camara",
        f"Sistema: {platform.platform()}",
        f"Python {platform.python_version()} - OpenCV {cv2.__version__}",
        "",
        f"{'camara':>6} {'metodo':>6}  {'tamano':>9} {'brillo':>6} {'nitidez':>8} {'color':>6} {'fps':>5} {'abrir':>6}  resultado",
    ]
    print("\n".join(lines), flush=True)

    results = []
    for index in range(3):
        for name, backend in METHODS:
            r = test(index, name, backend)
            r["resultado"] = verdict(r)
            results.append(r)
            if r["abre"] and r.get("imagenes"):
                row = (f"{index:>6} {name:>6}  {r['tamano']:>9} {r['brillo']:>6.0f} {r['nitidez']:>8.0f} "
                       f"{r['color']:>6.1f} {r['fps']:>5.1f} {r['seg_abrir']:>5.1f}s  {r['resultado']}")
            else:
                row = f"{index:>6} {name:>6}  {'-':>9} {'-':>6} {'-':>8} {'-':>6} {'-':>5} {'-':>6}  {r['resultado']}"
            print(row, flush=True)
            lines.append(row)

    # La mejor: con imagen, no negra, de preferencia a color; luego la más nítida.
    usable = [r for r in results if r.get("imagenes") and r["brillo"] > DARK_LEVEL]
    tail = [""]
    if not usable:
        tail += ["Ninguna camara entrego una imagen que se vea.",
                 "Revisa: 1) que ningun otro programa use la camara,",
                 "        2) la tapa o el interruptor de privacidad,",
                 "        3) en Configuracion de Windows, Privacidad, Camara:",
                 "           que las aplicaciones de escritorio tengan permiso."]
    else:
        best = max(usable, key=lambda r: (r["color"] >= GRAY_LEVEL, r["nitidez"]))
        extra = "" if best["metodo"] == "auto" else f" --metodo {best['metodo']}"
        tail += [f"La mejor fue la camara {best['camara']} con el metodo {best['metodo']} ({best['resultado']}).",
                 "Para usarla, abre la terminal en la carpeta del experimento y escribe:",
                 f"    correr --camera {best['camara']}{extra}"]
    tail += ["", f"Las fotos de cada prueba estan en la carpeta: {OUT.name}",
             "Si pides ayuda, envia el archivo resultado.txt de esa carpeta."]
    print("\n".join(tail), flush=True)
    (OUT / "resultado.txt").write_text("\n".join(lines + tail) + "\n", encoding="utf-8")


if __name__ == "__main__":
    os.chdir(HERE)
    main()
