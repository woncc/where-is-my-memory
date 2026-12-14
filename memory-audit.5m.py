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

LANGUAGE = "auto"      # auto / zh / zh-Hant / en / ja / ko / de / fr / es. MEMORY_AUDIT_LANG overrides this setting.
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


MESSAGES = {
    "WebKit 网页进程（Safari 等）": {
        "en": "WebKit content (Safari, etc.)",
        "ja": "WebKit コンテンツ（Safari など）",
        "zh-Hant": "WebKit 網頁內容（Safari 等）",
        "ko": "WebKit 콘텐츠(Safari 등)",
        "de": "WebKit-Inhalte (Safari usw.)",
        "fr": "Contenu WebKit (Safari, etc.)",
        "es": "Contenido WebKit (Safari, etc.)"
    },
    "微信开发者工具": {
        "en": "WeChat DevTools",
        "ja": "WeChat 開発者ツール",
        "zh-Hant": "微信開發者工具",
        "ko": "WeChat 개발자 도구",
        "de": "WeChat-Entwicklertools",
        "fr": "Outils de développement WeChat",
        "es": "Herramientas de desarrollo de WeChat"
    },
    "Electron 应用": {
        "en": "Electron apps",
        "ja": "Electron アプリ",
        "zh-Hant": "Electron 應用程式",
        "ko": "Electron 앱",
        "de": "Electron-Apps",
        "fr": "Apps Electron",
        "es": "Apps de Electron"
    },
    "%d 天 %d 小时": {
        "en": "%d d %d h",
        "ja": "%d日%d時間",
        "zh-Hant": "%d 天 %d 小時",
        "ko": "%d일 %d시간",
        "de": "%d T. %d Std.",
        "fr": "%d j %d h",
        "es": "%d d %d h"
    },
    "%d 小时": {
        "en": "%d h",
        "ja": "%d時間",
        "zh-Hant": "%d 小時",
        "ko": "%d시간",
        "de": "%d Std.",
        "fr": "%d h",
        "es": "%d h"
    },
    "%d 分钟": {
        "en": "%d min",
        "ja": "%d分",
        "zh-Hant": "%d 分鐘",
        "ko": "%d분",
        "de": "%d Min.",
        "fr": "%d min",
        "es": "%d min"
    },
    "仅手动刷新": {
        "en": "Manual refresh only",
        "ja": "手動更新のみ",
        "zh-Hant": "僅手動更新",
        "ko": "수동 새로 고침만",
        "de": "Nur manuell aktualisieren",
        "fr": "Actualisation manuelle",
        "es": "Solo actualización manual"
    },
    "秒": {
        "en": "sec",
        "ja": "秒",
        "zh-Hant": "秒",
        "ko": "초",
        "de": "Sek.",
        "fr": "s",
        "es": "s"
    },
    "分钟": {
        "en": "min",
        "ja": "分",
        "zh-Hant": "分鐘",
        "ko": "분",
        "de": "Min.",
        "fr": "min",
        "es": "min"
    },
    "小时": {
        "en": "h",
        "ja": "時間",
        "zh-Hant": "小時",
        "ko": "시간",
        "de": "Std.",
        "fr": "h",
        "es": "h"
    },
    "天": {
        "en": "d",
        "ja": "日",
        "zh-Hant": "天",
        "ko": "일",
        "de": "T.",
        "fr": "j",
        "es": "d"
    },
    "每 %s %s自动刷新": {
        "en": "Refresh every %s %s",
        "ja": "%s%sごとに更新",
        "zh-Hant": "每 %s %s自動更新",
        "ko": "%s%s마다 새로 고침",
        "de": "Intervall: %s %s",
        "fr": "Intervalle : %s %s",
        "es": "Cada %s %s"
    },
    "、": {
        "en": ", ",
        "ja": "、",
        "zh-Hant": "、",
        "ko": ", ",
        "de": ", ",
        "fr": ", ",
        "es": ", "
    },
    "；": {
        "en": ". ",
        "ja": "。",
        "zh-Hant": "；",
        "ko": ". ",
        "de": ". ",
        "fr": ". ",
        "es": ". "
    },
    "，": {
        "en": ", ",
        "ja": "、",
        "zh-Hant": "，",
        "ko": ", ",
        "de": ", ",
        "fr": ", ",
        "es": ", "
    },
    "%s 近 %d 分钟还涨了 %s": {
        "en": "%s grew over the last %d min by %s",
        "ja": "%s は直近%d分で%s増加",
        "zh-Hant": "%s 在最近 %d 分鐘又增加了 %s",
        "ko": "%s 메모리가 최근 %d분간 %s 증가했습니다",
        "de": "%s in den letzten %d Min.: +%s",
        "fr": "%s sur les %d dernières min : +%s",
        "es": "%s en los últimos %d min: +%s"
    },
    "%s 本身标签页/窗口也偏多": {
        "en": "Check open tabs and windows in %s",
        "ja": "%s のタブやウインドウも確認してください",
        "zh-Hant": "%s 的分頁或視窗也偏多",
        "ko": "%s의 탭과 창을 확인하세요",
        "de": "Tabs und Fenster in %s prüfen",
        "fr": "Vérifiez les onglets et fenêtres de %s",
        "es": "Revisa las pestañas y ventanas de %s"
    },
    "同时开着 %d 个浏览器：%s；只留 %s 约可省 %s%s": {
        "en": "%d browsers open: %s. Keeping only %s could free %s%s",
        "ja": "ブラウザを%d個使用中（%s）。%s だけ残すと約%s解放できます%s",
        "zh-Hant": "同時開啟 %d 個瀏覽器：%s；只保留 %s 約可釋出 %s%s",
        "ko": "브라우저 %d개 실행 중: %s. %s만 남기면 약 %s 확보 가능%s",
        "de": "%d Browser geöffnet: %s. Nur %s geöffnet lassen und etwa %s freigeben%s",
        "fr": "%d navigateurs ouverts : %s. Garder uniquement %s pourrait libérer %s%s",
        "es": "%d navegadores abiertos: %s. Mantener solo %s podría liberar %s%s"
    },
    "近 %d 分钟涨了 %s，可能在泄漏或越开越多": {
        "en": "up in the last %d min by %s, possibly a leak or increased use",
        "ja": "直近%d分で%s増加。メモリリークまたは使用量増加の可能性",
        "zh-Hant": "最近 %d 分鐘增加了 %s，可能有記憶體洩漏或使用量增加",
        "ko": "최근 %d분간 %s 증가, 메모리 누수 또는 사용량 증가 가능성",
        "de": "in %d Min. um %s gestiegen, eventuell Speicherleck oder erhöhte Nutzung",
        "fr": "en %d min : +%s, fuite possible ou utilisation accrue",
        "es": "en %d min: +%s, posible fuga o mayor uso"
    },
    "已运行 %s": {
        "en": "running for %s",
        "ja": "起動から%s",
        "zh-Hant": "已執行 %s",
        "ko": "실행 시간 %s",
        "de": "läuft seit %s",
        "fr": "en cours depuis %s",
        "es": "en ejecución desde hace %s"
    },
    "标签页/窗口太多": {
        "en": "check open tabs and windows",
        "ja": "タブやウインドウを確認",
        "zh-Hant": "請檢查分頁和視窗",
        "ko": "탭과 창 확인",
        "de": "Tabs und Fenster prüfen",
        "fr": "vérifiez les onglets et fenêtres",
        "es": "revisa las pestañas y ventanas"
    },
    "不用就退出": {
        "en": "quit if unused",
        "ja": "使っていなければ終了",
        "zh-Hant": "不用時可結束",
        "ko": "사용하지 않으면 종료",
        "de": "bei Nichtgebrauch beenden",
        "fr": "quittez l’app si elle est inutilisée",
        "es": "cierra la app si no la usas"
    },
    "%s %s：%s": {
        "en": "%s %s: %s",
        "ja": "%s %s：%s",
        "zh-Hant": "%s %s：%s",
        "ko": "%s %s: %s",
        "de": "%s %s: %s",
        "fr": "%s %s : %s",
        "es": "%s %s: %s"
    },
    "交换区已用 %s / %s，内存长期不够、在拿硬盘顶": {
        "en": "Swap used: %s / %s. High swap use may indicate sustained memory pressure.",
        "ja": "スワップ使用量 %s / %s。メモリ不足が続いている可能性があります",
        "zh-Hant": "已使用交換空間 %s / %s，記憶體可能持續不足",
        "ko": "스왑 사용량 %s / %s. 메모리 부족이 지속될 수 있습니다",
        "de": "Swap: %s / %s. Möglicherweise anhaltender Speicherdruck.",
        "fr": "Swap utilisé : %s / %s. Pression mémoire potentiellement élevée.",
        "es": "Intercambio: %s / %s. Puede que falte memoria desde hace tiempo."
    },
    "紧张": {
        "en": "Critical",
        "ja": "逼迫",
        "zh-Hant": "吃緊",
        "ko": "매우 부족",
        "de": "Kritisch",
        "fr": "Critique",
        "es": "Crítica"
    },
    "偏紧": {
        "en": "Low",
        "ja": "少なめ",
        "zh-Hant": "偏低",
        "ko": "부족",
        "de": "Knapp",
        "fr": "Faible",
        "es": "Escasa"
    },
    "一般": {
        "en": "Moderate",
        "ja": "普通",
        "zh-Hant": "一般",
        "ko": "보통",
        "de": "Mittel",
        "fr": "Moyenne",
        "es": "Moderada"
    },
    "宽松": {
        "en": "Ample",
        "ja": "十分",
        "zh-Hant": "充足",
        "ko": "여유",
        "de": "Ausreichend",
        "fr": "Suffisante",
        "es": "Suficiente"
    },
    "内存状态：%s（系统可用 %d%%）": {
        "en": "Memory: %s (%d%% available)",
        "ja": "メモリの余裕：%s（使用可能 %d%%）",
        "zh-Hant": "記憶體狀態：%s（可用 %d%%）",
        "ko": "메모리: %s (사용 가능 %d%%)",
        "de": "Speicher: %s (%d%% verfügbar)",
        "fr": "Mémoire : %s (%d%% disponibles)",
        "es": "Memoria: %s (%d%% disponible)"
    },
    "物理内存 %s　空闲 %s　固定 %s": {
        "en": "Physical %s  Free %s  Wired %s",
        "ja": "物理 %s　空き %s　固定 %s",
        "zh-Hant": "實體記憶體 %s　閒置 %s　固定 %s",
        "ko": "물리 %s  여유 %s  고정 %s",
        "de": "Physisch %s  Frei %s  Reserviert %s",
        "fr": "Physique %s  Libre %s  Résidente %s",
        "es": "Física %s  Libre %s  Fija %s"
    },
    "压缩 %s　交换 %s / %s": {
        "en": "Compressed %s  Swap %s / %s",
        "ja": "圧縮 %s　スワップ %s / %s",
        "zh-Hant": "已壓縮 %s　交換 %s / %s",
        "ko": "압축 %s  스왑 %s / %s",
        "de": "Komprimiert %s  Swap %s / %s",
        "fr": "Compressée %s  Swap %s / %s",
        "es": "Comprimida %s  Intercambio %s / %s"
    },
    "进程合计 %s（含被压缩部分）": {
        "en": "Processes %s (including compressed memory)",
        "ja": "プロセス合計 %s（圧縮分を含む）",
        "zh-Hant": "行程合計 %s（含已壓縮部分）",
        "ko": "프로세스 합계 %s (압축 포함)",
        "de": "Prozesse %s (inkl. komprimiertem Speicher)",
        "fr": "Processus %s (mémoire compressée incluse)",
        "es": "Procesos %s (incluye memoria comprimida)"
    },
    "可用 近%d分钟 %s %d%%→%d%%": {
        "en": "Available, last %d min %s %d%%→%d%%",
        "ja": "使用可能 直近%d分 %s %d%%→%d%%",
        "zh-Hant": "可用 最近%d分鐘 %s %d%%→%d%%",
        "ko": "최근 %d분 사용 가능 %s %d%%→%d%%",
        "de": "Verfügbar, letzte %d Min. %s %d%%→%d%%",
        "fr": "Disponible sur %d min %s %d%%→%d%%",
        "es": "Disponible en %d min %s %d%%→%d%%"
    },
    "趋势：再过几次刷新就能看到变化": {
        "en": "Trends will appear after a few refreshes",
        "ja": "数回更新すると推移が表示されます",
        "zh-Hant": "再更新幾次即可查看趨勢",
        "ko": "몇 번 더 새로 고치면 추세가 표시됩니다",
        "de": "Trend nach einigen Aktualisierungen sichtbar",
        "fr": "Tendance visible après quelques actualisations",
        "es": "La tendencia aparecerá tras varias actualizaciones"
    },
    "结论": {
        "en": "Insights",
        "ja": "分析結果",
        "zh-Hant": "分析結果",
        "ko": "분석 결과",
        "de": "Auswertung",
        "fr": "Analyse",
        "es": "Análisis"
    },
    "按上面处理，预计可腾出约 %s": {
        "en": "Estimated memory savings: %s",
        "ja": "解放できるメモリの目安：%s",
        "zh-Hant": "預計可釋出約 %s",
        "ko": "확보 가능한 메모리 약 %s",
        "de": "Geschätzte Ersparnis: %s",
        "fr": "Gain estimé : %s",
        "es": "Ahorro estimado: %s"
    },
    "• 没有明显浪费内存的程序": {
        "en": "• No obvious excessive memory use",
        "ja": "• メモリを過剰に使っているアプリは見当たりません",
        "zh-Hant": "• 未發現明顯浪費記憶體的程式",
        "ko": "• 과도한 메모리 사용이 감지되지 않았습니다",
        "de": "• Kein auffällig hoher Speicherverbrauch",
        "fr": "• Aucune consommation excessive apparente",
        "es": "• No se detecta un consumo excesivo"
    },
    "按应用排行（点开看进程）": {
        "en": "Memory by app (expand for processes)",
        "ja": "アプリ別使用量（展開してプロセスを表示）",
        "zh-Hant": "依應用程式排序（展開查看行程）",
        "ko": "앱별 메모리 사용량 (펼쳐서 프로세스 보기)",
        "de": "Speicher je App (für Prozesse aufklappen)",
        "fr": "Mémoire par app (déplier pour voir les processus)",
        "es": "Memoria por app (despliega para ver procesos)"
    },
    "%8s  %3d 进程  %s%s": {
        "en": "%8s  %3d proc.  %s%s",
        "ja": "%8s  %3d プロセス  %s%s",
        "zh-Hant": "%8s  %3d 行程  %s%s",
        "ko": "%8s  %3d개  %s%s",
        "de": "%8s  %3d Proz.  %s%s",
        "fr": "%8s  %3d proc.  %s%s",
        "es": "%8s  %3d proc.  %s%s"
    },
    "--已运行最久 %s": {
        "en": "--Longest uptime: %s",
        "ja": "--最長稼働時間 %s",
        "zh-Hant": "--最長執行時間 %s",
        "ko": "--최장 실행 시간 %s",
        "de": "--Längste Laufzeit: %s",
        "fr": "--Durée maximale : %s",
        "es": "--Mayor tiempo de ejecución: %s"
    },
    "--…还有 %d 个进程": {
        "en": "--…%d more",
        "ja": "--…ほか%d件",
        "zh-Hant": "--…還有 %d 個行程",
        "ko": "--…외 %d개",
        "de": "--…%d weitere",
        "fr": "--…%d de plus",
        "es": "--…%d más"
    },
    "--退出 %s": {
        "en": "--Quit %s",
        "ja": "--%s を終了",
        "zh-Hant": "--結束 %s",
        "ko": "--%s 종료",
        "de": "--%s beenden",
        "fr": "--Quitter %s",
        "es": "--Salir de %s"
    },
    "刷新": {
        "en": "Refresh",
        "ja": "更新",
        "zh-Hant": "更新",
        "ko": "새로 고침",
        "de": "Aktualisieren",
        "fr": "Actualiser",
        "es": "Actualizar"
    },
    "打开活动监视器": {
        "en": "Open Activity Monitor",
        "ja": "アクティビティモニタを開く",
        "zh-Hant": "打開活動監視器",
        "ko": "활성 상태 보기 열기",
        "de": "Aktivitätsanzeige öffnen",
        "fr": "Ouvrir Moniteur d’activité",
        "es": "Abrir Monitor de Actividad"
    },
    "更新于 %s　%s": {
        "en": "Updated %s · %s",
        "ja": "更新 %s　%s",
        "zh-Hant": "更新於 %s　%s",
        "ko": "%s 업데이트 · %s",
        "de": "Stand %s · %s",
        "fr": "Mise à jour à %s · %s",
        "es": "Actualizado a las %s · %s"
    }
}


