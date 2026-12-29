# shellcheck shell=bash
# sabantuy.sh — «ayda сабантуй»: урнаштырулар чабышы / a race of deployments.
#
# Сабантуйда атлар чаба, көрәштә җиңүчегә тәкә бирелә. Монда мәйданга урнаштырулар
# чыга: кайсысының яңа кузаклары тизрәк Ready була. Файдасы — җибәрү вакытын
# үлчәү: вакыт кайда үтә — чиратта, төен табуда, образ төшерүдәме, әллә
# әзерлек тикшерүендәме.
# At Sabantuy horses race, and the wrestling champion gets a ram. Here deployments
# race, and the fastest gets the ram:
# whose new pods are all Ready first. The point is measuring startup time and
# where it goes: waiting for a turn, scheduling, pulling and starting, or the
# readiness probe.
#
# Ике режим / two modes:
#   чабыш (default)   kubectl rollout restart, раслаудан соң / after a confirmation
#   --соңгы, --last   соңгы җәюне укый, бернәрсәгә дә кагылмый / reads the last
#                     rollout from ReplicaSets, conditions and events; read-only
#
# Вакытлар — API-серверныкы, төгәллеге 1 секунд / times are the API server's
# own timestamps, whole seconds; the local clock only limits the wait.
# Requires: render, i18n, dictionary, faces (tat_width), when. Bash 3.2, no jq.

SB_DCOLS='N:.metadata.name,U:.metadata.uid,G:.metadata.generation,O:.status.observedGeneration,W:.spec.replicas,P:.spec.paused,V:.metadata.annotations.deployment\.kubernetes\.io/revision,C:.status.conditions[?(@.type=="Progressing")].reason,T:.status.conditions[?(@.type=="Progressing")].lastUpdateTime'
SB_RCOLS='H:.metadata.labels.pod-template-hash,N:.metadata.name,U:.metadata.ownerReferences[0].uid,V:.metadata.annotations.deployment\.kubernetes\.io/revision,C:.metadata.creationTimestamp,X:.metadata.annotations.deployment\.kubernetes\.io/revision-history'
SB_PCOLS='R:.metadata.ownerReferences[0].name,C:.metadata.creationTimestamp,D:.metadata.deletionTimestamp,S:.status.conditions[?(@.type=="PodScheduled")].status,ST:.status.conditions[?(@.type=="PodScheduled")].lastTransitionTime,SR:.status.conditions[?(@.type=="PodScheduled")].reason,A:.status.containerStatuses[*].state.running.startedAt,Y:.status.conditions[?(@.type=="Ready")].status,YT:.status.conditions[?(@.type=="Ready")].lastTransitionTime,W:.status.containerStatuses[*].state.waiting.reason'
SB_ECOLS='D:.involvedObject.name,T:.lastTimestamp,M:.message'

