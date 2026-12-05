#!/usr/bin/env python3
"""Muestra un número con los dedos y la computadora lo dice en voz alta.

Correr en Windows:  .venv\\Scripts\\python hand_number.py
Correr en Linux:    .venv/bin/python hand_number.py
Salir:              tecla q o Esc sobre la ventana de video.

Pasos: imagen de la cámara -> MediaPipe ubica 21 puntos en cada mano
       -> se cuentan los dedos levantados (hasta dos manos, de 0 a 10)
       -> se espera a que el total se mantenga quieto
       -> se dice la palabra una sola vez.
"""

import argparse
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# Modelo de MediaPipe que ubica los puntos de la mano.
MODEL_PATH = Path(__file__).parent / "models" / "hand_landmarker.task"

WORDS = ["cero", "uno", "dos", "tres", "cuatro", "cinco",
         "seis", "siete", "ocho", "nueve", "diez"]
LANGUAGE = "es"  # idioma de la voz; debe coincidir con las palabras de arriba
MAX_HANDS = 2

# Números de los puntos de la mano según MediaPipe (0 a 20).
WRIST = 0  # muñeca
THUMB_MCP, THUMB_IP, THUMB_TIP = 2, 3, 4  # pulgar: base, nudillo y punta
PINKY_MCP = 17  # base del meñique
# (punta, nudillo del medio) de índice, medio, anular y meñique.
FINGERS = [(8, 6), (12, 10), (16, 14), (20, 18)]
# En fotos de prueba, un pulgar estirado midió 169-178 grados y uno
# recogido 138-146. Este valor separa los dos casos.
THUMB_STRAIGHT_DEG = 157

# Pares de puntos que se unen con una línea para dibujar la mano.
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]


def _dist(a, b):
    """Distancia entre dos puntos de la mano."""
    return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))


def _angle(a, b, c):
    """Ángulo en el punto b, en grados: 180 es recto, menos es doblado."""
    u = (a.x - b.x, a.y - b.y, a.z - b.z)
    w = (c.x - b.x, c.y - b.y, c.z - b.z)
    norm = math.hypot(*u) * math.hypot(*w)
    if norm == 0:
        return 0.0
    cos = sum(p * q for p, q in zip(u, w)) / norm
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def count_fingers(lm):
    """Devuelve cuántos dedos están levantados (0 a 5) en una mano.

    Recibe los 21 puntos de la mano. Solo usa distancias y ángulos, así que
    no importa si es la mano derecha o izquierda, ni cómo esté girada.
    """
    count = 0
    # Un dedo está levantado cuando su punta queda más lejos de la muñeca
    # que su nudillo del medio. Al doblarlo, la punta vuelve hacia la palma.
    for tip, pip in FINGERS:
        if _dist(lm[tip], lm[WRIST]) > _dist(lm[pip], lm[WRIST]):
            count += 1
    # El pulgar no se dobla hacia la muñeca sino de costado, sobre la palma.
    # Cuenta cuando está casi recto y su punta se aleja de la base del meñique.
    straight = _angle(lm[THUMB_MCP], lm[THUMB_IP], lm[THUMB_TIP]) > THUMB_STRAIGHT_DEG
    away = _dist(lm[THUMB_TIP], lm[PINKY_MCP]) > _dist(lm[THUMB_IP], lm[PINKY_MCP])
    if straight and away:
        count += 1
    return count


class StableValue:
    """Avisa un valor solo cuando se mantuvo igual durante `hold` segundos."""

    def __init__(self, hold):
        self.hold = hold
        self.candidate = None
        self.since = 0.0
        self.announced = None

    def update(self, value, now):
        """Devuelve `value` una vez cuando pasa a ser el valor estable."""
        if value != self.candidate:
            self.candidate = value
            self.since = now
        if value is None:
            # No hay manos: se olvida lo dicho, para repetirlo la próxima vez.
            self.announced = None
            return None
        if value != self.announced and now - self.since >= self.hold:
            self.announced = value
            return value
        return None