def language():
    tag = os.getenv("MEMORY_AUDIT_LANG", LANGUAGE).strip().lower()
    if tag == "auto":
        prefs = run(["/usr/bin/defaults", "read", "-g", "AppleLanguages"], timeout=2)
        match = re.search(r"[a-zA-Z][a-zA-Z0-9_-]*", prefs)
        tag = match.group().lower() if match else os.getenv("LANG", "en").lower()
    parts = tag.lower().split(".")[0].replace("_", "-").split("-")
    if parts[0] == "zh" and "hans" not in parts:
        if any(code in parts for code in ("hant", "tw", "hk", "mo")):
            return "zh-Hant"
    return parts[0]


LANG = language()


def tr(key):
    return MESSAGES[key].get(LANG, key if LANG == "zh" else MESSAGES[key]["en"])


# Preserve group keys in history and browser detection across language changes.
def display(name):
    return tr(name) if name in FRIENDLY.values() and name in MESSAGES else name


def fmt_h(h):
    if h >= 48:
        return tr("%d 天 %d 小时") % (h // 24, h % 24)
    if h >= 1:
        return tr("%d 小时") % h
    return tr("%d 分钟") % max(1, h * 60)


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
        return tr("仅手动刷新")
    unit = {"s": tr("秒"), "m": tr("分钟"), "h": tr("小时"), "d": tr("天")}[m.group(2)]
    return tr("每 %s %s自动刷新") % (m.group(1), unit)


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
    names = tr("、").join("%s %s" % (display(k), fmt(g["mb"])) for k, g in browsers)
    extra = []
    kd = delta.get(keep[0], 0)
    if kd >= GROW_ALERT_MB:
        extra.append(tr("%s 近 %d 分钟还涨了 %s") % (display(keep[0]), base_min, fmt(kd)))
    if keep[1]["mb"] >= BIG_APP_MB:
        extra.append(tr("%s 本身标签页/窗口也偏多") % display(keep[0]))
    findings.append((tr("同时开着 %d 个浏览器：%s；只留 %s 约可省 %s%s")
                     % (len(browsers), names, display(keep[0]), fmt(save),
                        tr("；") + tr("，").join(extra) if extra else ""), save))
    named.update(k for k, _ in browsers)

# 每个应用最多一行：把“长时间挂着 / 占用大 / 在上涨”合并到同一行
for k, g in ranked:
    if k in SYSTEM or k in named:
        continue
    reasons = []
    d = delta.get(k, 0)
    if d >= GROW_ALERT_MB:
        reasons.append(tr("近 %d 分钟涨了 %s，可能在泄漏或越开越多") % (base_min, fmt(d)))
    long_run = g["mb"] >= 1024 and g["oldest_h"] >= LONG_RUN_H and k not in BROWSERS
    if long_run:
        reasons.append(tr("已运行 %s") % fmt_h(g["oldest_h"]))
    if g["mb"] >= BIG_APP_MB or long_run:
        reasons.append(tr("标签页/窗口太多") if k in BROWSERS else tr("不用就退出"))
    if reasons:
        save = 0 if k in BROWSERS or not (long_run or g["mb"] >= BIG_APP_MB) else g["mb"]
        findings.append((tr("%s %s：%s") % (display(k), fmt(g["mb"]), tr("，").join(reasons)), save))
        named.add(k)

swap_pct = swap_used / swap_total * 100 if swap_total else 0
if swap_used >= 2048 or swap_pct >= 60:
    findings.append((tr("交换区已用 %s / %s，内存长期不够、在拿硬盘顶") % (fmt(swap_used), fmt(swap_total)), 0))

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
    title += " · " + display(ranked[0][0])
print("%s | sfimage=%s sfcolor=%s" % (title, icon, color))
print("---")
print((tr("内存状态：%s（系统可用 %d%%）") + " | color=%s size=14") % (tr(status), free_pct, color))
print((tr("物理内存 %s　空闲 %s　固定 %s") + " | %s") % (fmt(total_mb), fmt(unused_mb), fmt(wired_mb), MONO))
print((tr("压缩 %s　交换 %s / %s") + " | %s") % (fmt(comp_mb), fmt(swap_used), fmt(swap_total), MONO))
print((tr("进程合计 %s（含被压缩部分）") + " | %s") % (fmt(proc_total), MONO))
if len(recent) >= 2:
    print((tr("可用 近%d分钟 %s %d%%→%d%%") + " | %s") % (int((now - hist[-len(recent)]["t"]) / 60) or 1,
          spark, recent[0], recent[-1], MONO))
else:
    print((tr("趋势：再过几次刷新就能看到变化") + " | color=gray"))
print("---")
print((tr("结论") + " | size=14"))
if findings:
    for text, _ in findings:
        print("• %s | color=%s" % (clean(text), "#f5a524"))
    if save_total > 0:
        print((tr("按上面处理，预计可腾出约 %s") + " | color=%s") % (fmt(save_total), "#30a46c"))
else:
    print((tr("• 没有明显浪费内存的程序") + " | color=#30a46c"))
print("---")
print((tr("按应用排行（点开看进程）") + " | size=14"))
for k, g in ranked[:TOP_N]:
    d = delta.get(k, 0)
    tag = "  ▲%s" % fmt(d) if d >= GROW_SHOW_MB else ("  ▼%s" % fmt(-d) if d <= -GROW_SHOW_MB else "")
    print((tr("%8s  %3d 进程  %s%s") + " | %s%s") % (fmt(g["mb"]), g["n"], clean(display(k)), tag, MONO,
          " color=#f5a524" if d >= GROW_ALERT_MB else ""))
    print((tr("--已运行最久 %s") + " | color=gray") % fmt_h(g["oldest_h"]))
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
        print((tr("--…还有 %d 个进程") + " | color=gray") % (len(g["procs"]) - 8))
    if g["quit"] and k not in SYSTEM:
        print("-----")
        print((tr("--退出 %s") + " | bash=/usr/bin/osascript param1=-e param2='quit app \"%s\"' terminal=false refresh=true color=#e5484d")
              % (clean(display(g["quit"])), g["quit"].replace("'", "")))
print("---")
print((tr("刷新") + " | refresh=true sfimage=arrow.clockwise"))
print((tr("打开活动监视器") + " | bash=/usr/bin/open param1=-a param2='Activity Monitor' terminal=false sfimage=chart.bar"))
print((tr("更新于 %s　%s") + " | color=gray size=11") % (time.strftime("%H:%M:%S"), refresh_label()))
