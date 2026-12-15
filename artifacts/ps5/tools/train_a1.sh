set -euC -o pipefail
source artifacts/ps5/tools/env.sh
out="$L/a1"
case "$1" in
    probe) limit=600s ;;
    train) limit=10800s ;;
    *) exit 2 ;;
esac
timeout 60s sha256sum --check --quiet "$A/a1/"{registration,shipped,training_tools}.sha256
test ! -e checkpoints/char_variety_ps5
printf 'source artifacts/ps5/tools/env.sh\ntimeout %s python3 -u %s/train_a1.py %s\n' "$limit" "$T" "$1" > "$out/$1.command"
date -u +%FT%TZ > "$out/$1.begin"
code=0
timeout "$limit" python3 -u "$T/train_a1.py" "$1" > "$out/$1.log" 2>&1 || code=$?
date -u +%FT%TZ > "$out/$1.end"
printf 'rc=%s\n' "$code" > "$out/$1.exit"
cat "$out/$1.command" "$out/$1.begin"
tail -n 8 "$out/$1.log"
cat "$out/$1.end" "$out/$1.exit"
exit "$code"
