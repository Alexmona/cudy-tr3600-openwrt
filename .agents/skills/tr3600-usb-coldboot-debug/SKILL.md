---
name: tr3600-usb-coldboot-debug
description: Evidence-driven diagnosis of the Cudy TR3600 MT7987 USB cold-boot failure with a ZTE F50 ECM tethering device. Use for kernel/PHY/xHCI boot sequencing, Linux 5.4 vs 6.12 comparison, trace collection, hypothesis testing, and minimal fixes. Do not use for unrelated USB or general OpenWrt tasks.
---

# TR3600 USB cold-boot debugging

## Mission

Find the first causal divergence that makes a ZTE F50 connected before power-on remain invisible to the TR3600 on customized OpenWrt, while replug can recover it. Produce a reproducible diagnosis and the smallest evidence-backed repair. Do not optimize for producing a patch quickly.

## Mandatory operating rule

This skill is an investigation protocol, not a suggestion list. Do not advance to a later gate while a required earlier gate is incomplete. If a gate cannot be completed, record the blocker and choose an action that resolves that blocker; do not silently skip it.

Read these files before each investigation cycle:
- `references/hardware-baseline.md`
- `references/hypothesis-ledger.md`
- `references/experiment-protocol.md`
- `references/trace-collection.md`
- `references/source-audit.md`

## Evidence vocabulary

Every material statement must be labelled as one of:
- **Observed:** directly present in a raw log, measurement, source file, or reproducible test.
- **Inferred:** interpretation supported by identified observations, but not directly measured.
- **Hypothesis:** a possible mechanism awaiting a discriminating test.
- **Confirmed:** a causal explanation supported by reproducible evidence and a source/runtime chain.

Do not upgrade a hypothesis to a conclusion because it is plausible. Record contradictory evidence and uncertainty. An absent log event is not proof that an event did not occur unless the capture method was capable of observing it.

## Mandatory gates

| Gate | Entry evidence | Exit condition |
|---|---|---|
| G0 Baseline frozen | Hardware, firmware, image/build identity, cable/power topology, timestamps | A reproducible test record with unresolved fields explicitly marked |
| G1 Failure reproduced | G0 record | Failing cold boot preserved before replug; recovery behavior separately recorded |
| G2 Instrumentation established | G1 capture | G2.1 current-kernel capability audited; G2.2 diagnostic kernel config verified from final Linux `.config`; G2.3 early-boot capture mechanism demonstrated to start before PHY/xHCI probe and preserve a usable trace |
| G3 Hypotheses discriminated | G2 evidence | At least one hypothesis supported/rejected by a test that separates it from alternatives |
| G4 Root cause supported | G3 evidence | First causal divergence plus source-level mechanism supported by runtime evidence |
| G5 Fix validated | G4 and reviewed patch | Controlled build provenance, rollback, repeated cold-boot and regression validation |

Do not claim a gate is passed merely because commands were run. State the evidence that satisfies its exit condition. A blocked gate must be reported as blocked.

## Known system and failure boundary

Read `references/hardware-baseline.md`; it is a historical evidence ledger, not proof that all observations remain current. Reconfirm firmware, kernel, board revision, port, cable topology and test sequence for every new experiment.

The reported failing cold boot showed xHCI port state RxDetect / Not-connected and no F50 enumeration or CDC-ECM interface. A conventional USB flash drive enumerated on the same TR3600 USB-A port. This narrows the observed failure boundary but does not prove that the F50, splitter, cable, PHY, VBUS or controller is individually healthy in the failing topology.

Distinguish these milestones:
1. Board power and physical VBUS availability.
2. USB2/USB3 PHY probe, init, power-on, calibration and mode selection.
3. xHCI probe, clocks, resets, PHY association and controller start.
4. Root-hub registration, port power and port status changes.
5. Physical connect detection and link training.
6. Port reset and USB address assignment.
7. Descriptor/configuration enumeration.
8. CDC-ECM interface binding.
9. Network device registration and DHCP/routing.

Do not assume a strictly linear sequence; verify actual call paths and asynchronous work.

## Non-negotiable safety and evidence rules

