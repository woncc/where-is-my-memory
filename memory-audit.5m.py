#!/usr/bin/python3
# -*- coding: utf-8 -*-
# <xbar.title>内存去哪了</xbar.title>
# <xbar.version>1.1</xbar.version>
# <xbar.author>woncc</xbar.author>
# <xbar.author.github>woncc</xbar.author.github>
# <xbar.desc>macOS 内存占用分析插件：按应用汇总真实占用（含压缩），记录 24 小时历史趋势，自动给出排查结论。纯本地运行，不消耗任何 AI token。</xbar.desc>
# <xbar.dependencies>macOS 自带 top / ps / sysctl / memory_pressure / python3</xbar.dependencies>
# <swiftbar.hideRunInTerminal>true</swiftbar.hideRunInTerminal>
# <swiftbar.hideDisablePlugin>false</swiftbar.hideDisablePlugin>
# <swiftbar.refreshOnOpen>false</swiftbar.refreshOnOpen>
#
# 文件名里的 .5m. 表示 SwiftBar 每 5 分钟自动运行一次；去掉 .5m（改名为 memory-audit.py）即变为仅手动刷新。
# 每次采样记录保存到 ~/Library/Caches/memory-audit/history.json（保留 24 小时），用于分析趋势。
# 终端里也可以直接运行：./memory-audit.5m.py

import json
import os
import re
import subprocess
import time

TOP_N = 12            # 排行显示多少个应用
BIG_APP_MB = 1500     # 单个应用超过这个值就点名
LONG_RUN_H = 12       # 超过 1 GB 且运行超过这么多小时，提示“长时间挂着”
GROW_SHOW_MB = 200    # 近 1 小时涨幅超过这个值，在排行里标出来
GROW_ALERT_MB = 500   # 近 1 小时涨幅超过这个值，写进结论（疑似泄漏）
HIST_FILE = os.path.expanduser("~/Library/Caches/memory-audit/history.json")

BROWSERS = {
    "Google Chrome", "Firefox", "LibreWolf", "Safari", "Microsoft Edge", "Arc",
    "Brave Browser", "Opera", "Vivaldi", "Chromium", "Zen", "Zen Browser",
    "Orion", "Waterfox", "WebKit 网页进程（Safari 等）",
}

FRIENDLY = {
    "wechatwebdevtools": "微信开发者工具",
    "com.apple.WebKit.WebContent": "WebKit 网页进程（Safari 等）",
    "com.apple.WebKit.GPU": "WebKit 网页进程（Safari 等）",
    "com.apple.WebKit.Networking": "WebKit 网页进程（Safari 等）",
    "Electron": "Electron 应用",
}

# 系统核心进程，不建议退出
SYSTEM = {"WindowServer", "kernel_task", "launchd", "Finder", "Dock", "SystemUIServer",
          "loginwindow", "mds_stores", "ControlCenter"}

MONO = "font=Menlo size=12 trim=false"


def run(args, timeout=15):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def to_mb(v):
    m = re.match(r"([\d.]+)([BKMGT]?)", v.strip())
    if not m:
        return 0.0
    n, u = float(m.group(1)), m.group(2)
    return {"B": n / 1048576, "K": n / 1024, "": n / 1048576, "M": n,
            "G": n * 1024, "T": n * 1048576}[u]


def fmt(mb):
    return "%.1f GB" % (mb / 1024) if mb >= 1024 else "%d MB" % round(mb)


