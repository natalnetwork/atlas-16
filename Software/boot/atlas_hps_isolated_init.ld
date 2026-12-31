/* MIT — fixed isolated init executable; no mapping below 64 KiB. */
ENTRY(_start)
PHDRS {
    text PT_LOAD FLAGS(5);
    stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
    . = 0x10000;
    .text : { *(.text) } :text
    /DISCARD/ : { *(.comment) *(.note*) *(.ARM.attributes) }
}