1. Separate observation, inference, hypothesis and confirmation.
2. Every hypothesis must specify mechanism, evidence for, evidence against, discriminating test, expected outcomes and falsification condition.
3. Locate exact source path, source revision and kernel version before proposing code changes.
4. A patch in source or an image does not prove runtime execution.
5. USB enumeration, CDC-ECM binding and netdev creation are separate milestones.
6. Distinguish build, checkpoint, verifier, publication and hardware-test outcomes in GitHub Actions.
7. Change one variable per experiment. Preserve image hash, configuration, boot type, topology, cable, port and timings.
8. Never write arbitrary PHY/xHCI registers, alter EFUSE, force link states or apply unreviewed kernel patches on hardware. Require rationale, recovery plan and explicit user approval for any invasive test.
9. Prefer read-only diagnostics. Identify instrumentation that can perturb timing.
10. Compilation and static image verification do not establish a hardware fix.
11. Preserve negative results and rejected hypotheses. Do not repeat a test without stating the new uncertainty it resolves.
12. Never silently flash firmware, alter bootloader/partition state, or dispatch a build that may publish or replace release assets.
13. Do not infer physical VBUS voltage from dummy-regulator messages or software port status.
14. Do not infer tracing is disabled from missing `/proc/config.gz`, empty capability output, or an unmounted tracefs.
15. Do not interpret absent trace events unless the relevant event was enabled and capture began early enough to observe it.
16. Treat timestamps as untrusted until timezone, clock source and clock synchronization are recorded. Flag impossible chronology rather than silently normalizing it.

## Required workflow

### Phase A — G0: Freeze baseline

Use `references/experiment-protocol.md`. Record:
- Exact flashed image SHA-256, image filename, build/run ID, source commit and build variant.
- Kernel release, OpenWrt revision, board model/revision, DTS/DTB identity and final kernel config.
- F50 firmware/mode and VID:PID (reported 19d2:1353; verify).
- USB port, cable/splitter wiring, power source, power sequence and connection timing.
- Cold boot vs software reboot vs post-boot replug.
- Whether F50 is independently powered and fully booted before data connection.
- Raw dmesg, lsusb, lsusb -t, sysfs, xHCI and PHY debugfs snapshots.
- Start/end timestamps, timezone and whether the router clock is trustworthy.
- Collector version and archive hash.

Mark unknown fields as unknown. Do not fill them from assumptions or prior runs.

### Phase B — G1: Reproduce and preserve failure

Capture at least one failing cold boot with F50 connected before power-on and no replug before collection. Record recovery behavior in a separate trial. Do not mix failure-state and post-replug evidence in one capture without clear timestamps and phase labels.

### Phase C — G2: Establish instrumentation capability

Before requesting a trace:
- Inspect `/proc/config.gz` or the exact final kernel `.config`.
- Inspect CONFIG_TRACING, CONFIG_TRACEPOINTS, CONFIG_FUNCTION_TRACER, CONFIG_DYNAMIC_FTRACE, CONFIG_FUNCTION_GRAPH_TRACER, CONFIG_KPROBES, CONFIG_DEBUG_FS, CONFIG_DYNAMIC_DEBUG.
- Check whether `/sys/kernel/tracing` or `/sys/kernel/debug/tracing` exists and whether tracefs is mounted.
- If permitted, test whether tracefs can be mounted read-only with respect to device state; mounting tracefs changes only diagnostic visibility, not USB hardware state.
- Inspect available events and functions; verify candidate driver functions actually exist and are traceable.
- Determine whether functions are built-in, modular, inlined or absent.

Classify the result precisely: supported and mounted; supported but unmounted; unsupported by config; interface inaccessible; or unknown. Empty output alone is not a valid classification.

If `/proc/config.gz` is unavailable, obtain the exact final config from the matching build artifact. A config fragment is not the final merged config.

### Phase C2 — G2.2/G2.3: Build and validate diagnostic instrumentation

Use `references/early-boot-tracing.md`. Treat these as separate acceptance stages:

1. **Build capability:** verify the final merged Linux kernel `.config`, not only OpenWrt's top-level `.config` or an overlay. Record the exact image hash, source commit, build profile, USB A/B variant, and checkpoint fingerprint.
2. **Runtime capability:** after boot, verify tracefs availability, available tracers/events/functions, trace clock, buffer size, and the required USB/PHY/xHCI symbols. A config option alone does not prove a function is present or traceable.
3. **Early-boot capture:** demonstrate that tracing starts before the target PHY/xHCI initialization. A post-boot trace of replug recovery is not evidence about cold-boot probe ordering.
4. **Trace integrity:** check for buffer overruns, dropped events, missing filters, clock limitations, and whether the trace was preserved before userspace collection. Record instrumentation overhead and compare with an uninstrumented control when timing sensitivity is plausible.

