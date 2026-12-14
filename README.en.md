# where-is-my-memory · Where is my memory?

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · **English** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

This macOS menu bar plugin groups helpers and renderers by app, including compressed memory. Analysis runs locally without AI services or third-party Python packages.

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `memory_pressure`

## Install

Install and open SwiftBar, then choose a plugin folder. Adjust PLUGIN_DIR below to match it.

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
<summary>Alternatively, clone the repository and symlink the script for easy updates.</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## Language

By default the plugin uses the first macOS language and falls back to English. To pin a language, replace auto at the top of the script with a code below and refresh. The environment variable takes precedence.

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=en ./memory-audit.5m.py
```

## Read the menu

Green means ample memory, yellow means moderate or low, and red means critical. Arrows mark changes of at least 10 percentage points over roughly an hour. Expand an app for uptime, up to eight processes with PIDs and a Quit action where available.

```text
Memory: Ample (56% available)
Physical 16 GB  Free 118 MB  Wired 2.8 GB
Available, last 58 min ▆▅▅ 72%→56%
Insights
• ChatGPT 1.6 GB: quit if unused
Memory by app (expand for processes)
  1.6 GB   21 proc.  ChatGPT
Refresh
Open Activity Monitor
```

When two or more browsers each use at least 200 MB, the estimate assumes you keep only the largest one. A warning appears when swap reaches 2 GB or 60%. Rapid growth alone does not prove a leak.

## Settings and removal

The filename sets the interval. Change .5m. to .10m. for ten minutes or use memory-audit.py for manual refresh.

The constants below control list length, large apps, long runtimes, change indicators and growth alerts, in that order.

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

The plugin keeps 24 hours of samples, plots two hours of trends and compares usage with about an hour ago. To uninstall, remove the plugin and the cache file below.

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
