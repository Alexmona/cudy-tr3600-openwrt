# Hypothesis ledger — TR3600 USB cold boot

Last reviewed: 2026-12-19  
Status: initial working ledger; no root cause confirmed.

## Rules

- Keep one row per independently testable mechanism.
- Record evidence references, not just narrative summaries.
- "Supported" means evidence favors the mechanism but does not establish causality.
- "Rejected" requires a discriminating result that contradicts the mechanism under the tested conditions.
- "Confirmed" requires reproducible runtime evidence and a source-level causal explanation.
- Do not delete rejected hypotheses; append the evidence and date.
- Do not use confidence as a substitute for evidence.

## Current ledger

| ID | Hypothesis / mechanism | Evidence for | Evidence against / limitations | Discriminating test | Expected outcomes | Status |
|---|---|---|---|---|---|---|
| H1 | VBUS delivery is absent, late or unstable during cold boot | xHCI logs report dummy regulators for vbus/vusb33; physical VBUS has not been measured | Dummy regulator is a Linux supply-description fact, not proof of absent voltage; USB flash drive works on the same port but not necessarily the same topology | Measure USB-A VBUS with a suitable meter/USB power analyzer throughout cold boot, without changing cable topology | Stable 5V through boot weakens H1; missing/dropping VBUS supports H1 and warrants board power-path audit | Open |
| H2 | USB2/USB3 PHY initialization, calibration or mode selection prevents link detection | MT7987 DTS includes PHY calibration/EFUSE properties; Linux 6.12 T-PHY behavior differs from reviewed vendor-era implementation; failing port remains RxDetect | No early PHY trace or validated register/calibration comparison; prior patch presence/build does not prove runtime effect | Capture early PHY init/power sequence and readable PHY calibration/debug state on controlled failing and successful boots | Divergent/missing PHY init or calibration correlated with failure supports H2; equivalent successful PHY sequence weakens it | Open |
| H3 | MTK xHCI probe, clock/reset sequencing, host enable or root-port setup differs | Failing capture has powered root hub/port but no device connect; prior distinct capture showed later xHCI recovery failure | Current cold-boot capture has no xHCI-dead report; controller appears initialized; port state alone does not identify cause | Compare early xHCI probe/host-enable and port-change timelines across failing and known-good boots | Missing/late clock/reset/host-enable or port-change handling supports H3; equivalent sequence weakens it | Open |
| H4 | F50 gadget startup/mode timing or host compatibility interaction prevents initial attach | Device is absent at cold boot but reported recoverable after replug; F50 has ECM/MTP modes | F50 was independently powered in one test and delayed data connection still failed; test topology details need confirmation | Repeat controlled timing matrix with same cable/topology: F50 powered before router, connected before boot, and data connected after router boot | Failure only in a specific startup ordering supports timing interaction; failure in all cases weakens simple startup timing | Open |
| H5 | Cable, splitter, connector or signal-integrity path prevents reliable attach | PC test showed F50/splitter can connect to another host; TR3600 test still failed with splitter and USB2 cable in a reported trial | PC test does not prove identical electrical path; same-port USB storage test does not validate F50 topology | Controlled A/B using the exact same cable path and a known-good host/device, changing only one topology variable | Failure follows a cable/splitter path across hosts/devices supports H5; stable operation across controls weakens H5 | Open |
| H6 | USB port power-switch/board GPIO or VBUS sequencing differs from vendor firmware | Vendor firmware reportedly detects F50 on cold boot; customized firmware logs dummy vbus/vusb33 regulators | Physical board power implementation and vendor DTS/bootloader sequence not yet established | Audit board schematic/GPL DTS/regulator GPIO and measure VBUS against boot timeline on both firmwares | Different GPIO/power sequence with matching voltage transition supports H6; identical behavior weakens H6 | Open |

## Evidence references

- Historical failing cold-boot capture: see `hardware-baseline.md`; archive from 2026-12-19 conversation was named `tr3600-usb-state-20260811-063304.tar.gz`. Timestamp needs reconciliation.
- Earlier capture with successful enumeration followed by disconnect/xHCI failure: see `hardware-baseline.md`; do not conflate it with the clean cold-boot failure.
- Initial source/instrumentation audit: `source-audit.md`.
- Controlled test procedure: `experiment-protocol.md`.

## Update log

### 2026-12-19 — Initial ledger

Created from the existing evidence. All six mechanisms remain open. No hypothesis is supported or confirmed by the current cold-boot archive alone.
