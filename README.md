# where-is-my-memory（内存去哪了）

**简体中文** · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

一个轻量级 macOS [SwiftBar](https://github.com/swiftbar/SwiftBar) 插件，帮你把「到底是什么在吃内存」直接总结成几句人话。

- **零外部依赖**：只用 macOS 自带的 `top`、`ps`、`sysctl`、`vm_stat`、`memory_pressure` 和系统内置 `python3`。
- **纯本地、不消耗 AI token**：用确定性规则自动归因，单次执行约 0.5 秒。
- **按应用聚合内存足迹**：基于 `top` 的 `MEM`（足迹，含压缩记账），把同一个 App 底下几十个 Helper / Renderer 子进程合并统计，比活动监视器单进程列表更直观。
- **自带 24 小时历史趋势**：自动记录每次采样，画出近 2 小时可用内存走势，并标出近 1 小时内存暴涨的疑似泄漏应用。

## 界面语言

默认取 macOS 的首选语言，不支持时显示英文。要固定语言，请编辑插件顶部的 `LANGUAGE = "auto"`，将 `auto` 改成下表代码，然后刷新插件。环境变量 `MEMORY_AUDIT_LANG` 优先于脚本设置。繁体中文也识别 `zh-TW`、`zh-HK` 和 `zh-MO`。

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```bash
MEMORY_AUDIT_LANG=zh-Hant ./memory-audit.5m.py
```

## 效果示例

菜单栏显示系统可用内存百分比和状态色（绿：宽松 / 黄：一般或偏紧 / 红：紧张）；如果近 1 小时变化达到 10 个百分点，会带上 `↓` / `↑` 趋势箭头；内存偏紧或紧张时顺带显示头号占用应用。

### 如何读懂双口径统计

系统已用量按物理总量减空闲估算，包含固定内存、压缩器 RAM 和其余已用部分（含缓存）。菜单栏百分比来自 memory_pressure，并非空闲 RAM 占比。系统压力单独显示。

按 MEM 足迹排序，含压缩记账。RSS 为驻留量，共享页可能重复。CMPRS 表示进程的压缩页记账量。三列不能相加。预计减少的是足迹，实际释放量可能不同。

vm_stat 报告压缩器的逻辑数据量与实际驻留量。差值和比值可能受交换影响。可用百分比、压缩器 RAM、交换量分别绘制近两小时趋势，最多 24 个点。升级后压缩趋势从新样本开始。

```text
内存状态：宽松（系统可用 56%）
物理内存 16.0 GB　空闲 512 MB　固定 2.5 GB
已用 15.5 GB  ·  其他已用 9.0 GB  ·  系统压力 正常
压缩器 RAM 4.0 GB  ·  交换 512 MB / 2.0 GB
逻辑量 8.0 GB  ·  差值 4.0 GB  ·  2.00×
逻辑量 / 驻留量（可能受交换影响）
可用 近30分钟 ▆▆▆▅▅▅▅ 68%→56%
压缩器 RAM 30 分钟 ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
交换 30 分钟 ▁▂▃▅▆▇█ 320 MB→512 MB
---
结论
• Example 2.0 GB：不用就退出
预计足迹减少约 2.0 GB
---
按足迹排行 · 展开查看进程数与明细
采样足迹合计 2.8 GB（含压缩记账）
RSS 可能重复计入共享页，三列不可相加
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
```

展开任意应用，可以看到：
- 该应用进程数和最长运行时间；
- 占用最高的前 8 个子进程及 PID（`node` 等命令行进程会保留脚本路径，悬停可看 RSS、CMPRS 和命令行摘要）；
- 非系统应用的红色「退出」按钮（放在二级菜单里，防止误点）。

## 自动结论规则

脚本按以下规则归纳，**每个应用在结论里最多出现一次**，避免重复刷屏：

1. **多浏览器并开**：同时运行 2 个及以上浏览器（每个 ≥ 200 MB）时，汇总并估算只保留主浏览器可减少多少足迹。
2. **长时间挂着**：非系统、非浏览器应用占用 ≥ 1 GB 且运行超过 `12 小时`，提示不用就退出。
3. **单应用占用过大**：非系统应用占用 ≥ `1500 MB` 时点名。
4. **疑似内存泄漏 / 持续上涨**：对比约 1 小时前的历史记录，某应用上涨 ≥ `500 MB` 时写入结论，并在排行里标黄显示 `▲涨幅`；变化超过 `200 MB` 时在排行里标注 `▲` / `▼`。
5. **交换区吃紧**：Swap 已用 ≥ `2 GB` 或使用率 ≥ `60%` 时提醒交换区使用量较高。

## 安装与使用

### 1. 安装 SwiftBar

如果还没安装 SwiftBar：

```bash
brew install --cask swiftbar
```

打开 SwiftBar，按提示选一个插件目录（例如 `~/swiftbar-plugins`），建议在 SwiftBar 设置中开启 **Launch at Login（开机启动）**。

### 2. 放入插件

**方式 A：直接下载到插件目录**

```bash
# 将下面的目录替换成你在 SwiftBar 里设置的插件目录
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"

curl -fsSL https://raw.githubusercontent.com/woncc/where-is-my-memory/main/memory-audit.5m.py \
  -o "$PLUGIN_DIR/memory-audit.5m.py"
chmod +x "$PLUGIN_DIR/memory-audit.5m.py"
```

**方式 B：Clone 仓库后用软链接（方便 `git pull` 更新）**

```bash
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -sf "$(pwd)/where-is-my-memory/memory-audit.5m.py" "$HOME/swiftbar-plugins/memory-audit.5m.py"
```

放入后点一下 SwiftBar 的 **Refresh All**，或在终端执行：

```bash
open -g "swiftbar://refreshallplugins"
```

### 3. 调整刷新频率（或改为仅手动刷新）

SwiftBar 通过文件名中的时间段决定刷新间隔：

- **每 5 分钟自动刷新（默认）**：`memory-audit.5m.py`
- **每 10 分钟自动刷新**：改名为 `memory-audit.10m.py`
- **不自动刷新，点菜单「刷新」才跑**：去掉时间段，改名为 `memory-audit.py`

底部显示的刷新模式提示会自动随文件名变化。

### 4. 在终端直接运行

不装 SwiftBar 也可以直接把脚本跑在终端里看输出：

```bash
./memory-audit.5m.py
```

## 自定义配置

直接编辑 `memory-audit.5m.py` 顶部的常量即可：

```python
TOP_N = 12            # 排行显示多少个应用
BIG_APP_MB = 1500     # 单个应用超过这个值（MB）就点名
LONG_RUN_H = 12       # 超过 1 GB 且运行超过这么多小时，提示“长时间挂着”
GROW_SHOW_MB = 200    # 近 1 小时涨跌超过这个值（MB），在排行里标 ▲ / ▼
GROW_ALERT_MB = 500   # 近 1 小时涨幅超过这个值（MB），写进结论并标黄
```

- `BROWSERS`：浏览器集合，可按需补充你常用的浏览器名称。
- `FRIENDLY`：进程/应用名映射表（例如把 `wechatwebdevtools` 显示为「微信开发者工具」）。
- `SYSTEM`：系统核心进程白名单，不会出现在结论建议和退出按钮中。

## 历史数据与卸载

- 历史采样保存在 `~/Library/Caches/memory-audit/history.json`，只保留最近 24 小时数据，体积很小。
- 卸载只需删除插件文件和该缓存目录：

```bash
rm -f ~/swiftbar-plugins/memory-audit*.py
rm -rf ~/Library/Caches/memory-audit
```

## License

[MIT](LICENSE)
