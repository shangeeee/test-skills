#!/usr/bin/env bash
set -euo pipefail

skill_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bin_dir="$skill_dir/bin"
mkdir -p "$bin_dir"

for command in git make; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Missing required tool: $command" >&2
    exit 1
  fi
done

source_dir="$(mktemp -d)"
trap 'rm -rf "$source_dir"' EXIT
git clone --depth 1 https://github.com/microsoft/pict.git "$source_dir/pict"
make -C "$source_dir/pict" pict
install -m 755 "$source_dir/pict/pict" "$bin_dir/pict"
echo "Installed PICT: $bin_dir/pict"

if command -v java >/dev/null 2>&1; then
  java -version
else
  echo "Java is required to run ACTS; install a Java runtime." >&2
fi

if [[ -n "${ACTS_JAR:-}" ]]; then
  if [[ ! -f "$ACTS_JAR" ]]; then
    echo "ACTS_JAR does not point to a file: $ACTS_JAR" >&2
    exit 1
  fi
  if [[ "$ACTS_JAR" != "$bin_dir/acts.jar" ]]; then
    cp "$ACTS_JAR" "$bin_dir/acts.jar"
  fi
  echo "Installed ACTS: $bin_dir/acts.jar"
elif [[ ! -f "$bin_dir/acts.jar" ]]; then
  echo "ACTS requires a manual download/registration from NIST:"
  echo "https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/downloadable-tools"
  echo "Place the official Advanced ACTS JAR at $bin_dir/acts.jar, or rerun with ACTS_JAR=/path/to/acts.jar."
fi
