<div align="center">

# OnePlus 13R · KernelSU Next · NMS · SUSFS

An independent OnePlus 13R kernel fork based on the [WildKernels OnePlus KernelSU/SUSFS project](https://github.com/WildKernels/OnePlus_KernelSU_SUSFS). This repository is for **OnePlus 13R only**: CPH2645, Snapdragon 8 Gen 3 (SM8650 / `pineapple`), Android common 6.1.157.

KernelSU Next root, SUSFS, optional NoMount and Re-Kernel modules, BORE/ADIOS, MGLRU, upstream security fixes, and device-specific scheduler, memory, storage, and power-management work.

**English** | [简体中文](README_zh.md)

[![Latest Release](https://img.shields.io/github/v/release/voisla/OnePlus-KsuNext_NMS?style=for-the-badge&logo=github&label=Latest%20Release&color=6C4AB6)](https://github.com/voisla/OnePlus-KsuNext_NMS/releases/latest)
[![Build](https://img.shields.io/github/actions/workflow/status/voisla/OnePlus-KsuNext_NMS/build-kernel-release.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=Build)](https://github.com/voisla/OnePlus-KsuNext_NMS/actions)
[![SUSFS](https://img.shields.io/badge/SUSFS-v2.4.0-C2410C?style=for-the-badge)](https://gitlab.com/simonpunk/susfs4ksu)

</div>

> [!WARNING]
> A custom kernel can break hardware key attestation, Google Wallet tap-to-pay, Play Integrity STRONG, or banking apps. Unlocking the bootloader wipes user data. Back up the stock `boot.img` and keep a way back to fastboot before flashing. Use only a release explicitly built for the OnePlus 13R.

## Download

[Latest OnePlus 13R release](https://github.com/voisla/OnePlus-KsuNext_NMS/releases/latest) · [All releases](https://github.com/voisla/OnePlus-KsuNext_NMS/releases)

Use the `AK3_OP13r_…zip` and the matching `KernelSU_Next_…apk` from the same release. The optional NoMount and Re-Kernel modules, when provided, are separate downloads.

## Device and source

| Item | OnePlus 13R build |
|---|---|
| Device | OnePlus 13R, model CPH2645 |
| SoC | Qualcomm SM8650, `pineapple` |
| Kernel source base | OnePlus Android common 6.1.157 |
| Build target | Device-specific OP13r configuration |
| Upstream lineage | Fork of [WildKernels/OnePlus_KernelSU_SUSFS](https://github.com/WildKernels/OnePlus_KernelSU_SUSFS) |

This fork is intentionally scoped to the OnePlus 13R; no other model is maintained here.

## Features in the OnePlus 13R build

| Area | Included features |
|---|---|
| Root and modules | KernelSU Next; SUSFS; NoMount support built into the kernel (install the matching NoMount Suite module to use it); optional Re-Kernel module |
| CPU scheduling | BORE; ADIOS I/O scheduler; Sultan FAIR/PELT placement changes, including 16 ms PELT half-life; Binder thread locality/critical-task improvements |
| Memory | MGLRU enabled; MGLRU and reclaim/OOM fixes; faster allocation and reduced reclaim work for critical tasks |
| Power and storage | Runtime-PM and cpuidle fixes; UFS Auto Hibern8 clock requests; alarm-aware suspend handling; F2FS and EROFS fixes and optimizations; timer/workqueue improvements |
| Network | BBRv3 and ECN; WireGuard; IP sets; IPv6 NAT; TTL target |
| Android integration | NTSync; Droidspaces; Baseband Guard; optional VPNHide and Re-Kernel components |
| Build optimization | AutoFDO, MLGO, ThinLTO and O3 where enabled by the release build |
| Security and reliability | 43 listed CVE backports for 6.1, applied only when the vendor source lacks the fix; device-specific kernel fixes; stock vendor-module KMI check |

Some features are optional, build-time only, or only active when the matching userspace component is installed. See [feature notes](docs/features.md), [security fixes](docs/cve.md), and [build instructions](docs/building.md).

**Battery and performance:** these changes target specific kernel paths; they do not guarantee higher FPS, faster app launches, or longer battery life. The kernel does not replace the OnePlus GPU, display, or charging vendor modules. Results need to be tested on the same phone, firmware, workload, and thermal conditions.

<a id="version-history"></a>

## Release history: v1–v30

The history below summarizes documented additions, not a promise that every old build is still safe or available. Release tags and notes in this repository begin at v10; v13 was removed after a bootloop, and there are no archived release records here for v1–v9 or v14–v15.

| Version | Main additions |
|---|---|
| v1–v9 | No release tags or notes are archived in this repository, so their changes cannot be reliably listed. |
| v10 | Recorded baseline: OnePlus 13R, kernel 6.1.157, KernelSU Next, SUSFS/NoMount, VPNHide and Re-Kernel support, BORE, ADIOS, AutoFDO, MLGO, ThinLTO and O3. |
| v11 | Power-management and idle-state fixes: PCI runtime-PM wakeup handling, xHCI platform autosuspend, cpuidle/TEO corrections. |
| v12 | Runtime-PM race and synchronization fixes; unbound PM workqueue; less tick/nohz IRQ work; F2FS memory/extent improvements; network batching and PCI ASPM fixes. |
| v13 | Removed: the experimental `-mtune=cortex-a720` build flags caused a bootloop. Do not use this build. |
| v14–v15 | No release tags or notes are archived in this repository. |
| v16 | CTABS Binder thread selection: prefer a waiting thread near the caller's CPU/cluster. |
| v17 | Stable safety fixes across networking, workqueues, block, memory/TLB, migration and F2FS, including use-after-free and bounds fixes. |
| v18 | Freezable epoll waits; UFS Auto Hibern8 clock-request support; IPv4 route handling fix. |
| v19 | Alarm-aware suspend: avoid unnecessary suspend/resume work near an imminent alarm and shorten aborted-suspend wake locks. |
| v20 | 155 stable-kernel fixes spanning BPF, tracing, networking, memory management, filesystems, keys, locking and block I/O. |
| v21 | FastRPC memory-safety fixes; optional DSP polling support; cache maintenance for non-coherent platforms. Polling is off by default. |
| v22 | Sultan scheduler placement and faster PELT response; F2FS dentry-leak fix and periodic GC plug flushing. |
| v23 | MGLRU/reclaim race fixes, including preventing a folio or moving memcg from hiding reclaimable generations and reducing premature OOM. |
| v24 | F2FS `atomic_inode` use-after-free fix. |
| v25 | PPS charging protocol support for compatible chargers; freezer, workingset, EROFS reserve-pool and ARM64 TLBI fixes; additional CVE coverage. |
| v26 | RCU cleanup and Binder wakeup/priority improvements for critical tasks. |
| v27 | Faster page-allocation paths and less slab shrinking/compaction for critical tasks, targeting responsiveness under memory pressure. |
| v28 | Scheduler load-balance, tick/hrtimer and workqueue improvements; V4L2/HEVC validation and dma-buf fixes. The media fixes are correctness/security work, not a video battery-life claim. |
| v29 | MGLRU dirty-folio accounting and cgroup-v1 writeback throttling to reduce reclaim stalls and premature OOM; more scheduler, runtime-PM, workqueue and media fixes. |
| v30 | Unbound RCU workers; stack buffers for small kernfs writes; F2FS hole-punch/checkpoint fixes; ARM64 `memcmp` optimization; more stable memory, block and networking fixes. |

### After v30

The source branch has a separate Sultan schedutil tuning backport for the OnePlus 13R 6.1.157 tree. It permits pending frequency updates to be amended, rate-limits frequency decreases when frequency-invariant utilization is available, may select a nearby lower frequency step, and sets a 2000 us default rate limit. **It is not part of the v30 release image and has not been A/B tested on-device; its effect on performance and battery life is unverified.**

The v30 release itself has not been verified on-device. The project notes report v28 and v26 as tested; check each release's notes before upgrading.

## Installation

You need an unlocked bootloader, a backup of the stock `boot.img`, and [Kernel Flasher](https://github.com/fatalcoder524/KernelFlasher/releases).

1. Download the OnePlus 13R kernel ZIP and matching manager APK from the [latest release](https://github.com/voisla/OnePlus-KsuNext_NMS/releases/latest).
2. Flash the ZIP with Kernel Flasher and install the matching manager APK.
3. If you use NoMount, install the matching NoMount Suite module from the same release. Without a metamodule, KernelSU root works, but modules that overlay `system/` will not be mounted.
4. Reboot. If the device does not boot, restore the stock boot image from fastboot.

An OTA restores the stock kernel; reinstall a compatible kernel release after updating. See [NoMount Suite](https://github.com/Bouteillepleine/NoMount-Suite) and [full build instructions](docs/building.md).

## Credits and license

This fork builds on [WildKernels](https://github.com/WildKernels/OnePlus_KernelSU_SUSFS), OnePlus's open-source kernel, Linux stable backports, KernelSU Next, SUSFS, NoMount Suite, BORE, ADIOS, BBRv3, and the developers credited in individual patches.

Kernel patches are licensed under [GPL-2.0](LICENSE). NoMount Suite is a separate project with [its own license](https://github.com/Bouteillepleine/NoMount-Suite).
