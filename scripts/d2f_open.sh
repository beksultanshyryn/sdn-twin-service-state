#!/usr/bin/env bash
# Opening of the D2 series with flash crowds in training (docs/article_d2/protocol_flash.md, section 5): once, after the
# freeze commit. The GPU is kept free (author's rule of 07.11: rebooter.service, then llama-server.service and
# rerank-server.service are stopped -- since 07.11 15:12 they stay stopped for the whole work of the series); the models
# are applied, then the bases and the evaluation of F1, F2 and the descriptive measures; the services are started again
# at the very end, in any case (trap), the times written to the log. Refuses to run when the manifest is not
# committed, when code, scripts or configurations differ from the commit, or when the series was opened already.
#   bash scripts/d2f_open.sh
set -o pipefail
D2=$HOME/DT-CATGARD-d2
PY=$HOME/DT-CATGARD/.venv/bin/python
GIT="git --no-optional-locks"
cd $D2 || exit 1
MAN=results/article_d2/flash/freeze/manifest.json
OUT=results/article_d2/flash
[ -f $MAN ] || { echo "Нет манифеста $MAN: сначала заморозка."; exit 1; }
$GIT ls-files --error-unmatch $MAN >/dev/null 2>&1 || { echo "Манифест не закоммичен: вскрытие только после коммита заморозки."; exit 1; }
$GIT diff --quiet HEAD -- $MAN src scripts stand configs results/article_d2/bases_thresholds.json || { echo "Изменения после коммита заморозки: вскрытие не выполняется."; exit 1; }
[ -n "$($GIT ls-files --others --exclude-standard -- src scripts stand configs)" ] && { echo "Неотслеживаемые файлы в коде: вскрытие не выполняется."; exit 1; }
[ -e $OUT/summary.json ] && { echo "Серия уже вскрыта ($OUT/summary.json)."; exit 1; }
mkdir -p $OUT
restore() {
  sudo systemctl start llama-server.service rerank-server.service rebooter.service
  echo "=== $(date '+%d.%m %H:%M:%S') службы видеокарты запущены снова: $(systemctl is-active llama-server.service rerank-server.service rebooter.service | tr '\n' ' ')"
}
{
  echo "=== d2f open $(date '+%d.%m %H:%M:%S'), HEAD $($GIT rev-parse --short HEAD), манифест sha256 $(sha256sum $MAN | cut -c1-16)"
  sudo systemctl stop rebooter.service && echo "=== $(date '+%d.%m %H:%M:%S') rebooter.service остановлена"
  sudo systemctl stop llama-server.service rerank-server.service && echo "=== $(date '+%d.%m %H:%M:%S') llama-server и rerank-server остановлены"
  trap restore EXIT
  sleep 5
  echo "=== видеокарта: $(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader)"
  DTCG_SERVICE=1 $PY -I scripts/d2f_apply.py --variant S --device cuda || exit 1
  $PY -I scripts/d2f_apply.py --variant noS --device cuda || exit 1
  $PY -I scripts/d2_bases.py --apply data/d2ffresh_fig3_1 --out $OUT/predictions || exit 1
  $PY -I scripts/d2f_eval.py || exit 1
  echo "=== d2f open done $(date '+%d.%m %H:%M:%S')"
} 2>&1 | tee -a $OUT/open_log.txt
