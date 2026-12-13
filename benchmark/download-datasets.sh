#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

mkdir -p datasets

wget -O input.csv \
  'https://huggingface.co/datasets/sapientinc/sudoku-extreme/resolve/main/test.csv'
awk -F',' '
    NR == 1 { next }  # skip header
    NF >= 4 {
        source = $1
        print $2 "," $3 >> ("datasets/" source ".csv")
        rows++
    }
    END {
        if (rows == 0) {
            print "No data rows processed. Check that input.csv is comma-separated and has a header." > "/dev/stderr"
        } else {
            print "Processed " rows " data rows."
        }
    }
' input.csv
rm input.csv

wget -O gen_puzzles.zip 'http://www.enjoysudoku.com/gen_puzzles.zip'
unzip gen_puzzles.zip
mv gen_puzzles datasets/
rm gen_puzzles.zip
