#!/bin/sh
# Builds the physics engine for physics.py: fetches Newton Dynamics 4 (Julio Jerez, zlib licence), one fixed state of it, and makes one library
# of it and bridge.cpp. Needs git, cmake and a C++ compiler; no root. Takes a minute or two, once.
#   ./build.sh where/the/library/goes.so
set -e
here=$(cd "$(dirname "$0")" && pwd)
to=${1:?where to put the library}
state=d2470f1038ec995f129e4d07ec97a5b6a1c624e7
for tool in git cmake c++; do
    command -v $tool >/dev/null || { echo "missing: $tool" >&2; exit 3; }
done
work=$(mktemp -d "${TMPDIR:-/var/tmp}/soulkit_newton.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
git init -q src
cd src
git remote add origin https://github.com/JulioJerez/newton-dynamics
git sparse-checkout set newton-4.00/sdk
git fetch -q --depth 1 --filter=blob:none origin $state
git checkout -q FETCH_HEAD
cd ..
cmake -S "$here" -B made -DNEWTON="$work/src/newton-4.00/sdk" >/dev/null
nice cmake --build made -j "$(nproc)" >build.log 2>&1 || { tail -20 build.log >&2; exit 4; }
mkdir -p "$(dirname "$to")"
cp made/libsoulkit_newton.so "$to.new"
mv "$to.new" "$to"
