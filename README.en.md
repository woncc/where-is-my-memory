# where-is-my-memory · Where is my memory?

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · **English** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

This macOS menu bar plugin groups helpers and renderers by app, including compressed memory. Analysis runs locally without AI services or third-party Python packages.

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `vm_stat` · `memory_pressure`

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

### Physical RAM and app footprints

Used RAM is estimated as total minus unused. It includes wired pages, compressor RAM and other use such as caches. The menu bar shows the memory_pressure percentage, distinct from unused RAM. System pressure is listed separately.

Apps are ranked by MEM footprint, including compressed pages. RSS counts resident pages and may repeat shared pages. CMPRS tracks compressed pages charged to each process. Never add the columns. Estimated footprint reductions may differ from RAM freed.

vm_stat supplies logical and resident compressor sizes. Swap can affect their difference and ratio. Availability, compressor RAM and swap each show up to 24 samples from the last two hours. Compressor history starts after upgrading.

```text
Memory: Ample (56% available)
Physical 16.0 GB  Free 512 MB  Wired 2.5 GB
Used 15.5 GB  ·  Other used 9.0 GB  ·  Memory pressure Normal
Compressor RAM 4.0 GB  ·  Swap 512 MB / 2.0 GB
Logical size 8.0 GB  ·  Difference 4.0 GB  ·  2.00×
Logical / resident (swap may affect ratio)
Available, last 30 min ▆▆▆▅▅▅▅ 68%→56%
Compressor RAM 30 min ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
Swap 30 min ▁▂▃▅▆▇█ 320 MB→512 MB
---
Insights
• Example 2.0 GB: quit if unused
Estimated footprint reduction: 2.0 GB
---
By footprint · expand for process details
Sampled footprint 2.8 GB (incl. compressed pages)
RSS may count shared pages twice. Do not add columns.
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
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
