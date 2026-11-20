#!/usr/bin/env bash
# Wave 2 of the post hoc analysis of article D2 (docs/article_d2/protocol_posthoc.md of the main repository, sections 1
# (step 3), 5 and 6), in two phases with the manager's commit of the freeze between them:
#   bash scripts/d2p_wave2.sh train   GPU services stopped (rebooter.service first, then llama-server.service and
#                                     rerank-server.service; times in the log) -> training queue and the copies of the
#                                     fresh sets (scripts/d2p_train.py) -> thresholds and freeze manifest
#                                     (scripts/d2p_freeze.py) -> STOP: the manager commits
#                                     results/article_d2/posthoc/freeze/manifest.json and thresholds.json.
#   bash scripts/d2p_wave2.sh apply   refuses without the commit of the freeze or with code different from it (the
#                                     scripts check again) -> GPU services stopped -> application (DT-CATGARD models on
#                                     the GPU, S then noS; the boosting and the autoencoder in a parallel process, never
#                                     at the same time as a boosting training) -> evaluation (scripts/d2p_eval2.py, on
#                                     the tag d2posthoc2). A second start after a technical failure resumes (files that
#                                     exist with their sha256 record are kept) and is written to the log with its
#                                     reason (REASON=...).
# In both phases (code review of 13.11.2026, 3.2 and 3.10):
#   * every step runs as a job in a process group of its own (setsid) that is recorded in the lock file; when a step
#     fails, when the parallel application of the bases fails (noticed at once, not after the GPU steps), on Ctrl-C,
#     SIGTERM or SIGHUP, every job group is sent SIGTERM, then SIGKILL after 30 s, and waited for -- no process of the
#     phase outlives it (the training jobs of d2p_train.py are in its group);
#   * the GPU services are started again at the end of the phase in every outcome -- success, failure or signal --
#     once the phase has stopped them (plan, section 0: stopped for the time of the GPU tasks); a start refused before
#     that touches nothing;
#   * one phase at a time: runs/article_d2/posthoc/logs/wave2.lock holds the pid of the running wrapper and the process
#     groups of its jobs, and a kernel lock (flock on wave2.lock.flock, inherited by the jobs) is held while any of them
#     lives. A new start refuses while the lock is held or while any process of a recorded group still runs a script of
#     the wave (an orphan of a killed wrapper too); the file is removed when every job is gone.
# Log: runs/article_d2/posthoc/logs/wave2.log; application and evaluation also in results/article_d2/posthoc/apply_log.txt.
# Do not run while a stand series is being recorded.
# D2P_SYSTEMCTL and D2P_NVIDIA_SMI replace `sudo systemctl` and `nvidia-smi` only for the experiment of the code review
# (harmless processes, no sudo, no services); D2P_ROOT and D2P_PYTHON as in the other scripts.
set -o pipefail
D2=${D2P_ROOT:-$HOME/DT-CATGARD-d2}
PY=${D2P_PYTHON:-$HOME/DT-CATGARD/.venv/bin/python}
SYSTEMCTL=${D2P_SYSTEMCTL:-sudo systemctl}
NVSMI=${D2P_NVIDIA_SMI:-nvidia-smi}
KILL_WAIT_S=${D2P_KILL_WAIT_S:-30}
GIT="git --no-optional-locks"
PHASE=${1:-}
shift || true
case "$PHASE" in
  train|apply) ;;
  *) echo "bash scripts/d2p_wave2.sh train [d2p_train.py options] | apply"; exit 2 ;;
esac
cd "$D2" || exit 1
unset DTCG_SERVICE DTCG_DROP_FEATURES          # each step sets what it needs
LOGDIR=runs/article_d2/posthoc/logs
LOG=$LOGDIR/wave2.log
LOCK=$LOGDIR/wave2.lock
APPLY_LOG=results/article_d2/posthoc/apply_log.txt
mkdir -p "$LOGDIR" results/article_d2/posthoc
note() { echo "$(date '+%d.%m %H:%M:%S') $*"; }
if pgrep -f "run_series.sh|stand/scripts/run_stand.sh|d2series_run.sh|d2u_run.sh|d2f_run.sh|d2r_run.sh" >/dev/null; then
  echo "Идёт запись серии стенда: волна 2 не запускается."; exit 1