Do not mark G2 complete until the trace is both early enough and technically interpretable. If the build has tracing support but early capture is not configured, report G2 as partially complete.

### Phase D — Capture comparable timelines

Begin with low-overhead static evidence: timestamped dmesg, regulator/clock/reset/PHY/xHCI state, root-hub/port state, live DT values and targeted dynamic-debug availability.

If ftrace is supported:
- Prefer relevant trace events.
- Use function-graph tracing only with verified available functions and narrow filters.
- Capture from early boot for probe-time ordering. Post-boot activation cannot reconstruct earlier initialization.
- Mark deliberate cable insertion with trace_marker where available.
- Save raw trace, enabled events, filters, tracer configuration and timestamps.
- Compare failing cold boot, customized-firmware recovery, and known-good vendor-firmware cold boot using equivalent physical topology.

If tracing is unavailable, design a diagnostic-only early-boot instrumentation build only after auditing the boot chain and config. Do not immediately modify production firmware.

### Phase E — Source audit

Compare exact vendor Linux 5.4.281 provenance with customized Linux 6.12.94. Audit:
1. MT7987 DTS: PHY nodes, nvmem, clocks, resets, regulators, syscon and xHCI PHY references.
2. T-PHY driver: probe/init/power_on/power_off/exit, calibration, EFUSE and error propagation.
3. MTK xHCI glue: probe, clocks/resets, PHY lifecycle, host start, port power and PM.
4. Generic PHY consumer path and generic xHCI core: root-hub, port-change, reset, warm reset and link-state handling.
5. Regulator/clock/reset providers and board power sequencing.
6. Relevant upstream/downstream commits and backports.

For every difference classify it as functional, timing/order-related, DTS/config-only, logging-only or unrelated. Do not assume the older vendor kernel is correct solely because it works. Source differences are candidate mechanisms until correlated with runtime evidence.

### Phase F — G3: Maintain and update hypothesis ledger

Use `references/hypothesis-ledger.md`. Every hypothesis requires:
- ID, mechanism and predicted failure stage;
- evidence for and against, with references;
- confidence and reason;
- one discriminating experiment;
- expected results for competing outcomes;
- explicit falsification condition;
- status: open, supported, rejected or confirmed.

Prioritize by information gain, safety, reversibility and cost, not intuition. Preserve rejected hypotheses and explain what evidence rejected them.

### Phase G — G4: Support root cause

A root-cause claim requires:
- first causal divergence between controlled failing and successful conditions;
- evidence that the event/state was observable;
- runtime evidence plus exact source-level explanation;
- alternative explanations considered and tested;
- reproducibility or independent corroboration.

A final symptom (for example, RxDetect or a later xHCI timeout) is not automatically the root cause.

### Phase H — G5: Repair and validation

A patch proposal must include exact cause/evidence chain, source file/function/version, why it addresses the first divergence, why it does not mask another fault, USB2/USB3 and PCIe shared-PHY regression risks, build/image provenance and rollback plan.

Validation includes:
- F50 connected before cold boot;
- independently powered F50 before cold boot;
- F50 connected after router boot;
- software reboot with F50 connected;
- USB2 data path;
- USB3/SuperSpeed path where supported;
- conventional USB storage control;
- at least 10 cold boots for preliminary validation and longer soak testing.

Record every trial, including failures. One successful boot is not confirmation.

## Diagnostic build and branch hygiene

- Keep diagnostic and production build profiles separate; production remains the default.
- Include build profile and diagnostic overlay content in the checkpoint/build fingerprint.
- The initial diagnostic image must use the USB3 `baseline` variant unless a separately stated experiment requires otherwise.
- Preserve final kernel config, tracing verification report, firmware hash, source ref and build/run ID with the candidate.
- A compiler success, candidate preservation, or static verifier pass is not a hardware validation.
- Keep the investigation protocol/evidence ledger versioned independently from firmware implementation where practical. Before hardware testing, record the exact skill commit used to govern the test.
- Do not change a branch or workflow input while a run is active if doing so could change that run's source or checkpoint provenance. Make protocol updates on the skill branch and inspect the running workflow independently.

## Deliverables for every cycle

