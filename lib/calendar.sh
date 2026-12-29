# shellcheck shell=bash
# calendar.sh — Милли көнтәртип / national calendar behaviour.
# Билгеле көннәрдә бәйрәм баннеры кайтара: Нәүрүз, Сабантуй, җомга, һ.б.
# Returns a festival catalog-key for special days (Nauruz, Sabantuy, Friday…).
# Күчмә (ислам) даталар — data/holidays.tt файлында (YYYY-MM-DD key), кулдан тутырыла.

_HOLIDAYS_FILE="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../data" 2>/dev/null && pwd)/holidays.tt"

# tat_newyear — бүген Яңа ел көннәреме (31 декабрь — 8 гыйнвар). Даталары
# ел саен бер үк, шуңа алар holidays.tt'та түгел һәм ул файлдагы елны
# «расланган» итми. The New Year days, December 31 to January 8: the same
# every year, so they are not in holidays.tt and do not make a year "verified".
tat_newyear() {
  case "$(date +%m-%d)" in 12-31|01-0[1-8]) return 0 ;; esac
  return 1
}

# tat_holidays_verified [ел] — ул елның расланган даталары бармы.
# Succeeds when data/holidays.tt has verified dates for the year (default:
# this one); without them that year's movable holidays are never recognised.
tat_holidays_verified() {
  local year="${1:-$(date +%Y)}"
  grep -E "^${year}-[0-9]{2}-[0-9]{2}[[:space:]]" "$_HOLIDAYS_FILE" 2>/dev/null | grep -qv 'festival\.newyear'
}

# tat_festival → каталог ачкычы яки буш / echoes a festival key or empty.
tat_festival() {
  local md ymd dow
  md="$(date +%m-%d)"
  ymd="$(date +%Y-%m-%d)"
  dow="$(date +%u)"   # 1=дүшәмбе … 7=якшәмбе / 1=Mon … 7=Sun

  # 1) Кулдан кертелгән күчмә бәйрәмнәр (Корбан/Ураза) / manual movable holidays.
  if [ -f "$_HOLIDAYS_FILE" ]; then
    local hkey
    hkey="$(grep -E "^${ymd}[[:space:]]" "$_HOLIDAYS_FILE" 2>/dev/null | awk '{print $2}' | head -1)"
    [ -n "$hkey" ] && { printf '%s' "$hkey"; return 0; }
  fi

  # 2) Тотрыклы даталар / fixed dates.
  tat_newyear && { printf 'festival.newyear'; return 0; }
  case "$md" in
    03-21|03-22) printf 'festival.nauruz'; return 0 ;;
  esac

  # 3) Җомга / Friday.
  [ "$dow" = "5" ] && { printf 'friday.greeting'; return 0; }

  return 1
}
