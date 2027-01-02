# OP13r (6.1.157): проверка AutoFDO, ADIOS и присланных кандидатов

Отчёт от 31.12.2026 к релизу **v23** (342 extra-патча, 0001–0352). Все проверки ниже — без телефона: по логу CI, эталонному конфигу, собранному Image и применению патчей к вендорным файлам.

## 1. AutoFDO, ADIOS, BORE, MLGO — работают и не конфликтуют

**Лог успешной сборки v23 (CI run 53014709830, head 759a7da):**
- AutoFDO: профиль проверен — AOSP android16-6.12 GKI profile, 4085062 байт, sha256 `a352787f…c879fa`; установлен в `gki/aarch64/afdo/`; `BK_AFDO: true`; `CONFIG_AUTOFDO_CLANG=y`; компилятор `clang 19.1.2` (ZyC, `+pgo +lto +mlgo +polly`); предупреждений и ошибок по AutoFDO/ADIOS/MLGO нет.
- ADIOS: `enable_adios: true`, `FP_ADIOS: true`, `opt=O3 mlgo=true afdo=true adios=true bore=true/true`. Шаг «Add ADIOS I/O Scheduler» применил `adios_ioscheduler_6.1.patch` (block/Kconfig.iosched, block/Makefile, block/elevator.c, новый block/adios.c), `block/adios.o` собрался; итог: `BORE: ✅ active at boot · ADIOS: ✅ default`.
- MLGO включён (по умолчанию `true`), флаги сборки не менялись: O3, Thin LTO, `unicode: false`.

**Эталонный конфиг `.github/known-good/OP13r.config`** (CI-шаг Config gate сравнивает с ним каждый собранный `.config`):
`CONFIG_AUTOFDO_CLANG=y`, `CONFIG_ARCH_SUPPORTS_AUTOFDO_CLANG=y`, `CONFIG_MQ_IOSCHED_ADIOS=y`, `CONFIG_MQ_IOSCHED_DEFAULT_ADIOS=y`, `CONFIG_SCHED_BORE=y`, `CONFIG_UCLAMP_TASK=y`, `CONFIG_LRU_GEN=y`, `CONFIG_WQ_POWER_EFFICIENT_DEFAULT=y`.

**Собранный Image v23** (38 566 400 байт, sha256 `c18a65d6…f5d6`) реально содержит код ADIOS и BORE:
- ADIOS: строки `adios_version`, `adios: no cgroup support`, `adios.request_queue`, `DRV_IN.queue.io_timeout`;
- BORE: `BORE CPU Scheduler modification`, `sched_bore`, `sched_bore_sysctls`, `bore_burst_time`.
- У AutoFDO строкового следа в Image нет (это compile-time оптимизация), он подтверждается логом CI и конфигом.

**Конфликты с 342 extra-патчами:** extras не трогают `block/elevator.c`, `block/Makefile`, `block/Kconfig.iosched`, `block/adios.c`, корневой `Makefile`, `scripts/Makefile*` (кроме самого 0073 — это и есть kbuild-поддержка AutoFDO), `kernel/Makefile`. Из `block/` extras трогают только `blk-mq.c` (2 патча), `fops.c`, `blk-lib.c`, `blk-iocost.c`, `blk-crypto-fallback.c`, `blk-cgroup.c`, `bdev.c` — пересечений нет.

**Dry-run на вендорных файлах** (OnePlusOSS/android_kernel_common_oneplus_sm8650 @ `7a7ae28e`, 31.12.2026):
- ADIOS 6.1 патч: все 4 файла применились, `block/elevator.c` — со смещением 81 строка (в CI так же), fuzz не нужен.
- AutoFDO 0073: `Makefile`, `arch/Kconfig`, `arch/arm64/Kconfig`, `scripts/Makefile.lib`, новый `scripts/Makefile.autofdo` — чисто.
- ADIOS, применённый первым, не мешает 0073 (повторный dry-run чистый).

**Честные оговорки:**
- Профиль AutoFDO — от AOSP android16-**6.12** GKI и наложен на вендорное **6.1**-дерево (формат принят, ядро собралось). Эффект может быть слабее, чем на нативном 6.12; без A/B на устройстве ускорение не доказано.
- Цифры ADIOS в `docs/adios-benchmark.md` (холодный запуск с фоновой записью −43% и т.п.) получены на OnePlus 15 с ядром 6.12.69 — это не замер на OP13r.

## 2. Присланные кандидаты: что с ними

| Кандидат | Что в вендорном 6.1.157 | Вердикт |
|---|---|---|
| Propeller (kbuild) | В `Makefile`, `arch/Kconfig`, `scripts/Makefile.lib` поддержки нет; upstream требует kbuild 7.2+, `-fbasic-block-sections=list=`, `scripts/Makefile.propeller`, линкерные правки, SPE-сбор профилей | Не включён: нет бэкпорта kbuild и профилей |
| EROFS reserved pool (short-lived pages) | Уже есть: `z_erofs_gbufpool`/`z_erofs_rsvbuf`/`reserved_pages` в `fs/erofs/zutil.c`, вызовы в `decompressor.c`, `zdata.c` | Уже в дереве |
| EROFS relaxed temp buffers on readahead | Уже есть: `besteffort` и выбор `GFP_KERNEL\|__GFP_NOFAIL` / `GFP_NOWAIT\|__GFP_NORETRY` в `fs/erofs/zdata.c`; окно 64k→16k — настройка образа/пользовательской части | Уже в дереве |
| sched/fair: Revert boost in `cpu_util()` | В 6.1 нет `cpu_util_cfs_boost`; `cpu_util_cfs()` (`kernel/sched/sched.h`) без boost | Не применимо |
| UCLAMP sum aggregation v2 (8 патчей) | 10 файлов, +341/−645: `fair.c` 430, `core.c` 308, `sched.h` 132, `pelt.c` 62; удаляет bucket-логику (`CONFIG_UCLAMP_BUCKETS_COUNT`). В вендоре — BORE, Sultan PELT (0347) и хуки OnePlus в `fair.c`/`pelt.c` | Отложено: отдельная адаптация и проверка |
| per-VMA lock page-fault retry (v6) | Нужна инфраструктура per-VMA lock, которой в 6.1 нет | Отложено |
| MGLRU: фикс `lru_lazyfree` (`448293c44d`) | В 6.1 нет `lru_lazyfree()`/`lru_gen_clear_refs()`; есть `lru_lazyfree_fn()` в `mm/swap.c`, который уже сбрасывает `referenced` | Не применимо |
| MGLRU: promote mapped executable folios v4 (Baolin Wang, 3 патча) | Опирается на новую механику MGLRU: `lru_gen_set_refs()` и проверку referenced/workingset в `folio_update_gen()` — в вендорном 6.1 их нет; сигнатуры `lru_gen_look_around(pvmw)` и ветки LRU_GEN в `folio_check_references()` отличаются. ACK-бэкпорт откатывали по той же причине — нет предпосылки workingset-protection. В 6.1 ageing-путь и так продвигает young PTE через `folio_update_gen()` | Отложено: нужен бэкпорт предпосылок MGLRU |
| Power-efficient workqueues | `CONFIG_WQ_POWER_EFFICIENT_DEFAULT=y` уже в эталонном конфиге OP13r | Уже включено |
| Backport-тулинг (b4, gentree.py, Patchpal, rerere, checkpatch с BACKPORT/UPSTREAM, ABI-проверки) | — | Информационно, кода не требует |

## 3. Итог

- Из первого списка кандидатов новых патчей не было: всё либо уже в вендорном дереве/конфиге, либо не применимо к 6.1, либо требует крупных рискованных бэкпортов (UCLAMP sum aggregation, MGLRU exec-folio, per-VMA, Propeller). Вторая подборка добавила один патч — 0353, см. раздел 5.
- v23 остаётся последней проверенной на устройстве версией; доказанного выигрыша в холодном запуске/автономности среди новых пунктов нет.
- AutoFDO, ADIOS, BORE, MLGO в v23 собраны, включены по умолчанию и не конфликтуют с extra-патчами.

## 4. Как проверить на устройстве

```sh
for d in /sys/block/*/queue/scheduler; do echo "$d"; cat "$d"; done   # ожидается [adios] ...
zcat /proc/config.gz 2>/dev/null | grep -E 'AUTOFDO|ADIOS|SCHED_BORE|UCLAMP|LRU_GEN|WQ_POWER|VPNHIDE'
dmesg | grep -i -E 'adios|bore'
```

Для замера эффекта нужен A/B на двух ядрах (v23 с ADIOS/AutoFDO и то же ядро без них) на одном сценарии — например, холодный запуск приложений при фоновой записи.

## 5. Вторая подборка кандидатов (31.12.2026) и v24

Проверено по вендорному дереву OnePlusOSS/android_kernel_common_oneplus_sm8650 @ `7a7ae28e` (6.1.157), по extra-серии v23 (0001–0352) и внешнему kernel_patches @ `60d0d9c` (в `common/cve/6.1` 51 патч, CVE-2026-63816 среди них нет).

| Кандидат | Что в дереве / extras v23 | Вердикт |
|---|---|---|
| F2FS: GC plug flush | extra 0349 (v22), 5 хунков в `fs/f2fs/gc.c` | Уже в v23 |
| F2FS: write_end_io UAF (CVE-2026-31715) | extras 0172 (Chao Yu) и 0173 (Yongpeng Yang) — оба фикса в `f2fs_write_end_io()` | Уже в v23 |
| F2FS: dentry folio leak (CVE-2026-89837) | extra 0348 (`find_in_level`) | Уже в v23 |
| F2FS: atomic_inode UAF (CVE-2026-63816) | В вендоре `gc.c:1177,1270` берут `F2FS_I(inode)->atomic_inode->i_mapping` без ссылки, `inode.c:876` очищает `atomic_inode` без `i_sem`; CVE-шаг CI этот CVE не применяет | **Добавлен extra 0353, ветка v24** |
| vmscan: не крутить locked folios в хвост LRU (Xiang Liu, 27.12.2026) | Лечит регрессию `664208a30604` («put rotation-missed folios at the LRU tail»); её и `do_rotate` в вендорном classic LRU нет. В MGLRU `evict_folios()` уже исключает `folio_test_locked()` из retry (`vmscan.c:5478`); MGLRU-аналог из обсуждения — про MGLRU-FG в новых ядрах | Не применимо: −21,7% `pgrotate_file` к нашей конфигурации (MGLRU) не относятся |
| OOM при свободном swap (Matthias Goergens, 3 патча) | extras 0350–0352 уже в v23: 0350 — ожидание rmap-lock в classic reclaim (`folio_referenced` остался обёрткой, CRC не менялся), 0351 и 0352 — MGLRU (`scan_folios`, `shrink_many`) | Уже в v23 |
| Binder Alloc RFC v5 (spinlock + install_mutex) | В вендоре `binder_alloc.h:99` один `struct mutex mutex`, полей RFC нет; сам патч — RFC, не в mainline | Не включён: RFC, нужны адаптация и ревью |
| ZRAM preemption fix (Barry Song RFC) | В вендоре `zcomp_stream_get/put` (`zcomp.c:106-115`) на обычном 6.1 `local_lock`, патча нет | Не включён: RFC, нет A/B |
| ZRAM Multi-Compression (ZRAM_MULTI_COMP) | В вендорном zram нет ни Kconfig-опции, ни кода recompression | Не включён: крупный порт с пользовательской частью |
| ZRAM multi-page compression RFC v6 | Вендорный zram page-based, 13 файлов, RFC | Отложено |
| zsmalloc object-alloc-API (11 патчей, mm-stable) | В вендоре старый API (`handle_cachep`, `zs_malloc`); менять его нужно вместе с zram/zswap | Отложено: крупный риск без доказанного выигрыша |
| EROFS: short-lived pages из reserved pool first | Уже в вендоре: `zdata.c:245` (`z_erofs_bvec_enqueue`) и `1531` (`z_erofs_fill_bio_vec`) передают `tryrsv=true` в `__erofs_allocpage()`, как в upstream `79f504a2cd` (6.12, Chunhai Guo); `erofs_allocpage()` в `zdata.c:609` — не short-lived путь | Уже в дереве |
| ANDROID: mm: хук `android_vh_isolate_folio_type` (`3240c9f88e3a`, qiwu.chen, 27.01.2026) | Уже в вендоре: вызов в `isolate_folios()` (`vmscan.c:5404`); `trace_android_vh_tune_swappiness()` уже есть в `get_swappiness()` (3548) и `get_scan_count()` (3262) | Уже в дереве |
| MGLRU-FG | Разбирали ранее: 149 коммитов, 66 файлов, правка `android/abi_gki_aarch64.stg` +212/−2 | Отложено |
| ZSMalloc deferred compaction, MGLRU reclaim loop | В подборке отмечены как не рекомендуемые; доказательств выигрыша нет | Не включены |

### extra 0353 и v24

