#!/usr/bin/env bash
# Opening of the D2 series with flash crowds at random places (docs/article_d2/protocol_random.md, section 5): once,
# after the freeze commit. The GPU is kept free (the GPU services stay stopped for the whole work of the series, as in the
# flash series after the author's question of 07.11; stopping them again is a no-op); the models are applied, then the
# bases, the rule on S and the evaluation of R1, R2, R3 and the descriptive measures; the services are started again
# at the very end, in any case (trap), the times written to the log. Refuses to run when the manifest is not
# committed, when code, scripts or configurations differ from the commit, or when the series was opened already.
#   bash scripts/d2r_open.sh
set -o pipefail
D2=$HOME/DT-CATGARD-d2
PY=$HOME/DT-CATGARD/.venv/bin/python
GIT="git --no-optional-locks"
cd $D2 || exit 1
unset DTCG_SERVICE DTCG_DROP_FEATURES     # each step sets what it needs
MAN=results/article_d2/random/freeze/manifest.json
OUT=results/article_d2/random
[ -f $MAN ] || { echo "Нет манифеста $MAN: сначала заморозка."; exit 1; }
$GIT ls-files --error-unmatch $MAN >/dev/null 2>&1 || { echo "Манифест не закоммичен: вскрытие только после коммита заморозки."; exit 1; }
$GIT diff --quiet HEAD -- $MAN src scripts stand configs results/article_d2/bases_thresholds.json results/article_d2/random/rule_thresholds.json || { echo "Изменения после коммита заморозки: вскрытие не выполняется."; exit 1; }
[ -n "$($GIT ls-files --others --exclude-standard -- src scripts stand configs)" ] && { echo "Неотслеживаемые файлы в коде: вскрытие не выполняется."; exit 1; }
[ -e $OUT/summary.json ] && { echo "Серия уже вскрыта ($OUT/summary.json)."; exit 1; }
{ [ -e $OUT/predictions ] || grep -q "^=== применение начато" $OUT/open_log.txt 2>/dev/null; } && { echo "Уже была попытка вскрытия ($OUT/predictions или отметка в open_log.txt): повтор только по решению автора, как отклонение."; exit 1; }
$GIT ls-files --error-unmatch results/article_d2/random/rule_thresholds.json >/dev/null 2>&1 || { echo "Пороги правила по S не закоммичены."; exit 1; }
# checks before the opening log: a failure here does not use up the single attempt
DTCG_SERVICE=1 $PY -I scripts/d2r_apply.py --variant S --check-only || { echo "Проверка перед вскрытием не пройдена (модели с S)."; exit 1; }
$PY -I scripts/d2r_apply.py --variant noS --check-only || { echo "Проверка перед вскрытием не пройдена (модели без S)."; exit 1; }
$PY -I scripts/d2r_eval.py --check-only || { echo "Проверка перед вскрытием не пройдена (оценка)."; exit 1; }
mkdir -p $OUT
restore() {
  sudo systemctl start llama-server.service rerank-server.service rebooter.service
  echo "=== $(date '+%d.%m %H:%M:%S') службы видеокарты запущены снова: $(systemctl is-active llama-server.service rerank-server.service rebooter.service | tr '\n' ' ')"
}
{
  echo "=== d2r open $(date '+%d.%m %H:%M:%S'), HEAD $($GIT rev-parse --short HEAD), манифест sha256 $(sha256sum $MAN | cut -c1-16)"
  sudo systemctl stop rebooter.service && echo "=== $(date '+%d.%m %H:%M:%S') rebooter.service остановлена"
  sudo systemctl stop llama-server.service rerank-server.service && echo "=== $(date '+%d.%m %H:%M:%S') llama-server и rerank-server остановлены"
  trap restore EXIT
  sleep 5
  echo "=== видеокарта: $(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader)"
  FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)
  [ "${FREE:-0}" -ge 16000 ] || { echo "=== видеопамять занята (свободно ${FREE:-?} МиБ): применение не начато"; exit 1; }
  echo "=== применение начато $(date '+%d.%m %H:%M:%S')"
  DTCG_SERVICE=1 $PY -I scripts/d2r_apply.py --variant S --device cuda || exit 1
  $PY -I scripts/d2r_apply.py --variant noS --device cuda || exit 1
  $PY -I scripts/d2_bases.py --apply data/d2rfresh_fig3_1 --out $OUT/predictions || exit 1
  $PY -I scripts/d2r_bases.py --apply data/d2rfresh_fig3_1 --out $OUT/predictions || exit 1
  $PY -I scripts/d2r_eval.py || exit 1
  echo "=== d2r open done $(date '+%d.%m %H:%M:%S')"
} 2>&1 | tee -a $OUT/open_log.txt
