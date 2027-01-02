# OnePlus 13R · KernelSU Next · NMS · SUSFS

**[English](README.md)** | 简体中文

这是一个仅面向 **OnePlus 13R（CPH2645，SM8650 / `pineapple`）** 的内核 fork，基于 [WildKernels OnePlus KernelSU/SUSFS](https://github.com/WildKernels/OnePlus_KernelSU_SUSFS)，内核源码基线为 OnePlus Android common 6.1.157。本仓库不声明支持其他机型。

> [!WARNING]
> 自定义内核可能影响硬件密钥认证、Google Wallet、Play Integrity STRONG 或银行应用。解锁 Bootloader 会清除数据。刷入前备份原厂 `boot.img`，并确认可进入 fastboot。

**[下载 OnePlus 13R 最新版本](https://github.com/voisla/OnePlus-KsuNext_NMS/releases/latest)** · [全部版本](https://github.com/voisla/OnePlus-KsuNext_NMS/releases)

请使用同一 Release 中的 `AK3_OP13r_…zip` 和对应的 `KernelSU_Next_…apk`。

## 当前功能

- KernelSU Next、SUSFS；内核支持 NoMount，需另装对应的 NoMount Suite 模块。
- BORE、ADIOS；Sultan FAIR/PELT 调度优化；MGLRU 与内存回收修复。
- BBRv3/ECN、WireGuard、IP sets、IPv6 NAT、TTL。
- NTSync、Droidspaces、Baseband Guard；可选 Re-Kernel、VPNHide。
- AutoFDO、MLGO、ThinLTO/O3（以对应 Release 的构建配置为准）。
- F2FS、EROFS、UFS、workqueue、定时器及多项上游安全修复。

这些改动不保证提升帧率或续航；实际效果需在同一台设备和相同负载下测试。[完整功能说明和 v1–v30 历史](README.md#version-history)。

## 版本历史说明

仓库保存了 v10–v12 和 v16–v30 的发布记录。v13 因启动循环问题撤回；v1–v9、v14–v15 在当前仓库中没有归档的 Release 标签或说明，不能可靠地补写其功能。

v30 尚未有真机验证记录；项目笔记记录 v28 和 v26 已在设备上测试。请先阅读对应 Release 的说明，再决定是否升级。

## 安装

1. 解锁 Bootloader 并备份原厂 `boot.img`。
2. 从上方 Release 下载 OP13R 内核 ZIP 和匹配的管理器 APK。
3. 使用 [Kernel Flasher](https://github.com/fatalcoder524/KernelFlasher/releases) 刷入 ZIP，安装 APK 后重启。
4. 使用 NoMount 时，再安装同一 Release 附带的 NoMount Suite 模块。无法启动时通过 fastboot 恢复原厂 boot 镜像。

OTA 会恢复原厂内核；系统升级后需重新刷入兼容版本。更多内容见[英文首页](README.md)与[构建说明](docs/building.md)。

## 许可证与致谢

本 fork 基于 [WildKernels](https://github.com/WildKernels/OnePlus_KernelSU_SUSFS)、OnePlus 开源内核及 Linux stable 修复，并使用 KernelSU Next、SUSFS、NoMount、BORE、ADIOS 等项目。内核补丁采用 [GPL-2.0](LICENSE)；NoMount Suite 使用其[独立许可证](https://github.com/Bouteillepleine/NoMount-Suite)。
