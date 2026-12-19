#!/usr/bin/env python3
"""Locate and archive the final Linux kernel config for a TR3600 diagnostic build."""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "CONFIG_DEBUG_FS",
    "CONFIG_KALLSYMS",
    "CONFIG_TRACING",
    "CONFIG_TRACEPOINTS",
    "CONFIG_FTRACE",
    "CONFIG_FUNCTION_TRACER",
    "CONFIG_FUNCTION_GRAPH_TRACER",
    "CONFIG_DYNAMIC_FTRACE",
    "CONFIG_DYNAMIC_DEBUG",
)
OBSERVE = REQUIRED + (
    "CONFIG_HAVE_FUNCTION_TRACER",
    "CONFIG_HAVE_FUNCTION_GRAPH_TRACER",
    "CONFIG_USB_XHCI_HCD",
    "CONFIG_USB_XHCI_MTK",
    "CONFIG_PHY_MTK_TPHY",
)


def value(config, key):
    enabled = f"{key}=y"
    module = f"{key}=m"
    if enabled in config:
        return "y"
    if module in config:
        return "m"
    if f"# {key} is not set" in config:
        return "n"
    return "unset"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=ROOT / "diagnostics")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    candidates = sorted((root / "openwrt/build_dir").glob("target-*/linux-*/linux-*/.config"))
    # Only consider a real kernel config, not OpenWrt's top-level .config.
    candidates = [p for p in candidates if p.is_file() and
                  "CONFIG_USB_XHCI_HCD=y" in p.read_text(errors="replace")]
    variant_file = root / "build-variant.json"
    variant = json.loads(variant_file.read_text()) if variant_file.is_file() else {}
    profile = variant.get("build_profile", "production")
    report = {
        "profile": profile,
        "kernel_config_candidates": [str(p.relative_to(root)) for p in candidates],
        "selected_kernel_config": None,
        "status": "not_applicable" if profile != "diagnostic" else "missing_or_ambiguous",
        "options": {},
        "missing_required": list(REQUIRED),
        "note": "This is the final Linux kernel .config, not the OpenWrt top-level .config.",
    }
    if profile == "diagnostic" and len(candidates) == 1:
        source = candidates[0]
        raw = source.read_text(errors="replace")
        options = {key: value(raw, key) for key in OBSERVE}
        missing = [key for key in REQUIRED if options[key] != "y"]
        report.update({
            "selected_kernel_config": str(source.relative_to(root)),
            "status": "pass" if not missing else "fail",
            "options": options,
            "missing_required": missing,
        })
        shutil.copyfile(source, output / "kernel.config")
    (output / "kernel-tracing-verification.json").write_text(
        json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    # Do not prevent preservation of a produced image; the independent verifier
    # must reject an unverified diagnostic image.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