# Windows: usa la voz que ya trae el sistema, eligiendo una en español si existe.
_POWERSHELL_SPEAK = (
    "Add-Type -AssemblyName System.Speech; "
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "$v = $s.GetInstalledVoices() | Where-Object "
    "{{ $_.Enabled -and $_.VoiceInfo.Culture.Name -like '{lang}*' }} "
    "| Select-Object -First 1; "
    "if ($v) {{ $s.SelectVoice($v.VoiceInfo.Name) }}; "
    "$s.Speak('{word}')"
)


class Speaker:
    """Dice palabras con la voz del sistema, sin detener el video."""

    def __init__(self, language=LANGUAGE, enabled=True):
        self.language = language
        self.program = None
        if not enabled:
            return
        if sys.platform == "win32":
            name = "powershell"
        elif sys.platform == "darwin":
            name = "say"
        else:
            name = "spd-say"
        self.program = shutil.which(name)
        if not self.program:
            print(f"No se encontró '{name}': los números se mostrarán sin voz.")

    def _command(self, word):
        if sys.platform == "win32":
            # Un apóstrofo dentro del texto cortaría el comando: se duplica.
            safe = word.replace("'", "''")
            script = _POWERSHELL_SPEAK.format(lang=self.language, word=safe)
            return [self.program, "-NoProfile", "-Command", script]
        if sys.platform == "darwin":
            return [self.program, word]
        return [self.program, "-l", self.language, word]

    def say(self, word):
        print(f"-> {word}", flush=True)
        if self.program:
            subprocess.Popen(
                self._command(word),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                # En Windows evita que parpadee una ventana negra.
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )


# Brillo medio (0 a 255) por debajo del cual la imagen se considera negra.
DARK_LEVEL = 8

DARK_HELP = """
La imagen de la cámara sale negra. Revisa, en este orden:
  1. Que ningún otro programa esté usando la cámara. Cierra los otros
     experimentos, Zoom, Meet, Teams y la app Cámara de Windows.
  2. La tapa o el interruptor de privacidad de la cámara.
  3. Si tu computadora tiene dos cámaras, prueba la otra agregando
     --camera 1 al comando (por ejemplo: correr --camera 1).
"""


def _gives_image(cap):
    """Lee unas pocas imágenes y dice si alguna no es negra.

    Las primeras imágenes de una cámara suelen salir oscuras mientras
    ajusta la luz, por eso se le da hasta un segundo.
    """
    for _ in range(25):
        ok, frame = cap.read()
        if ok and frame.mean() > DARK_LEVEL:
            return True
    return False


def open_camera(index, method="auto"):
    """Abre la cámara probando los métodos de cada sistema.

    En Windows hay dos métodos (DirectShow y Media Foundation). Con
    algunas cámaras uno de los dos entrega una imagen negra, así que se
    prueba el primero y, si sale negro o no abre, se pasa al segundo.
    Solo un programa puede usar la cámara a la vez.
    """
    if sys.platform == "win32":
        backends = {"dshow": [cv2.CAP_DSHOW], "msmf": [cv2.CAP_MSMF]}.get(
            method, [cv2.CAP_DSHOW, cv2.CAP_MSMF])
    elif sys.platform.startswith("linux"):
        backends = [cv2.CAP_V4L2, cv2.CAP_ANY]
    else:
        backends = [cv2.CAP_ANY]

    opened_dark = None
    for backend in backends:
        cap = cv2.VideoCapture(index, backend)
        if not cap.isOpened():
            cap.release()
            continue
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)  # por si otra app dejó el foco fijo
        if _gives_image(cap):
            return cap
        # Abrió pero se ve negro: se suelta para poder probar el otro método.
        cap.release()
        if opened_dark is None:
            opened_dark = backend

    if opened_dark is None:
        return cv2.VideoCapture()  # ningún método abrió la cámara
    # Todos se ven negros. Puede ser un cuarto oscuro: se sigue, con aviso.
    print(DARK_HELP, flush=True)
    cap = cv2.VideoCapture(index, opened_dark)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def draw_hand(frame, lm):
    h, w = frame.shape[:2]
    pts = [(int(p.x * w), int(p.y * h)) for p in lm]
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, pts[a], pts[b], (0, 200, 0), 2)
    for p in pts:
        cv2.circle(frame, p, 4, (0, 0, 255), -1)


