#!/bin/sh
# Этап 5: визуализация — ASCII-дерево, Mermaid и изображение графа.
# Изображения сохраняются в out/*.html; при запуске без --no-open
# они открываются в браузере.
. "$(dirname "$0")/common.sh"

title "serde_json 1.0.100: ASCII-дерево, Mermaid, изображение"
depviz -p serde_json -V 1.0.100 -a -m -i out/serde_json.html --no-open

title "rand 0.8.5: ASCII-дерево, Mermaid, изображение"
depviz -p rand -V 0.8.5 -a -m -i out/rand.html --no-open

title "clap 4.5.0: ASCII-дерево, Mermaid, изображение"
depviz -p clap -V 4.5.0 -a -m -i out/clap.html --no-open

title "tokio 1.40.0: все необязательные (optional) зависимости"
depviz -p tokio -V 1.40.0 --all-features -a -i out/tokio.html --no-open

title "Ошибка: --all-features в тестовом режиме"
depviz -t -r repos/basic.txt -p A --all-features

title "Тестовый репозиторий с циклами"
depviz -t -r repos/cycle.txt -p A -a -m -i out/cycle.html --no-open

title "Тестовый репозиторий: обратные зависимости"
depviz -t -r repos/diamond.txt -p G -R -a -m -i out/reverse.html --no-open

title "Ошибка: изображение не в формате HTML"
depviz -p serde -i graph.png