# _sb_eval live|last — stdin: O (катнашучы), D, R, P, E юллары; stdout: һәр
# катнашучыга бер юл, буш урынсыз кырлар:
# One line per contestant, fields without spaces:
#   name state ready want progress% total queue sched start readiness source reason
#   state: done | run | fail | gone | nodata
# total = queue + sched + start + readiness, all of the last pod to get Ready.
_sb_eval() {
  # shellcheck disable=SC2016  # awk, not shell
  awk -v mode="$1" "$TAT_AWK_EPOCH"'
    function num(s) { return s ~ /^[0-9]+$/ ? s + 0 : 0 }
    function latest(list,   a, k, n, e, m) {        # "t1,t2" -> the latest
      m = -1; n = split(list, a, ",")
      for (k = 1; k <= n; k++) { e = epoch(a[k]); if (e > m) m = e }
      return m
    }
    $1 == "O" { order[++n] = $2; old[$2] = $3; next }
    $1 == "D" { seen[$2] = 1; uid[$2] = $3; gen[$2] = num($4); obs[$2] = num($5); want[$2] = num($6)
                rev[$2] = $8; why[$2] = $9; upd[$2] = $10; next }
    $1 == "R" { k = $4 SUBSEP $5; rsname[k] = $3; rsmade[k] = $6; rshist[k] = $7
                if (epoch($6) > newest[$4]) newest[$4] = epoch($6); next }
    $1 == "P" { if ($4 != "<none>") next           # being deleted: not a runner
                i = ++pods[$2]; made[$2, i] = epoch($3); sched[$2, i] = ($5 == "True") ? epoch($6) : -1
                if ($5 == "False" && $7 != "<none>") stuck[$2] = $7
                started[$2, i] = latest($8); ready[$2, i] = ($9 == "True") ? epoch($10) : -1
                if ($11 != "<none>") { split($11, wr, ","); if (wr[1] != "ContainerCreating" && wr[1] != "PodInitializing") stuck[$2] = wr[1] }
                next }
    # "Scaled up replica set NAME from 0 to N": when an old ReplicaSet came back.
    $1 == "E" { if ($4 " " $5 == "Scaled up" && $9 == "from" && $10 == "0") {
                  t = epoch($3); if (t > back[$8]) back[$8] = t }
                next }
    function out(st, total, q, s, a, r, src, reason) {
      printf "%s %s %d %d %d %s %s %s %s %s %s %s\n", nm, st, nready, want[nm], prog, total, q, s, a, r, src, reason
    }
    function finish(i, start, fin,   s, a, r, q) { # the breakdown of pod i, the last to be Ready
      q = made[rs, i] - start; s = sched[rs, i] - made[rs, i]
      a = started[rs, i] - sched[rs, i]; r = ready[rs, i] - started[rs, i]
      if (sched[rs, i] < 0 || started[rs, i] < 0 || q < 0 || s < 0 || a < 0 || r < 0) { q = s = a = r = "-" }
      out("done", fin - start, q, s, a, r, "pods", "-")
    }
    function blank(st, reason) { out(st, "-", "-", "-", "-", "-", "-", reason) }
    END {
      for (c = 1; c <= n; c++) {
        nm = order[c]; nready = 0; prog = 0; rs = ""
        if (!(nm in seen)) { blank("gone", "-"); continue }
        k = uid[nm] SUBSEP rev[nm]
        current = (obs[nm] >= gen[nm] && (k in rsname) && (mode == "last" || rev[nm] != old[nm]))
        if (current) rs = rsname[k]
        done_at = (why[nm] == "NewReplicaSetAvailable") ? epoch(upd[nm]) : -1

        # The Ready pods in the order they became Ready.
        m = 0; sum = 0
        for (i = 1; i <= pods[rs]; i++) {
          sum += (ready[rs, i] >= 0) ? 100 : (started[rs, i] >= 0) ? 60 : (sched[rs, i] >= 0) ? 25 : 10
          if (ready[rs, i] < 0) continue
          nready++
          # Pods replaced after the rollout say nothing about it.
          if (mode == "last" && (made[rs, i] > done_at || ready[rs, i] > done_at)) continue
          for (j = ++m; j > 1 && ready[rs, rank[j-1]] > ready[rs, i]; j--) rank[j] = rank[j-1]
          rank[j] = i
        }
        w = want[nm]
        if (w > 0) prog = int(sum / w)
        if (prog > 99) prog = 99
        reason = (rs != "" && stuck[rs] != "") ? stuck[rs] : "-"

        if (rs != "" && why[nm] == "ProgressDeadlineExceeded") { blank("fail", (reason == "-") ? why[nm] : reason); continue }
        start = (rs != "") ? epoch(rsmade[k]) : -1
        if (mode == "live") {
          if (rs != "" && w > 0 && m >= w) { prog = 100; finish(rank[w], start, ready[rs, rank[w]]) }
          else blank("run", reason)
          continue
        }
        # The last rollout. A ReplicaSet brought back by a rollback is older
        # than its rollout: only the event says when it was scaled up. An event
        # older than another ReplicaSet of the deployment is not the rollback:
        # its pods had been there all along, and it started none.
        if (!current || (why[nm] != "NewReplicaSetAvailable" && why[nm] != "<none>")) { blank("run", reason); continue }
        if (rshist[k] != "<none>") start = (rs in back && back[rs] <= done_at && back[rs] >= newest[uid[nm]]) ? back[rs] : -1
        if (start < 0 || done_at < 0) { blank("nodata", "-"); continue }
        if (w > 0 && m >= w) finish(rank[w], start, ready[rs, rank[w]])
        else if (done_at - start < 1) blank("nodata", "-")      # rolled out at zero replicas
        else out("done", done_at - start, "-", "-", "-", "-", "condition", "-")
      }
    }'
}