1. Gate status (G0–G5), with evidence for each passed gate and blockers for incomplete gates.
2. Executive finding: observed, inferred, hypothesized, confirmed, unknown.
3. Evidence table with archive/file/line/commit references.
4. Updated hypothesis ledger.
5. Exactly one next experiment, with commands, expected outcomes, falsification criteria, safety notes and stop conditions.
6. Explicit list of what was not tested.
7. If a code change is proposed, minimal patch, build provenance and regression plan.

## First task when invoked

Do not immediately write a patch. Read the baseline, ledger and protocol; inspect pinned source/DTS/config/patches; establish actual tracing capability; produce a gap report; then recommend one read-only experiment. If a required gate is blocked, address the blocker first.


## Efficiency and failure-prevention protocol (mandatory)

Read `references/workflow-reliability.md` before any repository, CI, build, checkpoint, verifier or release operation. Apply its priority order. This protocol exists because investigation time was previously lost to avoidable workflow and evidence-management failures.

### Priority 0 — Protect the investigation from false progress

1. **No build while a previous failure is unexplained.** A failed build/validation workflow must be classified to its exact failing step and root cause before any new firmware build is started. Inspection-only workflows are allowed only when they do not invoke compilation, alter firmware artifacts, or mutate the active build branch.
2. **No hardware action from an unverified artifact.** Never recommend flashing based on compilation success, artifact existence, candidate publication, or a static verifier result alone.
3. **No unverified claims from missing evidence.** Missing files, empty output, zero discovered configs, absent events and failed downloads are states to investigate—not proof of disabled features, failed hardware, or absent runtime behavior.
4. **Preserve the failed state first.** Before retrying, rerunning, replugging, editing or cleaning anything, capture the failing job logs, run metadata, commit/ref, workflow file, inputs, checkpoint identity and available artifacts.
5. **One active source of truth per investigation.** Explicitly name the branch, commit SHA, workflow run ID, candidate/checkpoint tag and skill commit. Do not mix results from similarly named runs.

### Priority 1 — Triage failures by pipeline stage

For every Actions run, classify independently:
- workflow trigger/queue and permissions;
- runner/environment setup;
- source checkout and exact ref;
- toolchain/compiler preparation;
- checkpoint creation/restore and fingerprint verification;
- firmware compilation;
- artifact preservation/publication;
- independent validation;
- hardware validation.

Report the first failing step, its direct error, upstream successful stages, downstream stages not reached, and what the failure does **not** establish. Never call a verifier failure a firmware compilation failure. Never call a checkpoint restore failure a source/build failure unless logs prove that.

### Priority 2 — Validate the validator before trusting it

For every verifier:
1. Read the verifier source and the exact workflow invocation.
2. Enumerate its assumptions: paths/globs, file names, config syntax, expected values, build layout, environment variables and exit codes.
3. Test it against a known-good fixture, a known-bad fixture, and realistic variants (for example built-in `=y`, modular `=m`, unset and missing config).
4. Separate **discovery** from **content validation**. First find candidate files robustly; then parse and validate their contents. Do not filter candidate discovery using a property that the validator itself is meant to test.
5. Emit diagnostic inventory even on failure: searched roots, glob/pattern, candidate paths, rejected candidates and rejection reasons.
6. Treat zero or multiple candidates as an actionable diagnostic with explicit paths and context, not as an opaque “missing/ambiguous” result.
7. Preserve the exact final Linux `.config` and its hash before running later validation steps.

A verifier change must be independently tested without compiling firmware. Do not trigger a firmware build merely to test a Python path-discovery or config-parsing fix.

### Priority 3 — Make checkpoint recovery deterministic

Before restore, compare checkpoint metadata with the intended workflow recipe:
- checkpoint tag and originating run;
- source commit/ref;
- build stage and profile;
- configuration/overlay fingerprint;
- relevant workflow/script versions;
- toolchain identity and expected restore destination.

Do not edit build scripts, workflow inputs, overlays or fingerprinted files and then attempt to restore an old checkpoint unless the restore contract explicitly permits it. If the fingerprint differs, stop and explain the exact mismatch; do not repeatedly retry the same incompatible checkpoint.

