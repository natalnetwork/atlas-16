#!/usr/bin/env python3
"""Canonical CPU word-map, symbol and decode-contract regression."""
from copy import deepcopy
from pathlib import Path
import json
import hashlib
import unittest
from memory_map import load_map, validate, symbols, renders, ROOT


class MemoryMapTests(unittest.TestCase):
    def setUp(self):
        self.map = load_map()

    def test_complete_disjoint_space(self):
        layout = validate(self.map)
        self.assertEqual(len(layout), 32768)
        self.assertEqual(layout[0], "ram")
        self.assertEqual(layout[0x3fff], "ram")
        self.assertEqual(layout[0x4000], "screen")
        self.assertEqual(layout[0x6000], "kbd")
        self.assertEqual(layout[0x6470:0x6480], ["irq"]*16)
        self.assertEqual(layout[0x646f], "reserved")
        self.assertEqual(layout[0x6480:0x6487], ["storage"]*7)
        self.assertEqual(layout[0x6487], "reserved")
        self.assertEqual(layout[0x6fff], "reserved")
        self.assertEqual(layout[0x7000:], ["bank_window"] * 4096)

    def test_bank_arithmetic(self):
        b = self.map["external_memory"]
        self.assertEqual(b["capacity_bytes"], 128 * 1024**2)
        self.assertEqual(b["capacity_words"], 1 << 26)
        self.assertEqual(b["window_words"], 1 << 12)
        self.assertEqual(b["bank_bits"], 14)
        self.assertEqual(b["bank_count"] * b["window_words"], b["capacity_words"])
        self.assertEqual(b["write_protect_bit"], 14)
        self.assertEqual(b["reserved_bit"], 15)
        self.assertEqual(((b["bank_count"]-1)<<12) | 0xfff, 0x3ffffff)

    def test_legacy_symbol_values(self):
        syms = symbols(self.map)
        for key, val in {"SP":0,"LCL":1,"R15":15,"SCREEN":0x4000,"KBD":0x6000,
                         "BANK_CTRL":0x6430,"VGA_MODE":0x6001,"PAD_CONNECTED":0x8000}.items():
            self.assertEqual(syms[key],val)
        self.assertEqual(len(syms), len(self.map["symbols"]))
        self.assertEqual(syms.pop("VGA_COMMIT"),0x6006)
        self.assertEqual(syms.pop("VGA_STATUS"),0x6007)
        for name, address in {
            "IRQ_CTRL":0x6470,"IRQ_MASK":0x6471,"IRQ_PENDING":0x6472,
            "IRQ_ACK":0x6473,"IRQ_STATUS":0x6474,"IRQ_RETURN":0x6475,
            **{f"IRQ_VECTOR{i}":0x6478+i for i in range(8)}
        }.items():
            self.assertEqual(syms.pop(name),address)
        for ch in (2,3):
            for i,field in enumerate(("ADDR_LO","ADDR_HI","LEN","RATE","VOL","CTRL")):
                self.assertEqual(syms.pop(f"PCM{ch}_{field}"),0x6310+ch*6+i)
        for ch in range(4):
            self.assertEqual(syms.pop(f"PCM{ch}_STATUS"),0x6328+ch)
        self.assertEqual(syms.pop("PCM_ACK"),0x632C)
        for name,value in {"UART_TX_READY":1,"UART_RX_AVAILABLE":2,
                           "UART_RX_FRAMING":4,"UART_RX_OVERRUN":8,"UART_TX_DROPPED":16}.items():
            self.assertEqual(syms.pop(name),value)
        for i,name in enumerate(("CMD","STATUS","LBA_LO","LBA_HI","INDEX","DATA","ERROR")):
            self.assertEqual(syms.pop("STORAGE_"+name),0x6480+i)
        for name,address in {"MOUSE_META":0x6443,"SPRITE_0_COMMIT":0x6106,"SPRITE_0_CAP":0x6107}.items():
            self.assertEqual(syms.pop(name),address)
        self.assertEqual(next(r for r in self.map["regions"] if r["name"]=="mouse_meta")["profile"],"native_pointer")
        # Original M1h symbol map fingerprint (all legacy aliases and masks).
        self.assertEqual(hashlib.sha256(json.dumps(syms,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                         "64d4a5326627e465bdec425fae53517dd5c8e423a6f720abeebd9cd250c90357")

    def test_generated_sources_current(self):
        for path, content in renders(self.map).items():
            self.assertEqual(path.read_text(),content,str(path.relative_to(ROOT)))

    def test_reject_overlapping_opl(self):
        m = deepcopy(self.map)
        m["regions"].append({"name":"opl", "start":0x7000, "end":0x7004,
                             "modes":["plus"], "kind":"mmio", "access":"mixed"})
        with self.assertRaises(ValueError):
            validate(m)

    def test_reject_register_outside_its_decoder(self):
        m = deepcopy(self.map)
        m["registers"][0]["address"] = 0x7000
        with self.assertRaises(ValueError):
            validate(m)

    def test_reject_duplicate_register(self):
        m = deepcopy(self.map)
        m["registers"].append(dict(m["registers"][0], name="DUP"))
        with self.assertRaises(ValueError):
            validate(m)

    def test_reject_non_classic_extension(self):
        m = deepcopy(self.map)
        next(r for r in m["regions"] if r["name"]=="vga")["modes"].append("classic")
        with self.assertRaises(ValueError):
            validate(m)

    def test_reject_wrong_unit_or_bank_geometry(self):
        for key, val in [("capacity_words",1<<25),("bank_bits",7),("window_words",2048)]:
            m=deepcopy(self.map)
            m["external_memory"][key]=val
            with self.assertRaises(ValueError):
                validate(m)
        m=deepcopy(self.map)
        m["address_unit"]="byte"
        with self.assertRaises(ValueError):
            validate(m)


if __name__ == "__main__":
    unittest.main(verbosity=2)