# _sb_hashes live|last — O, D, R юлларыннан катнашучыларның агымдагы
# ReplicaSet хешлары; rc 1 — кемнекедер әле юк.
# The pod-template-hash of every contestant's current ReplicaSet; rc 1 when
# some have none yet.
_sb_hashes() {
  # shellcheck disable=SC2016
  awk -v mode="$1" '
    $1 == "O" { order[++n] = $2; old[$2] = $3 }
    $1 == "D" { key[$2] = $3 SUBSEP $8; rev[$2] = $8 }
    $1 == "R" { hash[$4 SUBSEP $5] = $2 }
    END { for (c = 1; c <= n; c++) { nm = order[c]; if (!(nm in key)) continue
            if ((mode == "last" || rev[nm] != old[nm]) && (key[nm] in hash)) print hash[key[nm]]; else miss = 1 }
          exit miss }'
}

# _sb_k ARGS… — kubectl, кулланучы биргән мәйдан/контекст белән / in the
# namespace and context the user named.
_sb_k() { "$KUBECTL_BIN" "$@" ${SB_SCOPE[@]+"${SB_SCOPE[@]}"} --request-timeout=20s; }

# _sb_cols TAG KIND COLS ARGS… — `kubectl get` юллары, һәркайсы TAG белән башлана.
_sb_cols() {
  local tag="$1" kind="$2" cols="$3" out rc=0; shift 3
  out="$(_sb_k get "$kind" "$@" --no-headers -o custom-columns="$cols" 2>"$SB_TMP/err")" || rc=$?
  [ -n "$out" ] && printf '%s\n' "$out" | sed "s/^/$tag /"
  return "$rc"
}

# _sb_field N LINE — юлның N-нче сүзе / the N-th word of a line.
_sb_field() {
  local -a f=()
  read -r -a f <<<"$2"
  printf '%s' "${f[$(($1 - 1))]:-}"
}

# Экран киңлеге буенча тутыру / pad by display width: _sb_padr — сулга, _sb_padl — уңга.
_sb_padr() { local w; w=$(tat_width "$2"); printf '%s%*s' "$2" $(( $1 > w ? $1 - w : 0 )) ''; }
_sb_padl() { local w; w=$(tat_width "$2"); printf '%*s%s' $(( $1 > w ? $1 - w : 0 )) '' "$2"; }

_sb_usage() { printf '%s\n' "$1" "$(t sabantuy.usage)" >&2; return 64; }
_sb_warn()  { printf '%b\n' "  ${TAT_RED}$1${TAT_RESET}" >&2; }

