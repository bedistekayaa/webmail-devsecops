#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# DevSecOps security gate: normalises the reports of every scanner into one
# severity scale, applies the blocking policy, writes a Markdown summary and a
# Prometheus metrics file (pushed to the Pushgateway -> Grafana "Security").
#
# Usage:  security/gate.sh <stage> [reports_dir]
#   stage = code   -> gitleaks.json, semgrep.json, trivy-fs.json
#           image  -> trivy-image.json
#           dast   -> zap.json
#
# Policy (override with environment variables):
#   - any secret found                       -> BLOCK   (BLOCK_ON_SECRETS=1)
#   - critical findings  > MAX_CRITICAL (0)   -> BLOCK
#   - high findings      > MAX_HIGH     (0)   -> BLOCK
#     (SCA: a HIGH CVE with no fixed version is an accepted risk -> WARN only)
#   - medium / low                            -> WARN, reported only
#   GATE_MODE=audit reports everything but never fails the job.
# Exit code: 0 = pass, 1 = blocked, 2 = usage / missing report.
# -----------------------------------------------------------------------------
set -euo pipefail

STAGE="${1:-}"
DIR="${2:-reports}"
MAX_CRITICAL="${MAX_CRITICAL:-0}"
MAX_HIGH="${MAX_HIGH:-0}"
BLOCK_ON_SECRETS="${BLOCK_ON_SECRETS:-1}"
GATE_MODE="${GATE_MODE:-enforce}"
COMMIT="${GITHUB_SHA:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}"
COMMIT="${COMMIT:0:7}"

command -v jq >/dev/null || { echo "gate: jq is required" >&2; exit 2; }
case "$STAGE" in code|image|dast) ;; *) echo "usage: $0 code|image|dast [reports_dir]" >&2; exit 2;; esac

SUMMARY="$DIR/gate-$STAGE.md"
METRICS="$DIR/security-metrics-$STAGE.prom"
declare -a ROWS=()
declare -a REASONS=()
declare -a TOOLS=()
TOTAL_CRIT=0; TOTAL_HIGH=0; SECRETS=0
METRIC_LINES=""

need() { [[ -f "$DIR/$1" ]] || { echo "gate: missing report $DIR/$1" >&2; exit 2; }; }

# record <tool> <critical> <high> <medium> <low> [note]
record() {
  local tool=$1 c=$2 h=$3 m=$4 l=$5 note=${6:-}
  ROWS+=("| $tool | $c | $h | $m | $l | $note |")
  TOOLS+=("$tool")
  TOTAL_CRIT=$((TOTAL_CRIT + c)); TOTAL_HIGH=$((TOTAL_HIGH + h))
  for sev in critical high medium low; do
    local v; case $sev in critical) v=$c;; high) v=$h;; medium) v=$m;; low) v=$l;; esac
    METRIC_LINES+="devsecops_findings{tool=\"$tool\",severity=\"$sev\",commit=\"$COMMIT\"} $v"$'\n'
  done
}

# --------------------------------------------------------------- gitleaks
scan_gitleaks() {
  need gitleaks.json
  SECRETS=$(jq 'length' "$DIR/gitleaks.json")
  record gitleaks "$SECRETS" 0 0 0 "every secret is critical"
}

# ---------------------------------------------------------------- semgrep
# Semgrep severities: CRITICAL | ERROR/HIGH | WARNING/MEDIUM | INFO/LOW
scan_semgrep() {
  need semgrep.json
  local f="$DIR/semgrep.json"
  local c h m l
  c=$(jq '[.results[] | select(.extra.severity=="CRITICAL")] | length' "$f")
  h=$(jq '[.results[] | select(.extra.severity=="ERROR" or .extra.severity=="HIGH")] | length' "$f")
  m=$(jq '[.results[] | select(.extra.severity=="WARNING" or .extra.severity=="MEDIUM")] | length' "$f")
  l=$(jq '[.results[] | select(.extra.severity=="INFO" or .extra.severity=="LOW")] | length' "$f")
  record semgrep "$c" "$h" "$m" "$l"
  jq -r '.results[] | "- **\(.extra.severity)** `\(.check_id | split(".") | last)` \(.path):\(.start.line) - \(.extra.message | split("\n")[0])"' "$f" \
    > "$DIR/semgrep-findings.md" || true
}

