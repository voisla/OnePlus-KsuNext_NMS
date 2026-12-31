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
