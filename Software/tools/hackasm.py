#!/usr/bin/env python3
# =============================================================================
# hackasm.py — Hack+ Assembler für Atlas 16
#
# Erweiterter Hack-Assembler gemäß [N2T] Kapitel 6 mit allen
# Memory-Mapped IO Symbolen des Atlas 16.
#
# Verwendung:
#   python3 hackasm.py programm.asm             # → programm.hack
#   python3 hackasm.py programm.asm -o out.hack # → out.hack
#   python3 hackasm.py programm.asm --bin       # → auch programm.bin
#
# Eingabeformat: Hack+ Assemblersprache (.asm)
#   A-Instruktion:  @wert  oder  @SYMBOL
#   C-Instruktion:  [dest=]comp[;jump]
#   Label:          (LABEL)
#   Kommentar:      // Text bis Zeilenende
#
# Ausgabeformat .hack: ASCII-Binär, eine 16-Bit-Instruktion pro Zeile
#   Beispiel: 0000000000000101
#
# Autor:  Sebastian Schwiebert
# Lizenz: MIT
# =============================================================================

import sys
import os
import argparse
import re

A_MAX = 0x7FFF
ROM_WORDS = A_MAX + 1
RAM_VAR_END = 0x3FFF
SYMBOL = re.compile(r"[A-Za-z_.$:][A-Za-z0-9_.$:]*")
DECIMAL = re.compile(r"[0-9]+")

