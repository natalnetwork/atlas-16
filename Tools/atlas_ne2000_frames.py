#!/usr/bin/env python3
"""Offline packet ownership extension of the Atlas NE2000 probe.

Deterministic, untimed Ethernet frame boundary, no live networking.
The strict subset is documented in Spec/atlas_ne2000_v1.md.
"""
import zlib
from atlas_ne2000 import NE2000Probe, UnsupportedAccess, RAM_START, RAM_END

PRX, PTX, RXE, TXE, OVW = 1, 2, 4, 8, 16

class NE2000FrameModel(NE2000Probe):
    def __post_init__(self):
        # Never reuse a host completion token across guest resets.
        self._tx_sequence = 0
        super().__post_init__()

    def reset(self):
        super().reset()
        self.pending_tx = None
        self.tsr = 0
        self.rsr = 0

    def _ring(self):
        start, stop, boundary, current = (
            self.page0[1], self.page0[2], self.page0[3], self.page1[7])
        if not (RAM_START>>8 < start < stop <= RAM_END>>8
                and start <= boundary < stop and start <= current < stop):
            return None
        return start, stop, boundary, current

    def _command(self,v):
        if not v&4:
            super()._command(v)
            if v&1:
                self.pending_tx = None
            return
        if v != 0x26 or self.cr&3 != 2 or self.pending_tx is not None or self.direction is not None:
            raise UnsupportedAccess('TX requires started idle page-zero device and abort-DMA command')
        ring = self._ring()
        address = self.page0[4]<<8
        length = self.page0[5] | self.page0[6]<<8
        if not (ring and 60 <= length <= 1514 and
                RAM_START <= address < address+length <= ring[0]<<8):
            raise UnsupportedAccess('TX descriptor outside transmit partition or frame length')
        frame = bytes(self.ram[address-RAM_START:address-RAM_START+length])
        super()._command(v&~4)
        self._tx_sequence += 1
        self.pending_tx = (self._tx_sequence, frame)
        self.tsr = 0

    def read(self,port,width=1):
        self._checked_port(port,width)
        if port == 0:
            return self.cr | (4 if self.pending_tx is not None else 0)
        if self.page == 0:
            if port == 3:
                return self.page0[3]
            if port == 4:
                return self.tsr
            if port == 12:
                return self.rsr
        return super().read(port,width)

    def write(self,port,value,width=1):
        self._checked_port(port,width)
        if self.cr&3 == 2 and ((self.page == 0 and port in (1,2)) or
                               (self.page == 1 and port == 7)):
            raise UnsupportedAccess('ring geometry/CURR may change only while stopped')
        if self.page == 0 and port == 12 and type(value) is int and value&~0x24:
            raise UnsupportedAccess('only exact unicast, broadcast and monitor filters modeled')
        super().write(port,value,width)

    def complete_tx(self,token,success):
        if (type(token) is not int or type(success) is not bool or
                self.pending_tx is None or token != self.pending_tx[0]):
            return False
        self.pending_tx = None
        self.tsr = 1 if success else 8
        self.isr |= PTX if success else TXE
        return True

    def receive(self,frame):
        """Accept one frame *without* FCS, or report a deterministic drop.

        No mutation on invalid descriptor, busy, filtered or overflow
        except the documented status/interrupt bits. No implicit routing.
        """
        if self.cr&3 != 2:
            return 'stopped'
        if self.direction is not None:
            return 'busy'
        ring = self._ring()
        if ring is None:
            return 'invalid-ring'
        if not isinstance(frame,bytes) or not 60 <= len(frame) <= 1514:
            self.rsr = 0
            self.isr |= RXE
            return 'invalid'
        dest=frame[:6]
        broadcast=dest == b'\xff'*6
        if (self.page0[12]&0x20 or
                (broadcast and not self.page0[12]&4) or
                (not broadcast and (dest[0]&1 or dest != bytes(self.page1[1:7])))):
            return 'filtered'
        start,stop,boundary,current=ring
        pages=stop-start
        count=len(frame)+4 # header byte count includes FCS, excludes ring header
        used=(4+count+255)//256
        free=(boundary-current)%pages
        if used >= free: # boundary page remains guest-owned
            self.isr |= OVW
            return 'overflow'
        nxt=start+(current-start+used)%pages
        status=1 | (0x20 if broadcast else 0)
        packet=bytes((status,nxt,count&255,count>>8))+frame+zlib.crc32(frame).to_bytes(4,'little')
        base=(current<<8)-RAM_START
        end=(stop<<8)-RAM_START
        split=min(len(packet),end-base)
        self.ram[base:base+split]=packet[:split]
        if split<len(packet):
            base=(start<<8)-RAM_START
            self.ram[base:base+len(packet)-split]=packet[split:]
        self.page1[7]=nxt
        self.rsr=status
        self.isr|=PRX
        return 'accepted'
