#!/bin/sh
# Read-only tracing capability check for TR3600.
# Does not mount tracefs, enable tracing, change PM, or touch USB hardware.
set -u
OUT="${1:-/tmp/tr3600-tracing-check-$(date +%Y%m%d-%H%M%S 2>/dev/null || echo unknown).txt}"
{
  echo "capture_time=$(date -Ins 2>/dev/null || date)"
  echo "kernel=$(uname -a 2>/dev/null || true)"
  echo
  echo "=== tracefs/debugfs mounts ==="
  mount 2>/dev/null | grep -E 'tracefs|debugfs' || echo "No tracefs/debugfs mount line found"
  echo
  echo "=== tracing directories ==="
  for d in /sys/kernel/tracing /sys/kernel/debug/tracing; do
    if [ -d "$d" ]; then
      echo "PRESENT: $d"
      for f in current_tracer available_tracers tracing_on trace_clock; do
        if [ -r "$d/$f" ]; then
          echo "-- $f"
          cat "$d/$f" 2>&1
        else
          echo "-- $f: unavailable"
        fi
      done
      for f in available_events available_filter_functions; do
        if [ -r "$d/$f" ]; then
          echo "-- $f: relevant matches"
          grep -Ei 'usb|xhci|phy|regulator|clk|reset|power' "$d/$f" | head -n 300 || true
        else
          echo "-- $f: unavailable"
        fi
      done
    else
      echo "ABSENT: $d"
    fi
  done
  echo
  echo "=== kernel config ==="
  if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz 2>/dev/null | grep -E '^(CONFIG_(TRACING|TRACEPOINTS|FUNCTION_TRACER|DYNAMIC_FTRACE|FUNCTION_GRAPH_TRACER|KPROBES|DEBUG_FS|DYNAMIC_DEBUG)=|# CONFIG_(TRACING|TRACEPOINTS|FUNCTION_TRACER|DYNAMIC_FTRACE|FUNCTION_GRAPH_TRACER|KPROBES|DEBUG_FS|DYNAMIC_DEBUG) is not set)' || true
  else
    echo "/proc/config.gz unavailable; this does not establish that tracing is disabled"
  fi
  echo
  echo "=== dynamic debug ==="
  if [ -r /proc/dynamic_debug/control ]; then
    echo "AVAILABLE"
    grep -Ei 'xhci|usb|phy-mtk-tphy|phy/mediatek|regulator|clk' /proc/dynamic_debug/control | head -n 300 || true
  else
    echo "/proc/dynamic_debug/control unavailable"
  fi
  echo
  echo "=== classification guidance ==="
  echo "Do not infer unsupported tracing from absent/unmounted directories."
  echo "Classify only after checking exact final kernel config and interfaces."
} > "$OUT"
echo "Wrote $OUT"