# =============================================================================
# Vordefinierte Symbole (N2T + Atlas 16 Erweiterungen)
# =============================================================================
# BEGIN GENERATED CPU MEMORY SYMBOLS (Spec/memory_map.json)
PREDEFINED = {
    'R0': 0x0000,
    'R1': 0x0001,
    'R2': 0x0002,
    'R3': 0x0003,
    'R4': 0x0004,
    'R5': 0x0005,
    'R6': 0x0006,
    'R7': 0x0007,
    'R8': 0x0008,
    'R9': 0x0009,
    'R10': 0x000A,
    'R11': 0x000B,
    'R12': 0x000C,
    'R13': 0x000D,
    'R14': 0x000E,
    'R15': 0x000F,
    'SP': 0x0000,
    'LCL': 0x0001,
    'ARG': 0x0002,
    'THIS': 0x0003,
    'THAT': 0x0004,
    'SCREEN': 0x4000,
    'KBD': 0x6000,
    'VGA_COMMIT': 0x6006,
    'VGA_STATUS': 0x6007,
    'VGA_MODE': 0x6001,
    'VGA_FB_BASE_LO': 0x6002,
    'VGA_FB_BASE_HI': 0x6003,
    'PALETTE_0': 0x6004,
    'PALETTE_1': 0x6005,
    'SPRITE_0_X': 0x6100,
    'SPRITE_0_Y': 0x6101,
    'SPRITE_0_ADDR_L': 0x6102,
    'SPRITE_0_ADDR_H': 0x6103,
    'SPRITE_0_FLAGS': 0x6104,
    'SPRITE_0_CKEY': 0x6105,
    'SPRITE_0_COMMIT': 0x6106,
    'SPRITE_0_CAP': 0x6107,
    'SPRITE_1_X': 0x6108,
    'SPRITE_1_Y': 0x6109,
    'SPRITE_1_ADDR_L': 0x610A,
    'SPRITE_1_ADDR_H': 0x610B,
    'SPRITE_1_FLAGS': 0x610C,
    'SPRITE_1_CKEY': 0x610D,
    'BLIT_SRC_LO': 0x6200,
    'BLIT_SRC_HI': 0x6201,
    'BLIT_DST_LO': 0x6202,
    'BLIT_DST_HI': 0x6203,
    'BLIT_WIDTH': 0x6204,
    'BLIT_HEIGHT': 0x6205,
    'BLIT_COLOR': 0x6206,
    'BLIT_COLORKEY': 0x6207,
    'BLIT_OP': 0x6208,
    'BLIT_START': 0x6209,
    'BLIT_BUSY': 0x620A,
    'SQ0_FREQ': 0x6300,
    'SQ0_VOL': 0x6301,
    'SQ1_FREQ': 0x6302,
    'SQ1_VOL': 0x6303,
    'PCM0_ADDR_LO': 0x6310,
    'PCM0_ADDR_HI': 0x6311,
    'PCM0_LEN': 0x6312,
    'PCM0_RATE': 0x6313,
    'PCM0_VOL': 0x6314,
    'PCM0_CTRL': 0x6315,
    'PCM1_ADDR_LO': 0x6316,
    'PCM1_ADDR_HI': 0x6317,
    'PCM1_LEN': 0x6318,
    'PCM1_RATE': 0x6319,
    'PCM1_VOL': 0x631A,
    'PCM1_CTRL': 0x631B,
    'PCM2_ADDR_LO': 0x631C,
    'PCM2_ADDR_HI': 0x631D,
    'PCM2_LEN': 0x631E,
    'PCM2_RATE': 0x631F,
    'PCM2_VOL': 0x6320,
    'PCM2_CTRL': 0x6321,
    'PCM3_ADDR_LO': 0x6322,
    'PCM3_ADDR_HI': 0x6323,
    'PCM3_LEN': 0x6324,
    'PCM3_RATE': 0x6325,
    'PCM3_VOL': 0x6326,
    'PCM3_CTRL': 0x6327,
    'PCM0_STATUS': 0x6328,
    'PCM1_STATUS': 0x6329,
    'PCM2_STATUS': 0x632A,
    'PCM3_STATUS': 0x632B,
    'PCM_ACK': 0x632C,
    'MIDI_RX': 0x6330,
    'MIDI_STATUS': 0x6331,
    'UART_DATA': 0x6400,
    'UART_STATUS': 0x6401,
    'UART_TX_READY': 0x0001,
    'UART_RX_AVAILABLE': 0x0002,
    'UART_RX_FRAMING': 0x0004,
    'UART_RX_OVERRUN': 0x0008,
    'UART_TX_DROPPED': 0x0010,
    'RTC_SEC': 0x6410,
    'RTC_MIN': 0x6411,
    'RTC_HOUR': 0x6412,
    'RTC_DAY': 0x6413,
    'RTC_MON': 0x6414,
    'RTC_YEAR': 0x6415,
    'TMR_CNT': 0x6420,
    'TMR_RELOAD': 0x6421,
    'TMR_CTRL': 0x6422,
    'TMR_STATUS': 0x6423,
    'BANK_CTRL': 0x6430,
    'MOUSE_X': 0x6440,
    'MOUSE_Y': 0x6441,
    'MOUSE_BTN': 0x6442,
    'MOUSE_META': 0x6443,
    'PAD_BTN': 0x6460,
    'PAD_LEFT': 0x6461,
    'PAD_RIGHT': 0x6462,
    'PAD_TRG': 0x6463,
    'PAD_A': 0x0001,
    'PAD_B': 0x0002,
    'PAD_X': 0x0004,
    'PAD_Y': 0x0008,
    'PAD_LB': 0x0010,
    'PAD_RB': 0x0020,
    'PAD_START': 0x0040,
    'PAD_BACK': 0x0080,
    'PAD_DPAD_UP': 0x0100,
    'PAD_DPAD_DOWN': 0x0200,
    'PAD_DPAD_LEFT': 0x0400,
    'PAD_DPAD_RIGHT': 0x0800,
    'PAD_CONNECTED': 0x8000,
    'IRQ_CTRL': 0x6470,
    'IRQ_MASK': 0x6471,
    'IRQ_PENDING': 0x6472,
    'IRQ_ACK': 0x6473,
    'IRQ_STATUS': 0x6474,
    'IRQ_RETURN': 0x6475,
    'IRQ_VECTOR0': 0x6478,
    'IRQ_VECTOR1': 0x6479,
    'IRQ_VECTOR2': 0x647A,
    'IRQ_VECTOR3': 0x647B,
    'IRQ_VECTOR4': 0x647C,
    'IRQ_VECTOR5': 0x647D,
    'IRQ_VECTOR6': 0x647E,
    'IRQ_VECTOR7': 0x647F,
    'STORAGE_CMD': 0x6480,
    'STORAGE_STATUS': 0x6481,
    'STORAGE_LBA_LO': 0x6482,
    'STORAGE_LBA_HI': 0x6483,
    'STORAGE_INDEX': 0x6484,
    'STORAGE_DATA': 0x6485,
    'STORAGE_ERROR': 0x6486,
}
# END GENERATED CPU MEMORY SYMBOLS