# _sb_seconds 90|90s|2m|1h → секундлар; rc 1 — аңлашылмый / not a duration.
_sb_seconds() {
  local v="$1" k=1
  case "$v" in *s) v="${v%s}" ;; *m) v="${v%m}"; k=60 ;; *h) v="${v%h}"; k=3600 ;; esac
  case "$v" in ''|*[!0-9]*|??????*) return 1 ;; esac
  v=$(( 10#$v * k )); [ "$v" -gt 0 ] || return 1
  printf '%d' "$v"
}

# --- Чабышның бер мизгеле / one look at the race --------------------------
# SB_STATE'ны яңарта; rc 1 — кластер җавап бирмәде (элекке халәт кала).
# Refreshes SB_STATE; rc 1 when the cluster did not answer.
SB_STATE=""; SB_RS=""
_sb_look() { # live|last
  local mode="$1" d p="" e="" hashes rc=0
  d="$(_sb_cols D deploy "$SB_DCOLS" "${SB_NAMES[@]}")" || rc=$?
  # Бетерелгән катнашучы — кластер хатасы түгел / a deleted contestant is not an outage.
  if [ "$rc" -ne 0 ] && ! grep -q NotFound "$SB_TMP/err"; then return 1; fi
  if ! hashes="$(printf '%s\n%s\n%s\n' "$SB_ORDER" "$d" "$SB_RS" | _sb_hashes "$mode")"; then
    SB_RS="$(_sb_cols R rs "$SB_RCOLS")" || return 1
    hashes="$(printf '%s\n%s\n%s\n' "$SB_ORDER" "$d" "$SB_RS" | _sb_hashes "$mode")" || :
  fi
  if [ -n "$hashes" ]; then
    p="$(_sb_cols P pods "$SB_PCOLS" -l "pod-template-hash in ($(printf '%s\n' "$hashes" | paste -sd, -))")" || return 1
  fi
  # Вакыйгалар кире кайтарылган ReplicaSet булганда гына кирәк; укып булмаса,
  # ул катнашучының вакыты билгесез кала.
  # Events matter only for a ReplicaSet that a rollback brought back; when
  # they cannot be read, that contestant's time stays unknown.
  if [ "$mode" = last ] && printf '%s\n' "$SB_RS" | awk '$7 != "<none>" && NF { f = 1 } END { exit !f }'; then
    e="$(_sb_cols E events "$SB_ECOLS" --field-selector involvedObject.kind=Deployment,reason=ScalingReplicaSet)" || e=""
  fi
  SB_STATE="$(printf '%s\n%s\n%s\n%s\n%s\n' "$SB_ORDER" "$d" "$SB_RS" "$p" "$e" | _sb_eval "$mode")"
}

# --- Мәйдан: чабышны күрсәтү / drawing the race ----------------------------
# Ат эмодзилары сулга карый, шуңа финиш — сул якта.
# Horse emoji face left, so the finish line is on the left.
_sb_track() { # progress width
  local pos dots=""
  pos=$(( ($2 * (100 - $1)) / 100 ))
  printf -v dots '%*s' "$2" ''; dots="${dots// /.}"
  printf '🏁%s🐎%s' "${dots:0:pos}" "${dots:0:$(( $2 - pos ))}"
}

_sb_draw() { # elapsed — SB_DONE һәм SB_NOW буенча
  local i=0 line nm st rd wt pr tot tail
  [ "$SB_DRAWN" -eq 1 ] && printf '\033[%dA' "${#SB_NAMES[@]}" >&2
  SB_DRAWN=1
  while [ "$i" -lt "${#SB_NAMES[@]}" ]; do
    line="${SB_DONE[$i]:-}"; [ -n "$line" ] || line="${SB_NOW[$i]:-}"
    # shellcheck disable=SC2034  # nm: drawn padded, from SB_PADDED
    read -r nm st rd wt pr tot tail <<<"$line"
    case "$st" in
      done) tail="${TAT_GREEN}${tot} $SB_SEC${TAT_RESET}" ;;
      fail|gone|denied) tail="${TAT_RED}✗${TAT_RESET}" ;;
      *) tail="${rd:-0}/${wt:-0}  ${TAT_DIM}$1 $SB_SEC${TAT_RESET}" ;;
    esac
    printf '\r  %s  %b%s%b  %b\033[K\n' "${SB_PADDED[$i]}" "$TAT_GOLD" "$(_sb_track "${pr:-0}" "$SB_TRACK")" "$TAT_RESET" "$tail" >&2
    i=$((i + 1))
  done
}

# SB_STATE → SB_NOW; финишка җиткәннәр SB_DONE'да кала (соңыннан кузак егылса да).
# A finish stays a finish even if a pod stops being Ready afterwards.
_sb_record() {
  local i=0 line st
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    SB_NOW[i]="$line"
    st="$(_sb_field 2 "$line")"
    case "$st" in done|fail|gone)
      if [ -z "${SB_DONE[$i]:-}" ]; then
        SB_DONE[i]="$line"
        if [ "$SB_LIVE" -eq 0 ]; then
          if [ "$st" = "done" ]; then printf '  🏁 %s\n' "$(t sabantuy.finished "$(_sb_field 1 "$line")" "$(_sb_field 6 "$line")")" >&2
          else printf '  ✗ %s\n' "$(t sabantuy.dropped "$(_sb_field 1 "$line")")" >&2; fi
        fi
      fi ;;
    esac
    i=$((i + 1))
  done <<EOF
