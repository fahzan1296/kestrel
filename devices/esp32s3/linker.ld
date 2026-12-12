/* Kestrel MK1 — peta ruang freestanding untuk ESP32-S3.
 *
 * Fase ini tautkan semua ke RAM saja (belum memetakan flash): cukup untuk
 * membuktikan `make cross` menghasilkan ELF xtensa yang valid dengan entri
 * `k_start_esp32s3`. PSPRAM dan pemetaan flash masuk fase sesudahnya.
 */

/* entri ELF = fungsi C yang menyiapkan .data/.bss lalu menjalankan runner. */
ENTRY(k_start_esp32s3)

MEMORY
{
  iram (rx) : ORIGIN = 0x40378000, LENGTH = 384K /* IRAM instruksi + literal RO */
  dram (rw) : ORIGIN = 0x3FC88000, LENGTH = 320K /* data/bss (akan dipakai TT) */
}

/* batas atas stack, disediakan untuk fase berikut; ROM sudah set SP sendiri. */
__stack_atas = ORIGIN(dram) + LENGTH(dram);

SECTIONS
{
  /* kode: literal dulu supaya bisa dijangkau dengan l32r di IRAM. */
  .text : ALIGN(4)
  {
    *(.literal .literal.*)     /* konstant pool GCC */
    *(.text .text.*)           /* fungsi */
    *(.xtensa.info)            /* properti ABI xtensa, wajib dipertahankan */
  } > iram

  .rodata : ALIGN(4)
  {
    *(.rodata .rodata.*)       /* tabel konstan (digit, tabel PeSTO nanti) */
    *(.srodata .srodata.*)
  } > iram

  .data : ALIGN(4)
  {
    __data_mulai = .;          /* awal .data di DRAM */
    *(.data .data.*)           /* variabel global berisi awal */
    *(.sdata .sdata.*)
    *(.lit8 .lit4 .gnu.linkonce*) /* literal tersisa */
    __data_akhir = .;          /* akhir .data */
  } > dram

  /* bayangan .data yang tetap di LOAD flash, dipakai start.c saat boot. */
  __data_sumber = LOADADDR(.data);

  .bss : ALIGN(4)
  {
    __bss_mulai = .;           /* awal .bss */
    *(.bss .bss.*)             /* variabel global nol-awal */
    *(.sbss .sbss .sbss.*)
    *(COMMON)                  /* simbol tentative */
    __bss_akhir = .;           /* akhir .bss */
  } > dram

  /* cegah warning rwx-segment: semua seksi executable ada di IRAM. */
  /DISCARD/ :
  {
    *(.eh_frame)               /* unwinding tak dipakai di firmware */
    *(.comment)
    *(.note*)                  /* catatan build tak relevan di MCU */
  }
}
