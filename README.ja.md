# where-is-my-memory · メモリはどこへ？

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · **日本語** · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

macOS のメニューバーで、ヘルパーやレンダラーをアプリごとにまとめ、圧縮分を含むメモリ使用量を表示します。解析はすべてローカルで行い、AI サービスは使いません。

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `vm_stat` · `memory_pressure`

## インストール

SwiftBar をインストールして起動し、プラグインフォルダを選択します。下の PLUGIN_DIR をその場所に合わせてください。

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
<summary>更新しやすいように、リポジトリをクローンしてシンボリックリンクを作成する方法もあります。</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## 言語

macOS の最優先言語に従い、未対応の場合は英語を表示します。固定するにはスクリプト冒頭の auto を下記のコードに変更して更新します。環境変数が優先されます。

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=ja ./memory-audit.5m.py
```

## メニューの見方

緑は余裕あり、黄は普通または少なめ、赤は逼迫を表します。約1時間で10ポイント以上変化すると矢印が付きます。アプリを展開すると稼働時間、最大8件のプロセスと PID、対象アプリの終了操作が表示されます。

### 物理メモリとアプリのフットプリント

総量から空きを引いた使用量には固定、圧縮用 RAM、キャッシュなどが含まれます。メニューバーの memory_pressure の値は空き RAM の割合とは異なります。メモリプレッシャーは別表示です。

圧縮分を含む MEM 順に表示します。RSS は常駐量で共有ページが重複する場合があります。CMPRS はプロセスに計上された圧縮ページ量です。3列は合算できません。削減見込みは実際の RAM 解放量と異なる場合があります。

vm_stat の圧縮器の論理量と常駐量の差や比率はスワップの影響を受けます。使用可能率、圧縮用 RAM、スワップの直近2時間を最大24点で表示します。圧縮履歴は更新後からです。

```text
メモリの余裕：十分（使用可能 56%）
物理 16.0 GB　空き 512 MB　固定 2.5 GB
使用中 15.5 GB  ·  その他の使用量 9.0 GB  ·  メモリプレッシャー 正常
圧縮用 RAM 4.0 GB  ·  スワップ 512 MB / 2.0 GB
論理サイズ 8.0 GB  ·  差分 4.0 GB  ·  2.00×
論理量 / 常駐量（スワップの影響あり）
使用可能 直近30分 ▆▆▆▅▅▅▅ 68%→56%
圧縮用 RAM 30分 ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
スワップ 30分 ▁▂▃▅▆▇█ 320 MB→512 MB
---
分析結果
• Example 2.0 GB：使っていなければ終了
フットプリント削減の目安：2.0 GB
---
フットプリント順 · 展開して詳細を表示
計測したフットプリント合計 2.8 GB（圧縮分込み）
RSS は共有ページの重複あり。各列は合算不可
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
```

各200 MB以上のブラウザが複数あると、最大のものだけを残した場合の節約量を見積もります。スワップが2 GBまたは60%に達すると警告します。急増だけではメモリリークと断定できません。

## 設定と削除

更新間隔はファイル名で決まります。.5m. を .10m. にすると10分ごと、memory-audit.py にすると手動更新になります。

以下は順に表示件数、大容量アプリ、長時間稼働、増減表示、増加警告の設定です。

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

24時間分を保存し、直近2時間の推移と約1時間前との差を表示します。削除するにはプラグインと下記のキャッシュファイルを取り除きます。

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
