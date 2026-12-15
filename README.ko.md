# where-is-my-memory · 메모리가 어디로 갔을까요?

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · [日本語](README.ja.md) · **한국어** · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md)

macOS 메뉴 막대에서 보조 프로세스와 렌더러를 앱별로 묶어 압축된 메모리까지 집계합니다. AI 서비스 없이 Mac에서 직접 분석합니다.

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `vm_stat` · `memory_pressure`

## 설치

SwiftBar를 설치하고 실행한 뒤 플러그인 폴더를 선택하세요. 아래 PLUGIN_DIR을 선택한 경로에 맞게 바꾸세요.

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
<summary>업데이트가 쉽도록 저장소를 복제한 뒤 심볼릭 링크를 만들어도 됩니다.</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## 언어

macOS의 첫 번째 선호 언어를 사용하며 지원하지 않으면 영어로 표시합니다. 언어를 고정하려면 스크립트 상단의 auto를 아래 코드로 바꾸고 새로 고치세요. 환경 변수가 우선합니다.

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=ko ./memory-audit.5m.py
```

## 메뉴 읽기

초록색은 여유, 노란색은 보통 또는 부족, 빨간색은 매우 부족을 뜻합니다. 약 한 시간 동안 10%포인트 이상 변하면 화살표가 나타납니다. 앱을 펼치면 실행 시간과 최대 8개의 프로세스 및 PID가 표시되며 일부 앱은 종료할 수 있습니다.

### 물리 메모리와 앱 풋프린트

총량에서 여유 공간을 뺀 사용량에는 고정 메모리, 압축기 RAM, 캐시 등이 포함됩니다. 메뉴 막대의 memory_pressure 비율은 빈 RAM 비율과 다릅니다. 메모리 압력은 별도로 표시됩니다.

압축분을 포함한 MEM 순으로 정렬합니다. RSS는 상주량이며 공유 페이지가 중복될 수 있습니다. CMPRS는 프로세스에 집계된 압축 페이지 용량입니다. 세 열을 합산하지 마세요. 예상 풋프린트 감소량은 실제 확보되는 RAM과 다를 수 있습니다.

vm_stat의 압축기 논리량과 상주량의 차이 및 비율은 스왑의 영향을 받을 수 있습니다. 가용률, 압축기 RAM, 스왑의 최근 두 시간 추세를 최대 24개씩 표시합니다. 압축 기록은 업데이트 후 시작합니다.

```text
메모리: 여유 (사용 가능 56%)
물리 16.0 GB  여유 512 MB  고정 2.5 GB
사용 중 15.5 GB  ·  기타 사용량 9.0 GB  ·  메모리 압력 정상
압축기 RAM 4.0 GB  ·  스왑 512 MB / 2.0 GB
논리 크기 8.0 GB  ·  차이 4.0 GB  ·  2.00×
논리량 / 상주량 (스왑 영향 가능)
최근 30분 사용 가능 ▆▆▆▅▅▅▅ 68%→56%
압축기 RAM 30분 ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
스왑 30분 ▁▂▃▅▆▇█ 320 MB→512 MB
---
분석 결과
• Example 2.0 GB: 사용하지 않으면 종료
예상 풋프린트 감소량: 2.0 GB
---
풋프린트순 · 펼쳐서 프로세스 보기
표본 메모리 풋프린트 2.8 GB (압축 포함)
RSS는 공유 페이지 중복 가능. 세 열은 합산 불가
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
```

각각 200 MB 이상인 브라우저가 둘 이상이면 가장 많이 사용하는 브라우저만 남겼을 때 확보할 수 있는 용량을 계산합니다. 스왑이 2 GB 또는 60%에 도달하면 알립니다. 급증만으로 누수를 단정할 수 없습니다.

## 설정 및 제거

파일 이름에서 .5m.을 .10m.으로 바꾸면 10분마다 갱신합니다. memory-audit.py로 바꾸면 수동으로만 갱신합니다.

아래 설정은 순서대로 표시 개수, 대용량 앱, 장시간 실행, 증감 표시, 증가 경고를 제어합니다.

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

24시간 동안 기록을 보관하고 최근 2시간의 추세와 약 1시간 전 대비 변화를 표시합니다. 제거하려면 플러그인과 아래 캐시 파일을 삭제하세요.

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
