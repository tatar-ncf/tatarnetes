#!/usr/bin/env bash
# The tree that is published: the repository of the catalog with files in the
# place of symlinks, which an OCI artifact of flux does not carry, and with our
# images pinned.
#
#   stage.sh <directory> [release [digests]]
#
# release: the tag of our images, dev when omitted. digests: a file with lines
# "<image name> sha256:...", which pins each image by digest as well.
set -euo pipefail
out=${1:?usage: stage.sh <directory> [release [digests]]}
release=${2:-dev}
digests=${3:-}
root=$(cd "$(dirname "$0")/.." && pwd)

[ ! -e "$out/tatarnetes" ] || { echo "$out/tatarnetes exists already" >&2; exit 1; }
mkdir -p "$out"
cp -RL "$root/repos/tatarnetes" "$out/tatarnetes"

while IFS= read -r tag; do
	name=$(basename "$tag" .tag)
	ref="ghcr.io/tatar-ncf/tatarnetes-$name:$release"
	if [ -n "$digests" ]; then
		digest=$(awk -v n="tatarnetes-$name" '$1 == n {print $2}' "$digests")
		[[ $digest == sha256:* ]] || { echo "no digest of tatarnetes-$name in $digests" >&2; exit 1; }
		ref="$ref@$digest"
	fi
	echo "$ref" >"$tag"
	echo "$ref"
done < <(find "$out/tatarnetes" -path '*/images/*.tag' | sort)