# =============================================================================
# C-Instruktions-Tabellen (gemäß [N2T] Anhang A)
# =============================================================================
COMP_TABLE = {
    # a=0 (Operand A)
    '0':   '0101010', '1':   '0111111', '-1':  '0111010',
    'D':   '0001100', 'A':   '0110000', '!D':  '0001101',
    '!A':  '0110001', '-D':  '0001111', '-A':  '0110011',
    'D+1': '0011111', 'A+1': '0110111', 'D-1': '0001110',
    'A-1': '0110010', 'D+A': '0000010', 'D-A': '0010011',
    'A-D': '0000111', 'D&A': '0000000', 'D|A': '0010101',
    # a=1 (Operand M)
    'M':   '1110000', '!M':  '1110001', '-M':  '1110011',
    'M+1': '1110111', 'M-1': '1110010', 'D+M': '1000010',
    'D-M': '1010011', 'M-D': '1000111', 'D&M': '1000000',
    'D|M': '1010101',
}

DEST_TABLE = {
    '':    '000', 'M':   '001', 'D':   '010', 'MD':  '011',
    'A':   '100', 'AM':  '101', 'AD':  '110', 'AMD': '111',
}

JUMP_TABLE = {
    '':    '000', 'JGT': '001', 'JEQ': '010', 'JGE': '011',
    'JLT': '100', 'JNE': '101', 'JLE': '110', 'JMP': '111',
}

# =============================================================================
# Hilfsfunktionen
# =============================================================================
def strip_line(line):
    """Kommentare entfernen und Whitespace trimmen."""
    idx = line.find('//')
    if idx >= 0:
        line = line[:idx]
    return line.strip()

def to_bin16(value):
    """Ganzzahl als 16-Bit-Binärstring."""
    if not 0 <= value <= 0xFFFF:
        raise ValueError("Wert außerhalb 16-Bit-Wort.")
    return format(value, '016b')

# =============================================================================
# Erster Durchlauf: Labels sammeln
# =============================================================================
def first_pass(lines):
    """
    Durchläuft alle Zeilen und erstellt eine Tabelle Label→Instruktionsadresse.
    Labels (LABEL) zählen nicht als Instruktionen.
    """
    symbol_table = dict(PREDEFINED)
    instr_count = 0

    for lineno, line in enumerate(lines, 1):
        clean = strip_line(line)
        if not clean:
            continue
        if clean.startswith('(') and clean.endswith(')'):
            label = clean[1:-1]
            if not SYMBOL.fullmatch(label):
                raise ValueError(f"Zeile {lineno}: Ungültiges Label '{label}'.")
            if instr_count > A_MAX:
                raise ValueError(f"Zeile {lineno}: Label '{label}' außerhalb ROM-Adressraum.")
            if label in symbol_table:
                raise ValueError(f"Label '{label}' bereits definiert.")
            symbol_table[label] = instr_count
        else:
            instr_count += 1
            if instr_count > ROM_WORDS:
                raise ValueError(f"Zeile {lineno}: ROM enthält mehr als {ROM_WORDS} Wörter.")

    return symbol_table