def etime_h(s):
    s = s.strip()
    days = 0
    if "-" in s:
        d, s = s.split("-", 1)
        days = int(d)
    parts = [int(p) for p in s.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    h, m, sec = parts
    return days * 24 + h + m / 60 + sec / 3600


def fmt_h(h):
    if h >= 48:
        return "%d 天 %d 小时" % (h // 24, h % 24)
    if h >= 1:
        return "%d 小时" % h
    return "%d 分钟" % max(1, h * 60)


def clean(s):
    return s.replace("|", "/").replace("\n", " ")


def group_key(path):
    m = re.search(r"([^/]+)\.app/", path)
    if m:
        k = m.group(1)
    else:
        k = os.path.basename(path)
    return FRIENDLY.get(k, k)


def app_name_for_quit(path):
    m = re.search(r"/([^/]+)\.app/", path)
    return m.group(1) if m else None


def refresh_label():
    name = os.path.basename(__file__)
    m = re.search(r"\.(\d+)([smhd])\.[^.]+$", name)
    if not m:
        return "仅手动刷新"
    unit = {"s": "秒", "m": "分钟", "h": "小时", "d": "天"}[m.group(2)]
    return "每 %s %s自动刷新" % (m.group(1), unit)


# ---------------- 采集 ----------------
total_mb = int(run(["sysctl", "-n", "hw.memsize"]) or 0) / 1048576
swap = run(["sysctl", "-n", "vm.swapusage"])
swap_total = to_mb((re.search(r"total = ([\d.]+M)", swap) or [None, "0M"])[1])
swap_used = to_mb((re.search(r"used = ([\d.]+M)", swap) or [None, "0M"])[1])
level = int((run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"]) or "1").strip() or 1)
mp = run(["memory_pressure"])
m = re.search(r"free percentage: (\d+)%", mp)
free_pct = int(m.group(1)) if m else -1

top_out = run(["top", "-l", "1", "-o", "mem", "-n", "800", "-stats", "pid,mem"])
phys = re.search(r"PhysMem: (\S+) used \((\S+) wired, (\S+) compressor\), (\S+) unused", top_out)
wired_mb = to_mb(phys.group(2)) if phys else 0
comp_mb = to_mb(phys.group(3)) if phys else 0
unused_mb = to_mb(phys.group(4)) if phys else 0

mem_by_pid = {}
started = False
for line in top_out.splitlines():
    if line.startswith("PID"):
        started = True
        continue
    if started:
        p = line.split()
        if len(p) >= 2 and p[0].isdigit():
            mem_by_pid[int(p[0])] = to_mb(p[1])

procs = {}
for line in run(["ps", "-axo", "pid=,etime=,comm="]).splitlines():
    p = line.strip().split(None, 2)
    if len(p) == 3 and p[0].isdigit():
        procs[int(p[0])] = (p[1], p[2])
args_by_pid = {}
for line in run(["ps", "-axo", "pid=,args="]).splitlines():
    p = line.strip().split(None, 1)
    if len(p) == 2 and p[0].isdigit():
        args_by_pid[int(p[0])] = p[1]

groups = {}
for pid, mb in mem_by_pid.items():
    if pid not in procs:
        continue
    et, comm = procs[pid]
    k = group_key(comm)
    g = groups.setdefault(k, {"mb": 0.0, "n": 0, "oldest_h": 0.0, "procs": [], "quit": None})
    g["mb"] += mb
    g["n"] += 1
    h = etime_h(et)
    g["oldest_h"] = max(g["oldest_h"], h)
    g["procs"].append((mb, pid, h, comm))
    if g["quit"] is None:
        g["quit"] = app_name_for_quit(comm)

proc_total = sum(g["mb"] for g in groups.values())
ranked = sorted(groups.items(), key=lambda kv: -kv[1]["mb"])

# ---------------- 历史 / 趋势 ----------------
now = time.time()
try:
    with open(HIST_FILE) as f:
        hist = [h for h in json.load(f) if now - h["t"] <= 86400]
except Exception:
    hist = []
snap = {"t": now, "free": free_pct, "swap": round(swap_used),
        "apps": {k: round(g["mb"]) for k, g in ranked[:40]}}
if hist and now - hist[-1]["t"] < 60:
    hist[-1] = snap
else:
    hist.append(snap)
try:
    os.makedirs(os.path.dirname(HIST_FILE), exist_ok=True)
    tmp = HIST_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(hist, f, ensure_ascii=False)
    os.replace(tmp, HIST_FILE)
except Exception:
    pass


def base_at(sec):
    """约 sec 秒前的那次记录（至少要隔 sec/2 才算数）。"""
    cands = [h for h in hist[:-1] if now - h["t"] <= sec * 1.25]
    if not cands:
        return None
    b = cands[0]
    return b if now - b["t"] >= sec * 0.5 else None


base = base_at(3600)
base_min = int((now - base["t"]) / 60) if base else 0
delta = {}
if base:
    for k, g in ranked:
        if k in base["apps"]:
            delta[k] = g["mb"] - base["apps"][k]

BLOCKS = "▁▂▃▄▅▆▇█"
recent = [h["free"] for h in hist if now - h["t"] <= 7200 and h["free"] >= 0][-24:]
spark = "".join(BLOCKS[min(7, max(0, int(v / 100 * 8)))] for v in recent)

# ---------------- 结论 ----------------
findings = []   # (文本, 预计可省 MB)
named = set()

browsers = [(k, g) for k, g in ranked if k in BROWSERS and g["mb"] >= 200]
if len(browsers) >= 2:
    total_b = sum(g["mb"] for _, g in browsers)
    keep = browsers[0]
    save = total_b - keep[1]["mb"]
    names = "、".join("%s %s" % (k, fmt(g["mb"])) for k, g in browsers)
    extra = []
    kd = delta.get(keep[0], 0)
    if kd >= GROW_ALERT_MB:
        extra.append("%s 近 %d 分钟还涨了 %s" % (keep[0], base_min, fmt(kd)))
    if keep[1]["mb"] >= BIG_APP_MB:
        extra.append("%s 本身标签页/窗口也偏多" % keep[0])
    findings.append(("同时开着 %d 个浏览器：%s；只留 %s 约可省 %s%s"
                     % (len(browsers), names, keep[0], fmt(save),
                        "；" + "，".join(extra) if extra else ""), save))
    named.update(k for k, _ in browsers)

# 每个应用最多一行：把“长时间挂着 / 占用大 / 在上涨”合并到同一行
for k, g in ranked:
    if k in SYSTEM or k in named:
        continue
    reasons = []
    d = delta.get(k, 0)
    if d >= GROW_ALERT_MB:
        reasons.append("近 %d 分钟涨了 %s，可能在泄漏或越开越多" % (base_min, fmt(d)))
    long_run = g["mb"] >= 1024 and g["oldest_h"] >= LONG_RUN_H and k not in BROWSERS
    if long_run:
        reasons.append("已运行 %s" % fmt_h(g["oldest_h"]))
    if g["mb"] >= BIG_APP_MB or long_run:
        reasons.append("标签页/窗口太多" if k in BROWSERS else "不用就退出")
    if reasons:
        save = 0 if k in BROWSERS or not (long_run or g["mb"] >= BIG_APP_MB) else g["mb"]
        findings.append(("%s %s：%s" % (k, fmt(g["mb"]), "，".join(reasons)), save))
        named.add(k)

swap_pct = swap_used / swap_total * 100 if swap_total else 0
if swap_used >= 2048 or swap_pct >= 60:
    findings.append(("交换区已用 %s / %s，内存长期不够、在拿硬盘顶" % (fmt(swap_used), fmt(swap_total)), 0))

save_total = sum(s for _, s in findings)

if level >= 4:
    status, color, icon = "紧张", "#e5484d", "memorychip.fill"
elif level >= 2 or (0 <= free_pct < 30):
    status, color, icon = "偏紧", "#f5a524", "memorychip.fill"
elif free_pct < 50 or swap_used >= 2048:
    status, color, icon = "一般", "#f5a524", "memorychip"
else:
    status, color, icon = "宽松", "#30a46c", "memorychip"

# ---------------- 输出 ----------------
title = "%d%%" % free_pct if free_pct >= 0 else "?"
if base and free_pct >= 0 and base["free"] >= 0:
    if free_pct - base["free"] <= -10:
        title += "↓"
    elif free_pct - base["free"] >= 10:
        title += "↑"
if status in ("偏紧", "紧张") and ranked:
    title += " · " + ranked[0][0]
print("%s | sfimage=%s sfcolor=%s" % (title, icon, color))
print("---")
print("内存状态：%s（系统可用 %d%%） | color=%s size=14" % (status, free_pct, color))
print("物理内存 %s　空闲 %s　固定 %s | %s" % (fmt(total_mb), fmt(unused_mb), fmt(wired_mb), MONO))
print("压缩 %s　交换 %s / %s | %s" % (fmt(comp_mb), fmt(swap_used), fmt(swap_total), MONO))
print("进程合计 %s（含被压缩部分） | %s" % (fmt(proc_total), MONO))
if len(recent) >= 2:
    print("可用 近%d分钟 %s %d%%→%d%% | %s" % (int((now - hist[-len(recent)]["t"]) / 60) or 1,
          spark, recent[0], recent[-1], MONO))
else:
    print("趋势：再过几次刷新就能看到变化 | color=gray")
print("---")
print("结论 | size=14")
if findings:
    for text, _ in findings:
        print("• %s | color=%s" % (clean(text), "#f5a524"))
    if save_total > 0:
        print("按上面处理，预计可腾出约 %s | color=%s" % (fmt(save_total), "#30a46c"))
else:
    print("• 没有明显浪费内存的程序 | color=#30a46c")
print("---")
print("按应用排行（点开看进程） | size=14")
for k, g in ranked[:TOP_N]:
    d = delta.get(k, 0)
    tag = "  ▲%s" % fmt(d) if d >= GROW_SHOW_MB else ("  ▼%s" % fmt(-d) if d <= -GROW_SHOW_MB else "")
    print("%8s  %3d 进程  %s%s | %s%s" % (fmt(g["mb"]), g["n"], clean(k), tag, MONO,
          " color=#f5a524" if d >= GROW_ALERT_MB else ""))
    print("--已运行最久 %s | color=gray" % fmt_h(g["oldest_h"]))
    for mb, pid, h, comm in sorted(g["procs"], reverse=True)[:8]:
        a = args_by_pid.get(pid, comm)
        if "/" in a.split(" ")[0] and ".app/" in a:
            label = os.path.basename(comm)
        else:
            label = a
        label = clean(label).replace(os.path.expanduser("~"), "~")
        full = label.replace('"', "'")
        if len(label) > 70:
            label = label[:24] + "…" + label[-45:]
        print('--%8s  pid %-6d %s | %s tooltip="%s"' % (fmt(mb), pid, label, MONO, full[:400]))
    if len(g["procs"]) > 8:
        print("--…还有 %d 个进程 | color=gray" % (len(g["procs"]) - 8))
    if g["quit"] and k not in SYSTEM:
        print("-----")
        print("--退出 %s | bash=/usr/bin/osascript param1=-e param2='quit app \"%s\"' terminal=false refresh=true color=#e5484d"
              % (clean(g["quit"]), g["quit"].replace("'", "")))
print("---")
print("刷新 | refresh=true sfimage=arrow.clockwise")
print("打开活动监视器 | bash=/usr/bin/open param1=-a param2='Activity Monitor' terminal=false sfimage=chart.bar")
print("更新于 %s　%s | color=gray size=11" % (time.strftime("%H:%M:%S"), refresh_label()))
