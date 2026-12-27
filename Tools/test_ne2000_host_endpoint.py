#!/usr/bin/env python3
"""Offline session/ownership acceptance; no OS/network requests."""
import unittest
from dataclasses import replace
from atlas_ne2000_host_endpoint import (
    OfflineNicPort, HostEndpoint, RxKey, TxKey, RxDescriptor, RxByte,
    TxCompletion, TxDescriptor, MAX_ID, MAX_FRAME
)
from test_atlas_ne2000_frames import MAC, frame

def setup(n, curr=0x47, boundary=0x46):
    n.write(0,0x21)
    n.write(1,0x46);n.write(2,0x50);n.write(3,boundary)
    n.write(4,0x40);n.write(12,4)
    n.write(0,0x61)
    for i,b in enumerate(MAC,1):n.write(i,b)
    n.write(7,curr);n.write(0,0x22);n.write(15,0x7f)

def load(n, payload):
    for p,v in ((8,0),(9,0x40),(10,len(payload)&255),(11,len(payload)>>8)):
        n.write(p,v)
    n.write(0,0x12)
    for b in payload:n.write(16,b)
    n.write(7,0x7f);n.write(5,len(payload)&255);n.write(6,len(payload)>>8)
    n.write(0,0x26)

def nic_state(n):
    return (bytes(n.ram),bytes(n.page0),bytes(n.page1),n.cr,n.isr,n.imr,
            n.tsr,n.rsr,n.pending_tx,n.direction,n.ptr,n.remaining)

class Sink:
    def __init__(self):
        self.payload=None
        self.key=None
        self.accepted=0
        self.calls=0
        self.answer=None
    def __call__(self,key,payload):
        self.calls+=1
        self.key=key;self.payload=payload
        if self.answer is not None:self.accepted+=1
        return self.answer

