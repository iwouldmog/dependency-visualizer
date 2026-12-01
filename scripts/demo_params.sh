#!/bin/sh
# Этап 1: корректные наборы параметров.
. "$(dirname "$0")/common.sh"

title "Параметры по умолчанию"
depviz --package serde

title "Все параметры заданы"
depviz -p serde -r https://index.crates.io -V 1.0.200 --ascii-tree

title "Тестовый режим"
depviz -p A --test-mode --repo repos/basic.txt -a

title "Справка"
depviz --help
