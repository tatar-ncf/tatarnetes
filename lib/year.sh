# shellcheck shell=bash
# year.sh — «ayda ел»: кластерның ел йомгаклары / the cluster's year in review.
#
# Бары укый (kubectl get). API хәтерләгәнне генә әйтә: бетерелгән объектлар
# анда юк, шуңа «төзелгән» — хәзер кластерда булганнары. Серләр һәм
# көйләмәләр сорап алынмый: аларның эчтәлеге монда кирәкми.
# Read-only (kubectl get), and only what the API still knows: deleted objects
# are gone, so "created" counts the objects that exist now. Secrets and
# configmaps are never requested: listing them would fetch their contents.
#
# Ел чикләре — UTC, creationTimestamp кебек / the year's bounds are UTC, as
# creationTimestamp is. Requires: render, i18n, when. Bash 3.2, no jq.

YR_KINDS="pods deployments statefulsets daemonsets jobs cronjobs services ingresses persistentvolumeclaims"

_yr_cols() {
  case "$1" in
    nodes)       printf '%s' 'C:.metadata.creationTimestamp,N:.metadata.name,V:.status.nodeInfo.kubeletVersion' ;;
    namespaces)  printf '%s' 'C:.metadata.creationTimestamp,N:.metadata.name' ;;
    pods)        printf '%s' 'C:.metadata.creationTimestamp,S:.metadata.namespace,N:.metadata.name,P:.status.phase,R:.status.containerStatuses[*].restartCount,I:.spec.containers[*].image' ;;
    deployments) printf '%s' 'C:.metadata.creationTimestamp,S:.metadata.namespace,N:.metadata.name,V:.metadata.annotations.deployment\.kubernetes\.io/revision' ;;
    *)           printf '%s' 'C:.metadata.creationTimestamp' ;;
  esac
}

# _yr_fetch KIND ARGS… → $YR_TMP/KIND (юллар) һәм KIND.st: ok|forbidden|missing|error.
# kubectl зур исемлекне 500әр объектлап ала / kubectl pages through big lists.
_yr_fetch() {
  local kind="$1" st=ok; shift
  if ! "$KUBECTL_BIN" get "$kind" "$@" ${YR_SCOPE[@]+"${YR_SCOPE[@]}"} --request-timeout=60s --no-headers \
      -o custom-columns="$(_yr_cols "$kind")" >"$YR_TMP/$kind" 2>"$YR_TMP/$kind.err"; then
    case "$(cat "$YR_TMP/$kind.err")" in
      *Forbidden*|*forbidden*)               st=forbidden ;;
      *"doesn't have a resource type"*)      st=missing ;;
      *)                                     st=error ;;
    esac
    : > "$YR_TMP/$kind"      # ярты исемлек — исемлек түгел / half a list is no list
  fi
  printf '%s' "$st" > "$YR_TMP/$kind.st"
}
_yr_state() { cat "$YR_TMP/$1.st" 2>/dev/null; }

# _yr_facts — «ачкыч кыйммәтләр» юллары / "key values" lines from the fetched lists.
_yr_facts() { # year now
  # shellcheck disable=SC2016  # awk, not shell
  local lib="$TAT_AWK_EPOCH"'
    function hours(s,   e) { e = epoch(s); return (e < 0 || e > now) ? 0 : int((now - e) / 3600) }'
  # shellcheck disable=SC2016
  awk -v now="$2" "$lib"'
    { n++; if (old == "" || $1 < old) { old = $1; name = $2 } v[$3]++ }
    END { if (n) { print "nodes", n, name, hours(old); for (x in v) print "kubelet", v[x], x } }' "$YR_TMP/nodes" 2>/dev/null
  # shellcheck disable=SC2016
  awk -v now="$2" "$lib"'
    { n++ } $2 == "kube-system" { print "cluster", hours($1) }
    $2 ~ /^kube-/ || $2 == "default" { next }        # made with the cluster itself
    old == "" || $1 < old { old = $1; name = $2 }
    END { if (n) print "namespaces", n; if (old != "") print "oldns", name, hours(old) }' "$YR_TMP/namespaces" 2>/dev/null
  # shellcheck disable=SC2016
  awk -v now="$2" "$lib"'
    { n++; if ($4 == "Running" && (old == "" || $1 < old)) { old = $1; name = $2 "/" $3 }
      r = 0; if ($5 != "<none>") { k = split($5, a, ","); for (i = 1; i <= k; i++) r += a[i] }
      if (r > top || (r == top && r > 0 && $2 "/" $3 < topname)) { top = r; topname = $2 "/" $3 }
      k = split($6, a, ","); for (i = 1; i <= k; i++) { sub(/@sha256:.*/, "", a[i]); img[a[i]]++ } }
    END { print "pods", n + 0; if (old != "") print "oldpod", name, hours(old)
          if (n) print "restarts", top + 0, topname
          for (x in img) print "image", img[x], x }' "$YR_TMP/pods" 2>/dev/null
  # shellcheck disable=SC2016
  awk '$4 ~ /^[0-9]+$/ && ($4 + 0 > top) { top = $4 + 0; name = $2 "/" $3 }
    END { if (top > 1) print "revision", top, name }' "$YR_TMP/deployments" 2>/dev/null
  # Елда төзелгәннәр / created in the year: by kind, by day.
  local kind
  for kind in nodes namespaces $YR_KINDS; do
    [ "$(_yr_state "$kind")" = ok ] || continue
    # shellcheck disable=SC2016
    awk -v y="$1-" -v kind="$kind" '
      { n++ } index($1, y) == 1 { c++; day[substr($1, 1, 10)]++ }
      END { print "created", kind, c + 0, n + 0; for (d in day) print "day", d, day[d] }' "$YR_TMP/$kind"
  done
}

