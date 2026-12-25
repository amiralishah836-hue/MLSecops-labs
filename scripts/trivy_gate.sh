#!/bin/sh
set -eu
report="$1"

[ -s "$report" ] || { echo "TRIVY GATE: STOP - report missing or empty"; exit 2; }
jq -e '.Results | type == "array"' "$report" >/dev/null \
  || { echo "TRIVY GATE: STOP - report is not valid / has no Results"; exit 2; }
jq -e '[.Results[].Class] | (index("os-pkgs") != null) and (index("lang-pkgs") != null)' "$report" >/dev/null \
  || { echo "TRIVY GATE: STOP - report lacks OS or Python results"; exit 2; }

count=$(jq '[.Results[]?.Vulnerabilities[]? | select(.Severity=="HIGH" or .Severity=="CRITICAL")] | length' "$report")

if [ "$count" -gt 0 ]; then
  echo "TRIVY GATE: BLOCK - $count HIGH/CRITICAL findings, publication forbidden"
  exit 1
fi
echo "TRIVY GATE: ALLOW - no HIGH/CRITICAL findings"