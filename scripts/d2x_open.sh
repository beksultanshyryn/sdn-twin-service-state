#!/usr/bin/env bash
# Opening of experiment [О] 1 of article D2 (docs/article_d2/protocol_o1.md of the main repository, section 8): once,
# after the freeze commit; the pattern of scripts/d2r_open.sh. Refuses to run when the freeze manifest or a frozen input
# (thresholds, parameter study, power check) is not committed, when code, scripts, configurations or those inputs differ
# from the commit, when the code has untracked files, or when the series was opened already (summary.json, the
# predictions directory or the start mark in open_log.txt). The checks of the application and of the evaluation run
# before the log: a failure there does not use up the single attempt; with --check-only the script stops after them.
# The GPU services stay stopped for the whole work of the series (section 5; stopping them again is a no-op); the free
# memory of the GPU is checked; the models are applied (scripts/d2x_apply.py, with S then without S), then the
# evaluation of W1-W7 and D1-D9 (scripts/d2x_eval.py); the services are started again at the very end, in any case
# (trap), the times written to the log.
#   bash scripts/d2x_open.sh [--check-only]
set -o pipefail
D2=$HOME/DT-CATGARD-d2
PY=$HOME/DT-CATGARD/.venv/bin/python
GIT="git --no-optional-locks"
cd $D2 || exit 1
unset DTCG_SERVICE DTCG_DROP_FEATURES D2X_ROOT     # each step sets what it needs; the inputs are those of this tree
OUT=results/article_d2/o1
MAN=$OUT/freeze/manifest.json
FROZEN="$MAN $OUT/rule_thresholds.json $OUT/model_thresholds.json $OUT/w6_a.json $OUT/w6_b.json $OUT/power_check.json"
CHECK_ONLY=0
[ "$1" = "--check-only" ] && CHECK_ONLY=1
[ -f $MAN ] || { echo "Нет манифеста $MAN: сначала заморозка."; exit 1; }
for f in $FROZEN; do
  $GIT ls-files --error-unmatch $f >/dev/null 2>&1 || { echo "Не закоммичен $f: вскрытие только после коммита заморозки."; exit 1; }
done
$GIT diff --quiet HEAD -- $FROZEN src scripts stand configs || { echo "Изменения после коммита заморозки: вскрытие не выполняется."; exit 1; }
[ -n "$($GIT ls-files --others --exclude-standard -- src scripts stand configs)" ] && { echo "Неотслеживаемые файлы в коде: вскрытие не выполняется."; exit 1; }
[ -e $OUT/summary.json ] && { echo "Серия уже вскрыта ($OUT/summary.json)."; exit 1; }
{ [ -e $OUT/predictions ] || grep -q "^=== применение начато" $OUT/open_log.txt 2>/dev/null; } && { echo "Уже была попытка вскрытия ($OUT/predictions или отметка в open_log.txt): повтор только по решению автора, как отклонение."; exit 1; }
# checks before the opening log: a failure here does not use up the single attempt
DTCG_SERVICE=1 $PY -I scripts/d2x_apply.py --variant S --target fresh --check-only || { echo "Проверка перед вскрытием не пройдена (модели с S)."; exit 1; }
$PY -I scripts/d2x_apply.py --variant noS --target fresh --check-only || { echo "Проверка перед вскрытием не пройдена (модели без S)."; exit 1; }
$PY -I scripts/d2x_eval.py --check-only || { echo "Проверка перед вскрытием не пройдена (оценка)."; exit 1; }
if [ $CHECK_ONLY -eq 1 ]; then echo "Проверки пройдены (--check-only): вскрытие не начато."; exit 0; fi
mkdir -p $OUT
restore() {
  sudo systemctl start llama-server.service rerank-server.service rebooter.service
  echo "=== $(date '+%d.%m %H:%M:%S') службы видеокарты запущены снова: $(systemctl is-active llama-server.service rerank-server.service rebooter.service | tr '\n' ' ')"
}
{
  echo "=== d2x open $(date '+%d.%m %H:%M:%S'), HEAD $($GIT rev-parse --short HEAD), манифест sha256 $(sha256sum $MAN | cut -c1-16)"
  sudo systemctl stop rebooter.service && echo "=== $(date '+%d.%m %H:%M:%S') rebooter.service остановлена"
  sudo systemctl stop llama-server.service rerank-server.service && echo "=== $(date '+%d.%m %H:%M:%S') llama-server и rerank-server остановлены"
  trap restore EXIT
  sleep 5
  echo "=== видеокарта: $(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader)"
  FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  [ "${FREE:-0}" -ge 16000 ] || { echo "=== видеопамять занята (свободно ${FREE:-?} МиБ): применение не начато"; exit 1; }
  echo "=== применение начато $(date '+%d.%m %H:%M:%S')"
  DTCG_SERVICE=1 $PY -I scripts/d2x_apply.py --variant S --target fresh --device cuda || exit 1
  $PY -I scripts/d2x_apply.py --variant noS --target fresh --device cuda || exit 1
  $PY -I scripts/d2x_eval.py || exit 1
  echo "=== d2x open done $(date '+%d.%m %H:%M:%S')"
} 2>&1 | tee -a $OUT/open_log.txt
