#!/bin/sh
# Этап 1: обработка ошибок во всех параметрах.
. "$(dirname "$0")/common.sh"

title "Не задано имя пакета"
depviz

title "Пустое имя пакета"
depviz -p ""

title "Недопустимое имя пакета Cargo"
depviz -p "1serde!"

title "Слишком длинное имя пакета"
depviz -p "$(printf 'a%.0s' $(seq 1 65))"

title "Тестовый режим: имя не из больших латинских букв"
depviz -p serde -t -r repos/basic.txt

title "Некорректный URL репозитория"
depviz -p serde -r ftp://example.com

title "URL без адреса сервера"
depviz -p serde -r https://

title "Тестовый режим без пути к репозиторию"
depviz -p A -t

title "Файл тестового репозитория не найден"
depviz -p A -t -r repos/missing.txt

title "Путь к тестовому репозиторию — каталог"
depviz -p A -t -r repos

title "Некорректная версия"
depviz -p serde -V 1.0

title "Значение флага ASCII-дерева не допускается"
depviz -p serde --ascii-tree=yes

title "Неизвестный параметр"
depviz -p serde --unknown
