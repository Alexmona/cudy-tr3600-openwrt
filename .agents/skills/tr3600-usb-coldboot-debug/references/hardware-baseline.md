# TR3600 USB cold-boot: hardware and evidence baseline

Last consolidated from investigation notes: 2026-12-18. Reconfirm all conditions before relying on them in a new trial.

## Hardware and software

- Router: Cudy TR3600 v1, MediaTek MT7987B.
- USB device: ZTE F50, reported VID:PID 19d2:1353.
- F50 gadget modes reported: ECM, MTP.
- Router USB-A data port.
- Customized firmware: OpenWrt 25.12-SNAPSHOT, Linux 6.12.94.
- Vendor firmware: Cudy R126 2.5.19, Linux 5.4.281.

## Core symptom

- Vendor firmware reportedly detects F50 when F50 is connected before cold boot.
- Customized firmware often fails to detect F50 when it is connected before cold boot.
- Physical unplug/replug after router boot reportedly restores detection.
- Software reboot with F50 remaining powered/connected reportedly detects it.
- Do not conflate cold boot, software reboot, and physical replug; they are distinct conditions.

## Evidence ledger

### Failing cold boot, then no physical replug

File: `冷启动后未拔插F50.txt` (conversation file reference previously cited as turn202file1).
- lsusb showed only root hubs.
- No F50 device node and no eth2.
- cdc_ether, usbnet and rndis_host drivers were loaded.
- authorized_default=1.
- No downstream attach event in dmesg.
- Failure is before USB device enumeration.

### Successful physical unplug/replug

File: `冷启动后拔插F50一次.txt` (previous reference turn202file0).
- F50 appeared as 19d2:1353.
- lsusb -t reported SuperSpeed 5000M and cdc_ether binding.
- eth2 was created.
- Several USB Full-Speed/SuperSpeed connect/disconnect cycles preceded successful registration.
- Replug is a recovery trigger; exact mechanism remains unknown.

### Root-hub runtime PM check

Prior references: turn208file0, turn209file0.
- Root hubs showed runtime status suspended and power/control=auto.
- Forcing USB3 root hub power/control=on and waiting did not make F50 appear.
- No connect events appeared.
- Runtime PM alone is not supported as the root cause by this test.

### PHY and xHCI debugfs

Prior references: turn210file0 through turn213file0.
Paths:
- /sys/devices/platform/soc/11200000.usb/
- /sys/kernel/debug/usb/xhci/11200000.usb
- /sys/kernel/debug/phy/phy-soc:usb-phy@11c50000.0 (USB2)
- /sys/kernel/debug/phy/phy-soc:usb-phy@11c50000.1 (USB3)

Failed state observed on both PHY port views:
`0x0a0002a0 Powered Not-connected Disabled Link:RxDetect PortSpeed:0`

Successful reconnect state:
`PORT01 0x00001203 Powered Connected Enabled Link:U0 PortSpeed:4` (SuperSpeed).

This confirms the observed port state at the xHCI/PHY diagnostic layer; it does not identify why the state transition did not occur.

### Independently powered F50 and delayed data connection

Prior references: turn214file0 and turn216file0.
Sequence:
1. Power F50 independently using a splitter.
2. Wait for F50 startup.
3. Cold boot TR3600 with USB data disconnected.
4. Connect splitter data output to TR3600 after router boot.
- Still no F50 and no attach events in the recorded trial.
- F50 startup timing alone is not a sufficient explanation.
- Confirm exact splitter/cable wiring for future repetitions.

### Splitter tested on PC

- Windows detected F50 under Portable Devices and CDC ECM under Other devices with a warning icon, plus other warning/unknown interfaces.
- Supports that F50 plus splitter can establish a data connection to a PC.
- Does not prove the exact same cable path, port electrical behavior, or Linux host compatibility on TR3600.

### USB2 data cable

- F50 + splitter + USB2 data cable on TR3600 was still not detected.
- Weakens a SuperSpeed-only explanation, but does not prove USB2 PHY or cable path is healthy.

### USB flash drive control

Prior references: turn218file0 and turn221file1.
- User confirmed same TR3600 USB-A port used for F50 and flash drive.
- Fanxiang F202, USB ID 058f:6387.
- dmesg showed high-speed USB device enumeration and usb-storage binding; sda/sda1 appeared.
- PORT01 disconnected; PORT02 connected at High-Speed USB 2.0.
- Establishes that the port and general xHCI/USB host stack can enumerate a conventional USB storage device.
- Does not validate the F50/splitter/USB-C topology.

## EFUSE / T-PHY investigation

- Linux v6.12.94 upstream drivers/phy/mediatek/phy-mtk-tphy.c reads calibration nvmem cells (intr, rx_imp, tx_imp) but does not consume MT7987 auto_load_valid nvmem cells in the reviewed upstream implementation.
- phy_efuse_set() disables hardware EFUSE auto-load and applies software calibration values.
- mtk_phy_init() enables clocks, calls phy_efuse_set(), then initializes USB2 or USB3 PHY instance.
- mtk_phy_power_on(): USB2 path invokes u2_phy_instance_power_on() and slew-rate calibration; USB3 path lacks an equivalent explicit sequence in that function.
- MT7987 DTS has auto_load_valid nvmem properties:
  - USB2 validity bit at EFUSE offset 0x8cc, bit 0.
  - USB3 validity bit at EFUSE offset 0x8ee, bit 0.
