#!/usr/bin/env bash
# Opening of the D2 series with unseen variants (docs/article_d2/protocol_unseen.md, section 7): once, after the commit of
# freeze 2. Applies the frozen models of bf28dd3 to d2u and d2s (with S in a process with DTCG_SERVICE=1, the others
# without), computes the bases with their frozen thresholds and evaluates U1, U2 and the descriptive measures. Refuses
# to run when the manifest of freeze 2 is not committed, when code, scripts or configurations differ from the commit, or
# when the series was opened already.
#   bash scripts/d2u_open.sh            (DEVICE=cpu to apply on the processor)
set -o pipefail
D2=$HOME/DT-CATGARD-d2
PY=$HOME/DT-CATGARD/.venv/bin/python
GIT="git --no-optional-locks"
cd $D2 || exit 1
MAN=results/article_d2/unseen/freeze/manifest.json
OUT=results/article_d2/unseen
[ -f $MAN ] || { echo "Нет манифеста $MAN: сначала заморозка 2."; exit 1; }
$GIT ls-files --error-unmatch $MAN >/dev/null 2>&1 || { echo "Манифест не закоммичен: вскрытие только после коммита заморозки 2."; exit 1; }
$GIT diff --quiet HEAD -- $MAN src scripts stand configs || { echo "Изменения после коммита заморозки 2: вскрытие не выполняется."; exit 1; }
[ -n "$($GIT ls-files --others --exclude-standard -- src scripts stand configs)" ] && { echo "Неотслеживаемые файлы в коде: вскрытие не выполняется."; exit 1; }
[ -e $OUT/summary.json ] && { echo "Серия уже вскрыта ($OUT/summary.json)."; exit 1; }
mkdir -p $OUT
{
  echo "=== d2u open $(date '+%d.%m %H:%M:%S'), HEAD $($GIT rev-parse --short HEAD), манифест sha256 $(sha256sum $MAN | cut -c1-16)"
  for ds in d2u d2s; do
    DTCG_SERVICE=1 $PY -I scripts/d2u_apply.py --variant S --dataset $ds --device ${DEVICE:-cuda} || exit 1
    $PY -I scripts/d2u_apply.py --variant noS --dataset $ds --device ${DEVICE:-cuda} || exit 1
  done
  $PY -I scripts/d2_bases.py --apply data/d2u_fig3_1 --out $OUT/predictions/d2u || exit 1
  $PY -I scripts/d2_bases.py --apply data/d2s_scaled_10x50 --out $OUT/predictions/d2s || exit 1
  $PY -I scripts/d2u_eval.py || exit 1
  echo "=== d2u open done $(date '+%d.%m %H:%M:%S')"
} 2>&1 | tee -a $OUT/open_log.txt
