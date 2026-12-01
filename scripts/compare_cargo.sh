#!/bin/sh
# Этап 5: сравнение результата depviz с выводом cargo tree.
# Использование: sh scripts/compare_cargo.sh PACKAGE VERSION [--all-features]
# Для cargo создаётся временный проект build/compare/PACKAGE.
# С --all-features у пакета включаются все возможности (features).
. "$(dirname "$0")/common.sh"

name=$1
version=$2
flags=$3
project="build/compare/$name"
features=""
if [ "$flags" = "--all-features" ]; then
    features=$(PYTHONPATH=src "${PYTHON:-python3}" -c '
import sys
from crates_index import CratesIndex
from config import DEFAULT_REPO_URL
from sources import all_features
release = CratesIndex(DEFAULT_REPO_URL).release(sys.argv[1], sys.argv[2])
print(", ".join(sorted(chr(34) + f + chr(34) for f in all_features(release))))
' "$name" "$version") || exit 1
fi
mkdir -p "$project/src"
cat > "$project/Cargo.toml" <<TOML
[package]
name = "compare-$name"
version = "0.1.0"
edition = "2021"

[dependencies]
$name = { version = "=$version", features = [$features] }
TOML
echo "" > "$project/src/lib.rs"
# Старый Cargo.lock закрепил бы версии предыдущего запуска.
rm -f "$project/Cargo.lock"

# Рёбра графа «пакет -> зависимость» по выводу cargo tree: глубина
# узла задаёт префикс --prefix depth, родитель берётся из стека.
cargo tree --quiet --manifest-path "$project/Cargo.toml" \
    -p "$name@$version" -e normal --target all \
    --prefix depth --format '{p}' \
    | sed -E 's/ \(.*\)$//; s/ v([0-9])/ \1/' \
    | awk '{
        match($0, /^[0-9]+/)
        depth = substr($0, 1, RLENGTH) + 0
        node = substr($0, RLENGTH + 1)
        stack[depth] = node
        if (depth > 0) print stack[depth - 1] " -> " node
    }' | sort -u > "$project/cargo.txt"

# Те же рёбра по списку смежности depviz.
./run.sh -p "$name" -V "$version" $flags \
    | sed 's/ (optional)//g' \
    | awk -F ' -> ' '/^  / && $2 != "(нет)" {
        sub(/^  /, "", $1)
        count = split($2, deps, ", ")
        for (i = 1; i <= count; i++) print $1 " -> " deps[i]
    }' | sort -u > "$project/depviz.txt"

nodes() {
    sed 's/ -> /\n/' "$1" | sort -u | wc -l | tr -d ' '
}

edges() {
    wc -l < "$1" | tr -d ' '
}

title "$name $version $flags"
echo "cargo tree: пакетов $(nodes "$project/cargo.txt")," \
    "связей $(edges "$project/cargo.txt")"
echo "depviz:     пакетов $(nodes "$project/depviz.txt")," \
    "связей $(edges "$project/depviz.txt")"
echo "Связи только в cargo tree:"
comm -23 "$project/cargo.txt" "$project/depviz.txt" | sed 's/^/  /'
echo "Связи только в depviz:"
comm -13 "$project/cargo.txt" "$project/depviz.txt" | sed 's/^/  /'