fi

# ------------------------------------------------------------------------------------------------- jobs and the lock
JOBS=()                       # process groups (= pids of the job leaders) of the jobs started by this phase
SERVICES_STOPPED=0
LOCK_TAKEN=0

group_alive() {               # group_alive <pgid>: a process of the group that is not a zombie exists
  local p
  for p in $(pgrep -g "$1" 2>/dev/null); do
    [ -r "/proc/$p/status" ] && ! grep -q '^State:[[:space:]]*Z' "/proc/$p/status" 2>/dev/null && return 0
  done
  return 1
}

group_runs_wave() {           # group_runs_wave <pgid>: a live process of the group runs a script of the wave
  local p
  for p in $(pgrep -g "$1" -f "d2p_|dt_catgard" 2>/dev/null); do
    [ -r "/proc/$p/status" ] && ! grep -q '^State:[[:space:]]*Z' "/proc/$p/status" 2>/dev/null && return 0
  done
  return 1
}

take_lock() {
  exec 9>>"$LOCK.flock"
  if ! flock -n 9; then
    echo "Волна 2 уже идёт (замок $LOCK занят): $(head -1 "$LOCK" 2>/dev/null). Новый запуск не начат."; exit 1
  fi
  if [ -f "$LOCK" ]; then
    local w g alive=""
    w=$(awk '$1 == "pid" {print $2}' "$LOCK")
    if [ -n "$w" ] && [ -r "/proc/$w/cmdline" ] && tr '\0' ' ' < "/proc/$w/cmdline" | grep -q d2p_wave2; then
      alive="обёртка $w; "
    fi
    for g in $(awk '$1 == "pgid" {print $2}' "$LOCK"); do
      if group_runs_wave "$g"; then
        alive="${alive}группа $g: $(pgrep -g "$g" -a | head -3 | cut -c1-120 | tr '\n' ';') "
      fi
    done
    if [ -n "$alive" ]; then
      echo "Процессы прежнего запуска ещё живы ($alive): новый запуск не начат. Замок: $LOCK."; exit 1
    fi
    echo "$(date '+%d.%m %H:%M:%S') замок прежнего запуска без живых процессов снят: $(head -1 "$LOCK")" | tee -a "$LOG"
  fi
  printf 'pid %s phase %s started %s\n' "$$" "$PHASE" "$(date '+%d.%m %H:%M:%S')" > "$LOCK"
  LOCK_TAKEN=1
}

start_job() {                 # start_job <command...>: in the background, a session and process group of its own
  setsid "$@" &
  JOB=$!
  JOBS+=("$JOB")
  echo "pgid $JOB $*" | cut -c1-200 >> "$LOCK"
}

forget_job() {
  local g keep=()
  for g in "${JOBS[@]}"; do [ "$g" != "$1" ] && keep+=("$g"); done
  JOBS=("${keep[@]}")
}

run_job() {                   # run_job <command...>: a job, waited for; returns its exit code (a signal interrupts)
  start_job "$@"
  local pid=$JOB rc
  wait "$pid"
  rc=$?
  group_alive "$pid" && kill_groups "$pid"          # what the leader left behind in its group
  forget_job "$pid"
  return $rc
}

