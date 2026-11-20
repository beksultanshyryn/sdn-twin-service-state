#!/usr/bin/env bash
# Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10): the CPU cost of the agent of channel S
# (stand/mininet/svcstate.py of tag d2r, unchanged) and of the collector outside the server (stand/mininet/srvext.py,
# when the file exists) outside Mininet, at 0-10^5 idle established connections. Holder of the connections: nginx 1.24.0
# in user space (o2_hold.sh); clients from 127.0.0.1-127.0.0.4 and the cells: o2_agent.py; table: o2_table.py.
#
#   bash stand/scripts/o2_measure.sh               main part, no sudo: the root namespace of the machine (its TCP table,
#                                                  net.ipv4.tcp_ehash_entries 524 288); N in {0, 10^3, 10^4, 5*10^4,
#                                                  10^5} x f in {1, 2, 5, 10} Hz x placement {service port 8000, other
#                                                  port 8010}
#   bash stand/scripts/o2_measure.sh --netns       part with sudo: a new namespace made (ip netns add) while
#                                                  net.ipv4.tcp_child_ehash_entries = 4096, as on the stand; holder,
#                                                  clients and cells inside it (ip netns exec, as this user);
#                                                  N in {0, 10^3, 10^4} x f in {1, 2, 5, 10} Hz, service port; then
#                                                  the sysctl back to 0 and the namespace deleted
#   bash stand/scripts/o2_measure.sh [--netns] --check --out DIR    pipeline check of a part: N in {0, 200}, 5 s
#                                                  cells, one repeat (with --netns: sudo, the namespace as above); its
#                                                  numbers are not results (DIR outside runs/ and results/)
#   bash stand/scripts/o2_measure.sh [--netns] --dry-run  the settings and the plan only
#
# 60 s per cell, 3 repeats (repeats outermost, N ascending); the connections of a block are opened once and held while
# its four frequencies run, in an order drawn with a fixed seed (o2_agent.py plan); the agent always watches the service
# port. Per cell: established connections before and after (ss), machine load (/proc/loadavg, /proc/stat), sockstat;
# per part: conditions at the start and the end (kernel tables, limits, GPU and its services, top processes, code
# hashes). Refuses to start when a stand series or the [O] 1 series runs, when Mininet is up, when the post hoc wave 2
# or a GPU task of this user runs (only a warning with --check), when svcstate.py is not the file of tag d2r, or when
# the measurement files differ from tag $O2_TAG [d2x] (not checked with --check). Records go to
# runs/article_d2/o2/<part>/ of this tree (cells.jsonl, plan.tsv, conditions_*.json, measure.log, cells/, clients/,
# holder/); at the end o2_table.py writes results/article_d2/o2/summary.{md,json} from the parts recorded so far.
# Run from tmux as the normal user. The part with sudo makes its checks as the user, then runs itself once under
# `sudo -n` (one foreground sudo, as the series scripts do); as root it changes only the sysctl and the namespace, and
# every process it measures or uses (holder, clients, cells, ss) runs as the user through setpriv; at the end the
# records are given back to the user (chown). Ctrl-C stops after the running cell and cleans up (holder, clients,
# namespace, sysctl).
# Environment: DTCG_PYTHON [~/DT-CATGARD/.venv/bin/python], O2_TAG [d2x], O2_COLLECTORS [svcstate,srvext when
# stand/mininet/srvext.py exists, else svcstate; each collector gets its own blocks of cells], O2_SRVEXT_ARGS [extra
# arguments of srvext.py, default "--access-log {access_log}"; {access_log} becomes the holder's empty access log].
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
TREE=$(cd "$HERE/../.." && pwd)
SELF=$HERE/$(basename "$0")
AGENT=$HERE/o2_agent.py
HOLD=$HERE/o2_hold.sh
TABLE=$HERE/o2_table.py
PY=${DTCG_PYTHON:-$HOME/DT-CATGARD/.venv/bin/python}
O2_TAG=${O2_TAG:-d2x}
NS=o2ns
NOFILE=1048576
SETTLE_S=5            # after the clients of a block are ready, before its first cell
CLIENT_WAIT_S=600     # longest wait for the clients' ready file
DRAIN_S=60            # longest wait for the connections of a block to be gone
STAGE=${O2_STAGE:-user}
die() { echo "o2_measure: $*" >&2; exit 1; }
usage() { sed -n '2,/^set -uo pipefail/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }

ARGS=("$@")
NETNS=0; CHECK=0; DRY=0; TABLE_AT_END=1; OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --netns) NETNS=1 ;;
    --check) CHECK=1 ;;
    --dry-run) DRY=1 ;;
    --no-table) TABLE_AT_END=0 ;;
    --out) [ $# -ge 2 ] && [ -n "$2" ] || die "--out needs a directory"; OUT=$2; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1 (see --help)" ;;
  esac
  shift
done
if [ "$STAGE" = root ]; then
  [ "$(id -u)" = 0 ] && [ $NETNS = 1 ] && [ -n "${O2_UID:-}" ] && [ -n "${O2_GID:-}" ] \
    || die "O2_STAGE=root is the second stage of --netns, started by this script itself"
  UID_N=$O2_UID; GID_N=$O2_GID
else
  [ "$(id -u)" != 0 ] || die "run as the normal user: the part with sudo calls sudo itself"
  UID_N=$(id -u); GID_N=$(id -g)
fi
PART=main; [ $NETNS = 1 ] && PART=netns
if [ $CHECK = 1 ]; then
  [ -n "$OUT" ] || die "--check needs --out DIR (outside runs/ and results/ of the tree): its numbers are not results"
  case "$(realpath -m "$OUT")/" in
    "$TREE"/runs/*|"$TREE"/results/*) die "--check writes outside runs/ and results/ of $TREE" ;;
  esac
fi
OUT=${OUT:-$TREE/runs/article_d2/o2/$PART}
OUT=$(realpath -m "$OUT")
[ -x "$PY" ] || die "no Python at $PY (set DTCG_PYTHON)"
asuser() {    # a command as the user (as root: through setpriv)
  if [ "$STAGE" = root ]; then setpriv --reuid="$UID_N" --regid="$GID_N" --init-groups -- "$@"; else "$@"; fi
}
read -r SPORT OPORT < <(asuser "$PY" -I "$AGENT" ports) || die "o2_agent.py ports failed"
HAVE_SRVEXT=0; [ -f "$TREE/stand/mininet/srvext.py" ] && HAVE_SRVEXT=1
COLL=${O2_COLLECTORS:-}
if [ -z "$COLL" ]; then COLL=svcstate; [ $HAVE_SRVEXT = 1 ] && COLL=svcstate,srvext; fi
case ",$COLL," in
  *,srvext,*) [ $HAVE_SRVEXT = 1 ] || die "O2_COLLECTORS names srvext, but stand/mininet/srvext.py is absent" ;;
esac
PLAN_ARGS=(plan --part "$PART" --collectors "$COLL"); [ $CHECK = 1 ] && PLAN_ARGS+=(--check)

if [ $DRY = 1 ]; then
  plan=$("$PY" -I "$AGENT" "${PLAN_ARGS[@]}") || die "o2_agent.py plan failed"
  echo "part: $PART$([ $CHECK = 1 ] && echo ' (pipeline check: numbers are not results)')"
  echo "tree: $TREE"
  echo "out: $OUT"
  note=""
  [ $HAVE_SRVEXT = 0 ] && note=" (stand/mininet/srvext.py absent: no cells of it)"
  [ -n "${O2_COLLECTORS:-}" ] && note="$note (set by O2_COLLECTORS)"
  echo "collectors: $COLL$note"
  echo "ports: service $SPORT, other $OPORT; holder nginx (o2_hold.sh), clients from 127.0.0.1-127.0.0.4"
  if [ $NETNS = 1 ]; then
    echo "namespace: $NS, made while net.ipv4.tcp_child_ehash_entries = 4096; after: the sysctl back to 0, $NS deleted"
  else
    echo "namespace: the root namespace of the machine" \
         "(net.ipv4.tcp_ehash_entries $(sysctl -n net.ipv4.tcp_ehash_entries 2>/dev/null))"
  fi
  printf '%s\n' "$plan" | awk -F'\t' '{c++; s+=$7; b[$1"/"$2"/"$3"/"$5]=1}
    END {nb=0; for (k in b) nb++; printf "cells: %d in %d blocks, measuring time %.0f s (%.2f h)", c, nb, s, s/3600;
         print " without the opening of connections and the pauses"}'
  echo "plan (repeat, N, placement, port of the connections, collector, Hz, seconds):"
  printf '%s\n' "$plan"
  exit 0
fi

# ------------------------------------------------------------------------------------- refusals and checks (as user)
if [ "$STAGE" = user ]; then
  REFUSE=(); WARN=()
  mininet_up() {
    local out=""
    pgrep -f 'mininet:' >/dev/null && out="$out host shells mininet:*;"
    [ -n "$(ss -Hltn '( sport = :6653 )' 2>/dev/null)" ] && out="$out OpenFlow port 6653 listens;"
    ip -o link show 2>/dev/null | grep -qE '^[0-9]+: s[0-9]+(-eth[0-9]+)?[@:]' && out="$out stand switch interfaces;"
    [ -n "$out" ] && { echo "$out"; return 0; }
    return 1
  }
  own_gpu() {
    local pid out=""
    command -v nvidia-smi >/dev/null || return 1
    for pid in $(timeout 30 nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
      [ "$(stat -c %u "/proc/$pid" 2>/dev/null)" = "$UID_N" ] && out="$out $(ps -o pid=,args= -p "$pid" | cut -c1-100);"
    done
    [ -n "$out" ] && { echo "$out"; return 0; }
    return 1
  }
  others() {    # other runs: a shell running o2_measure.sh outside this process group (its own subshells share it)
                # and outside its ancestors (a launcher such as tmux or bash -c that names the script)
    local p g mine anc=" " q=$$
    mine=$(ps -o pgid= -p $$ | tr -d ' ')
    while [ -n "$q" ] && [ "$q" -gt 1 ]; do q=$(ps -o ppid= -p "$q" 2>/dev/null | tr -d ' '); anc="$anc$q "; done
    for p in $(pgrep -f '^[^ ]*(ba)?sh [^ ]*o2_measure\.sh( |$)'); do
      g=$(ps -o pgid= -p "$p" 2>/dev/null | tr -d ' ')
      [ -n "$g" ] && [ "$g" != "$mine" ] && [[ "$anc" != *" $p "* ]] \
        && echo "$(ps -o pid=,args= -p "$p" | cut -c1-100);"
    done
  }
  p=$(others); [ -n "$p" ] && REFUSE+=("another o2_measure.sh runs (the parts do not run together): $p")
  p=$(pgrep -af run_series.sh); [ -n "$p" ] && REFUSE+=("a stand series runs (pgrep -af run_series.sh): $p")
  p=$(pgrep -af d2x_run.sh); [ -n "$p" ] && REFUSE+=("the series of [O] 1 runs (pgrep -af d2x_run.sh): $p")
  p=$(mininet_up) && REFUSE+=("Mininet is up:$p")
  VALID=()
  p=$(pgrep -af d2p_wave2.sh)
  [ -n "$p" ] && VALID+=("the post hoc wave 2 runs (protocol, section 10: after its end): $p")
  p=$(own_gpu) && VALID+=("GPU tasks of $(id -un) run (protocol, section 10: not during GPU tasks):$p")
  if [ $CHECK = 1 ]; then WARN+=("${VALID[@]}"); else REFUSE+=("${VALID[@]}"); fi

  SVC=$TREE/stand/mininet/svcstate.py
  want=$(git -C "$TREE" show d2r:stand/mininet/svcstate.py 2>/dev/null | sha256sum | cut -d' ' -f1)
  have=$(sha256sum "$SVC" 2>/dev/null | cut -d' ' -f1)
  [ -n "$have" ] && [ "$have" = "$want" ] \
    || REFUSE+=("$SVC is not byte for byte the file of tag d2r (sha256 $have, tag $want)")
  FILES=(stand/scripts/o2_agent.py stand/scripts/o2_hold.sh stand/scripts/o2_measure.sh stand/scripts/o2_table.py
         stand/mininet/svcstate.py)
  [ $HAVE_SRVEXT = 1 ] && FILES+=(stand/mininet/srvext.py)
  if [ $CHECK = 1 ]; then
    WARN+=("pipeline check: the measurement files are not compared with tag $O2_TAG")
  elif git -C "$TREE" rev-parse -q --verify "refs/tags/$O2_TAG" >/dev/null; then
    for f in "${FILES[@]}"; do
      git -C "$TREE" cat-file -e "$O2_TAG:$f" 2>/dev/null || REFUSE+=("$f is not in tag $O2_TAG")
    done
    if ! git -C "$TREE" diff --quiet "$O2_TAG" -- "${FILES[@]}" 2>/dev/null; then
      REFUSE+=("the measurement files differ from tag $O2_TAG: $(git -C "$TREE" diff --name-only "$O2_TAG" \
               -- "${FILES[@]}" | tr '\n' ' ')")
    fi
  else
    REFUSE+=("no tag $O2_TAG in $TREE: the measurement runs on the tagged code (protocol, sections 2 and 11); \
O2_TAG=<tag> names another")
  fi
  ulimit -n "$NOFILE" 2>/dev/null || REFUSE+=("cannot set ulimit -n $NOFILE (hard limit $(ulimit -Hn))")
  if [ $NETNS = 0 ]; then
    for port in "$SPORT" "$OPORT"; do
      [ -z "$(ss -Hltn "( sport = :$port )" 2>/dev/null)" ] || REFUSE+=("port $port is taken in the root namespace")
    done
  else
    sudo -n true 2>/dev/null || REFUSE+=("--netns needs sudo without a password")
    v=$(sysctl -n net.ipv4.tcp_child_ehash_entries 2>/dev/null)
    [ "$v" = 0 ] \
      || REFUSE+=("net.ipv4.tcp_child_ehash_entries is $v, not 0 (a stand run, or one that did not restore it)")
    ip netns list 2>/dev/null | grep -qE "^$NS( |\$)" && REFUSE+=("network namespace $NS exists")
    command -v setpriv >/dev/null && command -v prlimit >/dev/null \
      || REFUSE+=("setpriv and prlimit (util-linux) are needed")
  fi
  [ -e "$OUT/cells.jsonl" ] \
    && REFUSE+=("$OUT/cells.jsonl exists: a measurement was recorded there (move the directory aside)")
  for w in "${WARN[@]}"; do [ -n "$w" ] && echo "o2_measure: warning: $w" >&2; done
  if [ ${#REFUSE[@]} -gt 0 ]; then
    for r in "${REFUSE[@]}"; do [ -n "$r" ] && echo "o2_measure: refused: $r" >&2; done
    exit 1
  fi
  mkdir -p "$OUT/cells" "$OUT/clients" || die "cannot create $OUT"
  : >> "$OUT/measure.log"
  for w in "${WARN[@]}"; do [ -n "$w" ] && echo "=== $(date '+%d.%m %H:%M:%S') warning: $w" >> "$OUT/measure.log"; done
  if [ $NETNS = 1 ]; then      # the second stage: one foreground sudo for the whole part
    ENVS=(O2_STAGE=root "O2_UID=$UID_N" "O2_GID=$GID_N" "DTCG_PYTHON=$PY" "O2_TAG=$O2_TAG"
          "O2_DESCRIBE=$(git -C "$TREE" describe --tags --always --dirty 2>/dev/null)")
    [ -n "${O2_COLLECTORS+x}" ] && ENVS+=("O2_COLLECTORS=$O2_COLLECTORS")
    [ -n "${O2_SRVEXT_ARGS+x}" ] && ENVS+=("O2_SRVEXT_ARGS=$O2_SRVEXT_ARGS")
    exec sudo -n env "${ENVS[@]}" bash "$SELF" "${ARGS[@]}"
  fi
fi

# --------------------------------------------------------------------------------------------------------- set-up
LOG=$OUT/measure.log
log() { echo "=== $(date '+%d.%m %H:%M:%S') $*" | tee -a "$LOG"; }
ulimit -n "$NOFILE" 2>/dev/null
inns() {      # a command as the user; inside the namespace with --netns (limits from prlimit)
  if [ $NETNS = 1 ]; then
    ip netns exec "$NS" prlimit --nofile="$NOFILE:$NOFILE" \
      setpriv --reuid="$UID_N" --regid="$GID_N" --init-groups -- "$@"
  else
    "$@"
  fi
}
alive() { local s; s=$(ps -o stat= -p "$1" 2>/dev/null) && [ -n "$s" ] && [ "${s#Z}" = "$s" ]; }
count_est() { inns ss -Htn state established "( sport = :$1 )" 2>/dev/null | wc -l; }
sockstat() { inns cat /proc/net/sockstat 2>/dev/null | grep '^TCP:'; }

CL_BG=""; CL_PIDF=""; CL_READY=""
start_clients() {     # N PORT TAG -> 0 when the ready file came
  local n=$1 port=$2 tag=$3 i
  CL_READY=$OUT/clients/$tag.json; CL_PIDF=$CL_READY.pid
  rm -f "$CL_READY" "$CL_PIDF"
  inns "$PY" -I "$AGENT" clients --n "$n" --port "$port" --ready "$CL_READY" \
    > "$OUT/clients/$tag.out" 2>&1 < /dev/null &
  CL_BG=$!
  for i in $(seq 1 $((CLIENT_WAIT_S * 2))); do
    [ -s "$CL_READY" ] && return 0
    alive "$CL_BG" || return 1
    sleep 0.5
  done
  return 1
}
stop_clients() {
  [ -n "$CL_BG" ] || return 0
  local pid i
  pid=$(cat "$CL_PIDF" 2>/dev/null)
  if [ -n "$pid" ] && alive "$pid"; then
    kill -TERM "$pid" 2>/dev/null
    for i in $(seq 1 120); do alive "$pid" || break; sleep 0.5; done
    alive "$pid" && kill -KILL "$pid" 2>/dev/null
  elif alive "$CL_BG"; then
    kill -TERM "$CL_BG" 2>/dev/null
  fi
  wait "$CL_BG" 2>/dev/null
  CL_BG=""
}
drain() {     # PORT: wait until no established connection is left on it
  local port=$1 i c=0
  [ -n "$port" ] || return 0
  for i in $(seq 1 $((DRAIN_S * 2))); do
    c=$(count_est "$port"); [ "$c" = 0 ] && return 0
    sleep 0.5
  done
  log "!!! port $port still has $c established connections after ${DRAIN_S} s"
}

NS_MADE=0; SYSCTL_SET=0; HOLDER_UP=0
restore_root() {      # protocol, section 10: net.ipv4.tcp_child_ehash_entries back to 0, the namespace deleted
  local pids
  if [ $NS_MADE = 1 ]; then
    pids=$(ip netns pids "$NS" 2>/dev/null | tr '\n' ' ')
    [ -n "${pids// /}" ] && kill -KILL $pids 2>/dev/null
  fi
  if [ $SYSCTL_SET = 1 ]; then sysctl -q -w net.ipv4.tcp_child_ehash_entries=0; SYSCTL_SET=0; fi
  if [ $NS_MADE = 1 ]; then ip netns delete "$NS"; NS_MADE=0; fi
  log "net.ipv4.tcp_child_ehash_entries = $(sysctl -n net.ipv4.tcp_child_ehash_entries) (back to 0);" \
      "namespace $NS: $(ip netns list 2>/dev/null | grep -cE "^$NS( |\$)") left"
}
cleanup() {
  stop_clients
  [ $HOLDER_UP = 1 ] && bash "$HOLD" stop "$OUT/holder" >> "$LOG" 2>&1
  if [ $NETNS = 1 ]; then
    { [ $NS_MADE = 1 ] || [ $SYSCTL_SET = 1 ]; } && restore_root
    chown -R "$UID_N:$GID_N" "$OUT" 2>/dev/null
  fi
}
trap cleanup EXIT
trap 'log "interrupted"; exit 130' INT TERM

DESCRIBE=${O2_DESCRIBE:-$(git -C "$TREE" describe --tags --always --dirty 2>/dev/null)}
log "o2 $PART$([ $CHECK = 1 ] && echo ' (pipeline check: numbers are not results)') begins: tree $TREE ($DESCRIBE)," \
    "out $OUT, collectors $COLL"
[ $HAVE_SRVEXT = 0 ] && log "stand/mininet/srvext.py absent: only the agent svcstate.py is measured"
[ -n "${O2_COLLECTORS:-}" ] && log "collectors set by O2_COLLECTORS: $COLL"
if [ $NETNS = 1 ]; then
  sysctl -q -w net.ipv4.tcp_child_ehash_entries=4096 || die "sysctl failed"
  SYSCTL_SET=1
  ip netns add "$NS" || die "ip netns add $NS failed"
  NS_MADE=1
  ip netns exec "$NS" ip link set lo up || die "lo of $NS not up"
  NS_EH=$(inns cat /proc/sys/net/ipv4/tcp_ehash_entries)
  log "namespace $NS made while net.ipv4.tcp_child_ehash_entries = $(sysctl -n net.ipv4.tcp_child_ehash_entries):" \
      "its tcp_ehash_entries = $NS_EH; lo: $(inns ip -o -4 addr show lo | awk '{print $4}')"
  [ "$NS_EH" = 4096 ] || die "the namespace has a TCP table of $NS_EH buckets, not 4096"
fi
inns "$PY" -I "$AGENT" conditions --out "$OUT/conditions_start.json" part=$PART check=$CHECK netns=$NETNS \
  "namespace=$([ $NETNS = 1 ] && echo $NS)" \
  "root_tcp_child_ehash_entries=$(sysctl -n net.ipv4.tcp_child_ehash_entries)" collectors=$COLL o2_tag=$O2_TAG \
  settle_s=$SETTLE_S "o2_collectors_env=${O2_COLLECTORS-unset}" "o2_srvext_args_env=${O2_SRVEXT_ARGS-unset}" \
  || die "conditions failed"
HOLDER_UP=1        # set before the start: a holder that started but did not answer is still stopped at exit
inns bash "$HOLD" start "$OUT/holder" "$SPORT" "$OPORT" > "$OUT/holder_start.out" 2>&1 \
  || die "the holder did not start: $(cat "$OUT/holder_start.out")"
log "$(cat "$OUT/holder_start.out")"
asuser "$PY" -I "$AGENT" "${PLAN_ARGS[@]}" > "$OUT/plan.tsv" || die "o2_agent.py plan failed"
log "plan: $(grep -c . "$OUT/plan.tsv") cells, $OUT/plan.tsv"

# ---------------------------------------------------------------------------------------------------------- cells
run_cell() {    # REP N PLACEMENT PORT COLLECTOR HZ SECONDS
  local rep=$1 n=$2 place=$3 port=$4 coll=$5 hz=$6 secs=$7 cell D e0 e1 s0 s1 l0 l1 k0 k1 rc line
  cell=r${rep}_n${n}_${place}_${coll}_f${hz}; D=$OUT/cells/$cell
  asuser mkdir -p "$D"
  e0=$(count_est "$port"); k0=$(sockstat); l0=$(cat /proc/loadavg); s0=$(head -1 /proc/stat)
  inns "$PY" -I "$AGENT" cell --collector "$coll" --hz "$hz" --seconds "$secs" --port "$SPORT" --dir "$D" \
       --access-log "$OUT/holder/logs/access.log" > "$D/cell.out" 2>&1 < /dev/null
  rc=$?
  s1=$(head -1 /proc/stat); l1=$(cat /proc/loadavg); k1=$(sockstat); e1=$(count_est "$port")
  line=$(asuser "$PY" -I "$AGENT" record --dir "$D" --jsonl "$OUT/cells.jsonl" part=$PART check=$CHECK rep=$rep \
         n=$n placement=$place port=$port collector=$coll hz=$hz seconds=$secs cell_rc=$rc est_pre=$e0 est_post=$e1 \
         "stat_pre=$s0" "stat_post=$s1" "load_pre=$l0" "load_post=$l1" "sockstat_pre=$k0" "sockstat_post=$k1")
  log "cell $cell: $line"
}
skip_cell() {   # REP N PLACEMENT PORT COLLECTOR HZ SECONDS REASON
  local cell=r${1}_n${2}_${3}_${5}_f${6}
  asuser "$PY" -I "$AGENT" record --dir "$OUT/cells/$cell" --jsonl "$OUT/cells.jsonl" --skipped "$8" part=$PART \
    check=$CHECK rep=$1 n=$2 placement=$3 port=$4 collector=$5 hz=$6 seconds=$7 > /dev/null
  log "cell $cell: skipped ($8)"
}

PREV=""; PREV_PORT=""; BLOCK_OK=1
while IFS=$'\t' read -r rep n place port coll hz secs <&3; do
  block=$rep/$n/$place/$coll
  if [ "$block" != "$PREV" ]; then
    stop_clients
    drain "$PREV_PORT"
    PREV=$block; PREV_PORT=$port; BLOCK_OK=1
    tag=r${rep}_n${n}_${place}_${coll}
    if [ "$n" -gt 0 ]; then
      log "block $tag: opening $n connections to 127.0.0.1:$port"
      if start_clients "$n" "$port" "$tag"; then
        est=$(grep -o '"established": [0-9]*' "$CL_READY" | grep -o '[0-9]*$')
        log "block $tag: $est of $n established ($(grep -o '"open_s": [0-9.]*' "$CL_READY")," \
            "$(count_est "$port") by ss)"
        [ "$est" = "$n" ] || log "!!! block $tag: $est of $n connections established (see $CL_READY)"
        sleep "$SETTLE_S"
      else
        log "!!! block $tag: the clients were not ready (see $OUT/clients/$tag.out); its cells are skipped"
        stop_clients
        BLOCK_OK=0
      fi
    else
      log "block $tag: no connections"
    fi
  fi
  if [ $BLOCK_OK = 1 ]; then
    run_cell "$rep" "$n" "$place" "$port" "$coll" "$hz" "$secs"
  else
    skip_cell "$rep" "$n" "$place" "$port" "$coll" "$hz" "$secs" "clients not ready"
  fi
done 3< "$OUT/plan.tsv"
stop_clients
drain "$PREV_PORT"

# ------------------------------------------------------------------------------------------------------- the end
log "$(bash "$HOLD" stop "$OUT/holder" 2>&1)"
HOLDER_UP=0
inns "$PY" -I "$AGENT" conditions --out "$OUT/conditions_end.json" part=$PART check=$CHECK netns=$NETNS \
  "root_tcp_child_ehash_entries=$(sysctl -n net.ipv4.tcp_child_ehash_entries)" || log "!!! conditions at the end failed"
if [ $NETNS = 1 ]; then
  restore_root
  chown -R "$UID_N:$GID_N" "$OUT"
fi
log "o2 $PART done: $(grep -c . "$OUT/cells.jsonl") cells in $OUT/cells.jsonl"
if [ $TABLE_AT_END = 1 ]; then
  if [ $CHECK = 1 ]; then
    asuser "$PY" -I "$TABLE" --check --main "$OUT" --netns "" --out "$OUT/summary" 2>&1 | tee -a "$LOG"
  elif [ $PART = main ]; then
    asuser "$PY" -I "$TABLE" --main "$OUT" 2>&1 | tee -a "$LOG"
  else
    asuser "$PY" -I "$TABLE" --netns "$OUT" 2>&1 | tee -a "$LOG"
  fi
fi
