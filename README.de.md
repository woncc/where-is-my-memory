# where-is-my-memory · Wo bleibt mein Arbeitsspeicher?

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Deutsch** · [Français](README.fr.md) · [Español](README.es.md)

Dieses macOS-Menüleisten-Plugin fasst Hilfsprozesse und Renderer pro App zusammen und zählt komprimierten Speicher mit. Die Analyse läuft lokal ohne KI-Dienste.

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `vm_stat` · `memory_pressure`

## Installation

SwiftBar installieren, öffnen und einen Plugin-Ordner auswählen. PLUGIN_DIR unten an diesen Pfad anpassen.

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
<summary>Für einfachere Updates lässt sich das Repository auch klonen und das Skript verlinken.</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## Sprache

Das Plugin verwendet die erste bevorzugte Sprache von macOS, bei fehlender Unterstützung Englisch. Für eine feste Sprache oben im Skript auto durch einen der folgenden Codes ersetzen und aktualisieren. Die Umgebungsvariable hat Vorrang.

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=de ./memory-audit.5m.py
```

## Menü lesen

Grün bedeutet ausreichend Speicher, Gelb mittlere oder knappe Reserven und Rot einen kritischen Zustand. Pfeile zeigen Änderungen ab 10 Prozentpunkten in etwa einer Stunde. Das Untermenü zeigt Laufzeit, bis zu acht Prozesse mit PID und gegebenenfalls eine Option zum Beenden.

### Physischer RAM und App-Footprint

Gesamt minus frei ergibt den geschätzten Verbrauch einschließlich reservierter Seiten, Kompressor-RAM und weiterer Nutzung wie Caches. Der Prozentwert von memory_pressure unterscheidet sich vom freien RAM-Anteil. Der Speicherdruck erscheint separat.

Sortiert wird nach MEM inklusive komprimierter Seiten. RSS zählt residente Seiten und kann gemeinsam genutzte Seiten mehrfach zählen. CMPRS erfasst die dem Prozess zugerechneten komprimierten Seiten. Die Spalten sind nicht addierbar. Die Footprint-Reduktion kann vom frei werdenden RAM abweichen.

vm_stat liefert logische und residente Kompressorgrößen. Swap kann Differenz und Verhältnis beeinflussen. Verfügbarkeit, Kompressor-RAM und Swap zeigen jeweils bis zu 24 Messwerte der letzten zwei Stunden. Die Kompressorhistorie beginnt nach dem Update.

```text
Speicher: Ausreichend (56% verfügbar)
Physisch 16.0 GB  Frei 512 MB  Reserviert 2.5 GB
Belegt 15.5 GB  ·  Sonstig belegt 9.0 GB  ·  Speicherdruck Normal
Kompressor-RAM 4.0 GB  ·  Swap 512 MB / 2.0 GB
Logische Größe 8.0 GB  ·  Differenz 4.0 GB  ·  2.00×
Logisch / resident (Swap kann Verhältnis ändern)
Verfügbar, letzte 30 Min. ▆▆▆▅▅▅▅ 68%→56%
Kompressor-RAM 30 Min. ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
Swap 30 Min. ▁▂▃▅▆▇█ 320 MB→512 MB
---
Auswertung
• Example 2.0 GB: bei Nichtgebrauch beenden
Geschätzte Footprint-Reduktion: 2.0 GB
---
Nach Footprint · für Prozesse aufklappen
Erfasster Footprint 2.8 GB (inkl. komprimierter Seiten)
RSS kann Seiten mehrfach zählen. Spalten nicht addieren.
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
```

Nutzen mindestens zwei Browser jeweils 200 MB oder mehr, zeigt das Plugin die mögliche Ersparnis, wenn nur der größte geöffnet bleibt. Ab 2 GB oder 60 % Swap erscheint eine Warnung. Schnelles Wachstum allein beweist kein Speicherleck.

## Einstellungen und Deinstallation

Der Dateiname bestimmt das Intervall. Für zehn Minuten .5m. durch .10m. ersetzen, für manuelle Aktualisierung memory-audit.py verwenden.

Die Werte steuern der Reihe nach Listenlänge, hohen Verbrauch, lange Laufzeit, Änderungsanzeige und Warnungen bei starkem Anstieg.

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

Das Plugin speichert Messwerte für 24 Stunden, zeigt den Verlauf der letzten zwei Stunden und vergleicht mit dem Stand vor etwa einer Stunde. Zur Deinstallation das Plugin und die folgende Cache-Datei löschen.

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