# Айлар буенча сызык / twelve bars, one per month: "0 4 12 …" → "·▃█…"
_yr_bars() {
  # shellcheck disable=SC2016
  awk '{ split("▁ ▂ ▃ ▄ ▅ ▆ ▇ █", b, " "); for (i = 1; i <= NF; i++) if ($i + 0 > top) top = $i + 0
         for (i = 1; i <= NF; i++) printf "%s", ($i + 0) ? b[1 + int(7 * $i / top)] : "·" }'
}

_yr_age() { # hours
  if [ "$1" -lt 1 ]; then t year.age.new
  elif [ "$1" -lt 48 ]; then t year.age.hours "$1"
  else t year.age "$(($1 / 24))"; fi
}
_yr_line() { printf '  %s\n' "$1"; }

# Күренми торган төрләр / kinds that could not be read, and why.
_yr_unseen() {
  local kind no="" err=""
  for kind in "$@"; do
    case "$(_yr_state "$kind")" in
      forbidden) no="${no:+$no, }$kind" ;;
      error)     err="${err:+$err, }$kind" ;;
    esac
  done
  [ -n "$no$err" ] && echo
  [ -n "$no" ] && _yr_line "$(t year.forbidden "$no")"
  [ -n "$err" ] && _yr_line "$(t year.unread "$err")"
  return 0
}

# year_main [ЕЛ] [-n мәйдан] [--context …]. rc 1: кластер белән сөйләшеп
# булмады (ERRTEXT); 64: әмер дөрес түгел.
# rc 1: nothing could be read at all (ERRTEXT says why); 64: usage.
year_main() {
  local year="" want="" ns="" a kind now all=""
  YR_SCOPE=(); ERRTEXT=""
  for a in "$@"; do
    if [ -n "$want" ]; then
      case "$want" in -n|--namespace) ns="$a" ;; *) YR_SCOPE+=("$want" "$a") ;; esac
      want=""; continue
    fi
    case "$a" in
      -n|--namespace|--context|--kubeconfig|--cluster|--user|--as|--as-group) want="$a" ;;
      --namespace=*)  ns="${a#*=}" ;;
      -n?*)           ns="${a#-n}"; ns="${ns#=}" ;;
      --context=*|--kubeconfig=*|--cluster=*|--user=*|--as=*|--as-group=*) YR_SCOPE+=("$a") ;;
      -A|--all-namespaces) ;;                                   # болай да шулай / the default
      [12][0-9][0-9][0-9]) year="$a" ;;
      *) printf '%s\n' "$(t year.bad_arg "$a")" "$(t year.usage)" >&2; return 64 ;;
    esac
  done
  [ -n "$want" ] && { printf '%s\n' "$(t year.bad_arg "$want")" "$(t year.usage)" >&2; return 64; }
  now="$(date +%s)"; [ -n "$year" ] || year="$(date -u +%Y)"

  YR_TMP="$(mktemp -d)" || return 1
  trap 'rm -rf "$YR_TMP"' EXIT
  # Сораулар бер үк вакытта китә / the lists are fetched at the same time.
  if [ -z "$ns" ]; then
    for kind in nodes namespaces; do _yr_fetch "$kind" & done
    for kind in $YR_KINDS; do _yr_fetch "$kind" -A & done
    all="nodes namespaces"
  else
    for kind in $YR_KINDS; do _yr_fetch "$kind" -n "$ns" & done
  fi
  wait
  local fell_back=0
  if [ -z "$ns" ] && [ "$(_yr_state pods)" = forbidden ]; then
    # Бөтен кластерга рөхсәт юк — үз мәйданы / no cluster-wide rights: one's own namespace.
    ns="$("$KUBECTL_BIN" config view --minify ${YR_SCOPE[@]+"${YR_SCOPE[@]}"} -o jsonpath='{..namespace}' 2>/dev/null)"
    ns="${ns:-default}"; fell_back=1
    for kind in $YR_KINDS; do _yr_fetch "$kind" -n "$ns" & done
    wait
  fi
  # Бер генә исемлек тә укылмаса — йомгак юк / nothing readable, nothing to review.
  a=""; for kind in $all $YR_KINDS; do [ "$(_yr_state "$kind")" = ok ] && a=1; done
  if [ -z "$a" ]; then
    ERRTEXT="$(cat "$YR_TMP/pods.err")"; printf '%s\n' "$ERRTEXT" >&2; return 1
  fi

  # Фактлар / the facts
  local key x y z nodes="" oldnode="" kubelets="" cluster="" nss="" oldns="" pods=0 oldpod="" restarts="" revision=""
  local created="" images="" days=""
  while read -r key x y z; do
    case "$key" in
      nodes)      nodes="$x"; oldnode="$(t year.oldest "$y" "$(_yr_age "$z")")" ;;
      kubelet)    kubelets="${kubelets:+$kubelets, }$y ×$x" ;;
      cluster)    cluster="$(_yr_age "$x")" ;;
      namespaces) nss="$x" ;;
      oldns)      oldns="$(t year.oldest "$x" "$(_yr_age "$y")")" ;;
      pods)       pods="$x" ;;
      oldpod)     oldpod="$(t year.oldest_pod "$x" "$(_yr_age "$y")")" ;;
      restarts)   if [ "$x" -gt 0 ]; then restarts="$(t year.restarts "$y" "$x")"; else restarts="$(t year.no_restarts)"; fi ;;
      revision)   revision="$(t year.revision "$y" "$x")" ;;
      created)    created="$created$x $y $z
