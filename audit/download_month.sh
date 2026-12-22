#!/bin/bash
# Download one monthly file whole or not at all, with up to 3 tries. The server cuts long downloads (E-002).
# Usage: audit/download_month.sh 202611 ZIP_FOLDER
set -u
month=$1
file=$2/$month.zip
url=https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3_$month.zip
[ -s "$file" ] && exit 0
for try in 1 2 3; do
  if curl -sS -f -m 1500 -o "$file.part" "$url" && python3 -I -m zipfile -t "$file.part" > /dev/null; then
    mv "$file.part" "$file"
    echo "$(sha256sum "$file" | cut -d' ' -f1) $(date -u +%FT%TZ) $month.zip" >> "$2/SHA256.txt"
    exit 0
  fi
  echo "$month: try $try failed" >&2
  sleep 15
done
rm -f "$file.part"
exit 1