kill_groups() {               # kill_groups <pgid...>: SIGTERM to every group, SIGKILL after KILL_WAIT_S, reaped
  local g i alive
  [ $# -eq 0 ] && return 0
  for g in "$@"; do kill -TERM -- "-$g" 2>/dev/null; done
  for ((i = 0; i < KILL_WAIT_S * 2; i++)); do
    alive=0
    for g in "$@"; do group_alive "$g" && alive=1; done
    [ $alive = 0 ] && break
    sleep 0.5
  done
  for g in "$@"; do
    if group_alive "$g"; then
      note "!!! группа $g жива после SIGTERM: SIGKILL"
      kill -KILL -- "-$g" 2>/dev/null
    fi
  done
  for g in "$@"; do wait "$g" 2>/dev/null; done
  return 0
}

stop_services() {
  SERVICES_STOPPED=1          # from here on the services are started again at the end, whatever happens
  $SYSTEMCTL stop rebooter.service && note "rebooter.service остановлена"
  $SYSTEMCTL stop llama-server.service rerank-server.service && note "llama-server.service и rerank-server.service остановлены"
  sleep 5
  note "видеокарта: $($NVSMI --query-gpu=memory.used,memory.total --format=csv,noheader)"
}

start_services() {
  $SYSTEMCTL start llama-server.service rerank-server.service rebooter.service
  note "службы запущены снова: $($SYSTEMCTL is-active llama-server.service rerank-server.service rebooter.service | tr '\n' ' ')"
}

cleanup() {                   # EXIT trap: every job group gone, the services started again, the lock released
  local rc=$? g left=0
  trap '' INT TERM HUP PIPE
  if [ ${#JOBS[@]} -gt 0 ]; then
    note "!!! завершаются задания фазы: группы ${JOBS[*]}"
    kill_groups "${JOBS[@]}"
  fi
  if [ "$SERVICES_STOPPED" = 1 ]; then start_services; fi
  if [ "$LOCK_TAKEN" = 1 ]; then
    for g in $(awk '$1 == "pgid" {print $2}' "$LOCK" 2>/dev/null); do group_alive "$g" && left=1; done
    if [ $left = 0 ]; then rm -f "$LOCK"; else note "!!! в записанных группах остались процессы: замок $LOCK оставлен"; fi
  fi
  note "=== d2p_wave2 $PHASE: код $rc"
  exit $rc
}

on_signal() {
  note "!!! сигнал $1"
  exit $((128 + $2))
}

take_lock
trap cleanup EXIT
trap 'on_signal INT 2' INT
trap 'on_signal TERM 15' TERM
trap 'on_signal HUP 1' HUP

# ------------------------------------------------------------------------------------------------- phases
case "$PHASE" in
train)
  $GIT rev-parse -q --verify refs/tags/d2posthoc2 >/dev/null && $GIT diff --quiet d2posthoc2 HEAD -- src scripts configs \
    && [ -z "$($GIT status --porcelain -- src scripts configs)" ] \
    || { echo "Код (src, scripts, configs) не равен метке d2posthoc2 или метки нет: обучение не запускается."; exit 1; }
  exec > >(exec 9>&-; trap '' HUP; exec tee -a -i --output-error=warn "$LOG") 2>&1   # outlives Ctrl-C and a hang-up
  note "=== d2p_wave2 train: HEAD $($GIT rev-parse --short HEAD) ($($GIT describe --tags --always --dirty)); ${REASON:+повтор: $REASON}"
  stop_services
  FREE=$($NVSMI --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  [ "${FREE:-0}" -ge 22000 ] || { note "!!! видеопамять занята (свободно ${FREE:-?} МиБ): обучение не начато"; exit 1; }
  note "=== обучение и копии наборов (scripts/d2p_train.py $*)"
  run_job "$PY" -I scripts/d2p_train.py "$@" \
    || { note "!!! очередь обучения закончилась с ошибкой (журнал runs/article_d2/posthoc/logs/train.log)"; exit 1; }
  note "=== пороги (scripts/d2p_freeze.py thresholds)"
  run_job "$PY" -I scripts/d2p_freeze.py thresholds || { note "!!! пороги: ошибка"; exit 1; }
  note "=== манифест заморозки (scripts/d2p_freeze.py manifest)"
  run_job "$PY" -I scripts/d2p_freeze.py manifest || { note "!!! манифест заморозки: ошибка"; exit 1; }
  note "=== СТОП: закоммитить results/article_d2/posthoc/freeze/manifest.json и results/article_d2/posthoc/thresholds.json, затем bash scripts/d2p_wave2.sh apply"
  ;;
apply)
  MAN=results/article_d2/posthoc/freeze/manifest.json
  THR=results/article_d2/posthoc/thresholds.json
  [ -f $MAN ] || { echo "Нет манифеста $MAN: сначала фаза train."; exit 1; }
  $GIT ls-files --error-unmatch $MAN $THR >/dev/null 2>&1 || { echo "Манифест или пороги не закоммичены: применение только после коммита заморозки."; exit 1; }
  $GIT diff --quiet HEAD -- $MAN $THR src scripts configs || { echo "Изменения после коммита заморозки: применение не выполняется."; exit 1; }
  [ -n "$($GIT ls-files --others --exclude-standard -- src scripts configs)" ] && { echo "Неотслеживаемые файлы в коде: применение не выполняется."; exit 1; }
  $GIT rev-parse -q --verify refs/tags/d2posthoc2 >/dev/null && $GIT diff --quiet d2posthoc2 HEAD -- src scripts configs \
    || { echo "Код (src, scripts, configs) отличается от метки d2posthoc2 или метки нет: применение не выполняется."; exit 1; }
  if [ -d results/article_d2/posthoc/predictions ] && [ -z "${REASON:-}" ]; then
    echo "Применение уже начиналось (results/article_d2/posthoc/predictions): повтор только с REASON=<причина технического сбоя>."; exit 1
  fi
  # checks before the log of the application (a failure here starts nothing and touches no service)
  run_job env DTCG_SERVICE=1 "$PY" -I scripts/d2p_apply.py --variant S --check-only || exit 1
  run_job "$PY" -I scripts/d2p_apply.py --variant noS --check-only || exit 1
  exec > >(exec 9>&-; trap '' HUP; exec tee -a -i --output-error=warn "$APPLY_LOG" "$LOG") 2>&1
  echo "=== d2p_wave2 apply $(date '+%d.%m %H:%M:%S'), HEAD $($GIT rev-parse --short HEAD), манифест sha256 $(sha256sum $MAN | cut -c1-16)${REASON:+; повтор: $REASON}"
  stop_services
  FREE=$($NVSMI --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  [ "${FREE:-0}" -ge 16000 ] || { note "!!! видеопамять занята (свободно ${FREE:-?} МиБ): применение не начато"; exit 1; }
  note "=== применение начато"
  start_job bash -c 'env DTCG_SERVICE=1 "$1" -I scripts/d2p_apply.py --variant S --kinds bases && "$1" -I scripts/d2p_apply.py --variant noS --kinds bases' \
    d2p_bases "$PY" > results/article_d2/posthoc/apply_bases.log 2>&1
  BASES=$JOB
  BASES_RC=""
  gpu_step() {                # gpu_step <command...>: waited for together with the bases' job; returns its exit code
    local g pid rc
    start_job "$@"
    g=$JOB
    while :; do                 # a trapped signal ends the wait and the script (its trap exits)
      if [ -z "$BASES_RC" ]; then wait -n -p pid "$g" "$BASES"; rc=$?; else wait "$g"; rc=$?; pid=$g; fi
      if [ "$pid" = "$BASES" ]; then
        BASES_RC=$rc
        forget_job "$BASES"
        if [ "$rc" -ne 0 ]; then
          note "!!! применение бустинга и автоэнкодера: ошибка $rc (results/article_d2/posthoc/apply_bases.log)"; exit 1
        fi
        note "применение бустинга и автоэнкодера закончено"
        continue
      fi
      [ "$pid" = "$g" ] || { note "!!! ожидание заданий прервано (код $rc)"; exit 1; }
      group_alive "$g" && kill_groups "$g"
      forget_job "$g"
      return "$rc"
    done
  }
  gpu_step env DTCG_SERVICE=1 "$PY" -I scripts/d2p_apply.py --variant S --kinds dtcatgard --device cuda \
    || { note "!!! применение DT-CATGARD с S: ошибка"; exit 1; }
  gpu_step "$PY" -I scripts/d2p_apply.py --variant noS --kinds dtcatgard --device cuda \
    || { note "!!! применение DT-CATGARD без S: ошибка"; exit 1; }
  if [ -z "$BASES_RC" ]; then
    wait "$BASES"
    BASES_RC=$?
    forget_job "$BASES"
    [ "$BASES_RC" -eq 0 ] || { note "!!! применение бустинга и автоэнкодера: ошибка $BASES_RC (results/article_d2/posthoc/apply_bases.log)"; exit 1; }
  fi
  cat results/article_d2/posthoc/apply_bases.log
  note "=== применение закончено; оценка"
  run_job "$PY" -I scripts/d2p_eval2.py || { note "!!! оценка: ошибка"; exit 1; }
  note "=== d2p_wave2 apply done"
  ;;
esac
exit 0
