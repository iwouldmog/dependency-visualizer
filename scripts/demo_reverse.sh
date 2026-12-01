#!/bin/sh
# Этап 4: обратные зависимости (пакеты, зависящие от заданного).
. "$(dirname "$0")/common.sh"

title "Простой граф: кто зависит от D"
cat repos/basic.txt
depviz -t -r repos/basic.txt -p D --reverse

title "Простой граф: от корня A не зависит никто"
depviz -t -r repos/basic.txt -p A -R

title "Граф с циклами: кто зависит от B (B входит в цикл)"
cat repos/cycle.txt
depviz -t -r repos/cycle.txt -p B -R

title "Граф с циклами: кто зависит от G (E зависит от себя)"
depviz -t -r repos/cycle.txt -p G -R

title "Ромбы: кто зависит от G"
cat repos/diamond.txt
depviz -t -r repos/diamond.txt -p G -R

title "Несколько компонент: кто зависит от UTIL и LOG"
cat repos/complex.txt
depviz -t -r repos/complex.txt -p UTIL -R
depviz -t -r repos/complex.txt -p LOG -R

title "Ошибка: обратные зависимости вне тестового режима"
depviz -p serde -R
