#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sdk=$(realpath "${1:?Pass parent directory of pinned SDK test checkouts}")
life=$sdk/carlifepro
link=$sdk/carlinkpro
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
(cd "$life" && sha256sum -c tools/artifacts.sha256)
(cd "$link" && sha256sum -c tools/artifacts.sha256 && sha256sum -c dependencies.sha256 --quiet)
test -x "$link/sdk/build/receiver"
unzip -q "$link/sdk/build/carlinkpro.aar" -d "$root/link"
unzip -q "$life/sdk/build/carlifepro-adapter.aar" -d "$root/life"
tests="$link/build/tests.jar"
jar="$root/link/classes.jar"
other="$root/life/classes.jar"
cp="$jar:$other:$tests:$life/sdk/build/carlifepro.jar"
for file in "$root/link/libs/"*.jar "$link"/.deps/{api35,json-*,kotlinx-coroutines-core*,protobuf-java*,junit-*,hamcrest-*}.jar; do cp="$cp:$file"; done
src=android/app/src/main/java/com/headswap/desk
kotlinc verification/ReceiverBench.kt "$src"/lab/{Projection,LifePort,LinkPort}.kt -cp "$cp" \
  -jvm-target 17 -Xfriend-paths="$jar,$other,$tests" -d "$root/bench.jar"
ffmpeg -v error -f lavfi -i testsrc2=size=1280x720:rate=30 -frames:v 1 -c:v libx264 -profile:v baseline -preset ultrafast -f h264 "$root/source.h264"
ffmpeg -v error -f lavfi -i sine=frequency=440:duration=0.2 -ac 2 -ar 48000 -f s16le "$root/tone.pcm"
ffmpeg -v error -f s16le -ar 48000 -ac 2 -i "$root/tone.pcm" -c:a aac -f adts "$root/tone.aac"
# For a consumer-runtime pass, load the Gradle-compiled application classes first.
if [[ -n ${LAB_GRADLE_CACHE:-} ]]; then
    app=android/app/build/intermediates/runtime_app_classes_jar/debug/bundleDebugClassesToRuntimeJar/classes.jar
    test -r "$app"
    runtime="$LAB_GRADLE_CACHE/caches/modules-2/files-2.1"
    std=("$runtime"/org.jetbrains.kotlin/kotlin-stdlib/2.4.20/*/kotlin-stdlib-2.4.20.jar)
    co=("$runtime"/org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.11.0/*/kotlinx-coroutines-core-jvm-1.11.0.jar)
    test -r "$std" && test -r "$co" || exit 1
    java -Dbench.root="$root" -Dbench.link="$link/sdk/build/receiver" \
       -Dbench.life="$life/CarLife-Phone-Lib/tools/headunit-emulator/carlife_hu.py" \
       -cp "$app:$std:$co:$root/bench.jar:$cp" bench.ReceiverBenchKt
    exit
fi
kotlin -J-Dbench.root="$root" -J-Dbench.link="$link/sdk/build/receiver" \
  -J-Dbench.life="$life/CarLife-Phone-Lib/tools/headunit-emulator/carlife_hu.py" -cp "$root/bench.jar:$cp" bench.ReceiverBenchKt
