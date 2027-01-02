# OnePlus 13R feature notes

These notes describe this fork's OnePlus 13R target only: CPH2645 / SM8650, OnePlus Android common 6.1.157.

- **KernelSU Next and SUSFS:** root and filesystem-hiding support. A custom kernel can affect hardware key attestation and Play Integrity; this project does not promise to restore either.
- **NoMount:** kernel support is built in, but the matching NoMount Suite module is required to use it. Without a metamodule, KernelSU root works but modules that overlay `system/` are not mounted.
- **Re-Kernel:** a separate optional KernelSU module for waking apps frozen by NoActive/Freezeit; it is not part of the kernel image.
- **VPNHide:** opt-in and requires its matching userspace daemon and LSPosed app. The kernel patch alone does not hide VPN state. Do not enable it without the userspace component.
- **Schedulers:** BORE is enabled and ADIOS is the default block I/O scheduler. ADIOS can be changed at runtime through `/sys/block/<dev>/queue/scheduler`; BORE remains enabled on this 6.1 build.
- **Sultan FAIR/PELT:** placement changes and a 16 ms PELT half-life aim to update load estimates more quickly. They change scheduler behavior and are not a measured FPS or battery guarantee.
- **MGLRU:** enabled in the OP13r configuration, with fixes for reclaim races and cgroup dirty-folio throttling.
- **Power and storage:** runtime-PM/cpuidle fixes, UFS Auto Hibern8 clock requests, alarm-aware suspend handling, and F2FS/EROFS improvements. Charging policy, display, and GPU behavior are controlled by vendor modules/firmware and are not generally changed by these Image-only kernel builds.
- **Android integration:** NTSync, Droidspaces, and Baseband Guard are included in the OP13r configuration. The build checks exported-symbol KMI against the stock vendor ABI.
- **Compiler profile:** OP13r builds use AutoFDO/MLGO and ThinLTO/O3 when configured by the release. Experimental compiler flags can regress bootability; v13 was removed after a bootloop caused by `-mtune=cortex-a720`.
- **Security fixes:** the 6.1 security list tracks upstream CVE backports. Fixes are applied only when the vendor source does not already contain them; see [the list](cve.md).
- **After v30 — Sultan schedutil:** a separate source backport for the 6.1.157 OP13r tree allows pending frequency updates to be amended, rate-limits frequency decreases when frequency-invariant utilization is available, may choose a nearby lower frequency step, and sets a 2000 us default rate limit. It is not part of the v30 release image, is not a runtime toggle, and has not been A/B tested on-device. Its performance and battery effects are unknown.

No tuning here is a promise of longer battery life. Compare builds on the same device, firmware, workload, and thermal conditions before drawing conclusions.
