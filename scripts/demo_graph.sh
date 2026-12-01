#!/bin/sh
# Этап 3: граф зависимостей с учётом транзитивности.
. "$(dirname "$0")/common.sh"

title "Тестовый репозиторий: простой граф"
cat repos/basic.txt
depviz -t -r repos/basic.txt -p A

title "Тестовый репозиторий: подграф от промежуточного пакета"
depviz -t -r repos/basic.txt -p C

title "Тестовый репозиторий: циклы и зависимость от себя"
cat repos/cycle.txt
depviz -t -r repos/cycle.txt -p A

title "Тестовый репозиторий: ромбовидные зависимости"
cat repos/diamond.txt
depviz -t -r repos/diamond.txt -p H

title "Тестовый репозиторий: несколько компонент"
cat repos/complex.txt
depviz -t -r repos/complex.txt -p APP

title "Тестовый репозиторий: пакет-лист"
depviz -t -r repos/complex.txt -p Z

title "Ошибка: пакета нет в репозитории"
depviz -t -r repos/basic.txt -p X

title "Ошибка: повреждённый файл репозитория"
depviz -t -r repos/broken.txt -p A

title "crates.io: транзитивные зависимости serde_json"
depviz -p serde_json -V 1.0.100
