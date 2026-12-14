# Binary delivery preflight — 2026-12-14

Scope: read-only archive validation of locally supplied CarLifePro binaries and synthetic regression tests. No SDK source changes, credential approval, application build or hardware test.

| Input | Bytes | Result |
| --- | ---: | --- |
| carlifepro-adapter.aar | 73651 | Pinned SHA-256 and ZIP CRC passed |
| carlifepro.jar | 276716 | Pinned SHA-256 and ZIP CRC passed |
| carlifepro.aar | 335748 | Pinned SHA-256 and ZIP CRC passed; inventory only |
| carlinkpro.aar | — | Not supplied locally; expected SHA-256 confirmed in pinned CarLinkPro manifest |

The real preflight returned exit code 1 because the required CarLinkPro binary was absent. The three supplied files passed individually. The synthetic regression suite passed 8/8 locally in 0.018 s. The test file committed to GitHub has the same Git blob SHA as the locally executed file: f5e41207d6256f37ba306e7ebd293d19b836a7d9.

Run the tests independently:

```sh
python3 verification/test_sdk_inputs.py
```

The separate CI workflow uses synthetic ZIPs and does not access private binaries. The standard APK authorization and packaging boundary remains unchanged. Full Gradle verification, CI execution result and device qualification are not established by this record.