$SB_STATE
EOF
}

_sb_all_done() {
  local i=0
  while [ "$i" -lt "${#SB_NAMES[@]}" ]; do [ -n "${SB_DONE[$i]:-}" ] || return 1; i=$((i + 1)); done
}

_sb_race() { # timeout — rc 1: кластер җавап бирми / the cluster stopped answering
  local limit="$1" t0=$SECONDS lost=0 cols lines namew=0 n
  SB_LIVE=0; SB_DRAWN=0; SB_PADDED=(); SB_SEC="$(t sabantuy.sec)"
  for n in "${SB_NAMES[@]}"; do [ "${#n}" -gt "$namew" ] && namew=${#n}; done
  for n in "${SB_NAMES[@]}"; do SB_PADDED+=("$(_sb_padr "$namew" "$n")"); done
  if tat_fun_enabled && [ -t 2 ]; then
    # stty stderr'дан укый: stdout торба булырга мөмкин / stdout may be a pipe.
    read -r lines cols <<<"$(stty size <&2 2>/dev/null || echo '0 0')"
    SB_TRACK=$(( ${cols:-0} - namew - 26 )); [ "$SB_TRACK" -gt 32 ] && SB_TRACK=32
    [ "$SB_TRACK" -ge 8 ] && [ "${#SB_NAMES[@]}" -lt $(( ${lines:-0} - 2 )) ] && SB_LIVE=1
  fi
  trap '_sb_interrupted' INT TERM
  [ "$SB_LIVE" -eq 1 ] && printf '\033[?25l' >&2
  while :; do
    if _sb_look live; then lost=0; _sb_record; else lost=$((lost + 1)); fi
    [ "$SB_LIVE" -eq 1 ] && _sb_draw $((SECONDS - t0))
    _sb_all_done && break
    [ $((SECONDS - t0)) -ge "$limit" ] && break
    [ "$lost" -ge 5 ] && break
    sleep 0.5
  done
  [ "$SB_LIVE" -eq 1 ] && printf '\033[?25h' >&2
  trap - INT TERM
  [ "$lost" -lt 5 ]
}

_sb_interrupted() {
  [ "${SB_LIVE:-0}" -eq 1 ] && printf '\033[?25h' >&2
  printf '\n' >&2; _sb_warn "$(t sabantuy.interrupted)"
  exit 130
}

# --- Нәтиҗә / the result ---------------------------------------------------
_sb_ram() {
  tat_fun_enabled || return 0
  printf '%b' "$TAT_GOLD" >&2
  cat >&2 <<'RAM'
       ,@@@,
      @@' `@@   ___________
     @@ (o) @@/`~ ~ ~ ~ ~ ~`\
     /__,  @@@ ~ ~ ~ ~ ~ ~ ~ }~
        \__/ \ ~ ~ ~ ~ ~ ~ ~/
              ||~~~~~~~~~||
              ||         ||
              ^^         ^^
RAM
  printf '%b' "$TAT_RESET" >&2
}