def draw_total(frame, total):
    cv2.putText(frame, str(total), (20, 90), cv2.FONT_HERSHEY_SIMPLEX,
                3, (0, 255, 255), 6)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--camera", type=int, default=0,
                    help="número de cámara (0 es la principal)")
    ap.add_argument("--metodo", choices=["auto", "dshow", "msmf"], default="auto",
                    help="método de captura en Windows; probar_camara.bat dice cuál conviene")
    ap.add_argument("--hold", type=float, default=0.5,
                    help="segundos que el número debe mantenerse antes de decirlo")
    ap.add_argument("--no-window", action="store_true",
                    help="correr sin la ventana de video")
    ap.add_argument("--mute", action="store_true",
                    help="mostrar los números sin decirlos")
    ap.add_argument("--seconds", type=float, default=0,
                    help="detenerse solo después de estos segundos (0 = no detenerse)")
    args = ap.parse_args()

    if not MODEL_PATH.exists():
        raise SystemExit(f"Falta el archivo del modelo: {MODEL_PATH}")

    cap = open_camera(args.camera, args.metodo)
    if not cap.isOpened():
        raise SystemExit(
            f"No se pudo abrir la cámara {args.camera}. Solo un programa puede usarla a la vez: "
            "cierra los otros experimentos, Zoom, Meet o Teams y vuelve a intentar."
        )

    options = vision.HandLandmarkerOptions(
        # El modelo se lee aquí y se entrega ya cargado. Si se diera solo la
        # ruta, en Windows falla cuando la carpeta tiene tildes o ñ.
        base_options=BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=MAX_HANDS,
    )
    speaker = Speaker(enabled=not args.mute)
    stable = StableValue(args.hold)
    start = time.monotonic()
    frames = 0
    stamp = -1

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("La cámara dejó de enviar imágenes.")
                break
            frames += 1
            now = time.monotonic()

            frame = cv2.flip(frame, 1)  # como un espejo, se siente más natural
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            # MediaPipe exige que cada imagen tenga un tiempo mayor que la
            # anterior. En Windows el reloj avanza a saltos y dos imágenes
            # seguidas pueden marcar lo mismo, así que se suma al menos 1.
            stamp = max(stamp + 1, int((now - start) * 1000))
            result = landmarker.detect_for_video(image, stamp)

            count = None
            if result.hand_landmarks:
                # Los puntos "world" están en metros, así que las distancias
                # no se deforman por la forma de la imagen.
                # El número que se dice es el total de todas las manos.
                count = sum(count_fingers(w) for w in result.hand_world_landmarks)
                for lm in result.hand_landmarks:
                    draw_hand(frame, lm)
                draw_total(frame, count)

            spoken = stable.update(count, now)
            if spoken is not None:
                speaker.say(WORDS[spoken])

            if not args.no_window:
                if frame.mean() <= DARK_LEVEL:
                    # Sin tildes: OpenCV no las dibuja.
                    cv2.putText(frame, "Imagen negra: otra app usa la camara?", (12, frame.shape[0] // 2),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.imshow("Conteo de dedos (q para salir)", frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
            if args.seconds and now - start >= args.seconds:
                break

    elapsed = time.monotonic() - start
    cap.release()
    cv2.destroyAllWindows()
    print(f"{frames} imágenes en {elapsed:.1f} s ({frames / max(elapsed, 1e-6):.1f} por segundo)")


if __name__ == "__main__":
    main()