- Патч: `patches/extra/6.1/0353-f2fs-atomic-fix-uaf-issue-on-f2fs-inode-info-atomic-inode.patch` — upstream `e0288584baa5` (Chao Yu, 21.05.2026, 2 файла, +50/−11, Fixes `3db1de0e582c` и `f18d00769336`). Код и diff совпадают с Android14-6.1 `BACKPORT: FROMGIT` `83f1262811ad`; diff переснят по вендорным файлам, номера строк вендорные.
- Суть: в `ra_data_block()` и `move_data_block()` перед использованием `F2FS_I(inode)->atomic_inode->i_mapping` берутся `i_sem` на чтение и `igrab(atomic_inode)` (если ссылка не взялась — `-EBUSY`); в `f2fs_evict_inode()` поля `cow_inode`/`atomic_inode` очищаются под `i_sem` на запись; ссылка отпускается на всех выходах через `out_iput`.
- Проверки без телефона: guard — 343 патча, префиксы и темы уникальны; `patch -p1 --forward -F0` по свежим вендорным `gc.c`, `inode.c`, `f2fs.h` — чисто; после 0349 — тоже чисто (offset 4 строки). Других extra-патчей, трогающих `fs/f2fs/inode.c`, нет; `fs/f2fs/gc.c` трогает только 0349, пересечения хунков нет.
- Ветка `v24`: `bf4a27e` поверх master `7e19577`, в ней только 0353. CI run `53020656161` (31.12.2026): **success** — guard 343 патча, 0353 применён (6 хунков `gc.c` с offset 4 после 0349, `inode.c` чисто), `fs/f2fs/gc.o` и `fs/f2fs/inode.o` собрались, KMI: 3582/3582 stock imports, 8435/8765 ABI symbols, 0 CRC changed; Config gate: baseline + разрешённый `CONFIG_VPNHIDE`; `BORE: active at boot`. Артефакты: AK3 zip `aef27887…0d29`, Image `15289c15…0405`, boot24.img `93abbb24…7b3d`, ReKernel `2ffa5d7c…9e11`. На устройстве v24 ещё не проверялся.

## 6. Третья–пятая подборки (31.12.2026): Energy Model, Battery KProfile, SM8650 thermal/UFS/KGSL/SMMU

Проверено по вендорным репозиториям OnePlusOSS: `android_kernel_common_oneplus_sm8650` @ `7a7ae28e` (ветка `oneplus/sm8650_b_16.0.0_oneplus_13r`), `android_kernel_modules_and_devicetree_oneplus_sm8650` @ `dda73f72` (та же ветка; DTS и вендорные модули), по `repo/.github/known-good/OP13r.config` и `OP13r.allow`.

Границы применимости: наш CI собирает только GKI Image (`make_release=false` → workflow artifact). Вендорные модули (KGSL, `ufs-qcom`, `cpufreq-hw`, `arm-smmu`, `zram`/`zsmalloc`) и DTS/DTBO не пересобираются — они стоковые от OnePlus. Config gate допускает только toolchain-опции и `CONFIG_VPNHIDE`; KMI-гейт требует 3582/3582 импортов стоковых модулей и 0 CRC changed.

| Кандидат | Что в дереве / конфиге | Вердикт |
|---|---|---|
| Dynamic Energy Model v8 (Lukasz Luba, 08.02.2024, 23 патча) | 7 файлов, +821/−169 (`energy_model.c/h`, `cpufreq_cooling`, `devfreq_cooling`, dtpm, docs), база 6.8-rc3. В вендоре старый EM: `em_perf_state {frequency,power,cost,flags}`, `em_cpu_energy()` — inline в `energy_model.h`; EAS его использует (`fair.c:7309 compute_energy()` → `em_cpu_energy`). Runtime API (`em_dev_update_perf_domain`) на OP13r никто не вызывает. Серия меняет `struct em_perf_domain`/`em_perf_state` → CRC `em_cpu_get` изменится, а его импортирует стоковый `cpufreq_uag.ko` (CRC `0x48203853`, `6.1-gen11-qc.tsv`), `em_cpu_get` не в `kmi_benign.tsv`. 1,43×/1,69× — ускорение только `em_cpu_energy()` на RockPi 4B, не батарея | **Не включён**: KMI (CRC `em_cpu_get`) + нет вызывающего runtime-API; отложено |
| EM performance limits v3 (Lukasz Luba, 30.10.2024, 1 патч) | Опирается на runtime-EM: `em_perf_table`, `em_perf_state.performance`, `min/max_perf_state` в `em_perf_domain`; вызова `em_update_performance_limits()` из cpufreq/SCMI в вендоре нет | Отложено вместе с Dynamic EM; отдельно не применим |
| Battery KProfile (VoltageOS: force min clamps to 0 on battery) | Драйвера kprofiles в вендоре нет: `drivers/misc/kprofiles.c` — 404, `CONFIG_KPROFILE` в `OP13r.config` отсутствует, в репозитории modules-and-devicetree файлов kprofile нет; в `rekernel.ko` нет строк `kprofile`/`uclamp` — Re-Kernel только будит замороженные приложения (NoActive/Freezeit) | **Не применимо**: менять нечего, Re-Kernel это не дублирует; A/B нет |
| Battery-aware Wake Grace (VoltageOS 6.3, Kprofiles) | Тот же kprofiles-драйвер, в дереве отсутствует; перенос поверх Re-Kernel не нужен | **Не включено**: нет драйвера, нет замеров |
| LRNG v57 | Замена `drivers/char/random.c` отдельной подсистемой (Jitter RNG, health tests SP800-90B, self-tests); в эталоне `CONFIG_RANDOM_TRUST_CPU=y`, `CONFIG_RANDOM_TRUST_BOOTLOADER=y`; доказанного преимущества на SM8650/Android нет | **Не включено**: крупная замена RNG без выигрыша |
| Android 6.1 Kernel Performance Patchset | 2 коммита, 0 звёзд, без бенчмарков (migration cost, WALT, schedutil, touch boost) | **Не включено** |
| SM8650 CPU/GPU thermal zones (`7f9a6703`, `2250f65b`, Neil Armstrong) | DTS в modules-and-devicetree: `pineapple-thermal.dtsi` содержит 213 `passive` trip points (CPU passive не удалены), OnePlus overlay добавляет свои socd/lbat trips (`pineapple-thermal-overlay.dtsi`, `pineapple_overlay_common.dtsi`). DTS/DTBO в Image не входят | **Не применимо** к Image-only; менять thermal-политику OnePlus вслепую нельзя |
| UFS 4.0 MCQ+ICE+clock scaling RFC v1 (Sirius Crimson, 30.12.2026) | `ufs-mcq.c` и `ufshcd.c` в Image (`CONFIG_SCSI_UFSHCD=y`, `SCSI_UFS_CRYPTO=y`), но `ufs-qcom.c` — стоковый вендорный модуль (`CONFIG_SCSI_UFS_QCOM` в эталоне не set). В v1 известен простой MCQ-очереди до 500 мс при отмене, нет Reviewed-by | **Отложено**: ждать v2 |
| Helios KSM + ZSWAP + ZRAM writeback | `OP13r.config`: `# CONFIG_KSM is not set`, `# CONFIG_ZSWAP is not set`, `# CONFIG_ZRAM_WRITEBACK is not set`; `CONFIG_ZRAM=m` (lzo-rle), `CONFIG_ZSMALLOC=m`. Включение меняет `.config` → Config gate (allow: только toolchain + `CONFIG_VPNHIDE`) и требует пересборки вендорных модулей; KSM на 12–16 ГБ ест CPU, A/B нет | **Не включено** |
| SM8650 CPU OPP + DDR/LLCC/L3 (Neil Armstrong, 01–02.2025) | DTS + `qcom,cpufreq-epss`: в `pineapple.dtsi` есть `cpufreq-hw` (EPSS), llcc, dcvs, interconnect-узлы, но нет CPU OPP-таблиц с полосами; DTS и `cpufreq-hw` (вендорный модуль) вне Image | **Не применимо** к Image-only |
| Adreno 750 GMU DDR bandwidth voting (7 патчей, Neil Armstrong, 12.2024) | Патчи для `drm/msm`; в вендоре KGSL (`adreno_gen7_gmu.c`, `kgsl_bus.c`, `kgsl_pwrctrl.c` в modules-репо; `CONFIG_DRM_MSM` не set), в DTS GMU уже `qcom,gmu-perf-ddr-bw = <MHZ_TO_KBPS(768,4)>`, `qcom,gmu-freq-table`, GPU — `MASTER_GFX3D → EBI1` | **N/A**: у KGSL свой механизм, он в стоковом модуле |
| Adreno SMMU GEM_NOC voting v5 (21 патч, Bibek Kumar Patro, 12.2026) | В вендорном `msm-arm-smmu-pineapple.dtsi:61-70` у `kgsl_smmu` уже есть дочерний `gpu_qtb@3de8000` (`qcom,qsmmuv500-tbu`, `qcom,qtb500`) с `interconnects = <&gem_noc MASTER_GPU_TCU &mc_virt SLAVE_EBI1>`; драйвер SMMU вендорный (`CONFIG_ARM_SMMU` не set), не Image | **Не включено**: механизм у вендора уже есть, драйвер вне Image |
| G750 Boost | KernelSU-модуль, поднимает min GPU freq до 680 МГц в играх; не патч ядра, может увеличить расход | **Не включено** |

**Итог по этим подборкам:** новых патчей для v25 нет. Единственный код, который реально попал бы в Image, — Dynamic Energy Model, но он ломает CRC `em_cpu_get` (стоковый `cpufreq_uag.ko`), а его runtime-API на OP13r никто не вызывает: выигрыш ограничен ускорением `em_cpu_energy()` в hot-path EAS. Остальное — DTS/вендорные модули вне Image-only сборки, выключенные конфиги (KSM/ZSWAP/ZRAM writeback), RFC без ревью (UFS v1) или community-настройки без замеров.

## 7. v25 (31.12.2026): PPS-патч пользователя + оптимизации, фиксы и защиты

Запрос: «...oplus_pps.patch и забудь про цифры и улучши что есть и еще оптимизация и фиксы и защиты». Цифры A/B больше не снимаются; в v25 — 5 новых extra-патчей (0354–0358) и новый CVE из CVE-шага CI. Всего 348 extras (0001–0358). Ветка `v25` = master `ba240e2` + `b2f4e996f41daa2b60b243e9f42e9a12820c9ac9`.

| Патч | Источник | Что даёт на 13R |
|---|---|---|
| 0354 `of: full oplus pps charging power in every region` | `Bouteillepleine/OPlus-Kernels_SUSFS_NMS patches/common/oplus_pps.patch`, XxxY 28.12.2026 | PPS 55 Вт во всех регионах. В `oplus-chg-23867-pps.dtsi` PPS 55 Вт есть только у дочернего `oplus,cpa_region_cfg_power_pps` (`oplus,region_id = 0x44 0xA7`), базовый `&oplus_cpa` и остальные регионы — VOOC 80 / PD 18 / QC 18 без PPS. Новый `drivers/of/oplus_pps.c` в `late_initcall` (раньше вендорного `oplus_chg_v2.ko`) читает `oplus_region=` из `/chosen/bootargs`, находит используемый узел (первый дочерний с регионом в `oplus,region_id`, иначе cpa); если список протоколов отличается только большей мощностью PPS — копирует `oplus,default_protocol_list` + `oplus,protocol_list` лучшего узла в используемый через `of_update_property()`. Если `oplus_region=` не задан (регион `0xff`, used=cpa) — PPS всё равно включается. `drivers/of/Makefile`: хунк `@@ -11,6 +11,7 @@` адаптирован (в нашем дереве нет `oplus_usb900.o`). Лог: `oplus_pps: full PPS power in region 0x..`. Риск: другая зарядная политика в регионах, где PPS не было (нагрев/совместимость адаптеров) |
| 0355 `fs/select: mark poll and select waits TASK_FREEZABLE` | Sadrul Chowdhury, 21.10.2026; часть серии `freeze_without_wakeup` (Linux d10e136e6614, 54407465bca2, 0589f51fe487) | `poll()`/`select()` ждут в `TASK_INTERRUPTIBLE | TASK_FREEZABLE`, `try_to_freeze_tasks()` проверяет `frozen()` раньше `freezing()` — меньше лишних пробуждений при засыпании. Epoll-хунк серии уже в 0175, здесь не дублируется (fs/select.c + kernel/freezer.c) |
| 0356 `mm: workingset: keep the notes on recently used files` | Bouteillepleine; Linux 7f93ac88ee3b (+ проверка Google) | `if (sc->memcg && !mem_cgroup_kmem_disabled())` в `mm/workingset.c`: при `cgroup.memory=nokmem` не учитывать в лимите shadow-записей страницы вне memcg. `CONFIG_MEMCG_KMEM=y`, `mem_cgroup_kmem_disabled()` в `include/linux/memcontrol.h:1857` есть |
| 0357 `erofs: keep 64 pages in reserve for decompression` | Bouteillepleine; Linux 0f6273ab4637 | Пул резерва декомпрессии EROFS включается на 64 страницы (256 КБ): `z_erofs_rsv_nrpages = 64`, `module_param_named(reserved_pages, z_erofs_rsv_param)` в `fs/erofs/zutil.c`; `CONFIG_EROFS_FS=y/ZIP=y/PCPU_KTHREAD=y` уже были |
| 0358 `arm64: tlb: optimize ARM64_WORKAROUND_REPEAT_TLBI` | Mark Rutland; Linux a8f78680ee6b + stable 6.1 59726d4608, 2500ea43d8 (вкл. hyp fixmap) | Эрратум 4118414 (Cortex-X4 — prime-ядро 13R) лечится одним повтором TLBI+DSB на всю пачку инвалидаций, а не на каждую; 6 файлов (tlbflush.h, kvm hyp nvhe/vhe tlb и pgtable, sys_compat.c, nvhe/mm.c), +42/−25. `CONFIG_ARM64_ERRATUM_4118414=y` и `CONFIG_ARM64_WORKAROUND_REPEAT_TLBI=y` в эталоне уже были, Kconfig не менялся |

**Новый CVE (CVE-шаг CI, `kernel_patches/common/cve/6.1` @ main `60d0d9c3`): 0938 — CVE-2026-146208, `net: initialize sk_peer_lock in cloned sockets`** (ff73a2bb558f). `sk_clone_lock()` не переинициализировал `sk_peer_lock`; `getsockopt(SO_PEERCRED)` на клоне мог навсегда занять спинлок (RCU grace periods встают, `accept()` виснет). В v24 этого CVE не было. Extra 0161 с тем же исправлением уже лежал в репозитории и был пропущен guard как дубль применённого CVE-шага. Ручной extra не добавлялся.

