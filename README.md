# DriveBridge LAB

An experimental Android application derived from [HeadSwap Desktop v0.6.13](https://github.com/SadykovIV/headswap_desk/tree/372698938112e7d95bab4fa597d833ecdc0d05e2). The Android package is `lab.drivebridge.desktop`. It can coexist with HeadSwap. Local debug signatures and the separate package identity mean activation and signature-protected components are independent.

**Bench use only.** The regular APK bundles the unchanged CarLinkPro SDK and the CarLifePro Android adapter. CarLife projection is disabled in that APK. Its required engine contains a credential with unresolved authorization. The separate JVM bench exercises both unchanged engines with synthetic peers. This project has no public release or vehicle qualification.

[Build and verification](docs/BUILD.md) · [Results and limitations](docs/VERIFICATION.md) · [Source comparison](verification/foundation.tsv) · [Licensing](notices/README.txt)

## Using a controlled receiver

1. Complete the original Android desktop setup and grant only the required access. Select the built-in Android Desktop if a separately installed, trusted companion is unavailable. No DriveDeck APK is included.
2. Open **DriveBridge LAB · Protocols & diagnostics** on the setup screen. Use an identified, authorized bench receiver. The USB route accepts the exact SDK accessory identities and rejects ambiguity. A detected accessory still needs Android permission and operator approval.
3. For a pre-authorized debug tunnel select the correct USB or wireless debug mode, SDK and local port. Both SDKs connect only to loopback. The host must already supply the correct outer stream or ICCOA USB mux. The app neither configures a remote ADB server nor infers the cable or radio behind a tunnel.
4. For native wireless use a known receiver IPv4 address or discover and select an ICCOA Bluetooth candidate. A separately authorized CarLife build requires the approved local LAN and peer IP. The phone advertises and waits for the six channels from that peer. Network association remains operator-controlled. An IP alone does not identify the projection protocol.
5. For CarLink bench use enter the assigned stable receiver ID, client ID and authorized PIN. The local Android Keystore identity and encrypted trust record are separate from OEM provisioning. PIN-free resume applies only to a previously trusted USB peer when the SDK authorizes it. Explicit approval is required for each new session. Never use vendor credentials in a test fixture.
6. Start or end the session on this screen. The log reports SDK state transitions, attempts, reasons, negotiated format, media admissions and drops. An accepted write does not prove display or speaker output.

## Integration boundaries

HeadSwap's setup, display backends, launcher, input peers, original MediaCodec pipeline and opt-in playback capture live under `android/app/src/main/java/com/headswap/desk`. The inherited `aa` directory still contains shared desktop media and UI utilities. The legacy AA and CarLife wire sessions, handshake, authentication, framing and transports are outside the LAB build. Existing connector and UI identifiers remain where required by the original desktop code.

* `lab/RoutePlan.kt` selects the SDK endpoint and consumer-side display preference. USB uses a single observed identity. Discovery requires user selection when identity is ambiguous. There is no blind handshake fallback after denial.
* `lab/LifePort.kt` and `lab/LinkPort.kt` translate the SDK callback contracts. `BridgeService` owns the active attempt, cancellation, source shutdown, display rebind and recovery. The SDK owns protocol retries, authentication and encryption.
* `lab/DesktopSink.kt` forwards the original Annex B access units with inline parameter sets, and accepts the negotiated stereo PCM or encodes AAC-LC/ADTS when selected. Screen capture follows HeadSwap's scoped virtual display and DeX backends. Touch follows the selected desktop peer and rejects coordinates outside the rendered area.
* `lab/Access.kt` is the host authorization boundary. To integrate a separately approved security provider, install an implementation through `AccessWindow.replace` inside the application process before the user starts a session. Denial must return null or false. No provider is installed for CarLife in the regular build.

Hardware, app-launch privileges, USB re-enumeration, native radio setup, OEM trust and long-running capture remain subject to the validation plan. Do not distribute this build.
