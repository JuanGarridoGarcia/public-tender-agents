#!/bin/sh
# Known vulnerabilities in what others wrote: the image and every locked package (D-015).
# A serious one (HIGH or CRITICAL) that already has a fix stops the pull request. One without
# a fix does not, because there is nothing to update to: the weekly report shows it.
# An exception goes in .trivyignore.yaml, with its reason and the date when it expires.
#
# Usage: sh ci/scan.sh IMAGE [report]     with "report", it also shows what has no fix
set -eu
TRIVY="aquasec/trivy:0.76.2@sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb"
CACHE="${TRIVY_CACHE:-$HOME/.cache/trivy}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$CACHE"
docker save "$1" --output "$work/image.tar"
cp uv.lock .trivyignore.yaml "$work/"
trivy() {
  # shellcheck disable=SC2086 # the extra flags are several words
  docker run --rm ${TRIVY_DOCKER_FLAGS:-} -v "$CACHE:/cache" -v "$work:/work" -w /work "$TRIVY" \
    "$@" --cache-dir /cache --quiet --scanners vuln --severity HIGH,CRITICAL \
    --ignorefile .trivyignore.yaml
}
if [ "${2:-}" = report ]; then
  trivy image --input image.tar
fi
failed=0
trivy image --input image.tar --ignore-unfixed --exit-code 1 || failed=1
trivy fs uv.lock --include-dev-deps --ignore-unfixed --exit-code 1 || failed=1
if [ "$failed" = 1 ]; then
  echo "A serious vulnerability has a fix: update it, or write an exception (D-015)"
  exit 1
fi
echo "No serious vulnerability with a fix"