# Нәтиҗәләр таблицасы stdout'ка / the table goes to stdout. rc 1: финишка
# җитмәгән бар / someone did not finish.
_sb_results() { # live|last timeout
  local mode="$1" limit="$2" all="" i=0 line n place=0 shown=0 prev="" bad=0 noted=0 winners="" best=""
  local nm st rd wt pr tot q s a r src why
  local -a h=() hw=()
  while [ "$i" -lt "${#SB_NAMES[@]}" ]; do
    line="${SB_DONE[$i]:-${SB_NOW[$i]:-}}"
    [ -n "$line" ] || line="${SB_NAMES[$i]} run 0 0 0 - - - - - - -"
    all="$all$line
"
    i=$((i + 1))
  done
  for n in place name pods total queue sched start ready; do
    line="$(t "sabantuy.col.$n")"; h+=("$line"); hw+=("$(tat_width "$line")")
  done
  for n in "${SB_NAMES[@]}"; do [ "${#n}" -gt "${hw[1]}" ] && hw[1]=${#n}; done
  _sb_row() { # place name pods total queue sched start ready
    local k=0 c out=""
    for c in "$@"; do
      if [ "$k" -eq 1 ]; then out="$out  $(_sb_padr "${hw[1]}" "$c")"; else out="$out  $(_sb_padl "${hw[$k]}" "$c")"; fi
      k=$((k + 1))
    done
    printf '%s\n' "$out"
  }
  _sb_row "${h[@]}"
  # shellcheck disable=SC2034  # st, pr and why say nothing about a finisher
  while read -r nm st rd wt pr tot q s a r src why; do
    [ -n "$nm" ] || continue
    shown=$((shown + 1))
    # Вакыт тигез булса, урын да уртак / equal time, equal place.
    [ "$tot" != "$prev" ] && place=$shown
    prev="$tot"
    [ "$place" -eq 1 ] && { winners="${winners:+$winners, }$nm"; best="$tot"; }
    [ "$src" = condition ] && { tot="$tot*"; noted=1; }
    _sb_row "$place" "$nm" "$rd/$wt" "$tot" "$q" "$s" "$a" "$r"
  done <<EOF
$(printf '%s' "$all" | awk '$2 == "done"' | sort -k6,6n -k1,1)
EOF
  # shellcheck disable=SC2034  # only the state and the reason matter here
  while read -r nm st rd wt pr tot q s a r src why; do
    [ -n "$nm" ] || continue
    bad=1
    _sb_row - "$nm" "$rd/$wt" - - - - -
    case "$mode:$st" in
      *:gone)      line="$(t sabantuy.dnf.gone)" ;;
      *:denied)    line="$(t sabantuy.dnf.denied)" ;;
      last:nodata) line="$(t sabantuy.dnf.nodata)" ;;
      last:run)    line="$(t sabantuy.dnf.rolling)" ;;
      live:run)    line="$(t sabantuy.dnf.timeout "$limit")" ;;
      *)           line="$(t sabantuy.dnf.failed)" ;;
    esac
    [ "$why" != "-" ] && line="$line ($why)"
    printf '     %s\n' "$line"
  done <<EOF
$(printf '%s' "$all" | awk '$2 != "done"' | sort -k1,1)
EOF
  if [ -n "$winners" ]; then
    printf '\n  %s\n  %s\n' "$(t sabantuy.legend)" "$(t sabantuy.legend.parts)"
    [ "$noted" -eq 1 ] && printf '  %s\n' "$(t sabantuy.legend.condition)"
  fi
  [ "$mode" = last ] && printf '  %s\n' "$(t sabantuy.legend.last)"
  echo
  if [ -z "$winners" ]; then
    printf '  %s\n' "$(t sabantuy.no_winner)"
  elif [ "${#SB_NAMES[@]}" -eq 1 ]; then
    printf '  %s\n' "$(t sabantuy.alone "$winners" "$best")"
  else
    _sb_ram
    case "$winners" in
      *,*) printf '  🐏 %s\n' "$(t sabantuy.winners "$winners" "$best")" ;;
      *)   printf '  🐏 %s\n' "$(t sabantuy.winner "$winners" "$best")" ;;
    esac
  fi
  return "$bad"
}

