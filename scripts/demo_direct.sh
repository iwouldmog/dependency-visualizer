#!/bin/sh
# Этап 2: прямые зависимости пакетов из индекса crates.io.
. "$(dirname "$0")/common.sh"

title "Последняя версия serde"
depviz -p serde

title "Заданная версия serde_json"
depviz -p serde_json -V 1.0.100

title "Старая версия rand"
depviz -p rand -V 0.8.5

title "Пакет не найден"
depviz -p no-such-crate-depviz

title "Версия не найдена"
depviz -p serde -V 9.9.9

title "Репозиторий недоступен"
depviz -p serde -r https://index.invalid
