# Building the private lab variant

Use Linux with Git, Bash, Python 3, curl, unzip, GNU coreutils, FFmpeg with libx264, GCC and working local TCP/UDP sockets. The SDK scripts use JDK 21, Kotlin CLI 2.1.20 and the locked Android 35 revision 2 SDK. The Gradle application uses JDK 17, Gradle 9.8.0, AGP 9.4.1, Kotlin 2.4.20, platform API 37.0 and build tools 36.0.0. Use properly licensed Android SDK installations.

## Prepare pinned inputs

From the LAB root, use a new private directory outside the checkout. Do not point this script at an original repository.

```sh
export JAVA_HOME=/path/to/jdk-21
export PATH="$JAVA_HOME/bin:/path/to/kotlinc-2.1.20/bin:$PATH"
export LAB_INPUTS="$HOME/drivebridge-private-inputs"
./verification/prepare.sh "$LAB_INPUTS" bench
```

The script fetches two detached checkouts, checks original file guards, compiles SDKs, verifies the pinned artifact hashes and runs both SDK suites and the adapter bench. The `build` mode prepares inputs without the optional receiver integration run. The `check` mode checks populated inputs without rebuilding. The C receiver script uses the SDK's pinned, separate reference checkout. Keep the entire inputs directory and ignored `android/app/libs` private. Never put an engine JAR or combined AAR in a source archive, public CI artifact or release.

## Verify prebuilt SDK deliveries

For locally supplied binary files, use the read-only preflight (Python 3.11+):

```sh
python3 verification/check-sdk-inputs.py \\
  --carlink /private/carlinkpro.aar \\
  --adapter /private/carlifepro-adapter.aar \\
  --engine /private/carlifepro.jar
````

The optional `--combined /private/carlifepro.aar` verifies the complete package. The standard APK continues to use the split adapter and compile-only JAR. The existing independently authorized private variant now consumes the pinned complete AAR instead of adding both split files; do not include the split artifacts alongside the combined AAR. The preflight checks pinned SHA-256 values and ZIP CRCs, refuses missing or mismatched required inputs, and does not extract or modify SDKs. This is not a substitute for the source guards, SDK tests or authorization review. Keep all binaries out of the public repository.

For the complete two-AAR input set, validate only the original black-box packages:

```sh
python3 verification/check-sdk-inputs.py --full --carlink /private/carlinkpro.aar --combined /private/carlifepro.aar
```

The full-input mode rejects split artifacts and does not change the existing runtime or distribution approval requirements.

## Compile and verify

```sh
export JAVA_HOME=/path/to/jdk-17
export ANDROID_HOME=/path/to/android-sdk
export LAB_ROBO_DIR="$LAB_INPUTS/carlinkpro/.deps/robo"
(cd android && ./gradlew --max-workers=3 :app:clean :app:assembleDebug :app:assembleDebugAndroidTest :app:testDebugUnitTest :app:lintDebug)
python3 verification/report.py
python3 verification/apk.py android/app/build/outputs/apk/debug/app-debug.apk "$ANDROID_HOME/build-tools/36.0.0"
```

Set `LAB_ROBO_DIR` only if the Android test dependency cache has been prepared by the CarLink SDK suite. Otherwise allow Robolectric to obtain its API 35 runtime. Gradle creates a local debug signing key. No release signing key is needed or supplied. The verifier intentionally rejects the full CarLife engine in the standard APK.

After a Gradle build, use the SDK toolchain again for a consumer runtime pass.

```sh
LAB_GRADLE_CACHE="${GRADLE_USER_HOME:-$HOME/.gradle}" ./verification/bench.sh "$LAB_INPUTS"
python3 verification/foundation.py /path/to/read-only/headswap_desk --check
```

The first command loads the compiled app classes and its resolved Kotlin and coroutines versions before test classes. The second compares the selected v0.6.13 files with the recorded LAB hashes.

## Authorization boundary

The full CarLife engine is a compile-only and local test dependency by default. The default APK does not implement a dynamic code loader. A private, independently authorized security integrator must confirm the exact engine hash, permission to use its credential and the scope of the test. Only after that approval may an integrator opt in with the existing Gradle property `authorizedCarLifeEngine=yes` and install a provider that explicitly approves CarLife. The private variant requires the original `carlifepro.aar` and `carlinkpro.aar` in the ignored local SDK input directory. The complete AAR is verified by its pinned digest before Gradle accepts it. Changing the property alone grants no session approval. That variant has not been qualified or distributed. Never use this flag to substitute for distribution rights.

The Android app has no publishing task or inherited HeadSwap release signing key. The application Gradle build supports a separately supplied maintainer release signing configuration (see below). For release review verify the dependency and component licenses, credential authorization, GPL corresponding source, signatures, explicit owner approval, and device results separately.

## Maintainer release signing

The application accepts the following environment variables from a private build environment or protected CI secrets. Supply all four or leave all four unset:

- `DRIVEBRIDGE_RELEASE_KEYSTORE`: path to the maintainer's keystore outside the checkout.
- `DRIVEBRIDGE_RELEASE_STORE_PASSWORD`: keystore password.
- `DRIVEBRIDGE_RELEASE_KEY_ALIAS`: signing key alias.
- `DRIVEBRIDGE_RELEASE_KEY_PASSWORD`: signing key password.

With all four configured, the Android `release` build type uses the supplied signing identity. With none configured the existing debug build is unchanged and release outputs are unsigned. An incomplete configuration is rejected without printing secret values.

This signing configuration does not activate a protocol, change either SDK, authorize redistribution, or publish an APK. A dual-protocol release remains contingent on independently approved CarLife runtime and provider integration, receiver testing, signing verification, and distribution review. Do not use a debug certificate to represent an official release. No actual release key is included.
