#!/usr/bin/env python3
"""Offline NE2000/DP8390 probe and remote-DMA functional reference.

Deliberately incomplete and untimed: no frame transport, TX/RX rings,
real MMIO, socket, network interface, or dependency on production RTL.
Unsupported transactions raise instead of silently imitating a chip.
See Spec/atlas_ne2000_v1.md for historical sources and subset differences.
"""
from dataclasses import dataclass, field

class UnsupportedAccess(ValueError):
    """Transaction is outside the explicitly modeled safe subset."""

RST=0x80
RDC=0x40
RAM_START=0x4000
RAM_END=0x8000

@dataclass
class NE2000Probe:
    mac: bytes
    ram: bytearray=field(default_factory=lambda:bytearray(RAM_END-RAM_START),init=False,repr=False)

    def __post_init__(self):
        # Use a configured unique, locally administered unicast address.
        # This is an offline reference, not a Novell-assigned MAC.
        if not isinstance(self.mac,bytes) or len(self.mac)!=6 or self.mac[0]&3!=2:
            raise ValueError('locally administered unicast MAC required')
        logical=self.mac+bytes(8)+b'\x57\x57'
        self.prom=bytes(b for b in logical for _ in range(2))
        self.reset()

    def reset(self):
        self.cr=0x21
        self.isr=RST
        self.imr=0
        self.dcr=0
        self.rsar=0
        self.rbcr=0
        self.ptr=0
        self.remaining=0
        self.direction=None
        self.page0=bytearray(16)
        self.page1=bytearray(16)

    @property
    def irq(self):
        return bool(self.isr & self.imr & 0x7f)

    @property
    def page(self):
        return (self.cr>>6)&3

    @staticmethod
    def _checked_port(port,width):
        if type(port) is not int or not 0<=port<=0x1f:
            raise UnsupportedAccess('port outside 32-address aperture')
        if type(width) is not int or width not in (1,2) or (width==2 and port!=0x10):
            raise UnsupportedAccess('word cycles allowed only on canonical data port')
        if 0x11<=port<0x1f:
            raise UnsupportedAccess('noncanonical data/reset aliases not modeled')

    def _finish(self):
        self.direction=None
        self.isr|=RDC

    def _command(self,v):
        page=(v>>6)&3
        rd=(v>>3)&7
        if page>1 or v&4 or (v&3) not in (1,2) or rd in (0,3):
            raise UnsupportedAccess('unsupported page, TX, start/stop or DMA command')
        if rd in (1,2):
            if self.direction is not None:
                raise UnsupportedAccess('abort or complete active DMA before reissue')
            # Reject the entire descriptor before accepting a data cycle.
            # No implicit wrap; word-mode transfers must be padded/aligned.
            width=2 if self.dcr&1 else 1
            base,end=self.rsar,self.rsar+self.rbcr
            prom_read=rd==1 and 0<=base<32 and end<=32
            in_ram=RAM_START<=base<RAM_END and end<=RAM_END
            if (not (prom_read or in_ram) or
                (width==2 and ((base|self.rbcr)&1))):
                raise UnsupportedAccess('invalid remote DMA descriptor')
            self.ptr=base
            self.remaining=self.rbcr
            self.direction=rd
            if not self.remaining:self._finish()
        else:
            # Abort retains the actual current pointer and does not invent
            # a completion interrupt; software must program a new count.
            self.direction=None
        self.cr=v
        if v&1:self.isr|=RST
        else:self.isr&=~RST

    def _data(self,width,write,value=0):
        needed=2 if self.dcr&1 else 1
        if self.direction!=(2 if write else 1) or width!=needed or self.remaining<width:
            raise UnsupportedAccess('no matching active DMA or wrong access width')
        offset=self.ptr-RAM_START
        if write:
            self.ram[offset:offset+width]=value.to_bytes(width,'little')
            result=0
        elif self.ptr<len(self.prom):
            result=int.from_bytes(self.prom[self.ptr:self.ptr+width],'little')
        else:
            result=int.from_bytes(self.ram[offset:offset+width],'little')
        self.ptr+=width
        self.remaining-=width
        self.rbcr=self.remaining
        if not self.remaining:self._finish()
        return result

    def read(self,port,width=1):
        self._checked_port(port,width)
        if port==0:return self.cr
        if port==0x10:return self._data(width,False)
        if port==0x1f:
            self.reset()
            return 0
        if self.page==1:return self.page1[port]
        if port==7:return self.isr
        if port==8:return self.ptr&255
        if port==9:return self.ptr>>8
        raise UnsupportedAccess('unmodeled page-zero read register')

    def write(self,port,value,width=1):
        self._checked_port(port,width)
        if type(value) is not int or not 0<=value<1<<(8*width):
            raise UnsupportedAccess('data outside access width')
        if port==0:
            self._command(value)
        elif port==0x10:
            self._data(width,True,value)
        elif port==0x1f:
            # The offline reset is immediate on reset-port read. A following
            # reset-port write acknowledges it, with no second side effect.
            return
        elif self.page==1:
            self.page1[port]=value
        elif port==7:
            self.isr&=~(value&0x7f)
        elif port==0x0f:
            self.imr=value&0x7f
        elif port==0x0e:
            if self.direction is not None or value&0x12:
                # Reject word byte-order reversal or auto-init; DMA must
                # be aborted before changing the bus width.
                raise UnsupportedAccess('unsupported DCR or active remote DMA')
            self.dcr=value
        elif port in (8,9,10,11):
            if self.direction is not None:
                raise UnsupportedAccess('cannot change descriptor during active DMA')
            if port==8:self.rsar=(self.rsar&0xff00)|value
            elif port==9:self.rsar=(self.rsar&255)|(value<<8)
            elif port==10:self.rbcr=(self.rbcr&0xff00)|value
            else:self.rbcr=(self.rbcr&255)|(value<<8)
        elif port in (1,2,3,4,5,6,12,13):
            self.page0[port]=value
        else:
            raise UnsupportedAccess('unmodeled page-zero write register')
