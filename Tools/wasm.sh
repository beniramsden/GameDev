#!/bin/sh
# Run with clang++ and wasm-ld in PATH, or CXX=/full/path/to/clang++.
set -eu
cd "$(dirname "$0")/.."
"${CXX:-clang++}" --target=wasm32 -std=c++17 -nostdlib -fno-builtin -ffreestanding -fno-exceptions -fno-rtti -O3 -Wall -Wextra -Werror -Wl,--no-entry -Wl,--export-all -Wl,--strip-all Web/bridge.cpp -o Web/rules.wasm
