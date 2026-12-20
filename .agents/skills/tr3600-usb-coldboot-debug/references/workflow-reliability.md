# Workflow reliability and investigation efficiency

This reference is mandatory whenever the investigation touches GitHub Actions, build outputs, checkpoints, verifiers or release assets.

## Failure patterns learned from the TR3600 investigation

### 1. A successful build and a failed validation are different outcomes

A run can compile and preserve a firmware image, then fail in an independent verification step. Report each stage separately. The presence of a candidate image does not imply the full workflow passed, and a verifier failure does not imply compilation failed.

### 2. Candidate discovery must not depend on the property being validated

A previous kernel-config verifier searched a narrow path glob and then filtered candidates by the literal string `CONFIG_USB_XHCI_HCD=y`. This conflated file discovery with config validation and could reject valid modular configurations (`=m`) or fail when the build directory layout differed. The actual empty-candidate cause must be established from inventory; do not assume the xHCI filter alone caused it.

Required design:
- Discover all plausible `.config` files under known build roots.
- Print the searched roots and every candidate path.
- Identify kernel configs using path/build metadata, not a required option value.
- Parse options as `y`, `m`, `n`/unset and report each state distinctly.
- Report why each candidate was accepted or rejected.
- Preserve the chosen final kernel config before later checks.

### 3. A checkpoint restore can succeed while the later verifier fails

The restore step and verifier step are separate. Capture their logs independently. If restore reports success, do not attribute the subsequent failure to checkpoint corruption without contradictory evidence.

### 4. A checkpoint is coupled to its build recipe

A checkpoint restore can fail because the current recipe fingerprint differs from the recipe that created it. Before retrying, compare source ref, workflow/script versions, config, overlay, build profile, stage and fingerprint inputs. Do not modify fingerprinted inputs and then repeatedly retry the same checkpoint.

### 5. A missing runtime interface does not prove missing kernel capability

An absent `/proc/config.gz`, unmounted tracefs, empty tracing inventory or missing debugfs path can result from export/mount/access limitations. Classify the state precisely and seek the matching final kernel config or another authoritative source.

### 6. Similar run IDs and release tags are not interchangeable

Always use full run ID, branch, commit SHA, candidate tag and checkpoint tag. Do not merge evidence across runs because their names or build variants look similar.

## Read-only workflow inspection checklist

Before any retry or code edit:
1. Fetch the workflow YAML from the exact commit/ref.
2. Fetch the failing job logs and identify the first failed step.
3. Fetch run metadata: event, branch, head SHA, workflow path, timestamps, conclusion.
4. Record which stages completed and which did not start.
5. Inspect the exact script invoked by the failed step.
6. Trace all inputs/environment variables and artifact paths.
7. Determine whether the failure is deterministic and whether a rerun would repeat it unchanged.
8. Preserve relevant logs/reports before changing anything.

## Verifier test matrix

A kernel config verifier should be tested without building firmware against fixtures covering:

| Fixture | Expected behavior |
|---|---|
| One kernel config, required bool options `=y` | Select and validate |
| One kernel config, supported modular option `=m` | Accept where module is valid |
| One config with required option unset | Select, then report missing/disabled option |
| Multiple kernel configs | Report all; select only with deterministic build metadata |
| No kernel config | Report searched roots and zero candidates |
| Different realistic build directory layouts | Discover or report explicit unsupported layout |
| Non-kernel package `.config` files | Do not mistake for final kernel config |

Discovery and semantic validation must be separate test suites. A config should not disappear from the candidate inventory merely because one option is unset or modular.

## Checkpoint inspection-only workflow acceptance

An inspection workflow is acceptable only if:
- It is tied to a named, immutable checkpoint tag and source commit.
- It restores the checkpoint with the same recipe fingerprint.
- It contains no firmware compilation, `make`, image generation or flashing action.
- It enumerates and reports all `.config` candidates, not only those passing the verifier.
- It preserves final kernel config copies and SHA-256 hashes.
- It records tool/script versions and restore outcome.
- It publishes forensic reports without replacing firmware artifacts.
- It reports no-config/multiple-config states without hiding evidence.
- Its workflow trigger is understood and its run ID is recorded.

## Current TR3600 forensic case record

The diagnostic firmware run `50488044054` compiled and preserved a candidate, but independent validation failed at `Verify final Linux tracing configuration for diagnostic candidate`. The verifier reported no selected kernel config and zero candidates. The checkpoint restore step in that validation job had succeeded. The verifier used a narrow `build_dir/target-*/linux-*/linux-*/.config` glob and also used a literal `CONFIG_USB_XHCI_HCD=y` test as a discovery filter. The latter is a confirmed design defect because a valid kernel may build xHCI as a module; whether it caused the empty candidate list in that run remains unproven.

The follow-up inspection-only workflow was created on branch `recovery/inspect-checkpoint-50488044054`, commit `bcc851e91d7e378e6070b7bc8b11f85fbd8b7e98`, and triggered run `50597359918`. Its result must be checked before claiming that the original final kernel config was recovered. Do not assume the workflow succeeded merely because it was committed or queued.

This case record is historical. Update it only with evidence from the actual run logs and recovered artifacts.

## Stop conditions

Stop and do not build if:
- the previous failure's cause remains ambiguous;
- the verifier has not been independently tested;
- checkpoint fingerprint compatibility is unknown;
- source ref or build inputs are mutable/ambiguous;
- artifacts cannot be tied to a unique run and commit;
- a proposed workflow could overwrite a candidate or mutate device state unexpectedly.
