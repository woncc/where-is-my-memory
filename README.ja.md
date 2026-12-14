# where-is-my-memory · メモリはどこへ？

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · **日本語** · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

macOS のメニューバーで、ヘルパーやレンダラーをアプリごとにまとめ、圧縮分を含むメモリ使用量を表示します。解析はすべてローカルで行い、AI サービスは使いません。

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `memory_pressure`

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

```text
メモリの余裕：十分（使用可能 56%）
物理 16 GB　空き 118 MB　固定 2.8 GB
使用可能 直近58分 ▆▅▅ 72%→56%
分析結果
• ChatGPT 1.6 GB：使っていなければ終了
アプリ別使用量（展開してプロセスを表示）
  1.6 GB   21 プロセス  ChatGPT
更新
アクティビティモニタを開く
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