- MediaTek-authored patch reviewed: 999-tphy-02-phy-mtk-tphy-add-auto-load-valid-check-mechanism.patch. It reads auto_load_valid and preserves hardware auto-load when valid; otherwise uses software calibration.
- Project combined patch on branch test/tr3600-usb2-autoload-ab: experiments/turboacc/usb3-auto-load-valid.patch. It explicitly covers USB2 and USB3.
- A patched candidate build exists, but a patch in the source is not evidence the hardware runtime condition is correct or that it fixes cold boot.

## Firmware candidate provenance (do not assume hardware fix)

Candidate from Actions run 50240008135:
- candidate tag: candidate-50240008135-1
- image SHA-256: de45d69b3a6a938eadf798f5e951c7b8a8eb9e339f9e1d82839e3eb4380412bc
- USB3 variant: patched
- This candidate did not solve cold boot according to subsequent user testing.

Candidate from Actions run 50450884106:
- candidate tag: candidate-50450884106-1
- checkpoint tag: checkpoint-50450884106-1-firmware
- image SHA-256: 3d20fa18dcb9de7a8c4e0fbb4983354e352b164a67d71bb6005337bee2549ea4
- Build compilation and checkpoint preservation succeeded.
- The original independent verification workflow failed due to an obsolete marker check. Later verification workflow dispatch attempts failed during checkpoint restore because the build recipe fingerprint did not match; do not label those as firmware compilation failures.
- Do not flash or treat as validated until independent verification is completed and a controlled hardware test is performed.

## Known source references

- Linux 6.12.94 T-PHY: https://github.com/gregkh/linux/blob/v6.12.94/drivers/phy/mediatek/phy-mtk-tphy.c
- MT7987 OpenWrt DTS pinned commit: https://github.com/openwrt/openwrt/blob/046aec0dccd90f5a156cb8e9725c121c81955dd3/target/linux/mediatek/dts/mt7987.dtsi
- MediaTek-authored EFUSE patch: https://github.com/chasey-dev/immortalwrt-mt798x-rebase/blob/6b6cb49719cc3ec228ee373fe767ddf48c525a70/target/linux/mediatek/patches-6.12/999-tphy-02-phy-mtk-tphy-add-auto-load-valid-check-mechanism.patch

## Open questions

1. What is the first boot-time event/state that differs between known-good vendor firmware and failing customized firmware?
2. Is VBUS present and stable at the F50 before, during, and after host initialization?
3. Are USB2 and USB3 PHYs initialized and powered in the expected order, with expected register state?
4. Does the MT7987 topmisc USB mode syscon at offset 0x218 match the vendor boot configuration?
5. Are xHCI clocks, resets, PHY handles, root-port power, and companion-port configuration equivalent?
6. Does a port status change interrupt occur on the failing cold boot?
7. Does early boot timing/order differ from post-boot replug recovery?
8. Which differences are causal rather than merely correlated?


## Archive received 2026-12-19 — router clock confirmed incorrect

Archive filename: `tr3600-usb-state-20260811-063304.tar.gz`.

The user clarified that the router system clock was incorrect. Therefore, the archive filename and router-generated timestamps are **not authoritative wall-clock capture times**. Do not use them to order this archive against other trials. For future experiments, use the synchronized PC clock as the primary wall-clock reference and preserve router/kernel-relative timestamps separately. The actual PC-side capture time for this historical archive has not been independently established; keep it chronologically unanchored.

Reported contents:
- Firmware: OpenWrt 25.12-SNAPSHOT, revision `r0-046aec0`.
- Kernel: Linux 6.12.94.
- `lsusb`: only USB2 and USB3 root hubs; no F50 VID:PID `19d2:1353`.
- No F50 CDC-ECM interface / `eth2`.
- xHCI debugfs port state: `Powered Not-connected Disabled Link:RxDetect`.
- Boot log reports `vbus` and `vusb33` supplies not found and dummy regulators used.
- `/proc/config.gz` unavailable.
- Tracing capability file empty in this capture. Because the collector only inspected existing tracefs/debugfs tracing paths and did not mount tracefs, this does not establish that tracing is disabled.
- Dummy-regulator messages do not establish physical VBUS voltage.
- The captured port state establishes the observed post-boot state, not the cause of missing connection detection.

Classification: observed archive contents; router timestamp is known unreliable and PC-side capture time is not established. Root cause remains unconfirmed.

## Diagnostic build instrumentation evidence — 2026-12-19

### Existing firmware configuration

The user-provided OpenWrt `config.full` was inspected. It is the OpenWrt build configuration, not the final Linux kernel `.config`. It explicitly selected:
- `CONFIG_KERNEL_DEBUG_FS=y`
- `# CONFIG_KERNEL_FTRACE is not set`
- `# CONFIG_KERNEL_DYNAMIC_DEBUG is not set`
- `# CONFIG_KERNEL_KPROBES is not set`

USB core, USB network/CDC-ECM, USB3, xHCI and MediaTek xHCI package selections were enabled. The exact final Linux kernel configuration still needs to be extracted from the matching build artifact.

### Diagnostic build attempt

- GitHub Actions run: `50488044054`.
- Branch: `diagnostic/tr3600-usb-tracing`.
- Selected profile: `diagnostic`.
- Selected USB3 variant: `baseline`.
- Stage: `tools` (fresh build; no resume checkpoint selected).
- At the last inspected status, the Tools and cross compiler job was in progress at “Prepare Linux compiler environment”; no firmware or tracing verification result was yet available.
- This run is a build attempt, not evidence that tracing is operational and not permission to flash the image.

The diagnostic profile currently enables kernel tracing-related build options and includes a final-kernel-config verifier. Early-boot activation, trace persistence and trace-quality acceptance are separate requirements described in `early-boot-tracing.md`; they are not yet demonstrated by this build configuration alone.
