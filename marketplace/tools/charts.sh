#!/usr/bin/env bash
# Package the charts of a published catalog for clusters without Cozystack.
#
#   charts.sh <unpacked catalog> <version> <directory>
#
# The input is the catalog as "flux pull artifact" unpacks it, so the charts are
# the ones that Cozystack installs, with their images pinned. The chart of the
# change freeze is published by release.yml, and the applications tatarnetes
# and tatarnetes-workbench need Cozystack.
set -euo pipefail
catalog=${1:?usage: charts.sh <unpacked catalog> <version> <directory>}
version=${2:?usage: charts.sh <unpacked catalog> <version> <directory>}
out=${3:?usage: charts.sh <unpacked catalog> <version> <directory>}

for chart in system/tatarnetes-toolbox apps/tatarnetes-handbook apps/tatarnetes-lab; do
	helm package "$catalog/$chart" --version "${version#v}" --destination "$out"
done
