# Early-boot tracing design and acceptance protocol

## Purpose

Capture the first USB2/USB3 PHY and MediaTek xHCI initialization events during a TR3600 cold boot. The objective is to compare a failing customized-firmware boot with a successful vendor-firmware boot and post-boot replug recovery without confusing these timelines.

This document is a design and acceptance protocol. It is not permission to flash firmware, change bootloader state, or write hardware registers.

## 1. Separate the three tracing layers

### 1.1 Kernel build capability

The final Linux kernel configuration must be extracted from the exact build tree or matching candidate. An OpenWrt top-level `.config`, config fragment, or requested overlay is not sufficient.

At minimum, inspect:

- `CONFIG_DEBUG_FS`
- `CONFIG_KALLSYMS`
- `CONFIG_TRACING`
- `CONFIG_TRACEPOINTS`
- `CONFIG_FTRACE`
- `CONFIG_FUNCTION_TRACER`
- `CONFIG_FUNCTION_GRAPH_TRACER`
- `CONFIG_DYNAMIC_FTRACE`
- `CONFIG_DYNAMIC_DEBUG`

Record related options and dependencies as well. Do not require unrelated instrumentation (for example Kprobes) unless a specific experiment needs it.

### 1.2 Runtime interface capability

After boot, check whether tracefs is mounted and inspect:

- `available_tracers`
- `available_filter_functions`
- `available_events`
- `trace_clock`
- `buffer_size_kb`
- `current_tracer`
- `tracing_on`
- `trace` and trace statistics/overrun counters where available

If tracefs is supported but unmounted, it may be mounted for a diagnostic session. Mounting tracefs changes diagnostic visibility; it does not itself prove that early-boot events were captured.

Verify exact candidate functions against the running kernel. Names may be absent due to configuration, compiler optimization, inlining, LTO, or source differences. Do not treat a function name in source as proof that it appears in `available_filter_functions`.

### 1.3 Early-boot activation and persistence

Post-boot enabling of ftrace cannot reconstruct earlier PHY or xHCI probe calls. The capture mechanism must be active before the target initialization.

Investigate bootconfig/kernel-command-line boot-time tracing support first, using the documentation matching the exact kernel version. Check the actual boot chain, bootloader environment, image layout and whether bootconfig is supported before selecting an implementation.

Do not assume that a userspace init script is early enough: it normally starts after built-in drivers have probed. If bootconfig is unavailable or cannot be safely integrated, consider a diagnostic initramfs or a minimal, reviewed kernel/initramfs mechanism. Do not modify bootloader or partition state without an explicit approved recovery plan.

Design trace persistence so the buffer remains available after the relevant initialization and can be exported read-only after boot. Verify whether the platform uses persistent trace storage, bootconfig trace options, or another supported mechanism. Do not assume trace contents survive reboot.

## 2. Candidate observation points

Inspect actual available functions/events before selecting filters. Candidate source-level areas include:

- MediaTek T-PHY probe, init, power-on and calibration.
- Generic PHY consumer calls.
- MediaTek xHCI probe, host enable and HCD registration.
- Generic xHCI controller start and root-hub handling.
- USB hub port-status changes, connect-change handling, port reset and enumeration.
- Regulator, clock and reset framework operations, where corresponding tracepoints exist.

Do not assume all candidates are traceable. Record the selected and unavailable candidates with reasons.

Prefer tracepoints for stable semantic events where available. Use function-graph tracing narrowly for call ordering and duration. Broad function tracing can generate excessive volume and perturb timing.

## 3. Buffer and clock design

Before the experiment, specify:

- Trace clock and its monotonicity/resolution.
- Per-CPU or global buffer behavior supported by the kernel.
- Buffer size and expected event volume.
- Whether overwrite mode is enabled.
- How overruns/dropped events are detected.
- How the trace is stopped and exported.
- How wall-clock PC time is aligned to kernel trace time.

Use a monotonic trace clock for ordering when supported. Do not merge router wall-clock and PC wall-clock timestamps without a documented alignment method.

Set buffer size based on a pilot and measured event volume. Do not blindly select a very large buffer on a memory-constrained router.

## 4. Trace quality acceptance

A trace is usable for causal comparison only if all applicable checks pass:

1. Capture activation is demonstrated to precede the target probe/init sequence.
2. Required tracepoints/functions are confirmed available and selected.
3. The raw trace and full tracing configuration are preserved.
4. Trace clock and units are recorded.
5. No unexplained buffer overrun or dropped-event condition invalidates the relevant interval.
6. The trace contains enough context to distinguish entry, exit, return/error, and relevant event order where available.
7. The exact image hash, kernel version, build profile, source commit and collector version are recorded.
8. The trace did not cause material instability; if timing perturbation is plausible, an uninstrumented control is recorded.
9. Absence of an event is interpreted only if capture was active and the event was observable during that interval.

A trace that fails these checks may still be retained as exploratory evidence, but must not be used to claim a causal divergence.

## 5. Controlled comparison matrix

Keep hardware, USB port, cable/splitter wiring and power sequence fixed wherever possible. Record any unavoidable differences.

| Trial | Firmware | Connection timing | Purpose |
|---|---|---|---|
| A | Customized diagnostic | F50 connected before cold boot | Capture failure |
| B | Customized diagnostic | F50 data connected after boot | Capture recovery |
| C | Vendor firmware | F50 connected before cold boot | Successful reference, if reproducible |
| D | Customized diagnostic | F50 connected before cold boot, tracing disabled | Detect instrumentation-induced timing changes |

Do not combine traces from different trials into one timeline without explicit phase labels and clock alignment.

## 6. Source-to-runtime correlation record

For each important event, record:

| Field | Required content |
|---|---|
| Kernel/source | Exact kernel version and source commit |
| File/function | Exact source path and function |
| Expected operation | Probe, init, power-on, clock/reset, HCD, port or enumeration |
| Runtime evidence | Trace event/function entry and exit |
| Return/error | Return value or associated error, if observable |
| State evidence | Relevant regulator/clock/PHY/xHCI/port state |
| Trial | A/B/C/D and archive reference |
| Interpretation | Observed, inferred, hypothesis or confirmed |

A function call occurring is not proof that the operation succeeded. Correlate return values and subsequent state where possible.

## 7. Safe collection and stop conditions

- Prefer read-only state collection.
- Do not write arbitrary PHY/xHCI registers, change EFUSE, force link state, or reset/power-cycle hardware outside the controlled experiment.
- Stop if xHCI becomes unresponsive, the router reboots, repeated reset loops occur, the F50/cable heats abnormally, or tracing materially destabilizes the system.
- Preserve the raw trace before further intervention.
- Do not silently flash or alter bootloader/partition state.

## 8. Required deliverables

Each early-boot tracing cycle must preserve:

1. Final Linux `.config`.
2. Machine-readable tracing capability report.
3. Exact bootconfig/command-line/initramfs tracing configuration used.
4. Raw trace and trace statistics.
5. Available and selected function/event lists.
6. Image hash, source commit, kernel version, build profile, USB A/B variant and Actions run ID.
7. Trial record and timestamp provenance.
8. Trace-quality assessment and explicit limitations.
9. Updated hypothesis ledger with evidence references.
