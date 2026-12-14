#!/usr/bin/env bash
# Use ONLY disposable clones. Neither SDK is embedded as source or committed to this repository.
set -euo pipefail
cd "$(dirname "$0")/.."
base=$PWD
dir=${1:?Choose a new private work directory for the SDK clones}
mode=${2:-build}
case "$mode" in build|bench|check) ;; *) exit 2;; esac
umask 077
if [[ $mode != check ]]; then mkdir "$dir"; fi
dir=$(realpath "$dir")
checkout() {
    local repo=$1 revision=$2
    if [[ $mode != check ]]; then
        git clone --no-checkout "https://github.com/hp8crn9vmd-code/$repo.git" "$dir/$repo"
        git -C "$dir/$repo" checkout --quiet --detach "$revision"
    fi
    (
        cd "$dir/$repo"
        test "$(git rev-parse HEAD)" = "$revision"
        git fsck --no-dangling
        test -z "$(git status --porcelain --untracked-files=no)"
        ./project check
        if [[ $mode != check ]]; then
            if [[ $repo == carlinkpro ]]; then
                ./sdk/build.sh
                if [[ $mode == bench ]]; then ./sdk/receiver.sh; ./sdk/test.sh; fi
            else
                # Use the approved build path without the credential-dependent legacy runner.
                source tools/targets.sh
                build_sdk
                if [[ $mode == bench ]]; then test_jars; ./sdk/test.sh; fi
            fi
        fi
        sha256sum -c tools/artifacts.sha256
    )
}
checkout carlifepro 3ef32464aedc9811c1dd8f7db168670c05ff7d87
checkout carlinkpro 2623aa55ba57ac60ac5e29a8b540ffaa4b95149c
if [[ $mode == bench ]]; then "$base/verification/bench.sh" "$dir"; fi
mkdir -p android/app/libs
for artifact in "$dir/carlinkpro/sdk/build/carlinkpro.aar" "$dir/carlifepro/sdk/build/carlifepro-adapter.aar" "$dir/carlifepro/sdk/build/carlifepro.jar"; do
    existing=android/app/libs/${artifact##*/}
    if [[ -f $existing ]]; then cmp "$artifact" "$existing"; else install -m 600 "$artifact" "$existing"; fi
done
