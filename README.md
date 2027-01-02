<div align="center">

# OnePlus 13R · KernelSU Next · NMS · SUSFS

Custom kernel for **OnePlus 13R (CPH2645)** with KernelSU Next, SUSFS,
NoMount support and the NMS patch set.

**English** | [简体中文](README_zh.md)

[![Latest Release](https://img.shields.io/github/v/release/d1i1l/OnePlus-KsuNext_NMS?style=for-the-badge&logo=github&label=Latest%20Release&color=6C4AB6)](https://github.com/d1i1l/OnePlus-KsuNext_NMS/releases/latest)
[![Build](https://img.shields.io/github/actions/workflow/status/d1i1l/OnePlus-KsuNext_NMS/build-kernel-release.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=Build)](https://github.com/d1i1l/OnePlus-KsuNext_NMS/actions)
[![SUSFS](https://img.shields.io/badge/SUSFS-v2.4.0-C2410C?style=for-the-badge)](https://gitlab.com/simonpunk/susfs4ksu)

</div>

> [!WARNING]
> A custom kernel may affect hardware key attestation, Google Wallet tap-to-pay,
> Play Integrity, and banking apps. Unlocking the bootloader erases user data.
> Back up the stock `boot.img` and keep fastboot access before flashing.

## Compatibility

| Target | Value |
|---|---|
| Device | OnePlus 13R |
| Model | CPH2645 |
| SoC | Qualcomm Snapdragon 8 Gen 3 (`SM8650`, `pineapple`) |
| Kernel | OnePlus Android common 6.1.157 |
| Android | Android 14 / 16 build source |

This repository maintains the OnePlus 13R build only. Do not flash it on
another model or a kernel image without an OP13r-specific build.

## Download

[Latest release](https://github.com/d1i1l/OnePlus-KsuNext_NMS/releases/latest) ·
[All releases](https://github.com/d1i1l/OnePlus-KsuNext_NMS/releases)

Use the `AK3_OP13r_*.zip` and matching `KernelSU_Next_*.apk` from the same
release. Any NoMount or Re-Kernel assets are optional and may be downloaded
separately.

## Included

| Area | Features |
|---|---|
| Root and hiding | KernelSU Next, SUSFS, NoMount support |
| Optional modules | Re-Kernel and VPNHide components where supplied |
| Scheduler | BORE, ADIOS, Sultan FAIR/PELT and critical-task fixes |
| Memory | MGLRU, reclaim, OOM and allocation fixes |
| Storage and power | F2FS/EROFS fixes, UFS, runtime-PM, cpuidle and suspend fixes |
| Network | BBRv3, ECN, WireGuard, IP sets, IPv6 NAT and TTL |
| Android | NTSync, Droidspaces and Baseband Guard |
| Build | AutoFDO and MLGO where enabled by the release |
| Security | Upstream CVE backports and stock vendor-module KMI checks |

Some options require the matching userspace app or module. Kernel features
do not guarantee higher FPS, longer battery life or faster app launches.
Read [feature notes](docs/features.md) and [CVE notes](docs/cve.md) for details.

## Installation

You need an unlocked bootloader, a stock `boot.img` backup and
[Kernel Flasher](https://github.com/fatalcoder524/KernelFlasher/releases).

1. Download the OP13r kernel ZIP and matching manager APK.
2. Flash the ZIP with Kernel Flasher, install the APK and reboot.
3. If NoMount modules are used, install the matching NoMount Suite module.
4. If the device does not boot, restore the stock boot image with fastboot.

An OTA or firmware update can restore or replace the stock kernel. Reinstall a
compatible release after updating.

## Build and documentation

This project is a fork of
[Bouteillepleine/OnePlus-KsuNext_NMS](https://github.com/Bouteillepleine/OnePlus-KsuNext_NMS).
For a one-device build, use the GitHub Actions workflow with
`op_target_model=OP13r` and the Android 14 kernel selector. The
[OP13r build instructions](docs/building.md) cover the required workflow
options and local build prerequisites.

- [Build instructions for OP13r](docs/building.md)
- [Feature notes](docs/features.md)
- [Security backports](docs/cve.md)
- [ADIOS benchmark](docs/adios-benchmark.md)
- [Compatibility matrix](compatibility.md)

## Credits and license

Forked from [Bouteillepleine/OnePlus-KsuNext_NMS](https://github.com/Bouteillepleine/OnePlus-KsuNext_NMS)
and based on [WildKernels OnePlus KernelSU/SUSFS](https://github.com/WildKernels/OnePlus_KernelSU_SUSFS),
OnePlus open-source kernel releases and Linux stable backports.

Kernel patches are licensed under [GPL-2.0](LICENSE). NoMount Suite and
Re-Kernel remain separate projects with their own licenses.
