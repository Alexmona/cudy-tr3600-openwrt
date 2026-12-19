# Experiment protocol — TR3600 USB cold boot

## Purpose

Ensure that each test changes one variable, preserves the failure state, and produces comparable evidence.

## Before every test

Create a test ID, for example `CB-20261219-01`, and record:

- Synchronized PC wall-clock start/end time and timezone (primary reference); router wall-clock time and trust status; kernel/trace monotonic timestamps and clock source. Keep clock domains separate unless an alignment method is documented.
- Operator and physical location if relevant to power/cabling.
- Router model/revision and USB port.
- Firmware filename, SHA-256, Actions run ID, source commit, USB A/B variant, production/diagnostic build profile, and investigation-skill commit.
- Kernel release and final kernel config identity; tracing activation method, trace clock, filters/events, buffer size and overrun/drop status when tracing is used.
- F50 model/firmware, gadget mode, VID:PID.
- Cable and splitter make/model/ports, data and power wiring.
- Power source for router and F50.
- Whether both devices were fully unpowered before the trial.
- Exact connection and power-on sequence.
- Whether any replug, reset or power intervention occurred before capture.

Use `unknown` when a field is unavailable. Never infer it from a different trial.

## Test classes

### A — Failing cold boot

1. Power off TR3600 and F50.
2. Disconnect F50 USB data cable.
3. Wait 30–60 seconds; record any LEDs or residual power if relevant.
4. Connect the documented normal cable topology.
5. Apply power according to the chosen test design. State explicitly whether power is simultaneous or sequential.
6. Wait a fixed, recorded interval after router boot.
7. Do not replug/reset F50.
8. Run the read-only collector and preserve the archive.

### B — Post-boot attach / recovery

1. Boot router without changing the chosen baseline firmware.
2. Record initial root-hub/port state.
3. Mark wall-clock time.
4. Connect F50 data path once.
5. Capture dmesg, lsusb, lsusb -t, port/PHY state and interface binding.
6. Do not combine this log with the cold-boot failure state without clear phase boundaries.

### C — Software reboot

1. Start from a documented working or failing state.
2. Keep F50 power/data topology unchanged.
3. Record the reboot command and time.
4. Capture the post-reboot result without physical replug.

### D — Vendor/customized comparison

Use the same router, F50, USB port, cable/splitter and power sequence. Change firmware only. Record exact flashed image hashes and source/build provenance. Do not claim a firmware-only comparison if the physical setup changed.

## Timestamp and provenance checks

- Record synchronized PC wall-clock time as the primary reference, router-reported time separately, and kernel/trace clock separately. The router clock in the previously supplied archive is known to be incorrect.
- Record timezone and UTC offset.
- If timestamps are implausible or differ materially, flag them as untrusted.
- Do not reorder events across different clock domains without a documented alignment method.
- Compute SHA-256 on every downloaded archive and firmware image on the PC.
- Keep raw archives immutable; analyze copies.
- Record collector script version/commit and its SHA-256.

## One-variable rule

Before the test, state the single independent variable. All other conditions should remain fixed. If more than one condition changes, classify the run as exploratory rather than controlled.

## Stop conditions

Stop and preserve evidence if:
- xHCI reports controller unresponsive/dead;
- repeated port power cycling or reset loops occur;
- the router reboots unexpectedly;
- the F50 or cable becomes abnormally hot;
- VBUS is outside the device/USB specification or unstable;
- tracing causes material instability.

Do not attempt arbitrary register writes, EFUSE changes or forced link states.

## Required result record

| Field | Value |
|---|---|
| Test ID | |
| Test class | |
| Single changed variable | |
| Firmware image SHA-256 | |
| Source/build ID | |
| Hardware/cable topology | |
| Power sequence | |
| Router and host timestamps | |
| F50 detected? | |
| USB speed/link state | |
| CDC-ECM bound? | |
| Netdev created? | |
| xHCI/PHY errors | |
| Archive filename + SHA-256 | |
| Deviations / interventions | |
| Interpretation (observed/inferred/hypothesis) | |
