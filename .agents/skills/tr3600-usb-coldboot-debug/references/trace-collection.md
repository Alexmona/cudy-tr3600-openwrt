# Boot-time trace collection strategy

**Normative companion:** read `early-boot-tracing.md` before designing or accepting any early-boot trace. This file provides collection examples; the companion defines build/runtime/early-capture gates and trace-quality criteria.

## Purpose

Capture and compare the earliest USB/PHY/xHCI initialization sequence on:
1. Customized firmware, F50 connected before cold boot (failure).
2. Customized firmware, F50 reconnected after boot (recovery).
3. Vendor firmware, F50 connected before cold boot (reported success).

Use identical physical wiring wherever possible. Preserve raw outputs.

## Step 0: identify the running image

Run read-only commands and save the output:

```sh
date -Ins
uname -a
cat /etc/openwrt_release 2>/dev/null
cat /proc/cmdline
cat /proc/version
sha256sum /boot/* 2>/dev/null
lsusb
lsusb -t
dmesg
```

Do not assume the boot partition layout; the image hash command above is only a best-effort inventory. Obtain the authoritative flashed image SHA-256 from the host that stored the image.

## Step 1: determine trace support

```sh
mount | grep -E 'tracefs|debugfs'
test -r /proc/config.gz && zcat /proc/config.gz | grep -E 'CONFIG_(TRACING|TRACEPOINTS|FUNCTION_TRACER|DYNAMIC_FTRACE|FUNCTION_GRAPH_TRACER|KPROBES|DEBUG_FS|DYNAMIC_DEBUG)='
ls -ld /sys/kernel/tracing /sys/kernel/debug/tracing 2>/dev/null
```

If tracefs is not mounted but supported, mount it only for the diagnostic session. This is a post-boot interface step and does not enable retroactive capture of earlier boot events:

```sh
mount -t tracefs nodev /sys/kernel/tracing
```

Check available interfaces:

```sh
T=/sys/kernel/tracing
cat $T/available_tracers 2>/dev/null
grep -Ei 'xhci|usb|phy|regulator|clk|reset' $T/available_events 2>/dev/null
grep -Ei 'xhci|usb|phy|regulator|clk|reset' $T/available_filter_functions 2>/dev/null
```

If `/proc/config.gz` is absent, record that fact and obtain the exact kernel config from the firmware build. Do not infer disabled features from a missing config export.

## Step 2: collect baseline state before changing anything

```sh
for p in /sys/bus/usb/devices/*; do
  [ -e "$p" ] || continue
  echo "### $p"
  readlink -f "$p/driver" 2>/dev/null
  for f in idVendor idProduct speed authorized power/control power/runtime_status; do
    [ -r "$p/$f" ] && printf '%s=' "$f" && cat "$p/$f"
  done
done
find /sys/kernel/debug/usb/xhci -maxdepth 3 -type f -print 2>/dev/null
find /sys/kernel/debug/phy -maxdepth 3 -type f -print 2>/dev/null
```

Capture the previously identified xHCI and PHY debugfs port states. Read-only register/state files only.

## Step 3: targeted ftrace, if available

First inspect `available_filter_functions`; do not assume function names. Candidate names to search for include:
- `mtk_phy_init`, `mtk_phy_power_on`, `mtk_phy_power_off`
- `xhci_mtk_probe`, `xhci_mtk_host_enable`, `xhci_run`
- `usb_add_hcd`, `usb_hcd_start`
- `hub_event`, `hub_port_connect_change`, `hub_port_init`
- `usb_new_device`

Names vary by kernel version, compiler, inlining, and downstream patches. Select only functions that actually appear in `available_filter_functions`.

Example template (do not paste until support and function availability are confirmed):

```sh
T=/sys/kernel/tracing
echo 0 > "$T/tracing_on"
echo nop > "$T/current_tracer"
: > "$T/trace"
echo function_graph > "$T/current_tracer"
# Populate only with verified function names:
printf '%s\n' 'verified_function_a' 'verified_function_b' > "$T/set_graph_function"
echo 1 > "$T/tracing_on"
# Perform one controlled event, e.g. reconnect data cable.
# Stop and save promptly:
echo 0 > "$T/tracing_on"
cat "$T/trace" > /tmp/tr3600-usb-trace.txt
```

This post-boot procedure traces replug recovery, not the earlier boot sequence. To capture probe-time initialization, tracing must be enabled from early boot (for example via bootconfig/kernel command line or a diagnostic initramfs/init script, depending on kernel support). Design that mechanism only after checking the boot chain and available kernel features.

## Step 4: dynamic debug, if available

Check `/proc/dynamic_debug/control` and CONFIG_DYNAMIC_DEBUG. Search for actual callsites before enabling:
```sh
grep -Ei 'phy-mtk-tphy|xhci-mtk|xhci-hcd|usb/core/hub' /proc/dynamic_debug/control
```
Enable only narrow, relevant callsites. Save the prior enabled state and restore it after the test. Dynamic debug can perturb timing; compare with an uninstrumented run.

## Step 5: synchronize external actions

Use ftrace trace_marker if present to mark deliberate cable insertions:
```sh
echo 'F50_DATA_CONNECTED' > /sys/kernel/tracing/trace_marker
```
Record wall-clock timestamps separately. trace_marker cannot mark events that occurred before userspace was ready.

## Step 6: compare and interpret

Compare:
- first PHY init/power-on event;
- clock/reset/regulator ordering;
- xHCI start and root-hub registration;
- port power and port status-change events;
- USB2 and USB3 link states;
- connect-detect interrupt handling;
- port reset and enumeration;
- CDC-ECM binding and netdev creation.

The first absent event is not automatically the root cause. Confirm whether its prerequisite occurred and whether the event was observable in that kernel build.

## Safety

All commands above are read-only except mounting tracefs and enabling/disabling tracing/debug messages. Do not write PHY/xHCI register values or force link states. Stop if the trace causes instability or the port state changes unexpectedly.
