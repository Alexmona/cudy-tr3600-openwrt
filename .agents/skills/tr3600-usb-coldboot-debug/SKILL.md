---
name: tr3600-usb-coldboot-debug
description: Evidence-driven diagnosis of the Cudy TR3600 MT7987 USB cold-boot failure with a ZTE F50 ECM tethering device. Use for kernel/PHY/xHCI boot sequencing, Linux 5.4 vs 6.12 comparison, trace collection, hypothesis testing, and minimal fixes. Do not use for unrelated USB or general OpenWrt tasks.
---

# TR3600 USB cold-boot debugging

## Mission

Find the first causal divergence that makes a ZTE F50 connected before power-on remain invisible to the TR3600 on the customized OpenWrt firmware, while physical unplug/replug can recover it. Produce a reproducible diagnosis and the smallest evidence-backed repair. Do not optimize for producing a patch quickly.

## Known system

Read `references/hardware-baseline.md` before proposing tests. Treat it as a historical evidence ledger, not proof that every observation is still current. Confirm the running firmware, kernel, board revision, port, cable topology, and test sequence for each new experiment.

## Non-negotiable investigation rules

1. Separate observation, inference, hypothesis, and conclusion. Label each explicitly.
2. Every hypothesis must state: mechanism, supporting evidence, contradicting evidence, discriminating test, expected outcomes, and falsification condition.
3. Locate the exact source path and kernel version before recommending code changes. Cite file paths, functions, commits, and relevant call sites.
4. Do not infer runtime execution from a patch being present in the source or firmware image.
5. Do not equate USB device enumeration, CDC-ECM binding, and creation of a network interface; they are separate milestones.
6. Do not call a failed Actions workflow a firmware compilation failure unless the compile step itself failed. Distinguish build, checkpoint, verifier, publication, and hardware-test outcomes.
7. Change one variable per experiment. Preserve firmware hashes, configuration, boot type, power topology, cable, port, and timings.
8. Never write arbitrary PHY/xHCI registers, alter EFUSE, force link states, or apply unreviewed kernel patches on hardware. Such actions require a documented rationale, recovery plan, and explicit user approval.
9. Prefer read-only diagnostics and existing tracepoints first. Instrumentation that changes timing must be identified as a possible Heisenbug source.
10. A passing compile or static image verifier does not establish a hardware fix. Require repeated cold-boot and reconnect trials.
11. Preserve negative results and rejected hypotheses. Do not repeat an experiment without explaining what new uncertainty it resolves.
12. Never silently flash firmware, alter bootloader/partition state, or dispatch a build that may publish/replace release assets.

## Failure boundary

Use the earliest known boundary as the starting point: in the reported failing cold boot, xHCI debug state showed the relevant port in RxDetect / Not-connected, and no F50 enumeration or CDC-ECM interface appeared. A conventional USB flash drive enumerated on the same TR3600 USB-A port. This narrows the failure but does not prove the F50, splitter, USB-C cable, PHY, VBUS, or controller is individually healthy in the failing topology.

The principal milestones to distinguish are:

1. Board power and regulator/VBUS availability.
2. USB2/USB3 PHY probe, init, power-on, calibration, and mode selection.
3. xHCI probe, clocks, resets, PHY association, and controller start.
4. Root-hub port power and port status changes.
5. Physical connect detection and link training (USB2 line state / USB3 RxDetect, Polling, U0).
6. Port reset and USB address assignment.
7. Descriptor/configuration enumeration.
8. CDC-ECM interface binding.
9. Network device registration and DHCP/routing.

Do not assume this sequence is strictly linear across the MediaTek implementation; verify actual call paths and asynchronous work.

## Required workflow

### Phase A — Freeze baseline

Record:
- Exact firmware image SHA-256 and build/run identifier.
- Kernel release, OpenWrt revision, DTS/DTB identity, kernel config.
- Board model/revision and USB port.
- F50 firmware/mode and VID:PID (known report: 19d2:1353; verify again).
- Cable/splitter/power topology, power source, and connection timing.
- Cold boot vs software reboot vs warm replug.
- Whether the F50 was independently powered and fully booted before data connection.
- Raw dmesg, lsusb, lsusb -t, sysfs, xHCI debugfs, PHY debugfs snapshots.
- Exact test start/end timestamps.

Use the same physical setup for paired good/bad tests. Do not compare different cable topologies as if only firmware changed.

### Phase B — Establish instrumentation capability