Use a dedicated inspection-only workflow for forensic recovery when appropriate. It must:
- have an explicit name and purpose;
- pin the checkpoint tag and source ref;
- avoid all `make`/compile/firmware-build commands;
- restore and verify without mutating the original checkpoint;
- enumerate all candidate config files before filtering;
- save raw diagnostic output and machine-readable report;
- preserve discovered final configs and hashes;
- publish reports separately from firmware assets where possible;
- return a clear result for zero, one or multiple configs;
- never flash or change router/bootloader/partition state.

### Priority 4 — Improve artifact and evidence observability

Every candidate/build record should include:
- source commit SHA and branch/ref;
- workflow file revision and run/job IDs;
- build profile and all variant inputs;
- checkpoint tag and fingerprint;
- final Linux `.config` path, hash and preserved copy;
- image filename and SHA-256;
- verifier version/hash and full report;
- compiler/build, preservation, publication and validation status as separate fields.

Do not rely on a release asset existing as proof that all checks passed. Record whether an asset was built, preserved, published, independently verified, and hardware tested.

### Priority 5 — Use a bounded investigation loop

For each cycle, write a one-sentence decision question before running tools. Choose the smallest read-only or inspection-only action that can resolve it. Define:
- expected outcomes for each branch;
- what each outcome would establish;
- stop condition;
- next action for each outcome.

Do not run multiple speculative edits or experiments in parallel when their results could become ambiguous. Do not repeat a failed command without changing a stated uncertainty. After each cycle, update the evidence ledger and gate status before proceeding.

### Priority 6 — Repository and workflow hygiene

- Keep investigation-skill changes on the skill branch; keep firmware implementation changes on the appropriate firmware branch.
- Use a dedicated branch for forensic workflow changes. Do not modify an active build branch or workflow while its run is active.
- Before committing, inspect the exact diff and ensure it contains only intended files.
- After committing, verify commit SHA, branch, changed paths and workflow trigger behavior.
- A push-triggered workflow can start simply because a workflow file was added/changed on a matching branch. State this explicitly; do not imply a manual dispatch occurred.
- Never rerun a workflow until the failure cause and rerun safety are understood.
- Avoid workflows that publish into or overwrite an existing candidate release unless that publication target is explicit and the operation is safe/idempotent.

### Mandatory preflight before any build

A firmware build is blocked unless all are true:
- Previous failed run has an evidence-backed root cause and corrective action.
- Relevant verifier has passed independent fixture tests.
- Checkpoint compatibility and build fingerprint are established.
- Exact branch/ref/commit and all build inputs are frozen.
- Expected outputs and preservation destinations are known.
- The run cannot silently flash hardware or alter bootloader/partition state.
- User authorization for the build action is explicit.

If any item is false or unknown, do not build. Report the blocker and perform only a bounded read-only investigation.

### Required failure report format

For any failed workflow, report in this order:
1. Run ID, branch, commit and workflow.
2. Failed job/step and exact error.
3. Pipeline stages that succeeded.
4. Pipeline stages not reached.
5. Proven root cause versus unresolved contributing factors.
6. Evidence inspected and evidence still missing.
7. Whether rerun is safe and why.
8. Single next action that does not violate the no-build gate.



## Simulation-review refinement: reproduce checkpoint fingerprints exactly

A checkpoint restore is not safe merely because the source commit appears close to the original. The restore recipe is computed from a specific set of file contents. Before restore, inspect `scripts/checkpoint.py` and enumerate every path included by `recipe()`, including conditional files such as `build-variant.json`.

For an inspection-only workflow:
1. Identify the checkpoint's original source commit and build inputs.
2. Recreate every fingerprinted input byte-for-byte before calling restore. For example, if the build wrote `build-variant.json`, the inspection workflow must write the same JSON values (USB3 variant and build profile) before restore.
3. Compare the effective recipe inputs against the checkpoint manifest where possible. Report missing files and hash differences explicitly.
4. Do not use `--refresh-target` to bypass a mismatch for forensic inspection; that changes the meaning of the checkpoint and is explicitly disallowed for `verify` stage restore.
5. Run a cheap preflight before installing a full compiler environment. If the restore contract can be checked with the existing Python/GitHub CLI dependencies, do so before expensive runner setup. Do not run broad SDK removal/package installation when the checkpoint is already known to be incompatible.
6. Only after the recipe matches should the workflow install any dependencies genuinely required for authenticated download/decryption and inspection.

A workflow that restores the right checkpoint tag but omits a fingerprinted variant/configuration file is not a valid recovery attempt. Classify it as a workflow-recipe mismatch, not checkpoint corruption.
