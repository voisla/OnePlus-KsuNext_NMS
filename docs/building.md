# Building for OnePlus 13R

This guide is for the OnePlus 13R build in this repository: model `CPH2645`,
SoC `SM8650` / `pineapple`, OnePlus Android common kernel `6.1.157`.

This repository is a fork of
[Bouteillepleine/OnePlus-KsuNext_NMS](https://github.com/Bouteillepleine/OnePlus-KsuNext_NMS).
The upstream build workflow supports many OnePlus models; OP13r-specific
settings must be selected explicitly.

## GitHub Actions build

Open **Actions → Build and Release OnePlus Kernels → Run workflow** in your
fork and use these OP13r settings:

| Option | Recommended OP13r value |
|---|---|
| `op_model` | `android14-6.1` |
| `op_target_model` | `OP13r` |
| `ksu_options` | `[{"type":"KSUN","hash":"pinned"}]` |
| `susfs_ref` | `pinned` |
| `optimize_level` | `O2` |
| `enable_mlgo` | Enabled |
| `enable_afdo` | Enabled |
| `mirror_toolchains` | Enabled on the first run |
| `same_firmware_kernels` | Disabled unless an extra kernel build is wanted |

Leave `op_target_model` exactly as `OP13r` to select the OP13r configuration
from `configs/OP13r.json`. Do not replace it with a broader prefix such as
`OP13` unless you intentionally want to build additional models.

For the pinned KernelSU Next and SUSFS versions, keep `ksu_options` and
`susfs_ref` as the pinned pair:

```json
[{"type":"KSUN","hash":"pinned"}]
```

`hash` may also name a KernelSU Next branch or a 40-character SHA. Use a
matching SUSFS fix set; incompatible newer SUSFS refs can make the build
fail.

Enable `make_release` only after verifying the build output. A release build
publishes GitHub assets and should use a unique `version_tag`, for example
`v31`.

## Build artifacts

The OP13r workflow normally produces:

- `AK3_OP13r_*.zip` for Kernel Flasher
- `KernelSU_Next_*.apk` for the matching userspace manager
- Optional `ReKernel_OP13r_*.zip` when the Re-Kernel module is enabled

Only flash the artifact whose name and build notes explicitly identify
OnePlus 13R.

## Local prerequisites

The repository's GitHub Actions workflow is the maintained build path.
Local building requires the repository's Android kernel tools, the pinned
Clang toolchain and the source manifest selected by
`configs/OP13r.json`. Do not substitute a local kernel config or another
device manifest: those changes can alter ABI, UFS, scheduler and vendor-module
compatibility.

`susfs_ref` picks the [susfs4ksu](https://gitlab.com/simonpunk/susfs4ksu)
ref. `pinned` uses the commits in [`.github/pins.json`](../.github/pins.json),
`auto` follows the matching GKI branch, and `off` removes SUSFS. Pinned refs
and the KernelSU Next pair should be updated together.