Before asking for a trace, inspect:
- `/proc/config.gz` or the exact kernel .config.
- `CONFIG_TRACING`, `CONFIG_TRACEPOINTS`, `CONFIG_FUNCTION_TRACER`, `CONFIG_DYNAMIC_FTRACE`, `CONFIG_FUNCTION_GRAPH_TRACER`, `CONFIG_KPROBES`, `CONFIG_DEBUG_FS`, `CONFIG_DYNAMIC_DEBUG`.
- `/sys/kernel/tracing` and `/sys/kernel/debug/tracing`.
- Available trace events and `available_filter_functions`.
- Whether the relevant driver functions are built-in, modules, inlined, or absent.

Never assume a trace feature exists merely because it is documented. If unavailable, select a lower-impact alternative or propose a diagnostic-only kernel build; do not claim the current image supports it.

### Phase C — Capture comparable timelines

Start with low-overhead static evidence:
- timestamped dmesg from earliest boot messages;
- regulator, clock, reset, PHY and xHCI sysfs/debugfs state;
- USB root-hub and port status;
- device-tree live values where readable;
- dynamic-debug availability and targeted driver messages.

Then use ftrace if supported:
- Prefer trace events for USB, IRQ, regulator, clock, and power domains where present.
- Use function-graph tracing only on verified available functions and narrow filters.
- Capture from boot as early as possible; post-boot activation cannot reconstruct probe-time ordering.
- Add trace markers for user-controlled events such as data-cable insertion.
- Save raw trace and exact tracer configuration, not just filtered excerpts.

Compare a failing cold boot with a successful warm replug and a known-good firmware boot. Align timelines around power-on and cable insertion. Identify the first missing or divergent event, not merely the last visible symptom.

### Phase D — Source audit

Compare the exact vendor Linux 5.4.281 source and customized Linux 6.12.94 source. Confirm the exact vendor source provenance before making claims about its implementation.

Audit in this order:
1. MT7987 DTS: PHY nodes, nvmem cells, clocks, resets, regulators, syscon fields, xHCI ports and PHY phandles.
2. MediaTek T-PHY driver: probe, init, power_on, power_off, exit, calibration, EFUSE handling, error propagation.
3. MediaTek xHCI glue: probe, clocks/resets, PHY init/power, host start, port power, runtime/system PM.
4. Generic xHCI core: root-hub registration, port status change, reset, warm reset, link-state handling.
5. Regulator/clock/reset provider drivers and board power sequencing.
6. Relevant commits between the vendor baseline and customized kernel, including backports and downstream patches.

For every difference, record whether it is:
- functional;
- timing/order-related;
- configuration/DTS-only;
- logging-only;
- unrelated.

Do not assume the older vendor kernel is correct solely because it works; isolate the exact behavioral difference experimentally.

### Phase E — Hypothesis ledger

Maintain a table with:
- ID and short name;
- mechanism;
- evidence for/against;
- confidence (low/medium/high, with reason);
- discriminating experiment;
- expected result under each outcome;
- status (open, supported, rejected, confirmed);
- source/trace references.

Prioritize tests by information gain, safety, reversibility, and cost. Do not rank hypotheses by intuition alone.

### Phase F — Repair and validation

A proposed patch must include:
- exact root cause and evidence chain;
- affected source file/function and version;
- why the change addresses the observed first divergence;
- why it does not mask a different fault;
- regression risks, especially USB2/USB3 and PCIe shared-PHY impacts;
- build and image provenance;
- rollback plan.

Validation matrix must include:
- F50 connected before cold boot;
- F50 independently powered before cold boot;
- F50 connected after router boot;
- software reboot with F50 remaining connected;
- USB2 data cable path;
- USB3/SuperSpeed path where supported;
- conventional USB storage control;
- at least 10 cold boots for preliminary reproducibility, then longer soak testing if successful.

Record every trial, including failures. A fix is not confirmed by one successful boot.

## Deliverables for each investigation cycle

1. Executive finding: what is known, unknown, and newly established.
2. Evidence table with file/log/commit references.
3. Updated hypothesis ledger.
4. One next experiment with exact commands, expected outputs, safety notes, and stop conditions.
5. Explicit statement of what was not tested.
6. If a code change is proposed, a minimal patch and focused regression plan.

## First task when invoked

Do not immediately write a patch. First:
1. Read the hardware baseline and prior evidence ledger.
2. Inspect the repository's current kernel source pins, DTS, T-PHY and xHCI patches, kernel config, and existing diagnostic scripts.
3. Determine what boot-time tracing is actually available in the current firmware.
4. Produce a source-and-instrumentation gap report.
5. Recommend one read-only diagnostic capture that can distinguish the leading hypotheses.
