# where-is-my-memory · Où passe ma mémoire ?

[简体中文](README.md) · [繁體中文](README.zh-Hant.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · **Français** · [Español](README.es.md)

Ce module de la barre des menus de macOS regroupe les processus auxiliaires et de rendu par app, mémoire compressée comprise. L’analyse reste sur le Mac et ne nécessite aucun service d’IA.

macOS · [SwiftBar](https://github.com/swiftbar/SwiftBar) · `python3` · `top` · `ps` · `sysctl` · `vm_stat` · `memory_pressure`

## Installation

Installez et ouvrez SwiftBar, puis choisissez un dossier de modules. Adaptez PLUGIN_DIR ci-dessous à ce dossier.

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
<summary>Pour faciliter les mises à jour, vous pouvez aussi cloner le dépôt et créer un lien symbolique.</summary>

```bash
PLUGIN_DIR="$HOME/swiftbar-plugins"
mkdir -p "$PLUGIN_DIR"
git clone https://github.com/woncc/where-is-my-memory.git
chmod +x where-is-my-memory/memory-audit.5m.py
ln -s "$PWD/where-is-my-memory/memory-audit.5m.py" "$PLUGIN_DIR/memory-audit.5m.py"
open -g "swiftbar://refreshallplugins"
```

</details>

## Langue

Le module utilise la première langue de macOS ou, si elle est indisponible, l’anglais. Pour imposer une langue, remplacez auto en tête du script par un code ci-dessous et actualisez. La variable d’environnement est prioritaire.

简体中文 `zh` · 繁體中文 `zh-Hant` · English `en` · 日本語 `ja` · 한국어 `ko` · Deutsch `de` · Français `fr` · Español `es`

```python
LANGUAGE = "auto"
```

```bash
MEMORY_AUDIT_LANG=fr ./memory-audit.5m.py
```

## Lire le menu

Le vert indique une réserve suffisante, le jaune une réserve moyenne ou faible et le rouge une situation critique. Les flèches signalent un écart d’au moins 10 points en une heure environ. Dépliez une app pour voir sa durée d’exécution, jusqu’à huit processus avec leur PID et, le cas échéant, la commande Quitter.

### RAM physique et empreinte des apps

La RAM utilisée est estimée par soustraction de la RAM libre au total. Elle inclut les pages câblées, le compresseur et les autres usages comme les caches. Le pourcentage de memory_pressure diffère de la part de RAM libre. La pression est indiquée séparément.

Le classement suit MEM, pages compressées incluses. RSS mesure les pages résidentes et peut compter plusieurs fois les pages partagées. CMPRS mesure les pages compressées imputées au processus. Ne cumulez pas ces colonnes. La baisse de l’empreinte peut différer de la RAM libérée.

vm_stat indique les tailles logique et résidente du compresseur. Le swap peut modifier leur écart et leur rapport. Disponibilité, RAM du compresseur et swap affichent chacun jusqu’à 24 mesures sur deux heures. L’historique du compresseur commence après la mise à jour.

```text
Mémoire : Suffisante (56% disponibles)
Physique 16.0 GB  Libre 512 MB  Résidente 2.5 GB
Utilisée 15.5 GB  ·  Autres usages 9.0 GB  ·  Pression mémoire Normale
RAM du compresseur 4.0 GB  ·  Swap 512 MB / 2.0 GB
Taille logique 8.0 GB  ·  Écart 4.0 GB  ·  2.00×
Logique / résidente (influence possible du swap)
Disponible sur 30 min ▆▆▆▅▅▅▅ 68%→56%
RAM du compresseur 30 min ▁▂▃▅▆▇█ 3.2 GB→4.0 GB
Swap 30 min ▁▂▃▅▆▇█ 320 MB→512 MB
---
Analyse
• Example 2.0 GB : quittez l’app si elle est inutilisée
Réduction estimée de l’empreinte : 2.0 GB
---
Par empreinte · déplier pour les processus
Empreinte mesurée 2.8 GB (pages compressées incluses)
RSS peut compter des pages en double. Ne pas additionner.
      MEM       RSS     CMPRS
   2.0 GB    1.2 GB    1.0 GB  Example
   800 MB    700 MB    100 MB  node
---
```

Si plusieurs navigateurs utilisent chacun au moins 200 Mo, le gain estimé suppose que seul le plus gourmand reste ouvert. Une alerte apparaît à 2 Go ou 60 % de swap. Une hausse rapide ne suffit pas à prouver une fuite.

## Réglages et désinstallation

Le nom du fichier fixe l’intervalle. Remplacez .5m. par .10m. pour dix minutes ou utilisez memory-audit.py pour une actualisation manuelle.

Ces paramètres règlent dans l’ordre la longueur de la liste, la consommation élevée, la durée prolongée, les variations affichées et les alertes de hausse.

```python
TOP_N = 12
BIG_APP_MB = 1500
LONG_RUN_H = 12
GROW_SHOW_MB = 200
GROW_ALERT_MB = 500
```

Le module conserve 24 h de mesures, trace les deux dernières heures et compare les valeurs à celles d’il y a environ une heure. Pour le désinstaller, supprimez le module et le fichier de cache ci-dessous.

`~/Library/Caches/memory-audit/history.json`

[MIT](LICENSE)
