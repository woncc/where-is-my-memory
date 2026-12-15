#!/usr/bin/python3
# -*- coding: utf-8 -*-
# <xbar.title>内存去哪了</xbar.title>
# <xbar.version>1.2</xbar.version>
# <xbar.author>woncc</xbar.author>
# <xbar.author.github>woncc</xbar.author.github>
# <xbar.desc>macOS 内存占用分析插件：区分系统物理内存与应用足迹、RSS 和压缩量，记录 24 小时历史趋势，自动给出排查结论。纯本地运行，不消耗任何 AI token。</xbar.desc>
# <xbar.dependencies>macOS 自带 top / ps / sysctl / vm_stat / memory_pressure / python3</xbar.dependencies>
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
    if mb is None:
        return "—"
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
    "交换区使用量较高：%s / %s": {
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
    "• 没有明显浪费内存的程序": {
        "en": "• No obvious excessive memory use",
        "ja": "• メモリを過剰に使っているアプリは見当たりません",
        "zh-Hant": "• 未發現明顯浪費記憶體的程式",
        "ko": "• 과도한 메모리 사용이 감지되지 않았습니다",
        "de": "• Kein auffällig hoher Speicherverbrauch",
        "fr": "• Aucune consommation excessive apparente",
        "es": "• No se detecta un consumo excesivo"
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
    },
    "已用": {
        "zh-Hant": "已使用",
        "en": "Used",
        "ja": "使用中",
        "ko": "사용 중",
        "de": "Belegt",
        "fr": "Utilisée",
        "es": "Usada"
    },
    "其他已用": {
        "zh-Hant": "其他使用量",
        "en": "Other used",
        "ja": "その他の使用量",
        "ko": "기타 사용량",
        "de": "Sonstig belegt",
        "fr": "Autres usages",
        "es": "Otros usos"
    },
    "系统压力": {
        "zh-Hant": "系統壓力",
        "en": "Memory pressure",
        "ja": "メモリプレッシャー",
        "ko": "메모리 압력",
        "de": "Speicherdruck",
        "fr": "Pression mémoire",
        "es": "Presión de memoria"
    },
    "正常": {
        "zh-Hant": "正常",
        "en": "Normal",
        "ja": "正常",
        "ko": "정상",
        "de": "Normal",
        "fr": "Normale",
        "es": "Normal"
    },
    "警告": {
        "zh-Hant": "警告",
        "en": "Warning",
        "ja": "警告",
        "ko": "경고",
        "de": "Warnung",
        "fr": "Alerte",
        "es": "Advertencia"
    },
    "压缩器 RAM": {
        "zh-Hant": "壓縮器 RAM",
        "en": "Compressor RAM",
        "ja": "圧縮用 RAM",
        "ko": "압축기 RAM",
        "de": "Kompressor-RAM",
        "fr": "RAM du compresseur",
        "es": "RAM del compresor"
    },
    "交换": {
        "zh-Hant": "交換空間",
        "en": "Swap",
        "ja": "スワップ",
        "ko": "스왑",
        "de": "Swap",
        "fr": "Swap",
        "es": "Intercambio"
    },
    "逻辑量": {
        "zh-Hant": "邏輯大小",
        "en": "Logical size",
        "ja": "論理サイズ",
        "ko": "논리 크기",
        "de": "Logische Größe",
        "fr": "Taille logique",
        "es": "Tamaño lógico"
    },
    "差值": {
        "zh-Hant": "差額",
        "en": "Difference",
        "ja": "差分",
        "ko": "차이",
        "de": "Differenz",
        "fr": "Écart",
        "es": "Diferencia"
    },
    "逻辑量 / 驻留量（可能受交换影响）": {
        "zh-Hant": "邏輯量 / 駐留量（可能受交換影響）",
        "en": "Logical / resident (swap may affect ratio)",
        "ja": "論理量 / 常駐量（スワップの影響あり）",
        "ko": "논리량 / 상주량 (스왑 영향 가능)",
        "de": "Logisch / resident (Swap kann Verhältnis ändern)",
        "fr": "Logique / résidente (influence possible du swap)",
        "es": "Lógica / residente (puede influir el intercambio)"
    },
    "采样足迹合计 %s（含压缩记账）": {
        "zh-Hant": "取樣足跡合計 %s（含壓縮計帳）",
        "en": "Sampled footprint %s (incl. compressed pages)",
        "ja": "計測したフットプリント合計 %s（圧縮分込み）",
        "ko": "표본 메모리 풋프린트 %s (압축 포함)",
        "de": "Erfasster Footprint %s (inkl. komprimierter Seiten)",
        "fr": "Empreinte mesurée %s (pages compressées incluses)",
        "es": "Huella muestreada %s (incluye páginas comprimidas)"
    },
    "按足迹排行 · 展开查看进程数与明细": {
        "zh-Hant": "依足跡排序 · 展開查看行程數與明細",
        "en": "By footprint · expand for process details",
        "ja": "フットプリント順 · 展開して詳細を表示",
        "ko": "풋프린트순 · 펼쳐서 프로세스 보기",
        "de": "Nach Footprint · für Prozesse aufklappen",
        "fr": "Par empreinte · déplier pour les processus",
        "es": "Por huella · despliega para ver procesos"
    },
    "预计足迹减少约 %s": {
        "zh-Hant": "預計足跡減少約 %s",
        "en": "Estimated footprint reduction: %s",
        "ja": "フットプリント削減の目安：%s",
        "ko": "예상 풋프린트 감소량: %s",
        "de": "Geschätzte Footprint-Reduktion: %s",
        "fr": "Réduction estimée de l’empreinte : %s",
        "es": "Reducción estimada de la huella: %s"
    },
    "%d 个浏览器：%s；只留 %s 可减少约 %s 足迹%s": {
        "zh-Hant": "%d 個瀏覽器：%s；只留 %s 可減少約 %s 足跡%s",
        "en": "%d browsers: %s. Keeping only %s could reduce footprint by %s%s",
        "ja": "ブラウザ%d個：%s。%s だけ残すとフットプリントが約%s減少%s",
        "ko": "브라우저 %d개: %s. %s만 남기면 풋프린트 약 %s 감소%s",
        "de": "%d Browser: %s. Nur %s behalten: Footprint um ca. %s kleiner%s",
        "fr": "%d navigateurs : %s. Garder seulement %s réduirait l’empreinte de %s%s",
        "es": "%d navegadores: %s. Mantener solo %s reduciría la huella en %s%s"
    },
    "%d 个进程": {
        "zh-Hant": "%d 個行程",
        "en": "Processes: %d",
        "ja": "プロセス数：%d",
        "ko": "프로세스 %d개",
        "de": "Prozesse: %d",
        "fr": "Processus : %d",
        "es": "Procesos: %d"
    },
    "RSS 可能重复计入共享页，三列不可相加": {
        "zh-Hant": "RSS 可能重複計入共享頁，三欄不可相加",
        "en": "RSS may count shared pages twice. Do not add columns.",
        "ja": "RSS は共有ページの重複あり。各列は合算不可",
        "ko": "RSS는 공유 페이지 중복 가능. 세 열은 합산 불가",
        "de": "RSS kann Seiten mehrfach zählen. Spalten nicht addieren.",
        "fr": "RSS peut compter des pages en double. Ne pas additionner.",
        "es": "RSS puede repetir páginas compartidas. No sumes las columnas."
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
level = int(run(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"]).strip() or 0)
mp = run(["memory_pressure"])
m = re.search(r"free percentage: (\d+)%", mp)
free_pct = int(m.group(1)) if m else -1

top_out = run(["top", "-l", "1", "-o", "mem", "-n", "800", "-stats", "pid,mem,cmprs"])
phys = re.search(r"PhysMem: (\S+) used \((\S+) wired, (\S+) compressor\), (\S+) unused", top_out)
wired_mb = to_mb(phys.group(2)) if phys else None
unused_mb = to_mb(phys.group(4)) if phys else None
# top rounds "used" to whole GiB. Derive it from the more precise unused field.
used_mb = total_mb - unused_mb if phys and total_mb else None

vm = run(["vm_stat"])
page = re.search(r"page size of (\d+) bytes", vm)


def compressor_pages(label):
    match = re.search(re.escape(label) + r":\s*(\d+)", vm)
    if page and match:
        return int(page[1]) * int(match[1]) / 1048576
    return None


logical_mb = compressor_pages("Pages stored in compressor")
comp_mb = compressor_pages("Pages occupied by compressor")
if comp_mb is None and phys:
    logical_mb = None  # Avoid ratios across different samples.
    comp_mb = to_mb(phys.group(3))
other_mb = used_mb - wired_mb - comp_mb if used_mb is not None and comp_mb is not None else None

mem_by_pid = {}
started = False
for line in top_out.splitlines():
    if line.startswith("PID"):
        started = True
        continue
    if started:
        p = line.split()
        if len(p) >= 2 and p[0].isdigit():
            compressed = to_mb(p[2]) if len(p) > 2 and p[2][0].isdigit() else None
            mem_by_pid[int(p[0])] = (to_mb(p[1]), compressed)

procs = {}
for line in run(["ps", "-axo", "pid=,etime=,rss=,comm="]).splitlines():
    p = line.strip().split(None, 3)
    if len(p) == 4 and p[0].isdigit():
        procs[int(p[0])] = (p[1], p[3], int(p[2]) / 1024 if p[2].isdigit() else None)
args_by_pid = {}
for line in run(["ps", "-axo", "pid=,args="]).splitlines():
    p = line.strip().split(None, 1)
    if len(p) == 2 and p[0].isdigit():
        args_by_pid[int(p[0])] = p[1]

groups = {}
for pid, (mb, compressed) in mem_by_pid.items():
    if pid not in procs:
        continue
    et, comm, rss = procs[pid]
    k = group_key(comm)
    g = groups.setdefault(k, {"mb": 0.0, "rss": 0.0, "cmprs": 0.0, "n": 0, "oldest_h": 0.0, "procs": [], "quit": None})
    g["mb"] += mb
    for key, value in (("rss", rss), ("cmprs", compressed)):
        g[key] = g[key] + value if value is not None and g[key] is not None else None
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
snap = {"t": now, "free": free_pct, "swap": round(swap_used) if swap else None,
        "compressor": comp_mb,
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


def trend(key, label):
    points = [(h["t"], h[key]) for h in hist if now - h["t"] <= 7200
              and h.get(key) is not None and h[key] >= 0][-24:]
    if len(points) < 2:
        return
    values = [v for _, v in points]
    low, high = (0, 100) if key == "free" else (min(values), max(values))
    spark = "".join(BLOCKS[min(7, int((v - low) * 8 / (high - low or 1)))] for v in values)
    minutes = max(1, int((points[-1][0] - points[0][0]) / 60))
    if key == "free":
        line = tr("可用 近%d分钟 %s %d%%→%d%%") % (minutes, spark, values[0], values[-1])
    else:
        line = "%s %s %s %s→%s" % (label, tr("%d 分钟") % minutes, spark, fmt(values[0]), fmt(values[-1]))
    print(line + " | " + MONO)
    return True


# ---------------- 结论 ----------------
findings = []   # (文本, 预计减少的足迹 MB)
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
    findings.append((tr("%d 个浏览器：%s；只留 %s 可减少约 %s 足迹%s")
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
    findings.append((tr("交换区使用量较高：%s / %s") % (fmt(swap_used), fmt(swap_total)), 0))

save_total = sum(s for _, s in findings)

if level >= 4:
    status, color, icon = "紧张", "#e5484d", "memorychip.fill"
elif level >= 2 or (0 <= free_pct < 30):
    status, color, icon = "偏紧", "#f5a524", "memorychip.fill"
elif 0 <= free_pct < 50 or swap_used >= 2048:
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
summary = tr("内存状态：%s（系统可用 %d%%）") % (tr(status), free_pct)
print(summary.replace("-1%", "—") + " | color=%s size=14" % color)
print((tr("物理内存 %s　空闲 %s　固定 %s") + " | %s") % (fmt(total_mb or None), fmt(unused_mb), fmt(wired_mb), MONO))
pressure = {1: "正常", 2: "警告", 4: "紧张"}.get(level)
print("%s %s  ·  %s %s  ·  %s %s | %s" % (
    tr("已用"), fmt(used_mb), tr("其他已用"), fmt(other_mb),
    tr("系统压力"), tr(pressure) if pressure else "—", MONO))
print("%s %s  ·  %s %s / %s | %s" % (
    tr("压缩器 RAM"), fmt(comp_mb), tr("交换"), fmt(swap_used) if swap else "—",
    fmt(swap_total) if swap else "—", MONO))
if logical_mb is not None and comp_mb:
    print("%s %s  ·  %s %s  ·  %.2f× | %s" % (
        tr("逻辑量"), fmt(logical_mb), tr("差值"), fmt(logical_mb - comp_mb),
        logical_mb / comp_mb, MONO))
    print(tr("逻辑量 / 驻留量（可能受交换影响）") + " | color=gray size=11")
if not trend("free", ""):
    print(tr("趋势：再过几次刷新就能看到变化") + " | color=gray")
trend("compressor", tr("压缩器 RAM"))
trend("swap", tr("交换"))
print("---")
print(tr("结论") + " | size=14")
if findings:
    for text, _ in findings:
        print("• %s | color=%s" % (clean(text), "#f5a524"))
    if save_total > 0:
        print((tr("预计足迹减少约 %s") + " | color=%s") % (fmt(save_total), "#30a46c"))
else:
    print((tr("• 没有明显浪费内存的程序") + " | color=#30a46c"))
print("---")
print((tr("按足迹排行 · 展开查看进程数与明细") + " | size=14"))
print(tr("采样足迹合计 %s（含压缩记账）") % fmt(proc_total) + " | color=gray")
print(tr("RSS 可能重复计入共享页，三列不可相加") + " | color=gray size=11")
print("%9s %9s %9s | %s" % ("MEM", "RSS", "CMPRS", MONO))
for k, g in ranked[:TOP_N]:
    d = delta.get(k, 0)
    tag = "  ▲%s" % fmt(d) if d >= GROW_SHOW_MB else ("  ▼%s" % fmt(-d) if d <= -GROW_SHOW_MB else "")
    print("%9s %9s %9s  %s%s | %s%s" % (
        fmt(g["mb"]), fmt(g["rss"]), fmt(g["cmprs"]), clean(display(k)), tag, MONO,
        " color=#f5a524" if d >= GROW_ALERT_MB else ""))
    print("--" + tr("%d 个进程") % g["n"] + " | color=gray")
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
        print('--%8s  pid %-6d %s | %s tooltip="RSS %s · CMPRS %s · %s"' % (
            fmt(mb), pid, label, MONO, fmt(procs[pid][2]), fmt(mem_by_pid[pid][1]), full[:400]))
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
