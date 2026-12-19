# Initial source and instrumentation gap report

Date: 2026-12-19
Repository source lock: `sources.json`
OpenWrt source commit: `046aec0dccd90f5a156cb8e9725c121c81955dd3`
Kernel source: Linux `6.12.94`, archive SHA-256 recorded in `experiments/turboacc/sources.json`
Board: `mt7987b-cudy-tr3600-v1.dts`

## 1. Confirmed source facts

### Board DTS

At the pinned OpenWrt commit, the TR3600 board DTS explicitly enables:
- `&ssusb { status = "okay"; }`
- `&tphyu3port0 { status = "okay"; }`

It does not override the USB2 PHY node in the board file. The inherited MT7987 SoC DTSI defines:
- USB2 PHY `tphyu2port0` at `0x11c50000`, reference clock `CLK_INFRA_USB_UTMI_CK_P1`, `auto_load_valid`, NVMEM cells `intr` and `auto_load_valid`.
- USB3 PHY `tphyu3port0` at `0x11c50700`, reference clock `CLK_INFRA_USB_PIPE_CK_P1`, `auto_load_valid`, NVMEM cells `intr`, `rx_imp`, `tx_imp`, and `auto_load_valid`; syscon property `mediatek,syscon-type = <&topmisc 0x218 0>`.
- xHCI controller `ssusb` at `0x11200000`, compatible `mediatek,mt7987-xhci` / `mediatek,mtk-xhci`, IRQ 172, five named clocks (`sys_ck`, `xhci_ck`, `ref_ck`, `mcu_ck`, `dma_ck`), both USB2 and USB3 PHY references, `mediatek,u3p-dis-msk = <0x0>`, and `usb2-lpm-disable`.

The SoC DTSI leaves the xHCI controller and USB3 PHY disabled by default; the TR3600 board DTS enables them. This is expected device-tree enablement, not evidence that initialization succeeds.

### Kernel config evidence

The pinned Mediatek Filogic `config-6.12` fragment explicitly contains `CONFIG_PHY_MTK_TPHY=y` and `CONFIG_USB_SUPPORT=y`. It does not explicitly list the tracing options searched (`CONFIG_TRACING`, `CONFIG_TRACEPOINTS`, `CONFIG_FUNCTION_TRACER`, `CONFIG_DYNAMIC_FTRACE`, `CONFIG_FUNCTION_GRAPH_TRACER`, `CONFIG_KPROBES`, `CONFIG_DEBUG_FS`, `CONFIG_DYNAMIC_DEBUG`). This fragment is not the final merged kernel config, so their absence here does NOT prove tracing is disabled. The actual router's `/proc/config.gz` or exact build `.config` is required.

### T-PHY source, Linux v6.12.94

In the reviewed upstream file `drivers/phy/mediatek/phy-mtk-tphy.c`:
- `mtk_phy_init()` enables the instance reference clocks, calls `phy_efuse_set()`, then runs USB2 or USB3 instance initialization.
- `mtk_phy_power_on()` has an explicit USB2 path invoking `u2_phy_instance_power_on()` and `hs_slew_rate_calibrate()`; it has a PCIe path but no equivalent USB3 branch in this callback.
- `phy_efuse_get()` reads software calibration cells when enabled. The reviewed upstream implementation does not consume the DT `auto_load_valid` cell.
- T-PHY probe calls `phy_efuse_get()` while creating each PHY instance.

The project's `experiments/turboacc/usb3-auto-load-valid.patch` adds an auto-load-valid check for USB2 and USB3. It is installed by `experiments/turboacc/integrate_openwrt.py` as `target/linux/mediatek/patches-6.12/9999-tr3600-usb3-auto-load-valid.patch` only when the build variant is `patched`. The standard OpenWrt pinned patch directory listing does not contain this project-specific patch by default.

### xHCI source, Linux v6.12.94

In reviewed `drivers/usb/host/xhci-mtk.c`:
- `xhci_mtk_probe()` obtains bulk regulators named `vbus` and `vusb33`, obtains optional clocks, enables runtime PM, enables regulators and clocks, calls `device_reset_optional()`, maps MAC/IPPPC registers, then calls `usb_add_hcd()` for the primary HCD and, where needed, the shared USB3 HCD.
- `xhci_mtk_host_enable()` powers on the host IP and enables U3 ports according to the disable mask.
- The visible probe path is therefore a promising instrumentation target for regulator/clock/reset/host-start order.
- In the inspected portion of this driver, PHY lifecycle calls are not directly visible; trace the generic PHY consumer path and determine whether another glue layer powers the PHYs. Do not assume the call sequence from DTS alone.

### Project-local changes

- `patches/cudy-tr3600-v1-fixes.patch` changes LEDs, fan PWM, Wi-Fi MAC offsets and thermal/fan configuration. It contains no USB PHY or xHCI changes.
- The project USB auto-load patch is maintained separately under `experiments/turboacc`.
- `scripts/kernel_audit.py` validates kernel/DTB bytes against an audited baseline; it is an image-integrity comparison, not a USB runtime diagnostic.
- `scripts/verify.py` checks image contents, required packages and the selected EFUSE patch marker in the compiled `phy-mtk-tphy.o`; it does not prove runtime PHY state, boot sequencing, xHCI port change interrupts, or F50 enumeration.
- No dedicated cold-boot ftrace capture script or boot-time trace configuration was found in the inspected project `scripts/` and `experiments/turboacc/` trees.

## 2. Current evidence gaps

1. No full final kernel config from the actual failing router has been captured in the current investigation cycle.
2. No trace starts early enough to capture PHY and xHCI probe on the failing cold boot.
3. No paired boot timeline exists for vendor firmware and customized firmware.
4. No measurement establishes VBUS voltage or stability at the F50 during the cold-boot window.
5. No verified live DTB comparison has been captured from both firmwares.
6. No source audit has yet completed the generic PHY consumer and MTK xHCI host-enable call chain across both exact kernel versions.
7. The F50/splitter/cable data path has not been proven electrically identical between the PC control and TR3600 test.

## 3. Leading diagnostic priorities (not conclusions)

Priority A: capture early boot state and determine trace support. Without early tracing or equivalent instrumentation, probe-time order cannot be reconstructed after boot.

Priority B: inspect the actual final kernel config and available ftrace functions/events on the failing router. The pinned config fragment alone cannot answer whether ftrace is available.

Priority C: compare the exact MTK xHCI probe/host-enable and generic PHY consumer sequences against the vendor 5.4.281 source. The DTS indicates the host uses both USB2 and USB3 PHYs and multiple clocks; their runtime ordering is not yet established.

Priority D: obtain a VBUS measurement or a non-invasive power observation during cold boot. This is not settled by the software port state.

## 4. Next user-side capture

Run the read-only collector in `tools/collect-state.sh` on the currently failing customized firmware, once with F50 attached before cold boot and without replugging. Save the generated tarball. If it shows no ftrace support, do not patch immediately; next design a diagnostic-only early-boot tracing build. If ftrace is available, collect the supported function/event inventory first, then prepare early boot tracing.

Do not run this collector after replug if the objective is the failing cold-boot state. Capture the failure before any action that changes the port state.
