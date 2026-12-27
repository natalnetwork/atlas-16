#!/usr/bin/env python3
"""Offline, untimed host-link contract for one local NE2000.

Strict typed messages, separate RX/TX identities, one bounded transfer
per direction. The fake port bridges to the independent NIC reference
model, NOT RTL/MMIO. No raw SRAM operation, socket, TAP or live device.
Session IDs are issued by a trusted reset supervisor; this is not
authentication or a persistent session-ID allocator across processes.
"""
from dataclasses import dataclass
from atlas_ne2000_frames import NE2000FrameModel

MAX_ID = (1 << 64) - 1
MIN_FRAME, MAX_FRAME = 60, 1514


def _uint(value, low, high):
    return type(value) is int and low <= value <= high


@dataclass(frozen=True)
class RxKey:
    session: int
    sequence: int


@dataclass(frozen=True)
class TxKey:
    session: int
    ticket: int


@dataclass(frozen=True)
class RxDescriptor:
    key: RxKey
    length: int


@dataclass(frozen=True)
class RxByte:
    key: RxKey
    index: int
    value: int
    last: bool


@dataclass(frozen=True)
class RxResult:
    key: RxKey
    status: str


@dataclass(frozen=True)
class TxDescriptor:
    key: TxKey
    length: int


@dataclass(frozen=True)
class TxCompletion:
    key: TxKey
    success: bool


def _rx_key(key):
    return (type(key) is RxKey and _uint(key.session, 1, MAX_ID)
            and _uint(key.sequence, 1, MAX_ID))


def _tx_key(key):
    return (type(key) is TxKey and _uint(key.session, 1, MAX_ID)
            and _uint(key.ticket, 1, MAX_ID))


def _frame(frame):
    return type(frame) is bytes and MIN_FRAME <= len(frame) <= MAX_FRAME


