# Workflow simulation review — TR3600 USB investigation skill

Date: 2026-12-20

## Scope

Simulated the revised skill against two real GitHub Actions cases: diagnostic candidate run 50488044054 and inspection-only checkpoint recovery run 50597359918. No firmware build, flash, router modification, checkpoint mutation or workflow rerun was performed.

## Case A — Original diagnostic candidate validation failure

### Run identity
- Run: 50488044054
- Source commit: ee877f9f1d4435734ff5c38778423c08c1870c97
- Candidate: candidate-50488044054-1
- Checkpoint: checkpoint-50488044054-1-firmware
- Workflow: .github/workflows/verify-candidate.yml

### Pipeline outcome

Build and artifact preservation succeeded. Independent verification failed at `Verify final Linux tracing configuration for diagnostic candidate`. The checkpoint restore in that validation job had succeeded before the verifier ran.

The verifier reported zero kernel config candidates, no selected config and `missing_or_ambiguous` status.

### Source-level findings

At the exact source commit, the verifier:
- searches only `openwrt/build_dir/target-*/linux-*/linux-*/.config`;
- filters discovered files using the literal condition `CONFIG_USB_XHCI_HCD=y`.

This confirms a design defect: discovery is coupled to one option's built-in state. A valid modular setting `=m` is excluded. The narrow glob is also an unverified build-layout assumption.

What remains unproven: which assumption caused the historical zero-candidate result. The actual final kernel `.config` was not preserved and the compiler runner no longer exists. Do not state that the `=m` condition alone caused the failure.

### Revised-skill simulation

The revised rules correctly require stage-by-stage pipeline classification, verifier source inspection, separation of discovery from semantic validation, fixture tests for `=y`, `=m`, unset and missing options, preservation of candidate inventory, and no new firmware build until the verifier defect is independently tested.

Result: PASS, with one improvement identified: explicitly require exact reconstruction of every conditional checkpoint fingerprint input before restore.

## Case B — Inspection-only checkpoint recovery failure

### Run identity
- Run: 50597359918
- Job: inspect, job ID 156124327088
- Workflow commit checked out: bcc851e91d7e378e6070b7bc8b11f85fbd8b7e98
- Checkpoint: checkpoint-50488044054-1-firmware
- Workflow: .github/workflows/inspect-firmware-checkpoint.yml

### Actual job sequence

- Checkout inspection recipe: success.
- Prepare checkpoint restore environment: success.
- Restore existing encrypted compiler checkpoint: failure.
- Config inspection step: skipped.

Exact exception: `RuntimeError: Compiled source inputs differ; refusing unsafe checkpoint reuse`.

The failure occurred in `scripts/release_checkpoint.py` before checkpoint extraction. No config discovery occurred and no checkpoint payload was restored or modified.

### Confirmed cause from workflow/source comparison

`scripts/checkpoint.py` defines the checkpoint recipe. It includes `build-variant.json` when that file exists.

The original build workflow writes `build-variant.json` before compilation with the selected `usb3_variant` and `build_profile`. For run 50488044054, the recorded inputs were `baseline` and `diagnostic`.

The inspection-only workflow did not recreate `build-variant.json` before calling `release_checkpoint.py restore`. Its current recipe therefore omitted a file included in the saved checkpoint recipe. The mismatch is explained by a missing fingerprint input in the inspection workflow.

This is a workflow-recipe mismatch, not evidence of a bad encryption key, corrupt checkpoint chunk, failed authentication, failed extraction or missing kernel config files. The restore code correctly refused unsafe reuse.

### Additional efficiency issue

The inspection workflow ran `bash scripts/environment.sh` before attempting restore. That script performs broad runner cleanup and a large apt update/install sequence. The job spent roughly three minutes preparing the environment before encountering a deterministic recipe mismatch.

A cheap fingerprint preflight should run before full environment preparation wherever the required dependencies allow it.

### Revised-skill simulation

The initial revised skill required checkpoint fingerprint compatibility but did not explicitly instruct an agent to enumerate and recreate conditional recipe inputs such as `build-variant.json`.

Result: PARTIAL PASS. It would have required stopping after the mismatch, but it did not sufficiently prevent the mismatch from being introduced.

The skill was refined in commit `3035b774e375511008b4063fa7f73acc04f72e4c` to require inspection of `recipe()`, enumeration of conditional fingerprint inputs, exact recreation of build variants, explicit reporting of missing files/hash differences, no forensic use of `--refresh-target`, and cheap preflight before expensive setup.

## Updated lessons and priority

| Priority | Lesson | Required behavior |
|---|---|---|
| P0 | Never build while previous failure is unresolved | Keep firmware build gate closed |
| P1 | Do not trust opaque verifier failure | Inspect verifier and test discovery/validation independently |
| P1 | Checkpoint fingerprint is content-based and conditional | Recreate all recipe inputs exactly, including generated variant files |
| P1 | Fail fast before expensive runner setup | Preflight recipe before broad environment preparation |
| P2 | Inspection workflow must report inventory even when semantic validation fails | Separate enumeration from filtering and validation |
| P2 | Preserve run/commit/checkpoint identity | Never combine evidence across runs |

## Gate status after simulation

- G0 Baseline: historical evidence available; timestamp caveats remain.
- G1 Failure reproduced: historical failure evidence exists; no new reproduction performed.
- G2 Instrumentation: BLOCKED pending recovery of the exact final kernel `.config` and early-boot capture proof.
- G3 Hypotheses discriminated: NOT PASSED.
- G4 Root cause: NOT PASSED.
- G5 Fix validation: NOT PASSED.

The CI/verifier failure analysis is a build-workflow issue, not the USB cold-boot root cause. It does not advance the hardware investigation gates.

## Single next action

Prepare a corrected inspection-only recovery recipe that writes the exact `build-variant.json` values (`usb3_variant=baseline`, `build_profile=diagnostic`) before restore, then performs a recipe preflight before expensive environment setup. Do not run it until the preflight proves all checkpoint recipe inputs match. If they match, restore and inspect the existing checkpoint without compiling firmware.
