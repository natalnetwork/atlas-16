#!/usr/bin/env python3
"""Independent port-transaction fixtures for the Atlas NE2000 probe subset."""
import unittest
from atlas_ne2000 import NE2000Probe, UnsupportedAccess

MAC=bytes.fromhex('024154160001')

class NE2000Tests(unittest.TestCase):
    def setUp(self):
        self.nic=NE2000Probe(MAC)

    def transfer(self, addr, count, write=False, words=True):
        n=self.nic
        n.write(0,0x22) # started, abort previous remote operation, page zero
        n.write(0x0e,0x49 if words else 0x48)
        n.write(0x07,0x7f)
        for port,value in ((8,addr&255),(9,addr>>8),(10,count&255),(11,count>>8)):
            n.write(port,value)
        n.write(0,0x12 if write else 0x0a)

    def test_reset_irq_and_page_isolation(self):
        n=self.nic
        self.assertEqual(n.read(0),0x21)
        self.assertEqual(n.read(7),0x80)
        n.write(0x0f,0xff)
        self.assertFalse(n.irq)
        n.write(7,0xff)
        self.assertEqual(n.read(7),0x80) # RST is not W1C
        n.write(0,0x22)
        self.assertEqual(n.read(7),0)
        n.write(0,0x62)
        for off,val in enumerate(MAC,1):n.write(off,val)
        n.write(7,0x47)
        for off,val in enumerate(range(8),8):n.write(off,val)
        self.assertEqual(bytes(n.read(x) for x in range(1,7)),MAC)
        self.assertEqual(n.read(7),0x47)
        self.assertEqual(bytes(n.read(x) for x in range(8,16)),bytes(range(8)))
        n.write(0,0x22)
        self.assertEqual(n.read(7),0)
        self.assertEqual(n.read(0x1f),0)
        self.assertEqual(n.read(0),0x21)
        self.assertEqual(n.read(7),0x80)
        self.assertFalse(n.irq)

    def test_ne2000_probe_prom_in_byte_and_word_mode(self):
        n=self.nic
        expected=MAC+b'\x00'*8+b'\x57\x57'
        duplicated=bytes(x for x in expected for _ in range(2))
        self.transfer(0,32,words=False)
        self.assertEqual(bytes(n.read(0x10) for _ in range(32)),duplicated)
        self.assertEqual(n.read(7),0x40)
        self.assertEqual(n.read(8),32)
        self.assertEqual(n.read(9),0)
        self.transfer(0,32)
        self.assertEqual([n.read(0x10,width=2) for _ in range(16)],
                         [x|(x<<8) for x in expected])
        self.assertEqual(n.read(7),0x40)

    def test_full_16k_packet_ram_all_addresses(self):
        n=self.nic
        payload=bytes(((i*73)^(i>>3)^0xa5)&255 for i in range(0x4000))
        self.transfer(0x4000,len(payload),write=True)
        for i in range(0,len(payload),2):
            n.write(0x10,payload[i]|payload[i+1]<<8,width=2)
            self.assertEqual(n.read(7),0x40 if i==len(payload)-2 else 0)
        self.assertEqual((n.read(9)<<8)|n.read(8),0x8000)
        self.transfer(0x4000,len(payload))
        readback=bytearray()
        for i in range(0,len(payload),2):
            readback.extend(n.read(0x10,width=2).to_bytes(2,'little'))
        self.assertEqual(readback,payload)
        self.assertEqual(n.read(7),0x40)

    def test_remote_dma_irq_mask_and_abort(self):
        n=self.nic
        self.transfer(0x4000,4,write=True)
        n.write(0x0f,0x40)
        n.write(0x10,0x1234,width=2)
        self.assertFalse(n.irq)
        n.write(0x10,0xabcd,width=2)
        self.assertTrue(n.irq)
        n.write(0x0f,0)
        self.assertFalse(n.irq)
        self.assertEqual(n.read(7),0x40)
        n.write(0x0f,0x40)
        self.assertTrue(n.irq)
        n.write(7,0x40)
        self.assertFalse(n.irq)
        self.transfer(0x4000,4)
        self.assertEqual(n.read(0x10,width=2),0x1234)
        n.write(0,0x22)
        self.assertEqual(n.read(8),2)
        self.assertEqual(n.read(7),0)
        with self.assertRaises(UnsupportedAccess):n.read(0x10,width=2)
        self.transfer(0x4002,2)
        self.assertEqual(n.read(0x10,width=2),0xabcd)
        self.assertTrue(n.irq)

    def test_empty_and_odd_byte_dma(self):
        n=self.nic
        self.transfer(0x4000,3,write=True,words=False)
        for x in (0x11,0x22,0x33):n.write(0x10,x)
        self.transfer(0x4000,3,words=False)
        self.assertEqual([n.read(0x10) for _ in range(3)],[0x11,0x22,0x33])
        self.transfer(0x4000,0)
        self.assertEqual(n.read(7),0x40)
        with self.assertRaises(UnsupportedAccess):n.read(0x10,width=2)

    def test_strict_out_of_scope_no_alias_or_mutation(self):
        n=self.nic
        self.transfer(0x4000,2,write=True)
        n.write(0x10,0x5a17,width=2)
        for addr,count,write,words in ((0x3fff,2,True,True),(0x7ffe,4,True,True),
            (0,2,True,True),(0xffff,2,False,True),(0x4001,2,False,True),
            (0x4000,3,False,True),(0x001f,2,False,False)):
            with self.assertRaises(UnsupportedAccess):
                self.transfer(addr,count,write,words)
        self.transfer(0x4000,2)
        self.assertEqual(n.read(0x10,width=2),0x5a17)
        with self.assertRaises(UnsupportedAccess):n.write(0,0x26) # TX not yet modeled
        self.transfer(0x4000,2)
        with self.assertRaises(UnsupportedAccess):n.read(0x10)
        self.assertEqual(n.read(8),0)
        self.assertEqual(n.read(0x10,width=2),0x5a17)
        with self.assertRaises(UnsupportedAccess):n.read(0x20)
        with self.assertRaises(UnsupportedAccess):n.write(5,1,width=2)

    def test_busy_descriptor_rejects_reissue_and_wrong_direction(self):
        n=self.nic
        self.transfer(0x4000,4,write=True)
        n.write(0x10,0x4444,width=2)
        for port,value in ((0,0x0a),(0,0x12),(8,0xff),(10,0xff),(14,0x48)):
            with self.assertRaises(UnsupportedAccess):n.write(port,value)
        with self.assertRaises(UnsupportedAccess):n.read(0x10,width=2)
        self.assertEqual(n.read(8),2)
        self.assertEqual(n.read(7),0)
        n.write(0x10,0x3333,width=2)
        self.assertEqual(n.read(7),0x40)
        self.transfer(0x4000,4)
        self.assertEqual(n.read(0x10,width=2),0x4444)
        self.assertEqual(n.read(0x10,width=2),0x3333)

    def test_station_address_not_fabricated_globally(self):
        for invalid in (b'',b'\0'*6,b'\xff'*6,bytes.fromhex('004154160001')):
            with self.assertRaises(ValueError):NE2000Probe(invalid)

if __name__=='__main__':unittest.main(verbosity=2)