class OfflineNicPort:
    """Fake local transport; methods represent accepted protocol edges.

    'busy' has no effect; 'stale' is wrong session/object; 'invalid'
    is a malformed envelope or matching malformed byte. The latter
    aborts only that exact RX transaction, never a different one.
    Device-side RX commit is atomic in the functional NIC reference.
    Backpressure switches simulate the acknowledged operation stalling.
    """
    def __init__(self, mac, session):
        if not _uint(session, 1, MAX_ID):
            raise ValueError("nonzero 64-bit session required")
        self.nic = NE2000FrameModel(mac)
        self._session = session
        self._link_up = True
        self._reset_transport()

    @property
    def session(self):
        return self._session

    @property
    def link_up(self):
        return self._link_up

    def disconnect(self):
        """Trusted link-loss event; no new use of this session."""
        self._link_up = False
        self._reset_transport()

    def _reset_transport(self):
        self._rx_highwater = 0
        self._rx_desc = None
        self._rx_bytes = bytearray()
        self._rx_result = None
        self._tx_key = None
        self._tx_pos = 0
        self._tx_released = False
        self.rx_blocked = False
        self.rx_write_blocked = False
        self.tx_read_blocked = False
        self.tx_blocked = False

    def coordinated_reset(self, new_session):
        """Trusted supervisor only: discard transport and reset both sides.

        The model requires a strictly increasing session for its lifetime.
        A real reboot needs a supervisor that never reuses a session while
        stale messages can survive (or a proof of complete transport drain).
        NIC SRAM is retained like the hardware, but local tickets restart.
        """
        if not _uint(new_session, self.session+1, MAX_ID):
            return False
        old = self.nic
        self.nic = NE2000FrameModel(old.mac)
        self.nic.ram[:] = old.ram
        self._session = new_session
        self._link_up = True
        self._reset_transport()
        return True

    @property
    def rx_result(self):
        return self._rx_result

    def rx_begin(self, desc):
        if (type(desc) is not RxDescriptor or not _rx_key(desc.key)
                or not _uint(desc.length, MIN_FRAME, MAX_FRAME)):
            return "invalid"
        if (not self.link_up or desc.key.session != self.session
                or desc.key.sequence <= self._rx_highwater):
            return "stale"
        if self._rx_desc is not None or self._rx_result is not None:
            return "busy"
        self._rx_highwater = desc.key.sequence
        self._rx_desc = desc
        self._rx_bytes.clear()
        return "ok"

    def _rx_active(self, key):
        return self.link_up and self._rx_desc is not None and key == self._rx_desc.key

    def _rx_end(self, status):
        self._rx_result = RxResult(self._rx_desc.key, status)
        self._rx_desc = None
        self._rx_bytes.clear()

    def rx_write(self, msg):
        if type(msg) is not RxByte or not _rx_key(msg.key):
            return "invalid"
        if not self._rx_active(msg.key):
            return "stale"
        if self.rx_write_blocked:
            return "busy"
        length = self._rx_desc.length
        if (not _uint(msg.index, 0, length-1)
                or msg.index != len(self._rx_bytes)
                or not _uint(msg.value, 0, 255)
                or type(msg.last) is not bool
                or msg.last != (msg.index == length-1)):
            self._rx_end("transport-error")
            return "invalid"
        self._rx_bytes.append(msg.value)
        return "ok"

    def rx_commit(self, key):
        if not _rx_key(key):
            return "invalid"
        if not self._rx_active(key):
            return "stale"
        if self.rx_blocked or len(self._rx_bytes) != self._rx_desc.length:
            return "busy"
        self._rx_end(self.nic.receive(bytes(self._rx_bytes)))
        return "ok"

    def rx_abort(self, key):
        return self._rx_cancel(key, "aborted")

    def rx_expire(self, key):
        # A timeout decision is supplied by a trusted caller, not a byte
        # producer. This untimed model does not set a hardware duration.
        return self._rx_timeout(key, complete=False, status="source-timeout")

    def rx_claim_expire(self, key):
        return self._rx_timeout(key, complete=True, status="claim-timeout")

    def _rx_timeout(self, key, complete, status):
        if not _rx_key(key):
            return "invalid"
        if not self._rx_active(key):
            return "stale"
        if (len(self._rx_bytes) == self._rx_desc.length) != complete:
            return "busy"
        return self._rx_cancel(key,status)

    def _rx_cancel(self, key, status):
        if not _rx_key(key):
            return "invalid"
        if not self._rx_active(key):
            return "stale"
        self._rx_end(status)
        return "ok"

    def rx_ack(self, key):
        if not _rx_key(key):
            return "invalid"
        if self._rx_result is None or self._rx_result.key != key:
            return "stale"
        self._rx_result = None
        return "ok"

    def _sync_tx(self):
        pending = self.nic.pending_tx if self.link_up else None
        # Actual reference model owns immutable data and guest cancellation.
        key = None if pending is None else TxKey(self.session, pending[0])
        if key is not None and not _tx_key(key):
            key = None
        if key != self._tx_key:
            self._tx_key = key
            self._tx_pos = 0
            self._tx_released = False
        return pending if key is not None else None

    def tx_live(self, key):
        return (_tx_key(key) and self._sync_tx() is not None
                and self._tx_key == key)

    def tx_descriptor(self):
        pending = self._sync_tx()
        if pending is None or self._tx_released:
            return None
        return TxDescriptor(self._tx_key, len(pending[1]))

    def tx_read(self, key, index):
        # Host-link subset requires strictly ordered byte consumption;
        # underlying hardware indexed read port is more general.
        if (not self.tx_live(key) or self._tx_released
                or self.tx_read_blocked):
            return None
        frame = self.nic.pending_tx[1]
        if not _uint(index, 0, len(frame)-1) or index != self._tx_pos:
            return None
        self._tx_pos += 1
        return frame[index]

    def tx_release(self, key):
        if not _tx_key(key):
            return "invalid"
        if not self.tx_live(key):
            return "stale"
        if self._tx_released:
            return "stale"
        if self._tx_pos != len(self.nic.pending_tx[1]):
            return "busy"
        self._tx_released = True
        return "ok"

    def tx_complete(self, message):
        if (type(message) is not TxCompletion or not _tx_key(message.key)
                or type(message.success) is not bool):
            return "invalid"
        if not self.tx_live(message.key):
            return "stale"
        if not self._tx_released or self.tx_blocked:
            return "busy"
        # This is the trusted host completion channel, not an arbitrary
        # external packet. No completion before a full read/release.
        assert self.nic.complete_tx(message.key.ticket,message.success)
        self._sync_tx()
        return "ok"


