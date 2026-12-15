# where-is-my-memory · 記憶體去哪了？

[简体中文](README.md) · **繁體中文** · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

這個 macOS 外掛會將同一應用程式的輔助行程合併計算，包含已壓縮的記憶體。所有分析都在本機完成，不需 AI 服務。

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `vm_stat` · `memory_pressure`

## 安裝

安裝並開啟 SwiftBar，選擇外掛資料夾。若路徑不同，請修改下方的 PLUGIN_DIR。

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
<summary>也可以複製儲存庫並建立符號連結，方便日後更新。</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## 語言

預設跟隨 macOS 首選語言，不支援時顯示英文。可在外掛開頭將 auto 改為下列代碼，再重新整理。環境變數優先。

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=zh-Hant ./memory-audit.5m.py
```

## 如何閱讀選單

綠色代表記憶體充足，黃色代表一般或偏低，紅色代表吃緊。近一小時變化達 10 個百分點會顯示箭頭。展開應用程式可查看執行時間、前八個行程與 PID，並可結束符合條件的應用程式。

### 如何閱讀兩種統計

已使用量以總量減閒置估算，含固定記憶體、壓縮器 RAM 與其他用量（含快取）。選單列的 memory_pressure 百分比並非閒置比例，系統壓力另列。

依 MEM 足跡排序，含壓縮計帳。RSS 為駐留量，共用頁可能重複。CMPRS 為行程的壓縮頁計帳量。三欄不可相加，足跡減少量不等於實際釋出的 RAM。

vm_stat 提供壓縮器邏輯量和駐留量，差額及比值可能受交換影響。可用比例、壓縮器 RAM 與交換量分別顯示近兩小時最多 24 筆趨勢。壓縮趨勢從更新後開始。

```text
記憶體狀態：充足（可用 56%）
實體記憶體 16.0 GB　閒置 512 MB　固定 2.5 GB
已使用 15.5 GB  ·  其他使用量 9.0 GB  ·  系統壓力 正常
壓縮器 RAM 4.0 GB  ·  交換空間 512 MB / 2.0 GB
邏輯大小 8.0 GB  ·  差額 4.0 GB  ·  2.00×
邏輯量 / 駐留量（可能受交換影響）
可用 最近30分鐘 ▆▆▆▅▅▅▅ 68%→56%
壓縮器 RAM 30 分鐘 ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
交換空間 30 分鐘 ▁▂▃▅▆▇█ 320 MB→512 MB
---
分析結果
• Example 2.0 GB：不用時可結束
預計足跡減少約 2.0 GB
---
依足跡排序 · 展開查看行程數與明細
取樣足跡合計 2.8 GB（含壓縮計帳）
RSS 可能重複計入共享頁，三欄不可相加
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
```

若至少兩個瀏覽器各使用 200 MB，會估算只保留用量最大者可釋出的空間。交換空間使用達 2 GB 或 60% 時會提醒。快速成長不一定代表記憶體洩漏。

## 設定與移除

檔名決定更新間隔。將 .5m. 改為 .10m. 可每十分鐘更新，移除時間則僅手動更新。

排行數量、用量門檻、長時間執行門檻、漲跌標記與成長警示依序如下。

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

保留 24 小時記錄，顯示近兩小時趨勢，比較約一小時前的用量。移除時刪除外掛及下方快取檔案。

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
