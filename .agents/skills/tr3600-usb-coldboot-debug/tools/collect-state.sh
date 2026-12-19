#!/bin/sh
# Read-only TR3600 USB/PHY/xHCI state collector.
# Run as root on the router. It does not write hardware registers, alter PM,
# change link state, reload drivers, or enable tracing.
set -eu

STAMP="$(date +%Y%m%d-%H%M%S 2>/dev/null || echo unknown)"
OUT="${1:-/tmp/tr3600-usb-state-$STAMP}"
mkdir -p "$OUT"

run() {
  name="$1"; shift
  {
    echo "# command: $*"
    "$@" 2>&1 || true
  } > "$OUT/$name.txt"
}

{
  echo "capture_time=$(date -Ins 2>/dev/null || date)"
  echo "hostname=$(uname -n 2>/dev/null || true)"
  echo "kernel=$(uname -a 2>/dev/null || true)"
  echo "openwrt_release:"
  cat /etc/openwrt_release 2>/dev/null || true
  echo "cmdline:"
  cat /proc/cmdline 2>/dev/null || true
  echo "proc_version:"
  cat /proc/version 2>/dev/null || true
} > "$OUT/system.txt"

run dmesg dmesg
run lsusb lsusb
run lsusb-tree lsusb -t
run lsmod lsmod
run mounts mount
run interrupts cat /proc/interrupts
run modules cat /proc/modules

if [ -r /proc/config.gz ]; then
  zcat /proc/config.gz > "$OUT/kernel-config.txt" 2>&1 || true
else
  echo "/proc/config.gz unavailable; obtain exact build .config separately" > "$OUT/kernel-config.txt"
fi

grep -E '^(CONFIG_(TRACING|TRACEPOINTS|FUNCTION_TRACER|DYNAMIC_FTRACE|FUNCTION_GRAPH_TRACER|KPROBES|DEBUG_FS|DYNAMIC_DEBUG|USB_SUPPORT|USB_XHCI_HCD|USB_XHCI_MTK|PHY_MTK_TPHY)=|# CONFIG_(TRACING|TRACEPOINTS|FUNCTION_TRACER|DYNAMIC_FTRACE|FUNCTION_GRAPH_TRACER|KPROBES|DEBUG_FS|DYNAMIC_DEBUG|USB_XHCI_HCD|USB_XHCI_MTK|PHY_MTK_TPHY) is not set)' "$OUT/kernel-config.txt" > "$OUT/kernel-config-relevant.txt" || true

{
  echo "### tracefs/debugfs mount status"
  mount 2>/dev/null | grep -E 'tracefs|debugfs' || echo "No tracefs/debugfs mount line found"
  echo "### tracing directories"
  for base in /sys/kernel/tracing /sys/kernel/debug/tracing; do
    if [ -d "$base" ]; then
      echo "PRESENT: $base"
      for f in current_tracer available_tracers tracing_on trace_clock; do
        [ -r "$base/$f" ] && { echo "-- $f"; cat "$base/$f"; } || echo "-- $f unavailable"
      done
      for f in available_events available_filter_functions; do
        if [ -r "$base/$f" ]; then
          echo "-- $f (USB/PHY/clock/reset/regulator matches)"
          grep -Ei 'usb|xhci|phy|regulator|clk|reset|power' "$base/$f" | head -n 500 || true
        else
          echo "-- $f unavailable"
        fi
      done
    else
      echo "ABSENT: $base"
    fi
  done
  echo "### interpretation"
  echo "Absent/unmounted tracing directories do not prove tracing is disabled."
  echo "Check the exact final kernel config separately if /proc/config.gz is unavailable."
} > "$OUT/tracing-capabilities.txt" 2>&1

{
  if [ -r /proc/dynamic_debug/control ]; then
    echo "dynamic_debug=available"
    grep -Ei 'xhci|usb|phy-mtk-tphy|phy/mediatek|regulator|clk' /proc/dynamic_debug/control | head -n 500 || true
  else
    echo "dynamic_debug control unavailable"
  fi
} > "$OUT/dynamic-debug.txt" 2>&1

{
  echo "### USB sysfs devices"
  for p in /sys/bus/usb/devices/*; do
    [ -e "$p" ] || continue
    echo "## $p"
    readlink -f "$p/driver" 2>/dev/null || true
    for f in idVendor idProduct speed authorized manufacturer product serial busnum devnum; do
      [ -r "$p/$f" ] && { printf '%s=' "$f"; cat "$p/$f" 2>/dev/null || true; }
    done
    for f in power/control power/runtime_status power/autosuspend_delay_ms; do
      [ -r "$p/$f" ] && { printf '%s=' "$f"; cat "$p/$f" 2>/dev/null || true; }
    done
  done
  echo "### USB platform devices"
  for p in /sys/bus/platform/devices/*usb* /sys/bus/platform/devices/*xhci*; do
    [ -e "$p" ] || continue
    echo "## $p"
    readlink -f "$p/driver" 2>/dev/null || true
    for f in power/control power/runtime_status power/autosuspend_delay_ms; do
      [ -r "$p/$f" ] && { printf '%s=' "$f"; cat "$p/$f" 2>/dev/null || true; }
    done
  done
} > "$OUT/usb-sysfs.txt" 2>&1

{
  for base in /sys/kernel/debug/usb/xhci /sys/kernel/debug/phy /sys/kernel/debug/regulator; do
    [ -d "$base" ] || continue
    echo "### $base"
    find "$base" -maxdepth 4 -type f 2>/dev/null | while IFS= read -r f; do
      echo "## $f"
      # Read only small text/debug files; skip large or binary objects.
      size="$(wc -c < "$f" 2>/dev/null || echo 999999)"
      if [ "$size" -le 65536 ]; then
        cat "$f" 2>&1 || true
      else
        echo "SKIPPED: $size bytes"
      fi
    done
  done
} > "$OUT/debugfs-state.txt" 2>&1

{
  echo "### Device tree compatible/model"
  for f in /sys/firmware/devicetree/base/model /sys/firmware/devicetree/base/compatible; do
    [ -r "$f" ] && { echo "## $f"; tr '\000' '\n' < "$f"; }
  done
  echo "### USB-related DT node paths"
  find /sys/firmware/devicetree/base -type d 2>/dev/null | grep -Ei 'usb|phy' | head -n 200 || true
} > "$OUT/device-tree.txt" 2>&1

{
  echo "### VBUS / regulator names and status (if exposed)"
  for p in /sys/class/regulator/*; do
    [ -e "$p" ] || continue
    echo "## $p"
    for f in name state status microvolts num_users; do
      [ -r "$p/$f" ] && { printf '%s=' "$f"; cat "$p/$f" 2>/dev/null || true; }
    done
  done
} > "$OUT/regulators.txt" 2>&1

(
  cd "$(dirname "$OUT")"
  tar -czf "$(basename "$OUT").tar.gz" "$(basename "$OUT")"
)
echo "Capture complete: $(dirname "$OUT")/$(basename "$OUT").tar.gz"
echo "This collector is read-only; it does not enable tracing or change USB/PHY state."
