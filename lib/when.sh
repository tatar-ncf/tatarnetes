# shellcheck shell=bash
# when.sh — RFC 3339 вакытлары awk эчендә / Kubernetes timestamps inside awk.
# macOS awk'ында mktime юк, шуңа үзебез саныйбыз (григориан календаре).
# awk on macOS has no mktime, so the days are counted here.
#   epoch("2026-12-31T21:00:00Z") → секундлар яки -1 / seconds, or -1
#   stamp(epoch)                  → кире / back to RFC 3339
# shellcheck disable=SC2034  # read by sabantuy.sh and year.sh
TAT_AWK_EPOCH='
  function epoch(s,   y, m, d, era, yoe, doy) {
    if (s !~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]/) return -1
    y = substr(s, 1, 4) + 0; m = substr(s, 6, 2) + 0; d = substr(s, 9, 2) + 0
    if (m <= 2) y--
    era = int(y / 400); yoe = y - era * 400
    doy = int((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5) + d - 1
    return (era * 146097 + yoe * 365 + int(yoe / 4) - int(yoe / 100) + doy - 719468) * 86400 \
      + substr(s, 12, 2) * 3600 + substr(s, 15, 2) * 60 + substr(s, 18, 2)
  }
  function stamp(e,   z, era, doe, yoe, doy, mp, d, m, y, r) {
    z = int(e / 86400) + 719468; r = e % 86400
    era = int(z / 146097); doe = z - era * 146097
    yoe = int((doe - int(doe / 1460) + int(doe / 36524) - int(doe / 146096)) / 365)
    doy = doe - (365 * yoe + int(yoe / 4) - int(yoe / 100))
    mp = int((5 * doy + 2) / 153); d = doy - int((153 * mp + 2) / 5) + 1
    m = mp < 10 ? mp + 3 : mp - 9; y = yoe + era * 400 + (m <= 2)
    return sprintf("%04d-%02d-%02dT%02d:%02d:%02dZ", y, m, d, int(r / 3600), int((r % 3600) / 60), r % 60)
  }
'