**Проверено в CI (run 53028021084, head b2f4e99, success 31.12.2026 19:47:49–20:06:13Z, ~18 мин — 0358 трогает `arch/arm64/include/asm/tlbflush.h`, поэтому широкий пересбор):**
- Extra guard: `348 patches, unique prefixes and subjects`; 0354–0358 применились в 19:49:46; `CC drivers/of/oplus_pps.o` в сборке.
- `0938-CVE-2026-146208: applied`; `Skipping 0161-net-initialize-sk_peer_lock-in-cloned-sockets.patch: already applied by CVE step`.
- KMI: `3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed`; config gate: только `CONFIG_VPNHIDE`; `BORE_RESULT: active at boot`; ADIOS default.
- Первая попытка (run 53027616890, head 211e6d3) упала: я добавил `bbg_fixes` в `add_bbg.sh`, а репозиторий уже применяет `patches/common/bbg_fixes.patch` в `action.yml` после `add_bbg.sh` → «Reversed (or previously applied) patch detected». Дубль убран, amend → `b2f4e99`.

**Что рассмотрено и не вошло (апстрим `Bouteillepleine/OPlus-Kernels_SUSFS_NMS`):** `oplus_usb900` (поднять SDP 500→900 мА/4500 мВт; в DTS 13R таблицы есть — SDP 2500 мВт / 600 мА, — но это зарядный твик с риском нагрева, не фикс/защита); `oplus_plc` (только v1-драйвер `oplus_chg.ko`, на 13R v2); `alarmtimer_wakeup_time` (устарел, есть 0177–0180); `rndis_host_overflow` (`CONFIG_USB_NET_RNDIS_HOST` не set); `f2fs_old_build_names` (не наш случай); `oplus_game_hooks` (хуки стокового game-tuning); `nintendo_switch2`/`usb_big_iso`/`amneziawg` (opt-in); `arm64_erratum_4118414` (уже в вендоре); `bbg_fixes` (уже в репозитории).

**Известные ограничения:** сборка GKI Image-only (`make_release=false`), вендорные модули и DTS/DTBO не пересобираются; `oplus_chg_v2.ko` загрузится после `late_initcall` и увидит уже обновлённые списки протоколов (логика сверена с вендорным `oplus_chg_cpa.c` v2). **v25 на устройстве не проверялся**; проверенный релиз — v24.

**Как проверить на устройстве:** `dmesg | grep oplus_pps` (строка `full PPS power in region 0x..`); `cat /sys/module/erofs/parameters/reserved_pages` → 64; PPS-адаптер 55 Вт — ток зарядки в `dumpsys battery`; стабильность suspend/resume. Откат — `op13r-v24` (`v24_boot24.img` / `v24_AK3_...zip`).

**Релиз op13r-v25** (target `b2f4e996f41daa2b60b243e9f42e9a12820c9ac9`, опубликован 2026-12-31T20:09:36Z):
- `v25_boot.img` 201326592, sha256 `d1d8ffc0b6749ba71ce5ae9fc97c7d476c44dc63704b1cf6b824df790b25e0ce` (repack из Image, kernel==src);
- `v25_AK3_OP13r_android14-6.1.157_KSUN_33780_NMS_1.36.19.zip` 18799932, sha256 `a377a8c7e8fb83da17c2722889b1a00ded022a5aac70ed4af8c7e8fc2f531b8b`;
- `v25_ReKernel_OP13r_android14-6.1.zip` 15474, sha256 `c7a7d0e7d2cd8cbc042d942a790dfdf9b4a05431860ed807293fa96e33f3d21d` (Re-Kernel v11.7-ac08296, тот же);
- Image 38566400, sha256 `da3f5de14ad198d35afd3b2478cee3abb5e7c62d915b5e06b336fe4029c6f062` (в v24 — `15289c15…`).
- Заметки релиза: `tools/v27/rel_v25.md` (7276 байт, 0 mojibake), readback `tools/v27/rel_v25_check.txt`.

**Проверка на устройстве (31.12.2026):** пользователь подтвердил «25 работает» — v25 загружается и работает на 13R. v25 стал проверенным релизом; откат при проблемах — на v24 (тоже проверен 31.12.2026), далее v23, v22, v21, v20, v19. Заметки релиза op13r-v25 обновлены (readback tools/v27/rel_v25_readback2.md, 9907 байт).

## 8. v26 (31.12.2026): YAAP SM8650 и Adreno/Turnip — что применимо к ядру

Пользователь подтвердил v25 на устройстве («25 работает», 31.12.2026) и прислал две подборки: Turnip/KGSL для Adreno 750 и оптимизации YAAP для OnePlus 12 (SM8650). Проверка шла по исходникам YAAP/kernel_oneplus_sm8650 (ветка `sixteen`) и вендорному дереву OnePlusOSS (ветка `oneplus/sm8650_b_16.0.0_oneplus_13r`).

**Итог:** в ядро чисто ложатся три изменения — 0359 (Lazy RCU: `call_rcu_hurry` для cred/task_struct) и 0360/0361 (binder для критических задач). Остальное либо userspace (Mesa/KGSL-обходы/модули), либо требует отсутствующей в вендоре инфраструктуры, либо меняет эталонный конфиг, либо слишком крупно и рискованно без A/B.

| Кандидат | Вердикт | Причина |
|---|---|---|
| Turnip KGSL zero-timeout (`e984ef29`), sync file + timestamp (`1da50a1b`), VBO sparse unbind (`749f282`) | **Не в ядро** | Патчи Mesa (userspace Turnip), не Linux. KGSL на 13R — вендорный модуль, в GKI Image KGSL не встроен (в `OP13r.config` KGSL-опций нет) и не пересобирается |
| KGSL Power Constraint workaround, G750 Boost v2.2.11, Mora Perf Daemon | **Не в ядро** | Userspace/KernelSU-модуль/демон; к тому же повышают расход или сделаны под RedMagic |
| 0359 `kernel: use call_rcu_hurry for credentials and tasks` | **Включено** | YAAP `a463b91f4615`; 3 строки в cred.c/exit.c/fork.c; `CONFIG_RCU_LAZY=y` и `call_rcu_hurry()` в вендоре уже есть (workqueue.c) |
| 0360 `binder: force sync wakeup for critical task transactions` | **Включено** | YAAP `c9dca2adf7ef` + локальный `task_is_critical()` (oom_score_adj <= -900, не kthread); вендорный binder.c совпадает по контексту |
| 0361 `binder: bypass priority inheritance cap for critical task senders` | **Включено** | YAAP `3106fbd1ac7a`; опирается на `task_is_critical()` из 0360 и вендорные `binder_do_set_priority(..., verify)` |
| Binder kick boost: `8fc3fa3f3eaa`, `2f9cd0265094`, `2b86113a67cf` | Не включено | Нужны `linux/cpu_boost.h`, `soc/qcom/dcvs_boost.h`, `kp_active_mode()`, `qcom_dcvs_bus_boost_kick()` — в вендоре 13R этих заголовков/инфраструктуры нет (404) |
| Per-cluster frequency headroom (`d3ac7309b986`) | Отложено | В вендорном `kernel/sched/cpufreq_schedutil.c` нет DVFS headroom вообще; патч — верхушка серии YAAP по schedutil (июнь 2025 → май 2026, ~12 коммитов; файл YAAP 986 строк против 878 вендорных). Меняет частоты всех кластеров — без A/B и проверки на тюнинге OnePlus рискованно |
| FIE + CASS (`f002949be6b5`, `5b91e37cdefa`, серия `sched/cass`) | Не включено | FIE: `kernel/sched/fie.c` ~1013 строк, `tensor_aio.c` 457 строк, правки `qcom-cpufreq-hw.c` (не в Image), `arch_topology`/`cpufreq`; CASS переписывает размещение задач в fair.c и конфликтует с BORE/WALT |
| Delayed Simple LMK + kcompressd | Не включено | `simple_lmk` и `kcompressd` в вендорном дереве отсутствуют; включение требует нового `CONFIG_SIMPLE_LMK` — Config gate пропускает только `CONFIG_VPNHIDE` |
| Battery-aware thermal mitigation | Не включено | Пороги и датчики OnePlus 12; на 13R свой `oplus_thermal`/LMH, перенос без калибровок опасен |
| ADFR static images, jitter, wake-from-suspend, idle packing | Не включено | Части стека YAAP (дисплей/CASS); idle packing в YAAP откатан (`7d255aaafe1b`) |

**Вендорные проверки для 0359–0361:** `include/linux/rcupdate.h:113` объявляет `call_rcu_hurry()`, `kernel/workqueue.c:1788` уже его использует; в cred.c:155, exit.c:233, fork.c:2221 — ровно те `call_rcu()`, что меняет YAAP; `binder_wakeup_thread_ilocked()` (строка 652) и `binder_transaction_priority()` (строка 819) совпадают с базой YAAP-патчей; `binder_do_set_priority(thread, desired, verify)` есть (строка 721).

**Dry-run и guard:** 0359–0361 применились последовательно на вендорных копиях с `-F 3` и `-F 0` чисто; guard: `351 patches, unique prefixes and subjects`. CVE-список `kernel_patches/common/cve/6.1` с v25 не менялся (main `60d0d9c3`).

**CI v26 (run 53033167725, ветка `v26`, head `9336b0a040d08404b9f334fa32fd4b01ba549b8c`, success 31.12.2026, ~7 мин):**
- Extra guard: `351 patches, unique prefixes and subjects`; 0359–0361 пропатчили `kernel/cred.c`, `kernel/exit.c`, `kernel/fork.c`, `drivers/android/binder.c` (без fuzz); KMI: `3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed`; config gate: только `CONFIG_VPNHIDE`; `BORE_RESULT: active at boot`; ADIOS default; CVE-шаг: `0938-CVE-2026-146208: applied`, 0161 пропущен как дубль. Image v26 `8010fc8e…` (v25 — `da3f5de1…`).

**Релиз op13r-v26** (target `9336b0a040d08404b9f334fa32fd4b01ba549b8c`, опубликован 2026-12-31T20:35:32Z):
- `v26_boot.img` 201326592, sha256 `7b247ce68402d49ee6605d4dd835ba169e87f4a9d0c8411856a44c46d6ca502f`;
- `v26_AK3_OP13r_android14-6.1.157_KSUN_33780_NMS_1.36.19.zip` 18799335, sha256 `97c931bee94e77a0c56db21e6ce407adcce4400b7bf309e62c70d5101b72405b`;
- `v26_ReKernel_OP13r_android14-6.1.zip` 15474, sha256 `edaca1cd5f3900ffc6d6c844d5a763691f86a55ce9517d393c5cab26cd4543dd`;
- Image 38566400, sha256 `8010fc8e54a71f73a68ba7f8c34f8c09bed929a03f2b713f3619ce38a89f5334`.
- **v26 на устройстве не проверялся**; проверенный релиз — v25 (31.12.2026), откат на v25/v24.

**Проверка на устройстве (31.12.2026):** пользователь подтвердил «работает» — v26 загружается и работает (подтверждены 0359–0361 и всё из v25). Заметки релиза `op13r-v26` обновлены (верхняя строка: «v26 проверен на устройстве 31.12.2026 — работает»); проверенный релиз — **v26**, откат при проблемах на v25, v24, v23, v22, v21, v20, v19.

## 9. v27 (01.01.2027): критическая память (mm), зарядка и расход — разбор

Пользователь подтвердил v26 на устройстве («работает», 31.12.2026) и попросил: ещё снизить расход (TikTok/YouTube/лаунчер), разобраться с медленной зарядкой от оригинального блока (~30 Вт максимум и раньше), убрать микрозамирание при открытии Настроек и проверить, что ещё вышло в апстримах.

**Итог:** в ядро добавлены два mm-патча для критических задач (0362, 0363) — косвенно про отзывчивость (в т.ч. открытие Настроек и запуск приложений). Новых патчей на расход и зарядку нет: расход TikTok/YouTube/лаунчера — это экран, аппаратный декодер, GPU (вендорный KGSL-модуль), сеть и код приложений; зарядка — вендорный `oplus_chg_v2.ko` и DTS/DTBO, которые Image-only сборка не пересобирает, а в DTS 13R SuperVOOC 80 Вт прописан без региональных ограничений. Оба binder UAF-фикса из YAAP уже приходят из CVE-шага. Пины KSU/SUSFS не двигались.

### Что вышло нового (проверено 01.01.2027)
| Источник | Состояние | Вывод |
|---|---|---|
| `Bouteillepleine/kernel_patches` main | без изменений (`60d0d9c3613de475b8093c30befcdd70d4a54abb`), cve/6.1 последний `0938-CVE-2026-146208` | новых CVE нет |
| `Bouteillepleine/OnePlus-KsuNext_NMS` origin/master | без изменений (`28f1cb3`, == merge-base) | брать нечего |
| `Bouteillepleine/OPlus-Kernels_SUSFS_NMS` master | обновлён 31.12.2026: форма отчётов, POCO X7 Pro, пины KernelSU Next v3.5.0 и kernel_patches с CVE-2026-146208 | к нашему форку/13R не относится |
| `patches/common` оттуда | `oplus_plc.patch` (v1-драйвер `oplus_chg.ko`, на 13R `oplus_chg_v2.ko`), `oplus_usb900.patch` (обычный USB-порт 500→900 мА), `alarmtimer_wakeup_time.patch` (дубль наших 0177–0180), `f2fs_old_build_names`, `bbg_fixes`, `oplus_pps` (источник нашего 0354) | ничего не добавлено |
| YAAP SM8650 `sixteen` | новые коммиты после v26-разбора: `2b3b219fd3`, `6824bb6548`, `c0a9505dc2`, `5e93f0630c`, `834d47f82b`, `f66a62bf95`, `d36ccda431` | взяты 0362/0363; остальное — см. ниже |
| апстримы KSU/SUSFS/NoMount/VPNHide | susfs4ksu `gki-android14-6.1` `46a45be8` (пин `c18c45c`), KernelSU-Next dev новее пина `5d63ab5`, NoMount main v1.4.3 `45acd7e0`, vpnhide без изменений `6022782536` | пару KSU+SUSFS не двигал: пины связаны, меняются только вместе и с проверкой на устройстве |

