#!/usr/bin/env python3
"""Offline packet ownership fixtures. No sockets or real interfaces."""
import unittest
import binascii
from atlas_ne2000 import UnsupportedAccess
from atlas_ne2000_frames import NE2000FrameModel

MAC=bytes.fromhex('024154160001')
SRC=bytes.fromhex('024154160002')
def frame(length=60,dest=MAC):
    return dest+SRC+b'\x08\x00'+bytes((i*37)&255 for i in range(length-14))

class Frames(unittest.TestCase):
    def setUp(self):
        self.n=NE2000FrameModel(MAC)
        self.configure()

    def configure(self,curr=0x47,boundary=0x46,stop=0x50):
        n=self.n
        n.write(0,0x21)
        n.write(1,0x46);n.write(2,stop);n.write(3,boundary)
        n.write(4,0x40);n.write(12,0x04)
        n.write(0,0x61)
        for i,b in enumerate(MAC,1):n.write(i,b)
        n.write(7,curr)
        n.write(0,0x22)
        n.write(15,0x7f)

    def transfer(self,addr,count,write=False):
        n=self.n
        n.write(0,0x22);n.write(14,0x48)
        for port,value in ((8,addr&255),(9,addr>>8),(10,count&255),(11,count>>8)):
            n.write(port,value)
        n.write(0,0x12 if write else 0x0a)

    def read_packet(self,addr,count):
        self.transfer(addr,count)
        return bytes(self.n.read(0x10) for _ in range(count))

    def test_rx_ring_header_fcs_and_interrupt(self):
        n=self.n; f=frame()
        self.assertEqual(n.receive(f),'accepted')
        self.assertEqual(n.read(7),1)
        self.assertTrue(n.irq)
        n.write(0,0x62);self.assertEqual(n.read(7),0x48)
        self.assertEqual(n.read(0),0x62)
        # Expected CRC for this exact fixture is independently calculated.
        data=self.read_packet(0x4700,68)
        self.assertEqual(data[:4],b'\x01\x48\x40\x00')
        self.assertEqual(data[4:64],f)
        self.assertEqual(data[64:],bytes.fromhex('8fe2396f'))
        n.write(7,0x41)
        self.assertFalse(n.irq)

    def test_wrap_and_protect_neighboring_bytes(self):
        n=self.n
        self.configure(curr=0x4f,boundary=0x4d)
        n.ram[:]=b'\xa5'*len(n.ram)
        f=frame(600)
        self.assertEqual(n.receive(f),'accepted')
        self.assertEqual(self.read_packet(0x4f00,4),b'\x01\x48\x5c\x02')
        self.assertEqual(self.read_packet(0x4f04,252),f[:252])
        self.assertEqual(self.read_packet(0x4600,348),f[252:])
        self.assertEqual(n.ram[0x5ff],0xa5)
        self.assertEqual(n.ram[0x800+4],0xa5)
        self.assertEqual(n.ram[0x1000],0xa5)

    def test_overflow_is_atomic_and_sticky(self):
        n=self.n
        self.configure(curr=0x49,boundary=0x4a)
        before=bytes(n.ram)
        self.assertEqual(n.receive(frame()),'overflow')
        self.assertEqual(bytes(n.ram),before)
        self.assertEqual(n.read(7),0x10)
        n.write(7,0x10);self.assertFalse(n.irq)
        n.write(3,0x4c)
        self.assertEqual(n.receive(frame()),'accepted')

    def test_rx_filter_length_and_busy(self):
        n=self.n;before=bytes(n.ram)
        self.assertEqual(n.receive(frame(dest=SRC)),'filtered')
        self.assertEqual(n.receive(frame(dest=b'\x01'+b'\0'*5)),'filtered')
        self.assertEqual(n.receive(frame(59)),'invalid')
        self.assertEqual(n.receive(frame(1515)),'invalid')
        self.assertEqual(n.read(7),0x04)
        self.assertEqual(bytes(n.ram),before)
        self.transfer(0x4000,2,True)
        self.assertEqual(n.receive(frame()),'busy')
        n.write(0,0x22)
        self.assertEqual(n.receive(frame(dest=b'\xff'*6)),'accepted')
        self.assertEqual(n.ram[0x700],0x21)
        n.write(0,0x21)
        self.assertEqual(n.receive(frame()),'stopped')

    def load_tx(self,f):
        self.transfer(0x4000,len(f),True)
        for b in f:self.n.write(0x10,b)
        self.n.write(7,0x7f)
        self.n.write(5,len(f)&255);self.n.write(6,len(f)>>8)

    def test_tx_snapshot_completion_and_token(self):
        n=self.n; f=frame(1514)
        self.load_tx(f)
        n.write(0,0x26)
        pending=n.pending_tx
        self.assertEqual(pending[1],f)
        self.assertTrue(n.read(0)&4)
        self.assertEqual(n.read(7),0)
        with self.assertRaises(UnsupportedAccess):n.write(0,0x26)
        self.assertFalse(n.complete_tx(pending[0]+1,True))
        self.transfer(0x4000,1,True);n.write(0x10,0x99)
        self.assertEqual(n.pending_tx,pending)
        n.write(7,0x40)
        self.assertTrue(n.complete_tx(pending[0],True))
        self.assertIsNone(n.pending_tx)
        self.assertEqual(n.read(0)&4,0)
        self.assertEqual(n.read(4),1)
        self.assertEqual(n.read(7),2)
        self.assertTrue(n.irq)
        self.assertFalse(n.complete_tx(pending[0],True))

    def test_tx_reject_partition_and_stale_after_reset(self):
        n=self.n
        self.load_tx(frame())
        for page,count in ((0x3f,60),(0x46,60),(0x45,300),(0x40,59),(0x40,1515)):
            n.write(4,page);n.write(5,count&255);n.write(6,count>>8)
            with self.assertRaises(UnsupportedAccess):n.write(0,0x26)
            self.assertIsNone(n.pending_tx)
        n.write(4,0x40);n.write(5,60);n.write(6,0)
        n.write(0,0x26);old=n.pending_tx[0]
        n.read(31)
        self.configure()
        self.load_tx(frame());n.write(0,0x26);new=n.pending_tx[0]
        self.assertNotEqual(old,new)
        self.assertFalse(n.complete_tx(old,True))
        self.assertTrue(n.complete_tx(new,False))
        self.assertEqual(n.read(7),8)
        self.assertEqual(n.read(4),8)

    def test_ring_exhaustive_page_positions_and_length_edges(self):
        n=self.n
        for current in range(0x46,0x50):
            for boundary in range(0x46,0x50):
                for size in (60,247,248,249,255,256,503,504,505,1514):
                    self.configure(curr=current,boundary=boundary)
                    n.write(7,0x7f)
                    old=bytes((index*17+3)&255 for index in range(0x4000))
                    n.ram[:]=old
                    payload=frame(size)
                    # Independent page walk: never hand the producer
                    # the boundary page, including its next header page.
                    positions=[]
                    page=current
                    for offset in range(size+8):
                        positions.append((page<<8)+(offset%256)-0x4000)
                        if offset%256==255:page=0x46 if page==0x4f else page+1
                    if (size+8)%256:page=0x46 if page==0x4f else page+1
                    occupied={((p+0x4000)>>8) for p in positions}|{page}
                    expected=bytearray(old)
                    if boundary in occupied:
                        self.assertEqual(n.receive(payload),'overflow')
                        self.assertEqual(n.read(7),0x10)
                    else:
                        count=size+4
                        packet=bytes((1,page,count&255,count>>8))+payload+binascii.crc32(payload).to_bytes(4,'little')
                        for address,byte in zip(positions,packet):expected[address]=byte
                        self.assertEqual(n.receive(payload),'accepted')
                        self.assertEqual(n.read(7),1)
                        n.write(0,0x62);self.assertEqual(n.read(7),page)
                    self.assertEqual(n.ram,expected)

    def test_stopped_tx_cannot_complete_later(self):
        n=self.n;self.load_tx(frame())
        n.write(0,0x26);ticket=n.pending_tx[0]
        n.write(0,0x21)
        self.assertIsNone(n.pending_tx)
        self.assertFalse(n.complete_tx(ticket,True))
        self.assertEqual(n.read(7),0x80)

    def test_invalid_ring_no_memory_mutation(self):
        n=self.n;before=bytes(n.ram)
        self.configure(curr=0x50,boundary=0x46)
        self.assertEqual(n.receive(frame()),'invalid-ring')
        self.assertEqual(bytes(n.ram),before)
        with self.assertRaises(UnsupportedAccess):n.write(1,0x40)

if __name__=='__main__':unittest.main(verbosity=2)