# =============================================================================
# Zweiter Durchlauf: Übersetzen
# =============================================================================
def second_pass(lines, symbol_table):
    """
    Übersetzt alle Instruktionen in 16-Bit-Binärcodes.
    Neue Variablen (unbekannte @Symbole) werden ab Adresse 16 vergeben.
    """
    output = []
    next_var_addr = 16  # Variable RAM beginnt nach R0–R15

    for lineno, line in enumerate(lines, 1):
        clean = strip_line(line)
        if not clean or (clean.startswith('(') and clean.endswith(')')):
            continue  # Leerzeile oder Label-Deklaration überspringen

        # ── A-Instruktion (@wert oder @SYMBOL) ──────────────────────────────
        if clean.startswith('@'):
            sym = clean[1:]
            if DECIMAL.fullmatch(sym):
                digits = sym.lstrip("0") or "0"
                if len(digits) > 5:
                    raise ValueError(f"Zeile {lineno}: A-Literal außerhalb 0–32767.")
                value = int(digits)
            elif not SYMBOL.fullmatch(sym):
                raise ValueError(f"Zeile {lineno}: Ungültiges A-Symbol '{sym}'.")
            elif sym in symbol_table:
                value = symbol_table[sym]
            else:
                # Neue Variablen dürfen nicht in SCREEN/KBD/MMIO hineinwachsen.
                if next_var_addr > RAM_VAR_END:
                    raise ValueError(f"Zeile {lineno}: Variablen-RAM voll.")
                symbol_table[sym] = next_var_addr
                value = next_var_addr
                next_var_addr += 1
            if not 0 <= value <= A_MAX:
                raise ValueError(f"Zeile {lineno}: A-Operand '{sym}' ({value}) außerhalb 0–32767.")
            output.append(to_bin16(value))

        # ── C-Instruktion (dest=comp;jump) ───────────────────────────────────
        else:
            # dest=comp;jump parsen
            dest = ''
            comp = clean
            jump = ''

            if '=' in comp:
                dest, comp = comp.split('=', 1)
            if ';' in comp:
                comp, jump = comp.split(';', 1)

            dest = dest.strip()
            comp = comp.strip()
            jump = jump.strip()

            if comp not in COMP_TABLE:
                raise ValueError(
                    f"Zeile {lineno}: Unbekannter comp-Wert '{comp}'.")
            if dest not in DEST_TABLE:
                raise ValueError(
                    f"Zeile {lineno}: Unbekannter dest-Wert '{dest}'.")
            if jump not in JUMP_TABLE:
                raise ValueError(
                    f"Zeile {lineno}: Unbekannter jump-Wert '{jump}'.")

            a_and_c = COMP_TABLE[comp]   # 7 Bits: a + cccccc
            d_bits  = DEST_TABLE[dest]   # 3 Bits
            j_bits  = JUMP_TABLE[jump]   # 3 Bits
            output.append(f'111{a_and_c}{d_bits}{j_bits}')

    return output

# =============================================================================
# Hauptfunktion
# =============================================================================
def assemble(source_path, output_path=None, also_binary=False):
    with open(source_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    symbol_table = first_pass(lines)
    binary_lines  = second_pass(lines, symbol_table)

    # Ausgabepfad bestimmen
    if output_path is None:
        base = os.path.splitext(source_path)[0]
        output_path = base + '.hack'

    # .hack-Datei schreiben (ASCII-Binär)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(binary_lines) + '\n')

    print(f"[hackasm] {len(binary_lines)} Instruktionen → {output_path}")

    # Optional: rohe Binärdatei
    if also_binary:
        bin_path = os.path.splitext(output_path)[0] + '.bin'
        with open(bin_path, 'wb') as f:
            for word in binary_lines:
                f.write(int(word, 2).to_bytes(2, 'big'))
        print(f"[hackasm] Binärdatei → {bin_path}")

    return binary_lines

# =============================================================================
# Kommandozeilen-Interface
# =============================================================================
if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Hack+ Assembler für Atlas 16',
        epilog='Beispiel: python3 hackasm.py spiel.asm --bin')
    parser.add_argument('source', help='Quelldatei (.asm)')
    parser.add_argument('-o', '--output', help='Ausgabedatei (.hack)')
    parser.add_argument('--bin', action='store_true',
                        help='Zusätzlich Binärdatei (.bin) erzeugen')
    args = parser.parse_args()

    try:
        assemble(args.source, args.output, args.bin)
    except (ValueError, FileNotFoundError) as e:
        print(f"Fehler: {e}", file=sys.stderr)
        sys.exit(1)
