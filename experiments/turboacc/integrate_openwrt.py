"""Install the paired experimental WED/NAT/TurboACC sources into pinned OpenWrt.

This edits a compiler source tree only. It does not contact a router, enable
WED on a running system, flash an image, or claim hardware verification.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
from prepare_package import prepare

HERE=Path(__file__).resolve().parent
LOCK=json.loads((HERE/'sources.json').read_text())


def sync_usb3_variant_patch(source, variant, replace_patches=False):
    """Install the selected USB3 patch, or remove a stale managed patch."""
    relative = 'target/linux/mediatek/patches-6.12/9999-tr3600-usb3-auto-load-valid.patch'
    target = Path(source) / relative
    patch = HERE / 'usb3-auto-load-valid.patch'
    if variant == 'patched':
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and (not target.is_file() or target.read_bytes() != patch.read_bytes()) and not replace_patches:
            raise RuntimeError('Refusing to overwrite a different patch: ' + relative)
        shutil.copyfile(patch, target)
        return {'path': relative, 'sha256': hashlib.sha256(patch.read_bytes()).hexdigest()}
    if target.exists():
        if not target.is_file():
            raise RuntimeError('Managed USB3 patch path is not a regular file: ' + relative)
        target.unlink()
    return None


def integrate(source, replace_patches=False):
    source=Path(source).resolve()
    if not (source/'target/linux/mediatek/dts/mt7987b-cudy-tr3600-v1.dts').is_file():
        raise RuntimeError('TR3600 board source is missing')
    if LOCK['kernel']['sha256'] not in (source/'target/linux/generic/kernel-6.12').read_text():
        raise RuntimeError('Kernel source version/hash differs')
    if LOCK['mt76_commit'] not in (source/'package/kernel/mt76/Makefile').read_text():
        raise RuntimeError('mt76 version differs')
    if 'PKG_VERSION:='+LOCK['backports']['version'] not in (source/'package/kernel/mac80211/Makefile').read_text():
        raise RuntimeError('mac80211 backports version differs')
    variant_file=HERE.parents[1]/'build-variant.json'
    variant=json.loads(variant_file.read_text()).get('usb3_variant','baseline') if variant_file.is_file() else 'baseline'
    if variant not in {'baseline','patched'}:
        raise RuntimeError('Unknown USB3 A/B variant: '+str(variant))
    paths={
        'bcm-fullcone-6.12-experimental.patch':'target/linux/generic/hack-6.12/9998-tr3600-fullcone.patch',
        'mt7987-wed-kernel.patch':'target/linux/mediatek/patches-6.12/9998-tr3600-wed.patch',
        'mt7987-wed-mt76.patch':'package/kernel/mt76/patches/9998-tr3600-wed.patch',
    }
    usb3_autoload_patch = sync_usb3_variant_patch(source, variant, replace_patches)
    for name,relative in paths.items():
        target=source/relative;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and target.read_bytes()!=(HERE/name).read_bytes() and not replace_patches:raise RuntimeError('Refusing to overwrite a different patch: '+relative)
        shutil.copyfile(HERE/name,target)
    prepare(source/'package/custom/luci-app-turboacc-mtk')
    values={
        'CONFIG_TARGET_mediatek':'y','CONFIG_TARGET_mediatek_filogic':'y',
        'CONFIG_TARGET_mediatek_filogic_DEVICE_cudy_tr3600-v1':'y',
        'CONFIG_PACKAGE_luci':'y','CONFIG_PACKAGE_luci-app-turboacc-mtk':'y',
        'CONFIG_PACKAGE_kmod-nft-offload':'y','CONFIG_PACKAGE_kmod-nf-conntrack-netlink':'y',
        'CONFIG_PACKAGE_luci-app-tr3600-acceleration':'n',
    }
    cfg=source/'.config';text=cfg.read_text() if cfg.exists() else ''
    for name,value in values.items():
        text=re.sub(r'^(?:'+re.escape(name)+r'=.*|# '+re.escape(name)+r' is not set)\n?','',text,flags=re.M)
        text+=('# '+name+' is not set' if value=='n' else name+'='+value)+'\n'
    cfg.write_text(text)
    manifest={
        'kernel':LOCK['kernel']['version'],'mt76_commit':LOCK['mt76_commit'],
        'usb3_autoload_variant':variant,
        'usb2_autoload_validity_check': variant == 'patched',
        'usb3_autoload_patch':usb3_autoload_patch,
        'patches':{relative:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name,relative in paths.items()},
        'hardware_runtime_verified':False,
        'wed_parameter_for_later_controlled_hardware_test':'options mt7996e wed_enable=1',
        'live_router_changes':False,
    }
    (source/'acceleration-port-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    installed=source/'package/custom/luci-app-turboacc-mtk/root/usr/share/turboacc/port-manifest.json'
    installed.parent.mkdir(parents=True,exist_ok=True)
    installed.write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('openwrt_source');args=parser.parse_args()
    print(json.dumps(integrate(args.openwrt_source),indent=2))
