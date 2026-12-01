#!/bin/sh
# Этап 5: сравнение результата depviz с выводом cargo tree.
# Использование: sh scripts/compare_cargo.sh PACKAGE VERSION
# Для cargo создаётся временный проект build/compare/PACKAGE.
. "$(dirname "$0")/common.sh"

name=$1
version=$2
project="build/compare/$name"
mkdir -p "$project/src"
cat > "$project/Cargo.toml" <<TOML
[package]
name = "compare-$name"
version = "0.1.0"
edition = "2021"

[dependencies]
$name = "=$version"
TOML
echo "" > "$project/src/lib.rs"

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
./run.sh -p "$name" -V "$version" \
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

title "$name $version"
echo "cargo tree: пакетов $(nodes "$project/cargo.txt")," \
    "связей $(edges "$project/cargo.txt")"
echo "depviz:     пакетов $(nodes "$project/depviz.txt")," \
    "связей $(edges "$project/depviz.txt")"
echo "Связи только в cargo tree:"
comm -23 "$project/cargo.txt" "$project/depviz.txt" | sed 's/^/  /'
echo "Связи только в depviz:"
comm -13 "$project/cargo.txt" "$project/depviz.txt" | sed 's/^/  /'