# ------------------------------------------------------------------ trivy
# <tool-name> <file>: vulnerabilities + misconfigurations + secrets
scan_trivy() {
  local tool=$1 file=$2
  need "$file"
  local f="$DIR/$file"
  local all='[.Results[]? | (.Vulnerabilities // [])[], (.Misconfigurations // [])[], (.Secrets // [])[]]'
  local c h hnofix m l
  c=$(jq "$all | map(select(.Severity==\"CRITICAL\")) | length" "$f")
  h=$(jq "$all | map(select(.Severity==\"HIGH\" and ((.VulnerabilityID == null) or ((.FixedVersion // \"\") != \"\")))) | length" "$f")
  hnofix=$(jq "$all | map(select(.Severity==\"HIGH\" and .VulnerabilityID != null and ((.FixedVersion // \"\") == \"\"))) | length" "$f")
  m=$(jq "$all | map(select(.Severity==\"MEDIUM\")) | length" "$f")
  l=$(jq "$all | map(select(.Severity==\"LOW\" or .Severity==\"UNKNOWN\")) | length" "$f")
  # HIGH without a fix = accepted risk: counted as medium for the gate
  record "$tool" "$c" "$h" "$((m + hnofix))" "$l" "$hnofix HIGH without fix (accepted, tracked)"
  jq -r '[.Results[]? | .Target as $t | (.Vulnerabilities // [])[] | select(.Severity=="CRITICAL" or .Severity=="HIGH")
          | "- **\(.Severity)** \(.VulnerabilityID) in `\(.PkgName)` \(.InstalledVersion) -> fix: \(.FixedVersion // "none") (\($t))"] | .[]' "$f" \
    > "$DIR/$tool-findings.md" || true
}

# -------------------------------------------------------------------- zap
# riskcode: 3 High, 2 Medium, 1 Low, 0 Informational
scan_zap() {
  need zap.json
  local f="$DIR/zap.json"
  local h m l
  h=$(jq '[.site[]?.alerts[]? | select(.riskcode=="3")] | length' "$f")
  m=$(jq '[.site[]?.alerts[]? | select(.riskcode=="2")] | length' "$f")
  l=$(jq '[.site[]?.alerts[]? | select(.riskcode=="1")] | length' "$f")
  record zap 0 "$h" "$m" "$l"
  jq -r '.site[]?.alerts[]? | select(.riskcode != "0") | "- **\(.riskdesc)** \(.alert) (\(.count) instance(s))"' "$f" \
    > "$DIR/zap-findings.md" || true
}

case "$STAGE" in
  code)  scan_gitleaks; scan_semgrep; scan_trivy trivy-fs trivy-fs.json ;;
  image) scan_trivy trivy-image trivy-image.json ;;
  dast)  scan_zap ;;
esac

# ---------------------------------------------------------------- decision
BLOCKED=0
if [[ "$BLOCK_ON_SECRETS" == "1" && "$SECRETS" -gt 0 ]]; then
  BLOCKED=1; REASONS+=("$SECRETS secret(s) committed to the repository")
fi
if (( TOTAL_CRIT > MAX_CRITICAL )); then
  BLOCKED=1; REASONS+=("$TOTAL_CRIT critical finding(s) (max allowed: $MAX_CRITICAL)")
fi
if (( TOTAL_HIGH > MAX_HIGH )); then
  BLOCKED=1; REASONS+=("$TOTAL_HIGH high finding(s) (max allowed: $MAX_HIGH)")
fi

{
  if (( BLOCKED )); then echo "## :x: Security gate \`$STAGE\`: BLOCKED"; else echo "## :white_check_mark: Security gate \`$STAGE\`: PASSED"; fi
  echo
  echo "Commit \`$COMMIT\` - policy: block on secrets, critical > $MAX_CRITICAL, high > $MAX_HIGH (mode: $GATE_MODE)"
  echo
  echo "| Tool | Critical | High | Medium | Low | Note |"
  echo "|------|---------:|-----:|-------:|----:|------|"
  printf '%s\n' "${ROWS[@]}"
  echo
  if (( BLOCKED )); then echo "**Blocking reasons:**"; printf -- '- %s\n' "${REASONS[@]}"; echo; fi
  for t in "${TOOLS[@]}"; do
    f="$DIR/$t-findings.md"
    [[ -s "$f" ]] || continue
    echo "<details><summary>$t findings</summary>"; echo; cat "$f"; echo; echo "</details>"
  done
} > "$SUMMARY"

{
  echo "# HELP devsecops_findings Findings reported by each scanner, by normalised severity"
  echo "# TYPE devsecops_findings gauge"
  printf '%s' "$METRIC_LINES"
  echo "# HELP devsecops_gate_blocked 1 if the security gate blocked the pipeline"
  echo "# TYPE devsecops_gate_blocked gauge"
  echo "devsecops_gate_blocked{commit=\"$COMMIT\"} $BLOCKED"
  echo "# HELP devsecops_last_run_timestamp_seconds Last gate execution"
  echo "# TYPE devsecops_last_run_timestamp_seconds gauge"
  echo "devsecops_last_run_timestamp_seconds $(date +%s)"
} > "$METRICS"

cat "$SUMMARY"
[[ -n "${GITHUB_STEP_SUMMARY:-}" ]] && cat "$SUMMARY" >> "$GITHUB_STEP_SUMMARY"

if (( BLOCKED )) && [[ "$GATE_MODE" != "audit" ]]; then
  echo "gate: pipeline BLOCKED by security policy" >&2
  exit 1
fi
exit 0
