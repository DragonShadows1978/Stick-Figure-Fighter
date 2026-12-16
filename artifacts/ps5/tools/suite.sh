set -uC
source artifacts/ps5/tools/env.sh
out="$1"
case "$out" in
    "$B"|"$F"|"$A"/iteration[0-9]*) ;;
    *) exit 2 ;;
esac
run_cases() {
    name="$1"
    shift
    timeout 300s python3 -m pytest -q -p no:cacheprovider "$@" --junitxml="$out/$name.xml" > "$out/$name.log" 2>&1
    code=$?
    echo "rc=$code" > "$out/$name.exit"
    tail -n 17 "$out/$name.log"
    echo "rc=$code"
    if (( code > 1 )); then exit "$code"; fi
    return "$code"
}
run_cases tests tests test_characters.py test_effects_comprehensive.py test_visual_effects.py
status=$?
for target in 'tests/test_ps1.py::test_interpoll_tap_acts_once_and_late_events_do_not_extend_a_press' 'tests/test_ps3.py::test_command_line_renderer[args2-procedural]'; do
    if grep -Fq "FAILED $target" "$out/tests.log"; then
        name="${target%%.py*}"
        run_cases "${name##*/}_alone1" "$target" || run_cases "${name##*/}_alone2" "$target"
    fi
done
exit "$status"
