# where-is-my-memory · ¿Adónde va mi memoria?

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **Español**

Este complemento para la barra de menús de macOS agrupa los procesos auxiliares y de renderizado por app e incluye la memoria comprimida. El análisis se realiza en el Mac sin servicios de IA.

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `memory_pressure`

## Instalación

Instala y abre SwiftBar, elige una carpeta de complementos y ajusta PLUGIN_DIR a esa ruta.

```bash
brew install --cask swiftbar
open -a SwiftBar
```

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
curl -fsSL https://raw.githubusercontent.com/woncc/where-is-my-memory/main/memory-audit.5m.py -o "$PLUGIN_DIR/memory-audit.5m.py"
chmod +x "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

<details>
<summary>También puedes clonar el repositorio y crear un enlace simbólico para facilitar las actualizaciones.</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## Idioma

Se usa el primer idioma de macOS o el inglés si no está disponible. Para fijar un idioma, sustituye auto al inicio del script por uno de estos códigos y actualiza el complemento. La variable de entorno tiene prioridad.

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=es ./memory-audit.5m.py
```

## Cómo leer el menú

El verde indica memoria suficiente, el amarillo moderada o escasa y el rojo una situación crítica. Las flechas indican cambios de al menos 10 puntos porcentuales en aproximadamente una hora. Despliega una app para ver el tiempo de ejecución, hasta ocho procesos con su PID y la opción de salir cuando esté disponible.

```text
Memoria: Suficiente (56% disponible)
Física 16 GB  Libre 118 MB  Fija 2.8 GB
Disponible en 58 min ▆▅▅ 72%→56%
Análisis
• ChatGPT 1.6 GB: cierra la app si no la usas
Memoria por app (despliega para ver procesos)
  1.6 GB   21 proc.  ChatGPT
Actualizar
Abrir Monitor de Actividad
```

Si dos o más navegadores consumen al menos 200 MB cada uno, el ahorro se calcula manteniendo abierto solo el que más consume. Se muestra un aviso al alcanzar 2 GB o el 60 % de intercambio. Un aumento rápido por sí solo no confirma una fuga.

## Configuración y desinstalación

El nombre del archivo determina el intervalo. Cambia .5m. por .10m. para actualizar cada diez minutos o usa memory-audit.py para actualizar manualmente.

Los valores controlan, en orden, la longitud de la lista, el consumo elevado, la ejecución prolongada, las variaciones visibles y las alertas de aumento.

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

Se conservan 24 horas de muestras, se muestran las dos últimas horas y se compara el consumo con el de hace aproximadamente una hora. Para desinstalar, elimina el complemento y el archivo de caché indicado abajo.

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
