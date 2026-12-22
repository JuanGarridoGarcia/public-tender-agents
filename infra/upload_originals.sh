#!/bin/bash
# Copies the original files to the private bucket (D-023) with the key made by originals.sh.
#   bash infra/upload_originals.sh FOLDER PREFIX
# S3 checks the SHA-256 of what arrives. A file already there with the same size is skipped, so it
# can be run again after a cut. The key cannot read or delete, and is never printed.
set -euo pipefail
folder=${1:?folder to copy} prefix=${2:?name of the folder in the bucket}
: "${ORIGINALS_KEY_ID:?}" "${ORIGINALS_SECRET:?}" "${ORIGINALS_BUCKET:?}"
export AWS_ACCESS_KEY_ID=$ORIGINALS_KEY_ID AWS_SECRET_ACCESS_KEY=$ORIGINALS_SECRET
export AWS_DEFAULT_REGION=eu-north-1 AWS_PAGER="" AWS_REQUEST_CHECKSUM_CALCULATION=when_required
unset AWS_SESSION_TOKEN

there=$(mktemp)
trap 'rm -f "$there"' EXIT
aws s3api list-objects-v2 --bucket "$ORIGINALS_BUCKET" --prefix "$prefix/" \
  --query 'Contents[].[Size,Key]' --output text > "$there"
while IFS= read -r -d '' file; do
  key=$prefix/${file#"${folder%/}/"}
  grep -qxF "$(stat -c %s "$file")"$'\t'"$key" "$there" && continue
  aws s3 cp --only-show-errors --checksum-algorithm SHA256 "$file" "s3://$ORIGINALS_BUCKET/$key"
  echo "$key"
done < <(find "${folder%/}/" -type f ! -name '*.part' -print0 | sort -z)
