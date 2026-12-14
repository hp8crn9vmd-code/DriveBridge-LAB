#!/usr/bin/env bash
# Build a private, complete two-AAR candidate without altering either SDK.
set -euo pipefail
umask 077
if [[ $# -ne 4 || $1 != --independently-authorized ]]; then
    echo "Usage: bash verification/build-private-full.sh --independently-authorized /private/carlifepro.aar /private/carlinkpro.aar /private/new-output-dir" >&2
    exit 2
fi
# This is an operator declaration, not an OEM grant. The app's runtime provider
# and receiver approval checks remain mandatory and unchanged.
life=$(realpath -e "$2")
link=$(realpath -e "$3")
out=$(realpath -m "$4")
cd "$(dirname "$0")/.."
root=$(pwd -P)
case "$out/" in "$root/"*) echo "Use an output directory outside the checkout" >&2; exit 2;; esac
[[ ! -e "$out" ]] || { echo "Output directory must not exist" >&2; exit 2; }
: "${ANDROID_HOME:?Set ANDROID_HOME to the installed Android SDK}"
tools="$ANDROID_HOME/build-tools/36.0.0"
test -x "$tools/apksigner"
test -x "$tools/zipalign"
python3 verification/check-sdk-inputs.py --full --combined "$life" --carlink "$link"
python3 verification/test_sdk_inputs.py
mkdir -p android/app/libs
for name in carlifepro.aar carlinkpro.aar; do
    git check-ignore -q "android/app/libs/$name" || { echo "SDK directory must remain ignored" >&2; exit 1; }
    if [[ "$name" == carlifepro.aar ]]; then source="$life"; else source="$link"; fi
    target="android/app/libs/$name"
    if [[ -e "$target" ]]; then
        cmp -s "$source" "$target" || { echo "Existing SDK differs: $name" >&2; exit 1; }
    else
        install -m 600 "$source" "$target"
    fi
done
(cd android && bash ./gradlew --no-daemon --max-workers=3 -PauthorizedCarLifeEngine=yes :app:assembleDebug :app:testDebugUnitTest :app:lintDebug)
apk=android/app/build/outputs/apk/debug/app-debug.apk
"$tools/apksigner" verify --verbose "$apk"
"$tools/zipalign" -c -P 16 4 "$apk"
python3 -m zipfile -t "$apk"
mkdir -m 700 "$out"
install -m 600 "$apk" "$out/DriveBridge-LAB-full-debug.apk"
(cd "$out" && sha256sum DriveBridge-LAB-full-debug.apk > SHA256SUMS.txt)
printf '%s\n' "Private debug candidate only. Runtime provider approval and real receiver tests still required." > "$out/STATUS.txt"
echo "Private build output: $out/DriveBridge-LAB-full-debug.apk"
