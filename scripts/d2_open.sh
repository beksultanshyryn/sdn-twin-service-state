#!/usr/bin/env bash
# Opening of the fresh series of article D2 (docs/article_d2/protocol_series.md, section 7): once, after the freeze
# commit. Applies the frozen models (with S in a process with DTCG_SERVICE=1, the others without it), computes the
# bases and evaluates S1, S5 and the descriptive measures. Refuses to run when the manifest is not committed, when code,
# scripts or configurations differ from the commit, or when the series was opened already.
#   bash scripts/d2_open.sh            (DEVICE=cpu to apply on the processor)
set -o pipefail
D2=$HOME/DT-CATGARD-d2
PY=$HOME/DT-CATGARD/.venv/bin/python
GIT="git --no-optional-locks"
cd $D2 || exit 1
MAN=results/article_d2/freeze/manifest.json
OUT=results/article_d2/fresh
[ -f $MAN ] || { echo "Нет манифеста $MAN: сначала заморозка."; exit 1; }
$GIT ls-files --error-unmatch $MAN >/dev/null 2>&1 || { echo "Манифест не закоммичен: вскрытие только после коммита заморозки."; exit 1; }
$GIT diff --quiet HEAD -- $MAN src scripts stand configs || { echo "Изменения после коммита заморозки: вскрытие не выполняется."; exit 1; }
[ -n "$($GIT ls-files --others --exclude-standard -- src scripts stand configs)" ] && { echo "Неотслеживаемые файлы в коде: вскрытие не выполняется."; exit 1; }
[ -e $OUT/summary.json ] && { echo "Свежая серия уже вскрыта ($OUT/summary.json)."; exit 1; }
mkdir -p $OUT
{
  echo "=== d2 open $(date '+%d.%m %H:%M:%S'), HEAD $($GIT rev-parse --short HEAD), манифест sha256 $(sha256sum $MAN | cut -c1-16)"
  DTCG_SERVICE=1 $PY -I scripts/d2_apply.py --variant S --device ${DEVICE:-cuda} || exit 1
  $PY -I scripts/d2_apply.py --variant noS --device ${DEVICE:-cuda} || exit 1
  $PY -I scripts/d2_bases.py --apply data/d2fresh_fig3_1 --out $OUT/predictions || exit 1
  $PY -I scripts/d2_eval.py || exit 1
  echo "=== d2 open done $(date '+%d.%m %H:%M:%S')"
} 2>&1 | tee -a $OUT/open.log