# --- Керү ноктасы / entry point --------------------------------------------
# rc: 0 — барысы да финишта; 1 — кемдер җитмәде, баш тарттылар яки kubectl
# хатасы (ERRTEXT); 64 — әмер дөрес түгел; 130 — Ctrl-C.
# rc: 0 all finished; 1 someone did not, the race was declined, or kubectl
# failed (ERRTEXT says how); 64 usage; 130 Ctrl-C.
sabantuy_main() {
  local sel="" last=0 yes=0 limit=300 want="" a v
  SB_NAMES=(); SB_SCOPE=(); SB_DONE=(); SB_NOW=(); SB_RS=""; ERRTEXT=""
  for a in "$@"; do
    if [ -n "$want" ]; then
      case "$want" in
        -l|--selector)       sel="$a" ;;
        --timeout|--вакыт)   limit="$(_sb_seconds "$a")" || { _sb_usage "$(t sabantuy.bad_timeout "$a")"; return; } ;;
        *)                   SB_SCOPE+=("$want" "$a") ;;
      esac
      want=""; continue
    fi
    case "$a" in
      -n|--namespace|--context|--kubeconfig|--cluster|--user|--as|--as-group|-l|--selector|--timeout|--вакыт) want="$a" ;;
      --namespace=*|--context=*|--kubeconfig=*|--cluster=*|--user=*|--as=*|--as-group=*|-n?*) SB_SCOPE+=("$a") ;;
      --selector=*|-l=*)      sel="${a#*=}" ;;
      -l?*)                   sel="${a#-l}" ;;
      --timeout=*|--вакыт=*)  limit="$(_sb_seconds "${a#*=}")" || { _sb_usage "$(t sabantuy.bad_timeout "${a#*=}")"; return; } ;;
      --last|--no-restart|--соңгы) last=1 ;;
      -y|--yes|--әйе)         yes=1 ;;
      -*)                     _sb_usage "$(t sabantuy.bad_flag "$a")"; return ;;
      */*) v="$(resolve_noun "${a%%/*}")"
           case "$v" in
             deploy|deployment|deployments|deployment.apps|deployments.apps) SB_NAMES+=("${a#*/}") ;;
             *) _sb_usage "$(t sabantuy.only_deploy "$a")"; return ;;
           esac ;;
      *)   # «урнаштыру» сүзе үзе — исем түгел / the Tatar noun itself is not a name
           if [ "$a" != deploy ] && [ "$(resolve_noun "$a")" = deploy ]; then continue; fi
           SB_NAMES+=("$a") ;;
    esac
  done
  [ -n "$want" ] && { _sb_usage "$(t sabantuy.no_value "$want")"; return; }
  if [ -n "$sel" ] && [ "${#SB_NAMES[@]}" -gt 0 ]; then _sb_usage "$(t sabantuy.names_or_selector)"; return; fi
  if [ -z "$sel" ] && [ "${#SB_NAMES[@]}" -eq 0 ]; then _sb_usage "$(t sabantuy.nobody)"; return; fi

  SB_TMP="$(mktemp -d)" || return 1
  trap 'rm -rf "$SB_TMP"' EXIT

  # 1) Катнашучылар / who takes part: read first, so a typo restarts nothing.
  local d line nm reps paused rev bad=0 ns ctx rc=0
  if [ -n "$sel" ]; then d="$(_sb_cols D deploy "$SB_DCOLS" -l "$sel")" || rc=$?
  else d="$(_sb_cols D deploy "$SB_DCOLS" "${SB_NAMES[@]}")" || rc=$?; fi
  if [ "$rc" -ne 0 ]; then
    ERRTEXT="$(cat "$SB_TMP/err")"; printf '%s\n' "$ERRTEXT" >&2; return 1
  fi
  [ -n "$d" ] || { _sb_warn "$(t sabantuy.none_match "$sel")"; return 1; }
  # Бер исем ике тапкыр язылса — бер ат / a name given twice is one horse.
  d="$(printf '%s\n' "$d" | awk '!dup[$2]++')"
  SB_NAMES=(); SB_ORDER=""
  while IFS= read -r line; do
    nm="$(_sb_field 2 "$line")"; reps="$(_sb_field 6 "$line")"
    paused="$(_sb_field 7 "$line")"; rev="$(_sb_field 8 "$line")"
    SB_NAMES+=("$nm")
    SB_ORDER="${SB_ORDER:+$SB_ORDER
}O $nm $rev"
    if [ "$last" -eq 0 ]; then
      [ "$reps" = 0 ] && { _sb_warn "$(t sabantuy.zero "$nm")"; bad=1; }
      [ "$paused" = true ] && { _sb_warn "$(t sabantuy.paused "$nm")"; bad=1; }
    fi
  done <<EOF