" ;;
      image)      images="$images$x $y
" ;;
      day)        days="$days$x $y
" ;;
    esac
  done <<EOF
$(_yr_facts "$year" "$now")
EOF

  tat_carpet
  tat_fun_enabled && tat_face newyear >&2
  _yr_line "🎄 $(t year.title "$year")"
  if [ "$fell_back" -eq 1 ]; then _yr_line "$(t year.only_ns "$ns")"
  elif [ -n "$ns" ]; then _yr_line "$(t year.ns "$ns")"; fi
  echo
  [ -n "$cluster" ] && _yr_line "$(t year.cluster "$cluster")"
  if [ -n "$nodes" ]; then
    _yr_line "$(t year.nodes "$nodes") · $oldnode"
    _yr_line "  kubelet: $kubelets"
  fi
  [ -n "$nss" ] && _yr_line "$(t year.namespaces "$nss")${oldns:+ · $oldns}"
  if [ "$(_yr_state pods)" = ok ]; then
    _yr_line "$(t year.pods "$pods")${oldpod:+ · $oldpod}"
    [ -n "$restarts" ] && _yr_line "$restarts"
  fi
  [ -n "$revision" ] && _yr_line "$revision"

  if [ -n "$created" ]; then
    echo; _yr_line "$(t year.created "$year")"
    printf '%s' "$created" | sort -k2,2nr -k1,1 | while read -r x y z; do
      [ "$z" -gt 0 ] && printf '    %5s / %-5s %s\n' "$y" "$z" "$(t "year.kind.$x")"
    done
    if [ -n "$days" ]; then
      # shellcheck disable=SC2016
      a="$(printf '%s' "$days" | awk '{ m[substr($1, 6, 2) + 0] += $2 } END { for (i = 1; i <= 12; i++) printf "%d ", m[i] }' | _yr_bars)"
      _yr_line "$(t year.months "$a")"
      # shellcheck disable=SC2016
      read -r x y <<<"$(printf '%s' "$days" | awk '{ d[$1] += $2 } END { for (x in d) print x, d[x] }' | sort -k2,2nr -k1,1 | head -1)"
      _yr_line "$(t year.busiest "$x" "$y")"
    fi
  fi
  if [ -n "$images" ]; then
    echo; _yr_line "$(t year.images)"
    printf '%s' "$images" | sort -k1,1nr -k2,2 | head -5 | while read -r x y; do printf '    %5s× %s\n' "$x" "$y"; done
  fi
  # shellcheck disable=SC2086  # kinds are single words
  _yr_unseen $all $YR_KINDS
  echo; _yr_line "$(t year.footnote)"
  tat_carpet
  return 0
}
