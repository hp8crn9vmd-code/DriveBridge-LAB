# DriveBridge LAB verification record

Run date 2026-12-14 UTC. Private debug variant `0.6.13-lab.1`, code 56, application ID `lab.drivebridge.desktop`. **No vehicle qualification or public binary release.** The SDK bench, Robolectric runtime and inspection of the signed APK are separate tests. No Android device or full system emulator ran the APK.

## Inputs

| Component | Revision | Check |
| --- | --- | --- |
| HeadSwap Desktop v0.6.13 | `372698938112e7d95bab4fa597d833ecdc0d05e2` | 653 selected files compared, 563 identical, 49 adapted, 41 retired |
| CarLifePro main | `3ef32464aedc9811c1dd8f7db168670c05ff7d87` | 80 original files and one pre-existing correction passed the SDK guard. JAR, AAR and adapter AAR digests matched |
| CarLinkPro main | `2623aa55ba57ac60ac5e29a8b540ffaa4b95149c` | 107 files and modes passed the SDK guard. AAR digest matched |
| Reference C receiver | `ec7f19d8d7dbf8ac4de3810b8a56c3c362f5d4e8` | Compiled executable SHA-256 `d60406298f33484470d61301dc1492ec5de2dbf624e1f98599d7f1d581e35097` |

Both SDK branches were checked against GitHub during this run. Their repositories and protocol implementations remain unchanged. [File comparison](../verification/foundation.tsv) tracks the selected application foundation. The build pins three consumer inputs by SHA-256. The desktop and both SDKs are separate checkouts. The reference receiver and local test identities are not shipped.

## Results

| Check | Observed result |
| --- | --- |
| [Clean Gradle run](../verification/results/build.txt) | Debug APK, instrumentation APK, unit tests and lint succeeded offline in 1 min 59 s. 94 tasks executed, 35 up to date |
| [App tests](../verification/results/unit.csv) | 1,112 passed across 156 suites, zero failures, errors or skips. Includes Robolectric API 35 setup, diagnostics navigation, approval refusal, service shutdown and credential buffer disposal |
| [Lint](../verification/results/lint.csv) | 0 errors, 176 warnings. Three TrustAllX509TrustManager findings in Bouncy Castle and Kadb require review of reachability and peer verification. Private API, static reference, wakelock and accessibility warnings remain. The build also uses Gradle features deprecated for Gradle 10 |
| [CarLife SDK](../verification/results/carlife-sdk.txt) | 16 tests passed with simulated endpoints. The credential-dependent legacy runner was excluded |
| [CarLink SDK](../verification/results/carlink-sdk.txt) | 14 tests passed. Twelve local C receiver sessions reached PLAYING in 10–196 ms. These are local observations with no vehicle latency guarantee |
| [LAB receiver scenarios](../verification/results/receiver-bench.txt) | All eight passed with the CLI build and again using the Gradle application classes, Kotlin 2.4.20 and coroutines 1.11.0 |
| [APK inspection](../verification/results/apk.txt) | APK Signature Scheme v2, 16 KiB alignment check, ZIP CRC, launch activity, min API 33, target API 37 and 13,520 unique DEX definitions verified. Both adapters and CarLink engine present. Restricted CarLife engine and listed obsolete wire classes absent |

The APK scan accepted a standalone NUL-terminated PEM header in DEX with no key body. Filename, class and marker checks have limited scope. They do not establish comprehensive security or redistribution rights. Debug signing uses a local key, so the recorded hashes identify these outputs only.

## Receiver coverage

The [receiver harness](../verification/ReceiverBench.kt) submits generated H.264, stereo 48 kHz PCM and AAC-LC/ADTS through the LAB adapters and real SDK sessions. Tests use disposable identities, local sockets, simulated streams and approved synthetic peers.

* CarLife exercised USB streams, both debug relay modes and native LAN channels using the Python head unit. It checked synthetic authentication, the SHA-256 of the first decoded video frame, an audio message, mapped touch, zero callback errors and close. The full engine is limited to the isolated test classpath. The standard Android APK declines CarLife projection.
* ICCOA exercised USB mux pairing and two trusted resume sessions through debug relays with the C receiver. It checked RTSP PLAY, video PES and ADTS frames. The native IP SDK test peer checked rejected proof without retry, one reconnect after control loss, transport stream sync and touch. Packet checks do not establish successful decoding or audio quality.

No tunnel was opened on a user's device. USB accessory detection relies on a unique observed SDK identity. Wireless discovery needs user selection and a reachable network. Lab debug routes consume previously established, authorized loopback tunnels.

## Failed attempts and coverage changes

The first migrated test build referenced removed protocol classes. Obsolete suites and six instrumented probes were retired. [The inventory](../verification/retired-tests.txt) records 313 retired test annotations across full and mixed suites. These cases are excluded from the pass total. The first executable app run failed 8 of 1,107 tests. Typed audio initialization, the retained diagnostic fixtures and a check against the current stream guard corrected those failures. A later launch smoke test failed on a context without an attached display. The idle controller now uses an available activity display or safely declines the operation. The final clean build passed. Setup also required a complete JDK, matching Android platform metadata and an explicit Stream import in the standalone bench.

## Required before deployment

1. Confirm the exact CarLife runtime, credential authorization, security provider and rights for all components. Verify OEM pairing and refusal paths with an authorized receiver. No credential approval is implied by this record.
2. Install and launch on supported Android versions. Run the compiled instrumentation probes. Verify lifecycle, process death, permission revocation, Android Keystore, display creation, app launch and capture consent. This worker had no attached phone or KVM. Robolectric covers only the listed JVM behaviors.
3. Exercise AOA enumeration, detach and reconnect, physical USB and wireless debug tunnels, Bluetooth discovery, native network transitions and trusted recovery on controlled equipment.
4. Measure decoded display and audio output, A/V sync, touch coordinates, rotation, resize, throughput, memory, thermal behavior and sustained recovery. Validate on a stationary authorized vehicle only after bench sign-off.
5. Review dependency warnings, release signing, shrinking, license obligations and distribution rights before any public APK release.