### Кандидаты YAAP и вердикты
| Кандидат | Вердикт | Причина |
|---|---|---|
| `6824bb6548` mm/page_alloc: give critical tasks faster page allocation paths | **Включено (0362)** | Для критических задач (oom_score_adj <= -900): skip `drain_all_pages()` в `__alloc_pages_direct_reclaim()` и повтор с `ALLOC_MIN_RESERVE` перед `trace_android_vh_should_alloc_pages_retry` в `__alloc_pages_slowpath()` |
| `2b3b219fd3` + `c0a9505dc2` mm: skip slab shrinking and compaction for critical tasks | **Включено (0363)** | Для критических задач `shrink_slab()` bypass и `__compact_finished()` → `COMPACT_SUCCESS`; в вендорном vmscan.c нет готового `task_is_critical()`, хелпер добавлен в начало `compaction.c` и `vmscan.c` |
| `5e93f0630c` sched/fair: Fix cpu_util runnable_avg arithmetic | Не применимо | В вендорном `fair.c` (12722 строки) нет `cpu_util()` с runnable-бустом — только `cpu_util_next`/`cpu_util_without` и `cpu_util_cfs`; править нечего |
| `834d47f82b`, `f66a62bf95` UPSTREAM binder UAF (`binder_free_transaction()`, `binder_thread_release()`) | Уже есть | CVE-шаг применяет `0901-CVE-2026-64469` и `0902-CVE-2026-64468` (подтверждено логом v26/v27); дубль не нужен |
| `d36ccda431` gki_defconfig: disable PSI | Не включено | Только конфиг; config gate пропускает лишь `CONFIG_VPNHIDE` |

### Детали 0362/0363 (вендор 6.1.157, ревизия `7a7ae28e849b0f9b42b8b6fc26feebe1864bf7ac`)
- Хелпер (11 строк): `#define CRITICAL_OOM_SCORE_ADJ (-900)`; `task_is_critical()` = false для `PF_KTHREAD`, false при `!current->signal`, иначе `READ_ONCE(current->signal->oom_score_adj) <= -900`. В `page_alloc.c` вставлен после второго `#include <trace/hooks/mm.h>` (строка 91, перед `fpi_t`); в `compaction.c` — после `#include "internal.h"` (строка 26, перед `#ifdef CONFIG_COMPACTION`); в `vmscan.c` — после `#include "swap.h"` (строка 68, перед `#define CREATE_TRACE_POINTS`).
- 0362: `if (!skip_pcp_drain && task_is_critical()) skip_pcp_drain = true;` после `trace_android_vh_drain_all_pages_bypass` (вендор 5442–5445); блок `if (task_is_critical() && !(alloc_flags & ALLOC_MIN_RESERVE)) { alloc_flags |= ALLOC_MIN_RESERVE; goto retry; }` перед `trace_android_vh_should_alloc_pages_retry` (вендор 5895) — в вендоре над хуком стоит блок `CONFIG_CONT_PTE_HUGEPAGE` (5869–5893), поэтому хунк YAAP сдвинут под него. 20 вставок.
- 0363: `if (!bypass && task_is_critical()) bypass = true;` после `trace_android_vh_compact_bypass` (вендор 2166) и после `trace_android_vh_shrink_slab_bypass` (вендор 1016). 30 вставок (15+15). Вендорные хуки `trace_android_vh_compact_bypass`, `trace_android_vh_shrink_slab_bypass`, `trace_android_vh_drain_all_pages_bypass`, `trace_android_vh_should_alloc_pages_retry` присутствуют; `ALLOC_MIN_RESERVE` уже используется в page_alloc.c (строка 4601).
- CVE-патчи 6.1 (50 файлов из `common/cve/6.1` скачаны и проверены) не трогают `mm/page_alloc.c`, `mm/compaction.c`, `mm/vmscan.c` — контекст до extras совпадает с сырым вендором.
- Dry-run: на свежих копиях вендора поверх уже применённых vmscan-патчей 0170/0350/0351/0352 — чисто и с `-F 3`, и с `-F 0`; guard: `353 patches, unique prefixes and subjects`, selftest 8/8.

### Зарядка: что проверено
- DTS 13R (`oplus-chg-23851.dtsi`, 2470 строк; `oplus-chg-23867-pps.dtsi`, 18 строк): `oplus,vooc_power_max_w = <80>` (строка 429), `oplus,vooc_curr_max = CP_CURR_LIMIT_7BIT_15_0A` (426), `oplus,voocphy_current_default = <73>`, `oplus_spec,cool_down_vooc_curr_ma = <1200 1500 2000 2500 3000 3000>` (344), узлы PLC (`oplus,plc_soc = <90>`). Базовый `oplus,protocol_list` = VOOC 80 / PD 18 / QC 18; региональный дочерний узел (`oplus,region_id = 0x44 0xA7`) добавляет только PPS 55. Значит, для оригинального SuperVOOC-блока региональной привязки нет; extra 0354 (v25) уже даёт PPS 55 Вт во всех регионах для сторонних PPS-зарядок.
- `oplus_chg_v2.ko` и DTS/DTBO — вендорные, в Image-only сборке не пересобираются; кривую зарядки ядром не изменить. `oplus_plc.patch` — для v1-драйвера (`oplus_chg.ko`), `oplus_usb900.patch` — только обычный USB-порт (500→900 мА), к оригинальному блоку не относятся.
- Наблюдаемые ~30 Вт скорее всего: кривая заряда/температура батареи (при нагреве ток снижается), зарядка при включённом экране, кабель/разъём или модель блока. Пользователю предложена диагностика: надпись на экране блокировки (SuperVOOC 80W / 55W / PD), температура батареи, `dmesg | grep -iE 'oplus_chg|vooc|pps' | tail -40`, нагрев в первые 10 минут.

### Замечание по alarmtimer (снятое противоречие)
Локальный dry-run 0177 на сыром вендорном `kernel/time/alarmtimer.c` (ревизия `7a7ae28`) падал на хунке #2: в сыром файле `pm_wakeup_event(dev, 2 * MSEC_PER_SEC);` (строка 284), а 0177 ждёт `ktime_to_ms(min) + 1`. В CI 0177–0180 применяются чисто, потому что шаг «Apply Optimisation patches» (до extras) сам патчит `kernel/time/alarmtimer.c` (лог v26, строка ~6792: «patching file kernel/time/alarmtimer.c»). Патч `alarmtimer_wakeup_time.patch` от Bouteillepleine не нужен — 0177–0180 уже делают то же самое.

### Сборка и проверки
**CI v27 (run 53079240742, ветка `v27`, head `88f39745d9ea683c3944d8af3477ae39843a7ed2`, dispatched 2027-01-01T02:59:41Z, success 03:06:04Z, ~6,5 мин; make_release=false, patches_ref=main, ksu_options pinned KSUN).** Лог `tools/v28/log_v27.txt` (20311 строк).
- Extra guard: `353 patches, unique prefixes and subjects`; `Extra patch guard: 1 duplicate(s) already handled by the CVE step` (0161, CVE-2026-146208).
- 0362 → `mm/page_alloc.c`, 0363 → `mm/compaction.c`, `mm/vmscan.c`: применились без fuzz/offset; в extras-секции лога нет FAILED/rejects.
- CVE-шаг: `0901-CVE-2026-64469` (binder: fix UAF in binder_thread_release), `0902-CVE-2026-64468` (binder: fix UAF in binder_free_transaction), `0938-CVE-2026-146208` — applied.
- KMI: `3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed (Image-only: module exports not built)`.
- Config gate: `matches the known-good baseline apart from 1 allowed option(s): CONFIG_VPNHIDE`; BORE `active at boot`, ADIOS `default`.
- AutoFDO: AOSP android16-6.12 GKI profile, 4085062 bytes, sha256 `a352787f533afd7b0bc7612c18c619ffdcbdecbbb195c06eccb3c39329c879fa`.

**Релиз op13r-v27** (target `88f39745d9ea683c3944d8af3477ae39843a7ed2`, опубликован 2027-01-01T03:46:55Z, not draft/prerelease, 3 ассета; заметки `tools/v28/rel_v27.md`, readback `tools/v28/rel_v27_readback.md`, 10651 байт, 0 mojibake, 0 плейсхолдеров):
- `v27_boot.img` 201326592, sha256 `a39f33b007e4a2212615aa7fb89440d0576b6bdea2b7c2978e0ce4aee2348e1a`;
- `v27_AK3_OP13r_android14-6.1.157_KSUN_33780_NMS_1.36.19.zip` 18799380, sha256 `d1c95e34b391700d1b0829d6d8d8fd9628d67447b192eae3d19a1412bcfbff76`;
- `v27_ReKernel_OP13r_android14-6.1.zip` 15474, sha256 `0d6bea3de3e0460caba1cda15a0bf244fc60c7b0503a88a3cc24d1404f14fd14`;
- Image 38566400, sha256 `5f64ffdf29bbb9e21cd4143d0857114d9635a8ee80d40536c959014167892b03` (v26 `8010fc8e…`).
- Артефакты CI: AK3 18376947538, ReKernel 18377426341, matrix.json 18377202495, ccache-binary 18375899441. `OP13r_A16.txt`: android14-6.1.157 / A16 / KSUN / 33780 / v2.4.0; `module.prop`: Re-Kernel v11.7-ac08296; `kernel.release`: `6.1.157-android14-11-o-gf068d80bf43b`.
- **v27 на устройстве не проверялся**; проверенный релиз — v26 (31.12.2026), откат на v26/v25/v24.


## 10. v28 (01.01.2027): планировщик/таймеры/workqueue и видеотракт — extras 0364–0376

Запрос пользователя: «пройдись по всему коду оптимизация и фиксы и надо бы в общем при видео снижение потребление». Сделана подборка свежих upstream-стабильных (6.1.160–6.1.189) и Klozz-коммитов, применимых к вендорному 6.1.157 без новых Kconfig-символов и без изменения ABI. Итог: **13 патчей (0364–0376)**, всего 366 extras; ветка `v28`, head `4aaf7ef38738b682743fb6c51750d76258e5115a` (родитель — master `5729ec2`).

### Состав v28
| # | Патч | Источник | Файлы | Суть |
|---|---|---|---|---|
| 0364 | sched/fair: Check CPU capacity before comparing group types during load balance | stable 6.1.188 `16b318dcb549` / upstream `50b101f6e586` | `kernel/sched/fair.c` | проверка misfit-группы перенесена до сравнения типов групп (взят только hunk 1: второго экземпляра в вендоре нет) |
| 0365 | sched/fair: Check root_domain::overload value before update | Klozz `2fd887e891` | `kernel/sched/fair.c` | `rd->overload` пишется только при изменении значения |
| 0366 | sched/fair: do not scan twice in detach_tasks() | Klozz `de3484b728` | `kernel/sched/fair.c` | `env.loop_max` считается под `rq_lock`; в 6.1.157 нет `cfs_rq::h_nr_queued` → используется `busiest->cfs.h_nr_running` |
| 0367 | tick/nohz: Avoid unused timekeeping_max_deferment() calls | Klozz `177baf030e` | `kernel/time/tick-sched.c` | `timekeeping_max_deferment()` только на CPU с do_timer, иначе `KTIME_MAX` |
| 0368 | hrtimer: Avoid pointless reprogramming in __hrtimer_start_range_ns() | upstream `d19ff16c11db` / stable `61397c2ab2a7` | `kernel/time/hrtimer.c` | при `in_hrtirq` повторное программирование clock event не делается (ранний выход после `enqueue_hrtimer()`) |
| 0369 | workqueue: Fix NULL current_pwq deref in flush dependency check | stable 6.1.189 `cc190a6a1d20` | `kernel/workqueue.c` | проверка `worker->current_pwq` перед разыменованием |
| 0370 | BACKPORT: workqueue: Reduce expensive locks for unbound workqueue | Klozz `62696dc9de` | `kernel/workqueue.c` | блокировка пула в `flush_workqueue_prep_pwqs()` берётся только при смене пула |
| 0371 | media: videobuf2: Fix device reference leak in vb2_dc_alloc error path | stable 6.1.160 `08fdc582fb60` | `drivers/media/common/videobuf2/videobuf2-dma-contig.c` | `put_device(buf->dev)` в ошибке `dma_alloc` |
| 0372 | media: v4l2-ctrls-request: add NULL check in v4l2_ctrl_request_complete() | stable 6.1.183 `96329cb192ea` | `drivers/media/v4l2-core/v4l2-ctrls-request.c` | чистый `goto error` при NULL от `media_request_object_find()` |
| 0373 | media: hevc: add bounded tile-count helpers | stable 6.1.189 `4a0a3732c7e3` | `include/media/v4l2-hevc.h` (новый) | `v4l2_hevc_pps_num_tile_columns()/tile_rows()` с границами `column_width_minus1[20]`/`row_height_minus1[22]` |
| 0374 | media: v4l2-ctrls: validate HEVC tile counts | stable 6.1.189 `975e01804889` | `drivers/media/v4l2-core/v4l2-ctrls-core.c` | `num_tile_columns_minus1`/`num_tile_rows_minus1` в границах массивов, иначе `-EINVAL` (зависит от 0373) |
| 0375 | media: v4l2-ctrls: validate HEVC active reference counts | stable 6.1.183 `3299c3905f3f` | `drivers/media/v4l2-core/v4l2-ctrls-core.c` | `num_ref_idx_l0/l1_active_minus1 < V4L2_HEVC_DPB_ENTRIES_NUM_MAX` |
| 0376 | udmabuf: Do not create malformed scatterlists | stable 6.1.184 `49ff67f4f88f` | `drivers/dma-buf/udmabuf.c` | при ошибке `sg_alloc_table_from_pages()` нет повторного освобождения таблицы |

