#!/bin/sh
# Этап 5: сравнение depviz с cargo tree на нескольких пакетах.
# Требуется установленный cargo и доступ к crates.io.
cd "$(dirname "$0")/.." || exit 1

for spec in "serde_json 1.0.100" "rand 0.8.5" "clap 4.5.0" \
        "tokio 1.40.0" "reqwest 0.12.9"; do
    # shellcheck disable=SC2086
    sh scripts/compare_cargo.sh $spec
done

# Все возможности tokio: в граф попадают все optional-зависимости.
sh scripts/compare_cargo.sh tokio 1.40.0 --all-features
