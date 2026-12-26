#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
lock=$(realpath "${1:-sources.lock.json}")
mkdir -p logs
python3 scripts/sources.py checkout --lock "$lock"
cd work/openwrt
./scripts/feeds update -a
cd ../..
python3 scripts/sources.py stage-mwan3 --lock "$lock"
cd work/openwrt
./scripts/feeds update -a -i
./scripts/feeds install -a
# This unused LuCI app introduces a recursive WeeChat Kconfig dependency.
./scripts/feeds uninstall luci-app-weechat
cd ../..
python3 scripts/sources.py stage --lock "$lock"
install -Dm755 tools/ow-firmware-update.sh work/openwrt/files/usr/sbin/ow-firmware-update
cp -a luci/root/. work/openwrt/files/
mkdir -p work/openwrt/files/etc
python3 scripts/sources.py id --lock "$lock" > work/openwrt/files/etc/ow-firmware-release
{
  cat work/openwrt/files/etc/ow-firmware-release
  python3 scripts/sources.py name --lock "$lock"
} > work/openwrt/files/etc/ow-firmware-name
cp config/x86-64.config work/openwrt/.config
cd work/openwrt
make defconfig
python3 ../../scripts/verify.py config .config
make download -j8 2>&1 | tee ../../logs/download.log
# OpenWrt's actual preparation/compile applies all ordered patch series.
# Success of file staging alone never means compatibility.
make -j"${BUILD_JOBS:-2}" V=s 2>&1 | tee ../../logs/build.log
if grep -Ei 'with fuzz|Hunk #[0-9]+ FAILED|Reversed \(or previously applied\) patch' ../../logs/build.log; then
  echo 'Patch/build anomaly requires review' >&2
  exit 1
fi
if find build_dir -name '*.rej' -print -quit | grep -q .; then
  echo 'Rejected patch found' >&2; exit 1
fi
cd ../..
python3 scripts/verify.py artifacts "$lock"
