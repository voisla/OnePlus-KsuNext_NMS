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

- Из присланного списка **новых патчей для v24 нет**: всё либо уже в вендорном дереве/конфиге, либо не применимо к 6.1, либо требует крупных рискованных бэкпортов (UCLAMP sum aggregation, MGLRU exec-folio, per-VMA, Propeller).
- v23 остаётся последней проверенной на устройстве версией; доказанного выигрыша в холодном запуске/автономности среди новых пунктов нет.
- AutoFDO, ADIOS, BORE, MLGO в v23 собраны, включены по умолчанию и не конфликтуют с extra-патчами.

## 4. Как проверить на устройстве

```sh
for d in /sys/block/*/queue/scheduler; do echo "$d"; cat "$d"; done   # ожидается [adios] ...
zcat /proc/config.gz 2>/dev/null | grep -E 'AUTOFDO|ADIOS|SCHED_BORE|UCLAMP|LRU_GEN|WQ_POWER|VPNHIDE'
dmesg | grep -i -E 'adios|bore'
```

Для замера эффекта нужен A/B на двух ядрах (v23 с ADIOS/AutoFDO и то же ядро без них) на одном сценарии — например, холодный запуск приложений при фоновой записи.
