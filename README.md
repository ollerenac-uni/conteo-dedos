# Conteo de dedos con la cámara

Muestras un número con los dedos frente a la cámara y la computadora lo dice en voz alta, en español, del cero al diez (sumando las dos manos).

- Clase paso a paso: https://ollerenac-uni.github.io/conteo-dedos/
- Diapositivas: https://ollerenac-uni.github.io/conteo-dedos/slides/
- Guía de laboratorios: https://ollerenac-uni.github.io/conteo-dedos/guia.html ([PDF](https://ollerenac-uni.github.io/conteo-dedos/guia-laboratorios.pdf))

## Atajo en Windows

Si ya preparaste tu computadora con el [preparador](https://ollerenac-uni.github.io/vision-por-computadora/) (se hace una sola vez y sirve para todos los experimentos), descarga el [ZIP del proyecto](https://github.com/ollerenac-uni/conteo-dedos/archive/refs/heads/main.zip), extráelo y haz doble clic en `correr.bat`.

## Instalación paso a paso en Windows

Necesitas Windows 10 u 11, cámara web y parlantes.

1. Instala [Python 3.12](https://www.python.org/downloads/windows/). En el instalador, marca **Add python.exe to PATH**.
2. Descarga el [ZIP del proyecto](https://github.com/ollerenac-uni/conteo-dedos/archive/refs/heads/main.zip) y extráelo.
3. Entra a la carpeta extraída, escribe `cmd` en la barra de dirección y presiona Enter.
4. Copia y pega estos tres comandos, uno por uno:

```bat
python -m venv .venv
```

```bat
.venv\Scripts\python -m pip install -r requirements.txt
```

```bat
.venv\Scripts\python hand_number.py
```

El segundo comando descarga las herramientas y puede tardar unos minutos. El tercero abre la ventana con la cámara: muestra la mano, mantenla quieta medio segundo y escucharás el número. Para salir, presiona `q` sobre la ventana.

Las siguientes veces solo hace falta el tercer comando.

## Instalación rápida en Linux

Necesitas Python 3.10 o superior, `git` y, para la voz, `speech-dispatcher` (el comando `spd-say`).

```bash
git clone https://github.com/ollerenac-uni/conteo-dedos.git
cd conteo-dedos
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python hand_number.py
```

## Opciones

Se agregan al final del comando que corre la aplicación.

| Opción | Qué hace |
|---|---|
| `--camera 1` | Usa otra cámara, si hay más de una. |
| `--hold 1` | Espera un segundo completo antes de hablar. |
| `--mute` | Muestra el número sin decirlo. |

## Si algo no funciona

| Lo que ves | Qué hacer |
|---|---|
| `python` no se reconoce como comando | Faltó marcar **Add python.exe to PATH**. Abre de nuevo el instalador de Python, elige *Modify* y márcalo. Cierra la terminal y ábrela otra vez. |
| No se pudo abrir la cámara | Cierra Zoom, Meet o Teams. Si tienes dos cámaras, prueba con `--camera 1`. |
| Se ve el número pero no se escucha | Revisa el volumen y el parlante seleccionado. |
| En Windows habla con acento inglés | Agrega una voz en español en Configuración → Hora e idioma → Voz. |
| Error con "DLL load failed" | Instala *Microsoft Visual C++ Redistributable* y vuelve a intentar. |

## Qué hay en el repositorio

| Archivo | Para qué sirve |
|---|---|
| `hand_number.py` | La aplicación. |
| `correr.bat` | Abre el experimento con doble clic en Windows. |
| `probar_camara.bat` | Prueba las cámaras y dice cuál usar si la imagen sale negra o borrosa. |
| `requirements.txt` | Las herramientas que se instalan (MediaPipe y, con ella, OpenCV). |
| `models/hand_landmarker.task` | El modelo de Google que ubica los 21 puntos de la mano. |
| `index.html` | La página de la clase. |
| `slides/` | Las diapositivas. |

## Estado de las pruebas

La aplicación fue probada en Ubuntu 22.04 con Python 3.10. La instalación en Windows sigue los paquetes publicados para Windows, pero todavía no fue probada en una computadora con Windows.