### Отброшено KMI-гейтом
- `c737f40bd202` (media: vb2: use ssize_t for vb2_read/vb2_write, stable 6.1.183) — меняет тип возврата экспортируемого `vb2_read`: CI run `53090564672` (14 патчей, компиляция прошла) упал на KMI: `vb2_read: 0xf618b20c != 0x6b862f1c` (1 CRC changed). Патч удалён, 0373–0377 перенумерованы в 0372–0376 (коммит `4aaf7ef`). Повторно не добавлять.

### Ранее разобранные кандидаты (исключены, см. также v27-подборку)
- дубли: `39d707097a08` (=0049), `cfabe909e6` (=0154), `77193fc82578` (=0011), `4da2b897283c` (=0001), `31640cb7452e` (=0014), `463147b7aac3` (=0147);
- не ложатся на вендор: `28e52c784cfc`/`04363a6de58f` (PELT lost idle time), `5b4634b2c8d3` (нужны переименования 6.1.158), `1e5ca82eee59` (нужен `timer_shutdown_sync()`), `94b32b473914`/`dd7f1e572f44` (`ubuf->sg_dir`), YAAP util_est-серия (`619a34104d1a`/`f105954eb6a1`/`e96e6e2e7fe2`), sai-g3p (EEVDF), Klozz task_h_load/backlink (`db2808d599`/`5f65f2a371`/`a268dd94cf`), `de97cc9d33d1` (SMT);
- `2627e17e4c51` (revert роста `max_newidle_lb_cost`) оставлен как есть;
- пины KSU/SUSFS/VPNHide не двигались (`5d63ab513a65` / `c18c45ccfdd8` / `6022782536db`), NoMount main v1.4.3 (`45acd7e0`) подтягивается автоматически.

### Потребление при видео — что реально меняется
- Декодер (venus), GPU (KGSL), дисплей/LTPO, cpufreq-hw, devfreq и DTS/DTBO — вендорные модули (`*.ko`), в Image-only сборке не пересобираются; частоты/напряжения декодера и GPU, политика LTPO и регулятор экрана этим ядром не меняются.
- Что может снизить накладные расходы во время воспроизведения: меньше лишних перепрограммирований hrtimer и вызовов `timekeeping_max_deferment()` (0367/0368 — таймерный путь, чаще спит CPU), меньше работы планировщика при балансировке (0364–0366), дешевле блокировки в flush workqueue (0369/0370).
- 0371–0376 — корректность/утечки/валидация параметров HEVC и dma-buf на пути буферов, а не «экономия ватт».
- Прямых замеров энергопотребления на 13R нет; цифры не заявлялись. Основной расход при видео задают экран (refresh rate, яркость, LTPO), декодер и приложение; из ядровых рычагов в сборке уже есть schedutil + BORE, ADIOS, AutoFDO/MLGO.