class Contract(unittest.TestCase):
    def setUp(self):
        self.p=OfflineNicPort(MAC,session=1)
        self.s=Sink();self.h=HostEndpoint(self.p,self.s)
        setup(self.p.nic)
    def advance_tx(self,n=2000):
        for _ in range(n):self.h.step_tx()
    def advance_rx(self,n=2000):
        for _ in range(n):
            result=self.h.step_rx()
            if result is not None:return result
        self.fail("RX did not complete")
    def test_strict_ids_and_coordinated_reset(self):
        p=self.p;n=p.nic
        n.ram[:]=b'\xa7'*len(n.ram)
        before=nic_state(n)
        for value in (0,-1,True,1,1.0,MAX_ID+1,None):
            self.assertFalse(p.coordinated_reset(value))
            self.assertEqual(p.session,1);self.assertEqual(nic_state(n),before)
        self.assertTrue(p.coordinated_reset(2))
        self.assertEqual(p.session,2);self.assertEqual(bytes(p.nic.ram),before[0])
        self.assertEqual(p.nic.isr,0x80)
        self.assertFalse(p.coordinated_reset(1))
        self.assertTrue(p.coordinated_reset(MAX_ID))
        self.assertFalse(p.coordinated_reset(MAX_ID+1))
        self.assertFalse(p.coordinated_reset(MAX_ID))
    def test_tx_partial_capture_no_completion_and_immutable(self):
        p=self.p;n=p.nic;f=frame(MAX_FRAME)
        load(n,f);d=p.tx_descriptor();k=d.key
        self.assertEqual(d.length,MAX_FRAME)
        before=nic_state(n)
        self.assertEqual(p.tx_complete(TxCompletion(k,True)),"busy")
        self.assertEqual(p.tx_release(k),"busy")
        self.assertIsNone(p.tx_read(k,1))
        self.assertIsNone(p.tx_read(k,True))
        self.assertIsNone(p.tx_read(RxKey(k.session,k.ticket),0))
        self.assertEqual(nic_state(n),before)
        self.h.step_tx() # descriptor
        for _ in range(500):self.h.step_tx()
        self.assertEqual(self.s.calls,0)
        self.assertTrue(n.pending_tx)
        # Guest overwrites all original source bytes under DMA.
        n.write(0,0x22)
        for port,value in ((8,0),(9,0x40),(10,len(f)&255),(11,len(f)>>8)):n.write(port,value)
        n.write(0,0x12)
        for _ in f:n.write(16,0x99)
        n.write(7,0x40)
        self.advance_tx()
        self.assertEqual(self.s.payload,f)
        self.assertEqual(self.s.accepted,0)
        self.assertEqual(n.read(7),0)
        self.assertIsNone(p.tx_descriptor()) # release is not send completion
        self.s.answer=True;p.tx_blocked=True
        self.advance_tx(20)
        self.assertEqual(self.s.accepted,1)
        self.assertTrue(n.pending_tx);self.assertEqual(n.read(7),0)
        p.tx_blocked=False;self.advance_tx(20)
        self.assertEqual(n.read(4),1);self.assertEqual(n.read(7),2)
        self.assertIsNone(n.pending_tx);self.assertEqual(self.s.accepted,1)
        self.assertEqual(p.tx_complete(TxCompletion(k,True)),"stale")
    def test_tx_session_replay_same_ticket_and_guest_stop(self):
        p=self.p;n=p.nic
        load(n,frame());old=p.tx_descriptor().key
        self.advance_tx(100);self.assertEqual(self.s.payload,frame())
        self.assertTrue(p.coordinated_reset(2));setup(p.nic);load(p.nic,frame(61))
        new=p.tx_descriptor().key
        self.assertEqual(old.ticket,new.ticket);self.assertNotEqual(old.session,new.session)
        before=nic_state(p.nic)
        self.assertEqual(p.tx_complete(TxCompletion(old,True)),"stale")
        self.assertIsNone(p.tx_read(old,0));self.assertEqual(p.tx_release(old),"stale")
        self.assertEqual(nic_state(p.nic),before)
        self.s.answer=False;self.advance_tx(150)
        self.assertEqual(self.s.key,new);self.assertEqual(self.s.payload,frame(61))
        self.assertEqual(p.nic.read(4),8);self.assertEqual(p.nic.read(7),8)
        load(p.nic,frame());third=p.tx_descriptor().key
        p.tx_blocked=True;self.advance_tx(100)
        self.assertEqual(self.s.key,third)
        p.nic.write(0,0x21);p.tx_blocked=False;self.advance_tx(30)
        self.assertEqual(p.nic.read(7),0x80)
        self.assertEqual(p.tx_complete(TxCompletion(third,True)),"stale")
    def test_tx_malformed_envelopes(self):
        p=self.p;load(p.nic,frame());d=p.tx_descriptor();k=d.key
        before=nic_state(p.nic)
        for x in (None,TxCompletion(k,1),TxCompletion(RxKey(1,1),True),
                  TxCompletion(TxKey(True,1),True),TxCompletion(TxKey(1,True),True),
                  TxCompletion(TxKey(1,MAX_ID+1),True)):
            self.assertEqual(p.tx_complete(x),"invalid")
            self.assertEqual(nic_state(p.nic),before)
        self.assertEqual(p.tx_complete(TxCompletion(TxKey(1,MAX_ID),True)),"stale")
    def test_tx_sink_contract_violation_never_retries(self):
        p=self.p;n=p.nic;load(n,frame())
        self.s.answer=1 # int, not a bool
        with self.assertRaises(ValueError):self.advance_tx(100)
        self.assertEqual(self.s.calls,1)
        self.advance_tx(100)
        self.assertEqual(self.s.calls,1)
        self.assertTrue(n.pending_tx);self.assertEqual(n.read(7),0)
        # Even guest STOP/restart doesn't turn an ambiguous sink into a retry.
        n.write(0,0x21);setup(n);load(n,frame(61))
        self.advance_tx(100);self.assertEqual(self.s.calls,1)
        p.coordinated_reset(2);setup(p.nic);load(p.nic,frame(61))
        self.s.answer=True;self.advance_tx(100)
        self.assertEqual(self.s.calls,2);self.assertEqual(p.nic.read(7),2)

    def test_tx_sink_exception_and_read_backpressure(self):
        p=self.p;n=p.nic;load(n,frame())
        calls=[]
        def broken(key,payload):
            calls.append((key,payload))
            raise OSError("ambiguous sink failure")
        host=HostEndpoint(p,broken)
        p.tx_read_blocked=True
        for _ in range(500):host.step_tx()
        self.assertEqual(calls,[])
        p.tx_read_blocked=False
        with self.assertRaises(OSError):
            for _ in range(100):host.step_tx()
        self.assertEqual(len(calls),1)
        for _ in range(100):host.step_tx()
        self.assertEqual(len(calls),1);self.assertTrue(n.pending_tx)
        self.assertEqual(n.read(7),0)

    def test_host_pending_rx_dropped_without_replay_on_new_session(self):
        p=self.p;n=p.nic
        self.assertTrue(self.h.queue_rx(frame(61)))
        for _ in range(20):self.h.step_rx()
        old=RxKey(1,1)
        p.coordinated_reset(2);setup(p.nic);before=nic_state(p.nic)
        for _ in range(100):self.assertIsNone(self.h.step_rx())
        self.assertEqual(nic_state(p.nic),before)
        self.assertEqual(p.rx_write(RxByte(old,20,1,False)),"stale")
        self.assertTrue(self.h.queue_rx(frame()))
        result=self.advance_rx()
        self.assertEqual(result.key,RxKey(2,1));self.assertEqual(result.status,"accepted")

    def test_link_loss_requires_fresh_session_and_drops_both_directions(self):
        p=self.p;n=p.nic;h=self.h
        load(n,frame());key=p.tx_descriptor().key
        self.assertTrue(h.queue_rx(frame(61)))
        for _ in range(20):h.step_rx()
        self.s.answer=True;p.tx_blocked=True
        self.advance_tx(100)
        self.assertEqual(self.s.accepted,1)
        before=nic_state(n);p.disconnect()
        self.assertFalse(p.link_up)
        self.assertFalse(h.queue_rx(frame()))
        for _ in range(50):
            h.step_tx();self.assertIsNone(h.step_rx())
        self.assertEqual(self.s.accepted,1)
        self.assertEqual(nic_state(n),before)
        self.assertIsNone(p.tx_descriptor())
        self.assertEqual(p.tx_complete(TxCompletion(key,True)),"stale")
        self.assertEqual(p.rx_begin(RxDescriptor(RxKey(1,2),60)),"stale")
        self.assertFalse(p.coordinated_reset(1));self.assertFalse(p.link_up)
        p.coordinated_reset(2);self.assertTrue(p.link_up);setup(p.nic)
        load(p.nic,frame(61));self.assertTrue(h.queue_rx(frame()))
        self.advance_tx(100)
        self.assertEqual(self.advance_rx().status,"accepted")
        self.assertEqual(self.s.accepted,2);self.assertEqual(self.s.key,TxKey(2,1))
        self.assertEqual(p.nic.read(7),3)

    def test_host_rejects_bad_tx_descriptor_and_never_uses_partial_frame(self):
        class CorruptPort(OfflineNicPort):
            forged=None
            def tx_descriptor(self):
                return self.forged
        p=CorruptPort(MAC,1);setup(p.nic);load(p.nic,frame(61))
        sink=Sink();sink.answer=True
        true=p.nic.pending_tx[0];before=nic_state(p.nic)
        for d in (TxDescriptor(TxKey(1,true),59),TxDescriptor(TxKey(1,true),1515),
                  TxDescriptor(TxKey(1,True),61),TxDescriptor(TxKey(2,true),61),
                  TxDescriptor(RxKey(1,true),61),TxDescriptor(TxKey(1,true),61.0),
                  TxDescriptor(TxKey(1,true+1),61),TxDescriptor(TxKey(1,true),60)):
            p.forged=d;host=HostEndpoint(p,sink)
            for _ in range(100):host.step_tx()
            self.assertEqual(sink.calls,0);self.assertEqual(nic_state(p.nic),before)

    def test_host_rx_sequence_saturates(self):
        # Reduced-distance white-box boundary setup (no wrapping arithmetic).
        h=self.h;h._rx_sequence=MAX_ID-1
        self.assertTrue(h.queue_rx(frame()))
        result=self.advance_rx()
        self.assertEqual(result.key,RxKey(1,MAX_ID))
        self.assertFalse(h.queue_rx(frame()))
        self.p.coordinated_reset(2);setup(self.p.nic)
        self.assertTrue(h.queue_rx(frame()))
        self.assertEqual(self.advance_rx().key,RxKey(2,1))

    def test_host_frame_length_boundaries_and_full_payloads(self):
        for size in (60,61,127,255,256,257,512,1024,1513,1514):
            with self.subTest(size=size):
                p=OfflineNicPort(MAC,1);setup(p.nic)
                f=frame(size);load(p.nic,f)
                sink=Sink();sink.answer=True
                h=HostEndpoint(p,sink)
                self.assertTrue(h.queue_rx(f));result=None
                for _ in range(size+10):
                    h.step_tx()
                    r=h.step_rx()
                    if r is not None:result=r
                self.assertEqual(result.status,"accepted")
                self.assertEqual(sink.payload,f);self.assertEqual(sink.accepted,1)
                self.assertEqual(p.nic.read(7),3)
                self.assertEqual(p.nic.ram[0x704:0x704+size],f)

    def test_rx_strict_envelope_and_no_mutation(self):
        p=self.p;before=nic_state(p.nic)
        for d in (None,RxDescriptor(RxKey(True,1),60),RxDescriptor(RxKey(1,True),60),
                  RxDescriptor(TxKey(1,1),60),RxDescriptor(RxKey(1,1),59),
                  RxDescriptor(RxKey(1,1),MAX_FRAME+1),RxDescriptor(RxKey(1,1),60.0),
                  RxDescriptor(RxKey(1,MAX_ID+1),60)):
            self.assertEqual(p.rx_begin(d),"invalid");self.assertEqual(nic_state(p.nic),before)
        k=RxKey(1,1);self.assertEqual(p.rx_begin(RxDescriptor(k,60)),"ok")
        self.assertEqual(p.rx_begin(RxDescriptor(RxKey(1,2),60)),"busy")
        self.assertEqual(p.rx_commit(k),"busy")
        self.assertEqual(p.rx_write(RxByte(RxKey(2,1),0,1,False)),"stale")
        self.assertEqual(p.rx_write(RxByte(RxKey(1,2),0,1,False)),"stale")
        self.assertEqual(p.rx_write(RxByte(k,0,1,False)),"ok")
        self.assertEqual(p.rx_write(RxByte(k,0,1,False)),"invalid") # duplicate index
        self.assertEqual(p.rx_result.status,"transport-error")
        self.assertEqual(nic_state(p.nic),before)
        self.assertEqual(p.rx_ack(RxKey(1,2)),"stale")
        self.assertEqual(p.rx_begin(RxDescriptor(RxKey(1,2),60)),"busy")
        self.assertEqual(p.rx_ack(k),"ok")
        self.assertEqual(p.rx_begin(RxDescriptor(k,60)),"stale")
        self.assertEqual(nic_state(p.nic),before)
    def test_rx_last_wrong_type_and_full_duplicate(self):
        p=self.p;before=nic_state(p.nic);seq=0
        for bad in (RxByte(RxKey(1,1),0,True,False),RxByte(RxKey(1,1),0,256,False),
                    RxByte(RxKey(1,1),False,0,False),RxByte(RxKey(1,1),0,0,1),
                    RxByte(RxKey(1,1),0,0,True),RxByte(RxKey(1,1),1,0,False)):
            seq+=1;k=RxKey(1,seq)
            self.assertEqual(p.rx_begin(RxDescriptor(k,60)),"ok")
            self.assertEqual(p.rx_write(replace(bad,key=k)),"invalid")
            self.assertEqual(p.rx_result.status,"transport-error")
            self.assertEqual(p.rx_ack(k),"ok")
            self.assertEqual(nic_state(p.nic),before)
        k=RxKey(1,seq+1);p.rx_begin(RxDescriptor(k,60))
        for i,b in enumerate(frame()[:-1]):self.assertEqual(p.rx_write(RxByte(k,i,b,False)),"ok")
        self.assertEqual(p.rx_write(RxByte(k,59,1,False)),"invalid")
        self.assertEqual(p.rx_result.status,"transport-error")
        self.assertEqual(nic_state(p.nic),before)
    def test_rx_host_bounded_and_real_ring_fcs(self):
        p=self.p;h=self.h;n=p.nic;f=frame(MAX_FRAME)
        before=nic_state(n)
        self.assertFalse(h.queue_rx(bytearray(f)))
        self.assertFalse(h.queue_rx(frame(59)))
        self.assertTrue(h.queue_rx(f));self.assertFalse(h.queue_rx(frame()))
        for _ in range(500):h.step_rx()
        self.assertEqual(nic_state(n),before)
        p.rx_blocked=True
        for _ in range(2000):h.step_rx()
        self.assertEqual(nic_state(n),before)
        p.rx_blocked=False
        result=self.advance_rx()
        self.assertEqual(result.status,"accepted");self.assertEqual(n.read(7),1)
        import binascii
        expected=bytes((1,0x4d,0xee,0x05))+f+binascii.crc32(f).to_bytes(4,"little")
        self.assertEqual(n.ram[0x700:0x700+len(expected)],expected)
        self.assertEqual(n.ram[:0x700],before[0][:0x700])
        self.assertEqual(n.ram[0x700+len(expected):],before[0][0x700+len(expected):])
        self.assertIsNone(p.rx_result)
        self.assertEqual(p.rx_commit(result.key),"stale")
    def test_rx_byte_backpressure_and_timeout_phase(self):
        p=self.p;n=p.nic;h=self.h;before=nic_state(n)
        self.assertTrue(h.queue_rx(frame()))
        h.step_rx() # descriptor
        p.rx_write_blocked=True
        for _ in range(100):h.step_rx()
        self.assertEqual(p.rx_commit(RxKey(1,1)),"busy")
        self.assertEqual(p.rx_claim_expire(RxKey(1,1)),"busy")
        self.assertEqual(nic_state(n),before)
        p.rx_write_blocked=False;p.rx_blocked=True
        for _ in range(100):h.step_rx()
        self.assertEqual(p.rx_expire(RxKey(1,1)),"busy")
        self.assertEqual(p.rx_claim_expire(RxKey(1,1)),"ok")
        self.assertEqual(self.advance_rx().status,"claim-timeout")
        self.assertEqual(nic_state(n),before)
        p.rx_blocked=False
        self.assertTrue(h.queue_rx(frame()));self.assertEqual(self.advance_rx().status,"accepted")

    def test_rx_abort_timeout_reset_sequence_and_exhaustion(self):
        p=self.p;n=p.nic;before=nic_state(n)
        self.assertTrue(self.h.queue_rx(frame()))
        self.h.step_rx();self.h.step_rx()
        k=RxKey(1,1);self.assertEqual(p.rx_expire(k),"ok")
        self.assertEqual(self.advance_rx().status,"source-timeout")
        self.assertEqual(nic_state(n),before)
        self.assertTrue(self.h.queue_rx(frame()));self.h.step_rx()
        self.assertTrue(self.h.cancel_rx());self.assertEqual(self.advance_rx().status,"aborted")
        self.assertEqual(nic_state(n),before)
        k=RxKey(1,MAX_ID)
        self.assertEqual(p.rx_begin(RxDescriptor(k,60)),"ok")
        self.assertEqual(p.rx_abort(k),"ok");self.assertEqual(p.rx_ack(k),"ok")
        self.assertEqual(p.rx_begin(RxDescriptor(RxKey(1,1),60)),"stale")
        self.assertTrue(p.coordinated_reset(2));setup(p.nic)
        before=nic_state(p.nic);new=RxKey(2,1)
        self.assertEqual(p.rx_begin(RxDescriptor(k,60)),"stale")
        self.assertEqual(p.rx_begin(RxDescriptor(new,60)),"ok")
        self.assertEqual(p.rx_write(RxByte(k,0,1,False)),"stale")
        self.assertEqual(p.rx_abort(k),"stale")
        self.assertEqual(p.rx_commit(k),"stale")
        self.assertEqual(nic_state(p.nic),before)
        self.assertEqual(p.rx_abort(new),"ok");self.assertEqual(p.rx_ack(new),"ok")
    def test_rx_guest_outcomes_and_tx_independence(self):
        p=self.p;h=self.h;n=p.nic
        load(n,frame(61));self.s.answer=True
        self.assertTrue(h.queue_rx(frame()))
        result=None
        for _ in range(250):
            h.step_tx();r=h.step_rx()
            if r is not None:result=r
        self.assertEqual(result.status,"accepted")
        self.assertEqual(n.read(7),3);self.assertEqual(n.read(4),1)
        n.write(7,0x7f)
        self.assertTrue(h.queue_rx(frame(dest=b'\x02\xaa\xaa\xaa\xaa\xaa')))
        self.assertEqual(self.advance_rx().status,"filtered")
        self.assertEqual(n.read(7),0)
        n.write(0,0x21)
        self.assertTrue(h.queue_rx(frame()));self.assertEqual(self.advance_rx().status,"stopped")
        self.assertEqual(n.read(7),0x80)

if __name__=="__main__":unittest.main(verbosity=2)