class HostEndpoint:
    """One bounded RX producer and TX consumer using the fake port API.

    Each step has bounded work. Sink returns None only if it has *not*
    accepted the frame (no side effect); True/False is the definitive
    accepted outcome. No async sink is modeled; completion backpressure
    retains only the decision and ticket, never resubmits the frame.
    """
    def __init__(self, port, sink):
        self.port = port
        self.sink = sink
        self._session = port.session
        self._reset_local()

    def _reset_local(self):
        self._rx_sequence = 0
        self._rx_desc = None
        self._rx_payload = None
        self._rx_pos = 0
        self._rx_admitted = False
        self._tx_faulted = False
        self._clear_tx()

    def _clear_tx(self):
        self._tx_desc = None
        self._tx_bytes = bytearray()
        self._tx_payload = None
        self._tx_completion = None

    def _sync_session(self):
        if self._session != self.port.session or not self.port.link_up:
            self._session = self.port.session
            self._reset_local()

    def queue_rx(self, frame):
        self._sync_session()
        if (not self.port.link_up or not _frame(frame) or self._rx_desc is not None
                or self._rx_sequence == MAX_ID):
            return False
        self._rx_sequence += 1
        self._rx_desc = RxDescriptor(RxKey(self._session,self._rx_sequence),len(frame))
        self._rx_payload = frame
        self._rx_pos = 0
        self._rx_admitted = False
        return True

    def _clear_rx(self):
        self._rx_desc = None
        self._rx_payload = None
        self._rx_pos = 0
        self._rx_admitted = False

    def cancel_rx(self):
        self._sync_session()
        if self._rx_desc is None:
            return False
        if not self._rx_admitted:
            self._clear_rx()
            return True
        return self.port.rx_abort(self._rx_desc.key) == "ok"

    def step_rx(self):
        self._sync_session()
        desc = self._rx_desc
        if desc is None:
            return None
        if not self._rx_admitted:
            outcome = self.port.rx_begin(desc)
            if outcome == "ok":
                self._rx_admitted = True
            elif outcome != "busy":
                self._clear_rx()
                return RxResult(desc.key,outcome)
            return None
        result = self.port.rx_result
        if result is not None and result.key == desc.key:
            if self.port.rx_ack(desc.key) == "ok":
                self._clear_rx()
                return result
            return None
        if self._rx_pos < desc.length:
            i = self._rx_pos
            outcome = self.port.rx_write(RxByte(desc.key,i,self._rx_payload[i],i == desc.length-1))
            if outcome == "ok":
                self._rx_pos += 1
            elif outcome == "stale":
                self._clear_rx()
                return RxResult(desc.key,outcome)
        else:
            outcome = self.port.rx_commit(desc.key)
            if outcome == "stale":
                self._clear_rx()
                return RxResult(desc.key,outcome)
        return None

    def step_tx(self):
        self._sync_session()
        if not self.port.link_up or self._tx_faulted:
            return
        desc = self._tx_desc
        if desc is None:
            d = self.port.tx_descriptor()
            if (type(d) is TxDescriptor and _tx_key(d.key)
                    and d.key.session == self._session
                    and _uint(d.length, MIN_FRAME, MAX_FRAME)):
                self._tx_desc = d
            return
        if not self.port.tx_live(desc.key):
            self._clear_tx()
            return
        if self._tx_completion is not None:
            outcome = self.port.tx_complete(self._tx_completion)
            if outcome != "busy":
                self._clear_tx()
            return
        if self._tx_payload is not None:
            try:
                outcome = self.sink(desc.key,self._tx_payload)
            except Exception:
                # The sink may already have caused an external effect.
                # Never resend or invent an outcome after ambiguity.
                self._tx_faulted = True
                self._clear_tx()
                raise
            if type(outcome) is bool:
                self._tx_completion = TxCompletion(desc.key,outcome)
                self._tx_payload = None
            elif outcome is not None:
                # The caller violated the sink contract: never fabricate
                # success or blindly retry an ambiguous external effect.
                # Fail closed until a trusted coordinated reset.
                self._tx_faulted = True
                self._clear_tx()
                raise ValueError("sink outcome must be None or bool")
            return
        if len(self._tx_bytes) < desc.length:
            value = self.port.tx_read(desc.key,len(self._tx_bytes))
            if _uint(value,0,255):
                self._tx_bytes.append(value)
            return
        if self.port.tx_release(desc.key) == "ok":
            self._tx_payload = bytes(self._tx_bytes)
            self._tx_bytes.clear()