### Сборка и проверки
**CI v28 (run 53091382023, ветка `v28`, head `4aaf7ef38738b682743fb6c51750d76258e5115a`, 2027-01-01T04:57:18Z → 05:04:16Z, success; job build 6m 40s, сборка ядра 3m 57s; make_release=false, patches_ref=main, ksu_options pinned KSUN).** Лог `tools/v28/job_v28d.txt` (19538 строк).
- Extra guard: self-test 8/8, `366 patches, unique prefixes and subjects`; 1 дубль уже обработан CVE-шагом. Все 13 патчей 0364–0376 применились (только offset'ы, fuzz/rejects нет); 0373 создаёт `include/media/v4l2-hevc.h`.
- Попытки до этого: run `53089308000` — ошибка компиляции 0366 (`no member named 'h_nr_queued' in 'struct cfs_rq'`) → исправлено на `cfs.h_nr_running` (коммит `f9dfbb5`); run `53090564672` — компиляция прошла, KMI-гейт: `vb2_read` CRC (`0xf618b20c != 0x6b862f1c`) → 0372 удалён (коммит `4aaf7ef`).
- KMI: `3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed (Image-only: module exports not built)`.
- Config gate: self-test 10/10, `matches the known-good baseline apart from 1 allowed option(s): CONFIG_VPNHIDE`.
- BORE: `active at boot`; ADIOS: `default`; AutoFDO: AOSP android16-6.12 GKI profile, 4085062 bytes, sha256 `a352787f533afd7b0bc7612c18c619ffdcbdecbbb195c06eccb3c39329c879fa`.
- Local dry-run (`tools/v29/dry5`, вендор + приоры 0010/0011/0049/0086/0154/0162/0347): все 13 патчей rc=0, rejects нет.

**Релиз op13r-v28** (target `4aaf7ef38738b682743fb6c51750d76258e5115a`, опубликован 2027-01-01T05:07:53Z, not draft/prerelease, 3 ассета; заметки `tools/v28/rel_v28.md`, readback `tools/v28/rel_v28_readback.md` 9468 символов, 0 mojibake, 0 плейсхолдеров):
- `v28_boot.img` 201326592, sha256 `324cdbc392c52e08f2ae289b4d510528028d52cee54723156d2172159bbf761e` (kernel==src true);
- `v28_AK3_OP13r_android14-6.1.157_KSUN_33780_NMS_1.36.19.zip` 18799794, sha256 `4d31a11be658196c3a488a4c77a084e6431708c69cf11af34a76707db02b0cca` (внутренний Image sha256 `3cf00dbd838a283d9f26606c78f89a8ae91a8a893bd456d5f15d8478bd0b657f` = Image из артефакта);
- `v28_ReKernel_OP13r_android14-6.1.zip` 15473, sha256 `16b039fdbd0855bd3ffbc8627cfba06e6cbd15ba7b2048fe9ba248a66bdb741d` (Re-Kernel v11.7-ac08296).
- Image 38566400, sha256 `3cf00dbd838a283d9f26606c78f89a8ae91a8a893bd456d5f15d8478bd0b657f` (v27 `5f64ffdf…`). Артефакты CI: AK3 18382084872, ReKernel 18383000549, matrix.json 18381419240, ccache-binary 18382286566. `OP13r_A16.txt`: android14-6.1.157 / A16 / KSUN / 33780 / v2.4.0; `kernel.release`: `6.1.157-android14-11-o-gf068d80bf43b`.
- **v28 проверен на устройстве 01.01.2027 — работает** (сообщение пользователя «работает все»). Заметки релиза обновлены (`tools/v28/rel_v28b.md`, readback `tools/v28/rel_v28_readback2.md`, 9772 символа, 0 mojibake): верхняя строка и разделы «Сборка и проверки»/«Откат» переведены в проверенное состояние. Проверенные релизы: v28 (01.01.2027), v26 (31.12.2026); v27 на устройстве не проверялся; откат на v26/v27/v25/v24.


## 11. v29 (01.01.2027): сон/пробуждение, нехватка памяти, PSI, binder, BORE — extras 0377–0391

Запрос пользователя: «Быстрее засыпание и пробуждение / Меньше пауз при нехватке памяти / Нет ложных сигналов о нехватке памяти / оптимизация BORE / Исправлена утечка памяти в binder». Подборка свежих upstream-стабильных (6.1.160–6.1.194) и Klozz-коммитов, применимых к вендорному 6.1.157 без новых Kconfig-символов и без изменения ABI, плюс одна своя микро-оптимизация BORE. Итог: **15 патчей (0377–0391)**, всего 381 extras; ветка `v29`, head `c99309837c22f2911a30213e2326e73102a04996` (родитель — master `541ace7`).

### Состав v29
| # | Патч | Источник | Файлы | Суть |
|---|---|---|---|---|
| 0377 | mm/vmscan: wake up flushers conditionally to avoid cgroup OOM | stable 6.1.193 `de88a5af6fe3` | `mm/vmscan.c` | MGLRU: флашер будится только если все взятые file-folio грязные и не в writeback; адаптировано под вендор (нет метки `done:`, вызов после `try_to_shrink_lruvec()` перед `clear_mm_walk()`) |
| 0378 | mm: vmscan: fix dirty folios throttling on cgroup v1 for MGLRU | stable 6.1.193 `cf62a84f1553` | `mm/vmscan.c` | при несработавшем штатном throttling — `reclaim_throttle(pgdat, VMSCAN_THROTTLE_WRITEBACK)`; зависит от 0377 |
| 0379 | mm: memcg: stop reclaim when a limit update is superseded | stable 6.1.188 `5c6f87d33733` | `mm/memcontrol.c` | reclaim прекращается, если параллельно лимит memcg уже обновлён |
| 0380 | memcg: bypass the reclaim and oom killer for dying tasks once oom_reaper is done | stable 6.1.193 `a133be7d5696` / upstream `6b0d1083364f` | `mm/memcontrol.c` | умирающие задачи после oom_reaper не запускают reclaim и не попадают под OOM killer |
| 0381 | mm: memcontrol: raise MEMCG_MAX for charges that fail without reclaiming | stable 6.1.193 `f8634b061546` / upstream `374f65b14819` | `mm/memcontrol.c` | корректный лимит при неудачном charge без reclaim; зависит от 0380 |
| 0382 | mm: page_alloc: do not give all non-blocking requests reserve access | stable 6.1.193 `d6a54efb308d` / upstream `6ee3d87b9408` | `mm/internal.h`, `mm/page_alloc.c` | `ALLOC_MASK_ATOMIC`: резерв pages — только блокирующим запросам |
| 0383 | mm: page_alloc: remove ALLOC_NON_BLOCK from ALLOC_RESERVES | stable 6.1.194 `f7cf27114150` / upstream `fe21f930d1e6` | `mm/internal.h` | продолжение 0382: неблокирующие запросы резерв не трогают; зависит от 0382 |
| 0384 | sched/psi: fix race between file release and pressure write | stable 6.1.191 `58e6ca11e45c` / upstream `a5b98009f16d` | `kernel/cgroup/cgroup.c` | `ctx = of->priv` под `cgroup_kn_lock_live()`, выход через `cgroup_kn_unlock(of->kn)`; адаптировано к pre-OFD `pressure_write()` |
| 0385 | binder: fix is_failure flag for superseded transaction cleanup | stable 6.1.191 `f4c072e544b8` | `drivers/android/binder.c` | корректный флаг `is_failure` |
| 0386 | binder: fix leaked fd fixups on TF_UPDATE_TXN supersede | stable 6.1.191 `ab3f0ea529d4` | `drivers/android/binder.c` | освобождение fd fixups при supersede `TF_UPDATE_TXN` (пара к 0385) |
| 0387 | blk-mq: Abort suspend when wakeup events are pending | stable 6.1.160 `7c2c131f2c2f` / upstream `c196bf43d706` | `block/blk-mq.c` | в `blk_mq_hctx_notify_offline()` ожидание запросов прерывается при `pm_wakeup_pending()`: `clear_bit(BLK_MQ_S_INACTIVE)`, `-EBUSY`; адаптировано: локальный прототип вместо `#include <linux/suspend.h>` |
| 0388 | FROMLIST: PM: runtime: Allocate pm_wq with WQ_HIGHPRI | Klozz `6182c476b654` | `kernel/power/main.c` (+ extra 0153) | `pm_wq` с `WQ_HIGHPRI`: работы runtime PM не ждут в общей очереди |
| 0389 | ANDROID: fuse: Use freezable wait in request_wait_answer | Klozz `01f387a456` | `fs/fuse/dev.c` | ожидание ответа через freezable wait (`TASK_FREEZABLE`) |
| 0390 | PM: CPU: Restore synchronize_rcu() to cpu_pm_unregister_notifier() | stable 6.1.193 `0d2c31dd508a` / upstream `61f7eee7d466` | `kernel/cpu_pm.c` | возвращён `synchronize_rcu()` при снятии notifier'а |
| 0391 | sched/bore: Skip needless priority recomputation in update_penalty() | наша (по `kernel/sched/bore.c` BORE 7.0.6) | `kernel/sched/bore.c` | `reweight_task_by_prio()` не вызывается, если penalty или его старший байт `(penalty >> 8)` не изменились |

### Адаптации под вендорские файлы
- 0377/0378: в вендорском MGLRU `lru_gen_shrink_lruvec()` нет метки `done:`; хунки перегенерированы из реального pre-состояния (`OnePlusOSS/android_kernel_common_oneplus_sm8650` @ `7a7ae28e849b0f9b42b8b6fc26feebe1864bf7ac` + extras < 0377). Первая попытка (run `53179664109`): hunk #5 с fuzz 2 ушёл в `lru_gen_seq_write()` → ошибка компиляции `mm/vmscan.c:6531`.
- 0384: вендорный PSI pre-OFD (3-аргументный `psi_trigger_create(group, buf, res)`); хунк перегенерирован из реального `kernel/cgroup/cgroup.c`. Первая попытка (run `53178251346`): hunk FAILED.
- 0387: upstream добавляет `#include <linux/suspend.h>`, но в вендорном `block/blk-mq.c` этот include меняет genksyms-CRC всех 30 экспортов файла (run `53181334809`: 3577/3582 импортов, 30 CRC changed). Замена — локальное объявление `extern bool pm_wakeup_pending(void);` в начале файла; код изменён идентично upstream. Финальный run `53182897188`: 0 CRC changed.
- 0388: применился с fuzz 3 (offset 63 строки) относительно вендорного `kernel/power/main.c` после extra 0153; проверено по логу CI.
- 0391: написана нами; `update_penalty()` пересчитывает приоритет только при изменении penalty или `(penalty >> 8)` (единственное, что читает `bore_score()`); семантика не меняется.

### Разобрано и не вошло
- psimon kthread outside cgroup_mutex (stable 6.1.191 `98c65eb367ae` / upstream `fadeedd7cfc5`) — требует rtpoll-архитектуры PSI, которой в вендорных pre-OFD `kernel/sched/psi.c` / `kernel/cgroup/cgroup.c` нет.
- PM: runtime: do not clear needs_force_resume with enabled runtime PM (`5a48efc7624e`) — в вендорном `drivers/base/power/runtime.c` `pm_runtime_reinit()` уже early-return при `pm_runtime_enabled(dev)`.
- erofs PSI (`a35e45b49418`) — не применимо к вендорному erofs.
- Пины KSU/SUSFS/VPNHide не двигались (`5d63ab513a65` / `c18c45ccfdd8` / `6022782536db`), NoMount main v1.4.3 (`45acd7e0`) подтягивается автоматически.

### Сборка и проверки
**CI v29 (run 53182897188, ветка `v29`, head `c99309837c22f2911a30213e2326e73102a04996`, 2027-01-01T18:46:49Z → 18:53:29Z, success; job build 6m 11s, сборка ядра BUILD_TIME 220 s; make_release=false, patches_ref=main, ksu_options pinned KSUN).** Лог `tools/v29/ci/job4.log` (19584 строки).
- Extra guard: self-test 8/8, `381 patches, unique prefixes and subjects`; 1 дубль уже обработан CVE-шагом. Все 15 патчей 0377–0391 применились, FAILED нет (только offset'ы; 0388 — fuzz 3, offset 63).
- Попытки до этого: run `53178251346` — 0384 hunk FAILED на pre-OFD `cgroup.c`; run `53179664109` — ошибка компиляции `mm/vmscan.c:6531` (0377 hunk #5 с fuzz попал в `lru_gen_seq_write()`); run `53181334809` — KMI: 30 CRC changed (все экспорты `block/blk-mq.c`, 3577/3582 импортов) из-за `#include <linux/suspend.h>` в 0387.
- KMI: `3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed (Image-only: module exports not built)`.
- Config gate: self-test 10/10, `matches the known-good baseline apart from 1 allowed option(s): CONFIG_VPNHIDE`.
- BORE: `active at boot`; ADIOS: `default`; AutoFDO: AOSP android16-6.12 GKI profile, 4085062 bytes, sha256 `a352787f533afd7b0bc7612c18c619ffdcbdbcbbb195c06eccb3c39329c879fa`.
- Local dry-run (`tools/v29/realvfy.py`: реальные вендорские файлы + extras < 0377 с `-F 3`, результат `tools/v29/realvfy5.out.txt`): все 15 патчей rc=0; диффы `realpre → realvfy` по `mm/vmscan.c` и `block/blk-mq.c` содержат только ожидаемые хунки.

**Релиз op13r-v29** (target `c99309837c22f2911a30213e2326e73102a04996`, опубликован 2027-01-01T18:56:42Z, not draft/prerelease, 3 ассета; заметки `tools/v29/rel_v29.md`, readback `tools/v29/rel_v29_readback.md` 9661 символ — совпадает с файлом заметок, 0 mojibake, 0 плейсхолдеров):
- `v29_boot.img` 201326592, sha256 `3b500287fd3f309cf52d24e7913fe3726156d634ff0bc19aee4143c75ea773b9` (kernel==src true);
- `v29_AK3_OP13r_android14-6.1.157_KSUN_33780_NMS_1.36.19.zip` 18798908, sha256 `56822705303ac86253615758499e6da967544d529df3c8c1d609d17e2bcb9f1a`;
- `v29_ReKernel_OP13r_android14-6.1.zip` 15473, sha256 `4b5c26301e98241dd2494468df0235a2bbe4385626eaf193c3d541131c75621a` (Re-Kernel v11.7-ac08296).
- Image 38566400, sha256 `1d0553a67ec38f02579bdc5bb5ec5662e9dece82afeafa1801674e933bc9abb4` (v28 `3cf00dbd838a…`). Артефакты CI: AK3 18419412288, ReKernel 18418773066, matrix.json 18419181069, ccache-binary 18418148255. `OP13r_A16.txt`: android14-6.1.157 / A16 / KSUN / 33780 / v2.4.0; `kernel.release`: `6.1.157-android14-11-o-gf068d80bf43b`.
- **v29 на устройстве не проверялся**; проверенные релизы — v28 (01.01.2027, «работает все») и v26 (31.12.2026); v27 не проверялся; откат на v28/v26/v27/v25/v24.


## 12. v30 (01.01.2027): FAIR/PELT, unbound RCU, kernfs stack-buf, F2FS punch/checkpoint, stable 6.1.195–196 — extras 0392–0413

Запрос пользователя: «FAIR (Sultan sched/fair + 16 ms PELT), Small kernfs writes without allocation, unbound RCU workers, ещё оптимизация/фиксы/улучшения/обновление/патчи» + обзор кандидатов из LKML/LKM (01.01.2027). FAIR уже был в 0347 (идентичен WildKernels `common/fair_6.1.patch`) — новый патч не понадобился. Итог: **22 патча (0392–0413)**, всего 403 extras; ветка `v30`, код-коммит `f688b8907620fda20c1e60d454d41c39faba8c8f` (родитель — master `e6472a6`).

### Состав v30
| # | Патч | Источник | Файлы | Суть |
|---|---|---|---|---|
| 0392 | rcu: Make the grace period workers unbound again (android14-6.1) | Sultan Alsawaf `450861b` (WildKernels `common/rcu_unbound_6.1.patch`, порт fatalcoder524) | `kernel/rcu/tree.c` | `rcu_gp_wq`/`rcu_par_gp_wq` с `WQ_UNBOUND`; при `CONFIG_RCU_EXP_KTHREAD=y` активное изменение — только `rcu_gp_wq` |
| 0393 | kernfs: avoid dynamic memory allocation for small write_iter buffers (android14-6.1) | Sultan Alsawaf `7798189` (WildKernels `common/kernfs_stackbuf_6.1.patch`) | `fs/kernfs/file.c` | буфер 64 байта на стеке для записей < 64 байт, без kmalloc/kfree; `#include <linux/sizes.h>` |
| 0394 | kernfs: recheck of->released after acquiring the active reference | stable 6.1.195 `0d3a52fe8474` | `fs/kernfs/file.c` (после 0077, 0393) | повторная проверка `of->released` под active-ref (+6 строк); **отличие от upstream:** `bool released:1` и обычная запись сохранены, хунк `include/linux/kernfs.h` и READ_ONCE/WRITE_ONCE не взяты — см. «KMI и 0394» |
| 0395 | f2fs: don't reserve a block beyond i_size when punching a hole (1/2) | linux-f2fs-devel, Karim Jobeily, 01.01.2027 | `fs/f2fs/file.c` | `punch_fill_zero()` не зовёт `fill_zero()` для блока за `i_size`; 3 вызова в `f2fs_punch_hole()`; адаптация: `((loff_t)bidx << PAGE_SHIFT) >= i_size_read(inode)` |
| 0396 | f2fs: punch holes that start at or beyond i_size (2/2) | linux-f2fs-devel, Karim Jobeily, 01.01.2027 | `fs/f2fs/file.c` | ранний выход для inline-inode при `offset >= i_size`; из `f2fs_fallocate()` убрана проверка `offset >= inode->i_size`; зависит от 0395 |
| 0397 | f2fs: write a checkpoint in fsync after a node block is removed | linux-f2fs-devel, Karim Jobeily, 01.01.2027 | `fs/f2fs/checkpoint.c`, `fs/f2fs/f2fs.h` (после 0155), `fs/f2fs/file.c`, `fs/f2fs/node.c`, `include/trace/events/f2fs.h` | метка `TRUNC_NODE_INO` в `truncate_node()`, ветка `CP_TRUNC_NODE` в `need_do_checkpoint()`, trace-строка; roll-forward recovery не воскрешает удалённые блоки узлов |
| 0398 | arm64: lib: Optimize memcmp | upstream `ca82046a8aac` (Wilco Dijkstra, WildKernels `common/optimise_memcmp.patch`) | `arch/arm64/lib/memcmp.S` | новый `__pi_memcmp`: +~25% на малых/средних, +~50% на больших (64-байтный SIMD-цикл); только ассемблер |
| 0399 | cpufreq: Skip inactive policies in cpufreq_driver_target() | stable 6.1.195 `5704efd9bf15` / upstream `c5bdb8757372` | `drivers/cpufreq/cpufreq.c` (после 0019) | `-EBUSY` при неактивной политике; адаптация: проверка внутри `down_write()/up_write()` вместо `guard(cpufreq_policy_write)` |
| 0400 | cgroup/freezer: test the freeze trap bit under siglock | stable 6.1.196 `9b20bc2c6788` | `kernel/cgroup/freezer.c` | проверка freeze-trap бита под siglock |
| 0401 | fuse: clear the old EOF tail before writeback-cache writes | stable 6.1.195 `b3d204986b4d` | `fs/fuse/file.c` (после 0115) | `truncate_pagecache_range()` в `fuse_write_begin()` при `pos > i_size` |
| 0402 | tcp: fix division by zero in tcp_cong_avoid_ai() | stable 6.1.196 `5e7d4b886a45` | `net/ipv4/tcp_cong.c` | деление на ноль |
| 0403 | tcp: fix negative sk_forward_alloc after MSG_ZEROCOPY append | stable 6.1.195 `5dd5222dfddd` | `net/ipv4/tcp.c` (после 0009, 0169) | отрицательный `sk_forward_alloc` |
| 0404 | tcp: fix shift-out-of-bounds in inet_csk_rto_backoff() | stable 6.1.195 `6cb75869a33d` | `include/net/inet_connection_sock.h` (после 0169) | только тело `static inline` — CRC не меняются |
| 0405 | mm/khugepaged: don't map folios that are not uptodate in MADV_COLLAPSE | stable 6.1.195 `855e9b78d61c` | `mm/khugepaged.c` | не маппить не-uptodate folio |
| 0406 | mm/memfd: handle GUP pins more reliably when write sealing | stable 6.1.195 `a61f86411015` | `mm/memfd.c` | корректная работа с GUP-пинами при write-sealing |
| 0407 | mm/huge_memory: use NOFS when allocating while splitting folios | stable 6.1.196 `7dcb4ef2f8d3` | `mm/huge_memory.c` (после 0098) | `memalloc_nofs_save()`/`restore()` в `split_huge_page_to_list()` |
| 0408 | mm/page_alloc: apply per-task GFP context in bulk allocator | stable 6.1.195 `f8be45a0988d` | `mm/page_alloc.c` (после 0362, 0382) | `current_gfp_context()` в `__alloc_pages_bulk()` |
| 0409 | block: fix BLKSECDISCARD zero-length range causing page cache invalidation | stable 6.1.195 `48aa8d2fb30d` | `block/ioctl.c` | нулевой диапазон BLKSECDISCARD |
| 0410 | blk-mq: reset queue state on scheduler teardown | stable 6.1.195 `d2d05fc86d9a` | `block/blk-mq-sched.c` | сброс состояния очереди при снятии планировщика |
| 0411 | net: skbuff: uncharge trimmed zerocopy frags on error | stable 6.1.195 `dbf3f0a617f1` | `net/core/skbuff.c` (после 0265) | uncharge обрезанных zerocopy-фрагментов при ошибке |
| 0412 | cgroup: fix divide error on long fractions in cgroup_parse_float | stable 6.1.195 `e4c1bc3d9800` | `kernel/cgroup/cgroup.c` (после 0220, 0384) | деление на ноль при длинных дробях |
| 0413 | mm/mmu_gather: flush pending references early before the folio limit | stable 6.1.195 `9e327ee1267a` | `include/asm-generic/tlb.h`, `include/linux/mm.h`, `mm/memory.c` (после 0163, 0168), `mm/mmu_gather.c` | `FOLIO_REF_COUNT_FLUSH_LIMIT` (только макрос) и досрочный flush в `__tlb_remove_page_size()` |

### FAIR и PELT
- Sultan sched/fair + 16 мс PELT уже включены в v29 патчем `0347-sched-fair-sultan-placement-and-pelt-optimizations-android14.patch` (порт fatalcoder524: 60d154f, bf7443e, 5dca47b, 9fdc36b, 95cae7f — `LOAD_AVG_PERIOD 16`). WildKernels `common/fair_6.1.patch` идентичен 0347 → нового патча в v30 нет.

### Адаптации под вендорские файлы
- Все 22 патча сгенерированы из реального pre-состояния (`OnePlusOSS/android_kernel_common_oneplus_sm8650` @ `7a7ae28e849b0f9b42b8b6fc26feebe1864bf7ac` + extras < 0392, включая OnePlus `oplus_f2fs` уже в вендоре) и проверены последовательным применением `patch -p1 --forward -F 0` (rc=0, 0 offset, 0 fuzz).
- 0394 перегенерирован поверх применённого 0393 (тот же `fs/kernfs/file.c`), иначе — offset 1–6 строк.
- 0394 (ABI-безопасная версия): от upstream-патча остаётся только перепроверка `if (unlikely(of->released)) { kernfs_put_active(of->kn); return NULL; }` после `kernfs_get_active(of->kn)` в `kernfs_get_active_of()`. Хунк `include/linux/kernfs.h` (`bool released:1` → `bool released`) и перевод обращений на `READ_ONCE()`/`WRITE_ONCE()` убраны: на битовое поле они всё равно неприменимы, а смена токенов структуры ломает KMI (ниже).
- 0399: upstream использует `guard(cpufreq_policy_write)(policy)`; в вендоре `guard()` нет — проверка `if (unlikely(policy_is_inactive(policy)))` внутри `down_write(&policy->rwsem)`, перед возвратом `up_write()` и `return -EBUSY;`.
- 0395/0396: вендорный `fs/f2fs/file.c` работает в страницах (`PAGE_SHIFT`/`PAGE_SIZE`), upstream — в блоках (`F2FS_BLK_TO_BYTES`/`F2FS_BLKSIZE`). `f2fs_fallocate()` сохраняет OnePlus `f2fs_info()`-лог.
- 0397: у вендора в enum'ах есть дополнительные `FLUSH_INO` и `CP_DEDUPED` — `TRUNC_NODE_INO` вставлен перед `FLUSH_INO`, `CP_TRUNC_NODE` после `CP_DEDUPED`. Вендорный `set_node_addr()` не перезаписывает `ni->blk_addr`, поэтому проверка `ni.blk_addr != NEW_ADDR` работает; комментарий в `checkpoint.c` обновлён (в вендоре не было `XATTR_DIR_INO`).
- 0401: в вендорном `fuse_write_begin()` `loff_t fsize;` уже объявлена — вставка после `WARN_ON(!fc->writeback_cache);`.
- 0407: хунки перегенерированы под вендорский `mm/huge_memory.c`; между проверкой writeback и `out:` нет ранних возвратов — save/restore NOFS корректны.

### Разобрано и не вошло
- **mm/rmap: batched TLB flush generations** (`227a1db6ad14`) — KMI: меняет `struct mm_struct` (`atomic_t tlb_flush_batched` → две atomic), CRC всех экспортов с `mm_struct`.
- **arm64 errata** `55213e42a613` (Cortex-A715/A720 AMU core counter) и `bda781f2df9c` (extend AMEVCNTR01) — нет инфраструктуры `ARM64_WORKAROUND_BROKEN_AMU_CONSTCNT`/`ARM64_ERRATUM_3821522` в вендорном `cpu_errata.c`, новые Kconfig-символы.
- Stable-кандидаты с rc=1 на вендорском дереве: `1c4e7cbb2f99` cpuset, `22ec246df329` tcp fraglist GSO, `4682f00521b8` futex requeue-PI, `64dcb8a664a2` sk_stream_wait_memory, `74e3a3b790f6` mmzone zoneref, `bc39b7590009` MADV_FREE PMD THP, `bef0b3d2c51d` maple_tree.
- Обзор без применимого патча под 6.1.157: `decay_pcp_high` v3 (нет функции), arm64 stack randomization (6.1: 18 бит, нет `mmap_rnd_bits_max`), khugepaged v2, filemap reverse readahead v3 (код 7.2), FastRPC DMA fix (эпоха 7.3), short-slice v4, zswap large swap-in.
- WildKernels: `force_tcp_nodelay`, `hide_adb_jdwp_sockets` (SUSFS-хуки), `fake_config`, `unicode_bypass_fix_6.1+`, `schedutil` — отклонены/не в цепочке.

### KMI и 0394: почему убран хунк include/linux/kernfs.h
- Первая попытка v30 (run `53204782574`, head `9a8970b`) собралась полностью, но KMI-гейт упал: 1300/3582 импортов, 8435/8765 символов, **5430 CRC changed** (изменённые CRC — в том числе среди 2349 импортов вендорских модулей; 2282 modversion-предупреждений; 1333 из 1415 genksyms-TU не попали в кэш и пересчитались заново — с корректными для пропатченных заголовков, но не стоковыми CRC).
- Причина — не кэш и не modpost, а сам патч: genksyms при экспанде типа рекурсивно обходит `struct kernfs_open_file` по указателям и указателям на функции. До него доходят `struct device` → `struct kobject` → `struct kernfs_node` → `struct kernfs_ops` (колбэки `open/release/read/write/poll/mmap` принимают `struct kernfs_open_file *`), а также `struct clk_hw`, `struct task_struct`, `struct inode` и др. Поэтому смена токенов структуры (удаление `:1`) сдвинула CRC тысяч экспортов, включая `__clk_get_hw` и прочие символы `drivers/clk/clk.c`. Подтверждено по сохранённому кэшу: запись genksyms для `clk.o` (`cf/cf37c6d0…`) содержит `__clk_get_hw 0xe01d2243` (новый, неверный) при стоковом `__clk_get_name 0xc569d8ce`.
- Остальные 21 патч проверены на genksyms-нейтральность: 0397 меняет константы enum только в f2fs (0 f2fs-символов в списке изменённых), 0404 — только тело `static inline`, 0413 добавляет лишь `#define FOLIO_REF_COUNT_FLUSH_LIMIT` в `mm.h` и комментарии в `tlb.h`. Новый ключ кэша для всех TU, зависящих от `kernfs.h`, вынуждает пересчитать их со стоковым `kernfs.h` → стоковые CRC.
- Исправленный 0394 меняет только `fs/kernfs/file.c` (+6 строк, один хунк) и не трогает заголовки; урок на будущее: любое изменение полей/типов в заголовках, достижимых из `kobject`/`device`/`kernfs_node`, `task_struct`, `inode`, `mm_struct`, `clk_hw` и т.п., нужно считать KMI-опасным даже без экспортов, принимающих структуру напрямую.

### Сборка и проверки
- CI: GitHub Actions run `53214318189` (ветка `v30`, head `f688b8907620fda20c1e60d454d41c39faba8c8f`), conclusion **success**; job `build (OP13r, …)` — завершён за 21 мин 59 с (BUILD_TIME: 1150 s).
- Extra patch guard: self-test 8/8, `403 patches, unique prefixes and subjects`.
- KMI: `✔ 3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed (Image-only: module exports not built)`.
- Config gate: `self-test 10/10, matches the known-good baseline apart from 1 allowed option(s): CONFIG_VPNHIDE`.
- BORE: `✅ active at boot · ADIOS: ✅ default`; AutoFDO: профиль проверен — AOSP android16-6.12 GKI profile, 4085062 bytes, sha256 a352787f533afd7b0bc7612c18c619ffdcbdecbbb195c06eccb3c39329c879fa (как в v26–v29).
- sha256: `v30_boot.img` — `84f48239feed17c87d8d94e5bbcf867ea3ff13aa067c565dd11ed82b6b859c8b`; `Image` — `f9f680d0a061fc736ff8c25111d1c92e2df4ba2ce6a718ed2cd381859b40006e` (v29: `1d0553a6…`); AK3 zip — `1d9d3c5b98c89d050967f372dc27efd7319997fc6fcbec7e4b9056ddecc31cb4`; Re-Kernel zip — `bbe17e9da421bcb57c19dbca73445284253db5280885b0ba39324fff9fc65350`.
- Релиз `op13r-v30` создан с тремя ассетами; **v30 на устройстве ещё не проверен** (откат — проверенный v29, затем v28/v26).


## 13. v31 (02.01.2027): сетевые фиксы stable 6.1.197 (tcp_metrics SipHash, ICMPv4→IPv6 сокеты, UDP reuseport, MPTCP, TCP CA reset, TUN, macvlan/macsec), тюнинг сборки ThinLTO `--lto-O3` + `-mtune=cortex-a720` — extras 0414–0421

Запрос пользователя: «rust more fixes new code optimizations better battery compile optimize» (02.01.2027). Итог: **8 новых патчей (0414–0421)**, всего 411 extras; ветка `v31`, код-коммит `280fc4eafe9e9b6729347e7aac42b72f2f46e351` (родитель — master `2d38e88`), плюс правка `.github/actions/build-kernel/action.yml` (тюнинг сборки OP13r).

Про «батарею» и «новые оптимизации кода»: все WildKernels-патчи из шага «Apply Optimisation Patches» (`repo/configs/OP13r.json`: `"opt": true`) уже применяются в каждой сборке v24–v30 — это `optimized_mem_operations`, `mem_opt_prefetch`, `reduce_cache_pressure`, `minimise_wakeup_time`, `int_sqrt`, `reduce_gc_thread_sleep_time`, `add_timeout_wakelocks_globally`, `f2fs_reduce_congestion`, `f2fs_enlarge_min_fsync_blocks`, `reduce_freeze_timeout`, `clear_page_16bytes_align`, `add/re_write_limitation_scaling_min_freq`, `adjust_cpu_scan_order`, `avoid_extra_s2idle_wake_attempts`, `disable_cache_hot_buddy`, `increase_ext4_default_commit_age`, `increase_sk_mem_packets`, `reduce_pci_pme_wakeups`, `silence_irq_cpu_logspam`, `silence_system_logspam`, `use_unlikely_wrap_cpufreq`. Повторно в extra их не добавляли. FAIR/PELT уже в 0347, kernfs stackbuf — в 0393. Новые «оптимизации кода» в v31 — только компиляторно-линкёрные (ниже).

### Состав v31 (8 патчей, все из ChangeLog stable 6.1.197)
| # | Патч | Источник | Файлы | Суть |
|---|---|---|---|---|
| 0414 | tcp_metrics: use SipHash to fix remote infoleak of client addresses | stable 6.1.197 `2d638850f74e` / upstream `49e60a8b6101` | `net/ipv4/tcp_metrics.c` | корзина `tcp_metrics` хэшируется SipHash вместо XOR-свёртки адреса; закрывает удалённую утечку адресов клиентов через подбор коллизий и RTO |
| 0415 | ipv4: ignore ICMP errors for IPv6 sockets that never send IPv4 | stable 6.1.197 `363329ee9936` / upstream `10d1066aa67c` | `net/ipv4/route.c`, `net/ipv4/tcp_ipv4.c`, `net/ipv4/udp.c`, `net/mptcp/protocol.h`, `net/mptcp/subflow.c` | `tcp_v4_err()`/`udp_err()` больше не обрабатывают ICMPv4-ошибку на IPv6-сокете с заглушкой `LOOPBACK4_IPV6` (127.0.0.6): KASAN slab-out-of-bounds в `ip6_xmit` (rt6_info как rtable) и обрыв IPv6 handshake; атака удалённая. В `protocol.h` только `WRITE_ONCE` в inline-теле |
| 0416 | udp: only quit inuse scan early on identical SO_REUSEPORT sockets | stable 6.1.197 `d7f433ce85f4` / upstream `d77700039d09` | `net/ipv4/udp.c` (после 0415) | ранний выход из `udp_lib_lport_inuse*()` при первом SO_REUSEPORT-сокете позволял обойти эксклюзивный листенер другого UID и перехватывать UDP |
| 0417 | mptcp: close a subflow reset for a bad mapping | stable 6.1.197 `6f9ea58caa9f` | `net/mptcp/subflow.c` (после 0415) | при фатальной ошибке маппинга — reset сабфлоу и `subflow_sched_work_if_closed()` |
| 0418 | tcp: reset congestion-control state when the route selects a new CA | stable 6.1.197 `db022d5dbccb` / upstream `3935b9d12fdc` | `net/ipv4/tcp_output.c` | `tcp_ca_dst_init()` освобождает старый CA через `tcp_cleanup_congestion_control()` и обнуляет `icsk_ca_priv` перед установкой нового; иначе при CDG — free указателя, который CDG не выделял. Адаптировано под вендорный 6.1.157 (прямое присваивание `icsk_ca_ops`, флаг до него) |
| 0419 | tun: reject iterators that are not user backed in NAPI frags mode | stable 6.1.197 `5d8ccd5f391b` / upstream `892a4baa8285` | `drivers/net/tun.c` | `tun_napi_alloc_frags()` отклоняет `ITER_BVEC` (io_uring fixed-buffer) с `-EINVAL`; иначе сумма размеров фрагментов ≠ `skb->data_len` и возможна утечка памяти ядра |
| 0420 | macvlan: drop the conntrack entry of source-mode clones to fix a double free | stable 6.1.197 `cfb0601de981` / upstream `3b06e1686f15` | `drivers/net/macvlan.c` | `nf_reset_ct(nskb)` на клоне в `macvlan_forward_source_one()` — нет гонки krealloc/double-free неподтверждённой conntrack-записи при RPS |
| 0421 | macsec: drop the conntrack entry of delivered clones to fix a double free | stable 6.1.197 `f9b537291e88` / upstream `81da8512a8c6` | `drivers/net/macsec.c` | `nf_reset_ct(nskb)` на трёх путях доставки клонов в `handle_not_macsec()` |

### Тюнинг сборки OP13r (`action.yml`, после блока MLGO)
- `-mtune=cortex-a720` в `KCFLAGS_EXTRA` при `OP_BRANCH=nms/sm8650` и `BK_OPT=O3` (проба `clang -O3 -mtune=cortex-a720 --target=aarch64-linux-gnu`). SM8650: 1× Cortex-X4 + 5× Cortex-A720 + 2× Cortex-A520.
- При `OP_LTO=thin`: проба `clang -flto=thin -fuse-ld=lld -Wl,--lto-O3,-mllvm=-import-instr-limit=25`; при успехе к `NMS_LD_MLLVM` дописываются `--lto-O3 -mllvm=-import-instr-limit=25`. `ld-wrapper` подставляет `${NMS_LD_MLLVM:-}` последними аргументами `ld.lld`, поэтому: (1) MLGO `-mllvm=-regalloc-enable-advisor=release` сохраняется (он в той же переменной раньше), (2) наш `-import-instr-limit=25` перекрывает `-mllvm -import-instr-limit=5` из top Makefile 6.1.157 (`KBUILD_LDFLAGS`), (3) `--lto-O3` поднимает уровень оптимизации lld по умолчанию (`-O2`) для ThinLTO. Идея из ветки `v13` (`0550df4`), которая так и не была влита в master.
- Пробы при отказе тулчейна печатают `::warning::` и сборка идёт без флага. `.config` не меняется; ccache-ключ прежний, но ccache в direct mode хэширует аргументы компилятора, так что объекты с `-mtune` не переиспользуют старые.
- В логе v31-сборки: `🧠 -mtune=cortex-a720 enabled for nms/sm8650` и `🧠 ThinLTO link tuning enabled: --lto-O3 -mllvm=-import-instr-limit=25` (MLGO остался включён: `🧠 MLGO regalloc advisor enabled (link time, LTO=thin)`).

### Что разобрано и не вошло
- Дубли наших extra-патчей (из ChangeLog 6.1.197): `62f02e1052ef` = 0079, `7794ef69ea7b` = 0101, `e9d8b76e0ea8` = 0102, `2844bc7ee300` = 0117, `94305598d5a2` = 0118, `7514842751aa` = 0137 (dry-run на слепке даёт «Reversed/previously applied» — в CI `--forward` завершил бы шаг с ошибкой, поэтому исключены).
- Не легли на базу 6.1.157: `121e106c72bd` writeback pin bdi (в вендорном `fs/fs-writeback.c` старая `inode_switch_wbs_work_fn()` без per-sb счётчика и `process_inode_switch_wbs`), `61db06eeb406` mptcp reset on abort after fallback (нет `msk->fastclosing` / `ae155060247b`), `ff6b3bb6b0d5` mptcp rtx timer (предпосылка «Avoid scheduling the rtx timer if no data has been pushed» отсутствует — в вендорном `__mptcp_push_pending()` таймер взводится безусловно).
- Исключены ранее: `227a1db6ad14` (mm_struct), `21b19a5ac2ce` (revert i2c-virtio), bump 6.1.197.
- WildKernels `common/` (27 файлов) повторно просмотрены: всё ценное либо уже в opt-шаге, либо в 0347/0393/0177–0180; `fair_6.1.patch` = 0347 и `file_struct_8bytes_align` — в opt-шаге, `force_tcp_nodelay`/`hide_adb_jdwp_sockets`/`fake_config`/`gki_ptrace`/`sultan_ksu_hooks`/`IPv6_NAT_FIX` отклонены.

### KMI и проверки
- Все 8 патчей меняют только тела функций в `.c` (и inline-тело с `WRITE_ONCE` в `net/mptcp/protocol.h` без изменения полей/типов/#define). genksyms-риска нет: `✔ 3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed (Image-only: module exports not built)`.
- Extra patch guard: self-test 8/8, `411 patches, unique prefixes and subjects`. Патчи сгенерированы против слепка «вендор + extras 0001–0413» (307 файлов + 9 сырых файлов `tcp_metrics.c`, `fs-writeback.c`, `udp.c`, `tun.c`, `mptcp/*`, `macvlan.c`, `macsec.c`, скачанных с ветки `oneplus/sm8650_b_16.0.0_oneplus_13r`); последовательное применение `patch -p1 -F 0` на слепке — 8/8 rc=0. `diff --git`/`index`-строки убраны, LF.
- CI: GitHub Actions run `53220878182` (ветка `v31`, head `280fc4eafe9e9b6729347e7aac42b72f2f46e351`), conclusion **success**; job `build (OP13r, …)` — завершён за 20 мин 05 с (BUILD_TIME: 1038 s).
- Config gate: `self-test 10/10, matches the known-good baseline apart from 1 allowed option(s): CONFIG_VPNHIDE`; BORE: `✅ active at boot · ADIOS: ✅ default`; AutoFDO: профиль проверен — AOSP android16-6.12 GKI profile, 4085062 bytes, sha256 a352787f533afd7b0bc7612c18c619ffdcbdecbbb195c06eccb3c39329c879fa (как в v26–v30).
- sha256: `v31_boot.img` — `3a0b7db1a81443bd0de4d053ea56ec85444de5e9f6a1ea0548254584aa3391e9`; `Image` — `be4f679873f8bbd4f2e716fbf00334cdba1ca2e1371d49dfa2f02054f5b5d6b0`; AK3 zip — `0cb4370b00e49aa59bbaa0bd7ec3ff37d9da4c7886023c9202b901bf9ee1743e`; Re-Kernel zip — `cc9971be5163acf52fe4c390920bbf6942cf611d585de6ac00ed7d9e99b1e4c7`.
- v31 на устройстве не проверялся на момент публикации; проверенные релизы для отката: v29, v28, v26, v25, v24, v23 (и v30, тоже без проверки на устройстве).


## 14. v32 (02.01.2027): откат -mtune=cortex-a720 (бутлуп v31), ThinLTO import-limit 12, HOSTLD=ld.lld, тег версии в uname — без новых патчей

Запрос пользователя: «быстро переделать 31 релиз без -mtune=cortex-a720 с ним бутлупит еще оптимизация фиксы баги проверки и сделай чтоб название версии типо ядра там было типо тире v32 и т.д» (02.01.2027).

**Итог:** v31 (код-коммит `280fc4e`, релиз `op13r-v31`) на устройстве не загрузился. Релиз `op13r-v31` и тег удалены; вместо него выпущен **v32** — ветка `v32`, код-коммит `dc90bfc8a917e121dfda2e21ac1b1d5d27dcb9d8` (родитель — master `24cf485`), только правки `.github/actions/build-kernel/action.yml` и `.github/workflows/build-kernel-release.yml`. Новых патчей ядра относительно v31 нет (411 extras, 0001–0421).

### Изменения v32
| Что | Было (v31) | Стало (v32) |
|---|---|---|
| `-mtune=cortex-a720` | проба + `KCFLAGS_EXTRA` | **убрано полностью** (бутлуп на устройстве) |
| ThinLTO link tuning | `--lto-O3 -mllvm=-import-instr-limit=25` при `BK_OPT=O3` | `--lto-O3 -mllvm=-import-instr-limit=12` (умеренный лимит: меньше раздувание кода под L1i/L2 A720/A520), только при `OP_BRANCH=nms/sm8650 && BK_OPT=O3 && OP_LTO=thin`, после MLGO-советника в `NMS_LD_MLLVM`, под пробой lld; при O2 линк-тюнинга нет |
| HOSTLD | `HOSTLD="$COMMON_KERNEL_FOLDER/ld-wrapper"` (6 вызовов make) | `HOSTLD=ld.lld` — целевые LTO/MLGO-флаги не попадают хост-утилитам (fixdep, dtc, objtool) |
| Версия в uname | `6.1.157-android14-11-o-gf068d80bf43b` | + суффикс из нового входа `version_tag`: `6.1.157-android14-11-o-gf068d80bf43b-v32` (в v32 тег `v32`; для v33 и далее — `version_tag=v33` при запуске workflow) |

Детали `version_tag`:
- `.github/workflows/build-kernel-release.yml`: новый вход `workflow_dispatch` `version_tag` (string, default `''`), передаётся в action как `version_tag: ${{ inputs.version_tag }}`.
- `.github/actions/build-kernel/action.yml`: новый input `version_tag`; в шаге «Customize Kernel Branding» пробрасывается через `env: VERSION_TAG` (без подстановки в shell-текст), проверяется по `^[A-Za-z0-9._-]{1,24}$` и при непустом значении дописывается к `CUSTOM_LOCALVERSION="-<android>-<uname>"` как `-<тег>`; печатается `CUSTOM_LOCALVERSION=<...>`. При пустом значении поведение прежнее.
- `.config`/gki_defconfig и набор Kconfig-символов не менялись — config-гейт проходит как раньше (только `CONFIG_VPNHIDE`).

### Config-гейт и первая попытка CI
- Первая попытка (run `53225233880`, ветка `v32`, коммит `5245082`): компиляция и линковка прошли (BUILD_TIME 884 с, Image 39MiB, в логе `🧠 ThinLTO link tuning enabled: --lto-O3 -mllvm=-import-instr-limit=12`, `🧠 MLGO regalloc advisor enabled (link time, LTO=thin)`, `CUSTOM_LOCALVERSION=-android14-11-o-gf068d80bf43b-v32`, ни одной строки про `-mtune`), но job упал на шаге Config gate: `UNLISTED CONFIG_LOCALVERSION: "-android14-11-o-gf068d80bf43b" -> "-android14-11-o-gf068d80bf43b-v32"` (гейт сравнивал значения в allow-файле только точно). Параллельная `v32-o2` (run `53225215520`) упала так же; шаги KMI, сборки zip и загрузки артефактов были пропущены.
- Исправление — коммит `dc90bfc8a917e121dfda2e21ac1b1d5d27dcb9d8` (на него переведены и `v32`, и `v32-o2`):
  - `.github/scripts/config_gate.py`: значение в строке `KEY=pattern` allow-файла сравнивается через `fnmatch.fnmatchcase(new, want)` (точное значение без масок работает как раньше); в selftest добавлены кейсы `glob value ok` и `glob value mismatch` → 12/12.
  - `.github/known-good/OP13r.allow`: `CONFIG_LOCALVERSION="-android14-11-o-gf068d80bf43b-*"` — разрешён только суффикс `-<тег>` внутри кавычек к базовой строке OP13r (тег валидируется `^[A-Za-z0-9._-]{1,24}$`); любое другое значение гейт по-прежнему отклоняет (проверено на эталоне OP13r.config: `-v32` и `-v32-o2` → rc 0, `"-something-else"` → rc 3).
- Перезапуск на `dc90bfc8a917e121dfda2e21ac1b1d5d27dcb9d8`: run `53227631355` (v32, O3) и run `53227611759` (v32-o2, O2).
- Результат перезапуска: оба run — **success**. v32: job 01:10:53–01:18:18 UTC (7 мин 25 с), BUILD_TIME 311 с (ccache от первой попытки), Image 39MiB, `Linux version 6.1.157-android14-11-o-gf068d80bf43b-v32`, `vermagic: 6.1.157-android14-11-o-gf068d80bf43b-v32 SMP preempt mod_unload modversions aarch64`; v32-o2: job 01:10:43–01:17:38 UTC (6 мин 55 с), BUILD_TIME 265 с, Image 37MiB, `Linux version 6.1.157-android14-11-o-gf068d80bf43b-v32-o2`. Config gate: selftest 12/12, `matches the known-good baseline apart from 2 allowed option(s): CONFIG_LOCALVERSION, CONFIG_VPNHIDE`; KMI: 3582/3582, 8435/8765, 0 CRC changed; ошибок/предупреждений линкера и modpost в логах нет. Артефакты v32 опубликованы в релизе `op13r-v32`, артефакты v32-o2 — только в run `53227611759`.

### Запасная сборка v32-o2 и план бисекции
- Параллельно (ветка `v32-o2` от того же коммита, run `53227611759`) собрана `optimize_level=O2` + `version_tag=v32-o2`: те же патчи, но без `--lto-O3`/`-import-instr-limit=12` (при O2 линк-тюнинг не включается). Артефакты не публиковались в релиз.
- Если v32 грузится — v32-o2 не нужна. Если v32 не грузится, а v32-o2 грузится — причина в линк-тюнинге O3. Если не грузятся обе — причина не в тюнинге сборки, а в патчах v30/v31 (0392–0413 или 0414–0421) либо в O3/AutoFDO/MLGO, и нужна бисекция от проверенного v29.
- Внимание: v30 на устройстве так и не проверялся, поэтому «v31 = v30 + 8 патчей + тюнинг» содержит три потенциальных источника бутлупа; v32 снимает только тюнинговый.

### Проверки v32 (CI run `53227631355`, job `build (OP13r, …)` — завершён за 7 мин 25 с (01:10:53–01:18:18 UTC; BUILD_TIME: 311 с — компиляция с ccache, первая попытка компиляции 884 с))
- Extra patch guard: self-test 8/8, `411 patches, unique prefixes and subjects`.
- KMI: `✅ 3582/3582 stock .157 module imports met · 8435/8765 ABI symbols in vmlinux · 0 CRC changed (Image-only: module exports not built)`; Config gate: `self-test 12/12, matches the known-good baseline apart from 2 allowed option(s): CONFIG_LOCALVERSION, CONFIG_VPNHIDE`; BORE: `✅ active at boot` · ADIOS: `✅ default`; AutoFDO: AutoFDO profile verified: AOSP android16-6.12 GKI profile, 4085062 bytes, sha256 a352787f533afd7b0bc7612c18c619ffdcbdecbbb195c06eccb3c39329c879fa (6.12 symbols on a 6.1 tree).
- Тюнинг сборки (лог CI): 🧠 ThinLTO link tuning enabled: --lto-O3 -mllvm=-import-instr-limit=12 (включён при O3+thin; MLGO остался включён: 🧠 MLGO regalloc advisor enabled (link time, LTO=thin)); строк с -mtune в логе нет; HOSTLD — обычный ld.lld.
- sha256: `v32_boot.img` — `b90491b645b3c885f50018460d28d39fba2c34a8ffa56c9e1f362d9105028e1e`; `Image` — `98661524e581d470024db3673705f03222f38981a95351c52419517d6bc25b64`; AK3 zip — `42a1b03bb14aac38909bd84fcd5d8bcedb87bd8587b469d299dbb51d08fb0092`; Re-Kernel zip — `5814be9d9d2d05add0fb213e8ca169876b9f260930258cb32145b398bf4fa69f`.

### Урок v31
- `-mtune=cortex-a720` (clang 19.1.2 ZyC, arm64, KCFLAGS для всего ядра) на OnePlus 13R привёл к бутлупу; в v32 флаг не используется и в комментарии action.yml помечен как запрещённый.
- `HOSTLD` через `ld-wrapper` раздавал целевые `-mllvm`-флаги и хост-линковке; в v32 хост-линкер — обычный `ld.lld`.
- ThinLTO-тюнинг остаётся экспериментальным и проверяется только на устройстве.