$d
EOF
  [ "$bad" -eq 1 ] && { _sb_warn "$(t sabantuy.untouched)"; return 1; }

  # Кайсы кластер, кайсы мәйдан / which cluster and namespace this is about:
  # the flags win over the kubeconfig.
  ctx="$("$KUBECTL_BIN" config current-context ${SB_SCOPE[@]+"${SB_SCOPE[@]}"} 2>/dev/null)"
  ns="$("$KUBECTL_BIN" config view --minify ${SB_SCOPE[@]+"${SB_SCOPE[@]}"} -o jsonpath='{..namespace}' 2>/dev/null)"
  a=""
  for v in ${SB_SCOPE[@]+"${SB_SCOPE[@]}"}; do
    case "$a" in -n|--namespace) ns="$v" ;; --context) ctx="$v" ;; esac
    case "$v" in --namespace=*) ns="${v#*=}" ;; --context=*) ctx="${v#*=}" ;; -n?*) ns="${v#-n}"; ns="${ns#=}" ;; esac
    a="$v"
  done
  tat_carpet
  printf '%b\n' "  ${TAT_GREEN}${TAT_BOLD}$(t sabantuy.title "${ns:-default}")${TAT_RESET}" >&2
  printf '  %s\n' "$(t sabantuy.where "${ctx:-?}" "${ns:-default}")" >&2

  # 2а) Соңгы җәюне уку / read the last rollout, touch nothing.
  if [ "$last" -eq 1 ]; then
    if ! _sb_look last; then ERRTEXT="$(cat "$SB_TMP/err")"; printf '%s\n' "$ERRTEXT" >&2; return 1; fi
    echo >&2
    SB_LIVE=1; _sb_record; SB_LIVE=0
    rc=0; _sb_results last 0 || rc=$?
    tat_carpet
    return "$rc"
  fi

  # 2б) Раслау / confirm: the race restarts what it measures.
  printf '\n  %s\n' "$(t sabantuy.will_restart)" >&2
  while IFS= read -r line; do
    printf '    • %s (%s)\n' "$(_sb_field 2 "$line")" "$(t sabantuy.replicas "$(_sb_field 6 "$line")")" >&2
  done <<EOF
$d
EOF
  if [ "$yes" -eq 0 ]; then
    if [ ! -t 0 ]; then _sb_warn "$(t sabantuy.need_yes)"; return 64; fi
    printf '\n  %s ' "$(t sabantuy.confirm)" >&2
    IFS= read -r v || v=""
    case "$v" in
      y|Y|yes|Yes|YES) ;;
      *) case "$(complete_to_cyrl "$v" ә әйе)" in
           ә|Ә|әйе|Әйе|ӘЙЕ) ;;
           *) printf '  %s\n' "$(t sabantuy.cancelled)" >&2; return 1 ;;
         esac ;;
    esac
  fi

  # 3) Киттеләр! / they're off.
  local out i=0
  rc=0
  out="$(_sb_k rollout restart deploy "${SB_NAMES[@]}" 2>"$SB_TMP/err")" || rc=$?
  [ -s "$SB_TMP/err" ] && cat "$SB_TMP/err" >&2
  if [ "$rc" -ne 0 ]; then
    # Кайберләре кире кагылырга мөмкин (RBAC, тыю): алар стартка чыкмый, калганнары чаба.
    # Some may have been refused (RBAC, a change freeze): they do not start,
    # the others race on.
    for nm in "${SB_NAMES[@]}"; do
      printf '%s\n' "$out" | grep -qxF "deployment.apps/$nm restarted" || SB_DONE[i]="$nm denied 0 0 0 - - - - - - -"
      i=$((i + 1))
    done
    if _sb_all_done; then ERRTEXT="$(cat "$SB_TMP/err")"; _sb_warn "$(t sabantuy.nobody_started)"; return 1; fi
  fi
  printf '\n%b\n' "  ${TAT_GOLD}${TAT_BOLD}$(t sabantuy.go)${TAT_RESET}" >&2
  if ! _sb_race "$limit"; then _sb_warn "$(t sabantuy.lost)"; cat "$SB_TMP/err" >&2; fi
  echo >&2
  rc=0; _sb_results live "$limit" || rc=$?
  tat_carpet
  return "$rc"
}
