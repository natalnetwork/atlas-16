"""AtlasFS v1 regular-image generation transactions (isolated host prototype).

Immutable images, a separately committed CURRENT marker, no raw media,
no guest WRITE opcode. Linux/POSIX, trusted private directory and
cooperative flock users. Failure before commit leaves the old marker;
an attempted commit with a failing outcome is deliberately UNKNOWN.
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat

from atlasfs import FormatError, MAX_SECTORS, SECTOR, NAME, parse_image, update_copy

LOCK = ".atlas-lock"
CURRENT = "CURRENT"
MAGIC = "ATLAS_GENERATION_1"
MAX_GENERATION = (1 << 64) - 1
MAX_MARKER = 512
IMAGE_NAME = re.compile(r"GEN-([0-9A-F]{16})-[0-9a-f]{32}\.IMG", re.ASCII)
DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)
TRANSIENT = frozenset((errno.EINTR, errno.EAGAIN, errno.EIO, errno.ETIMEDOUT))


@dataclass(frozen=True)
class Receipt:
    generation: int
    image_name: str
    sectors: int
    sha256: str


@dataclass(frozen=True)
class Snapshot:
    receipt: Receipt
    image: bytes


class TransactionError(RuntimeError):
    """Machine-readable failure; never reports uncertain commit as success."""
    def __init__(self, kind, phase, detail="", *, lba=None, attempts=0,
                 os_errno=None, outcome="UNCHANGED", names=(), prior=None, proposed=None, region=None, affected_file=None):
        self.kind, self.phase, self.detail = kind, phase, detail
        self.lba, self.attempts, self.os_errno = lba, attempts, os_errno
        self.outcome, self.names = outcome, tuple(names)
        self.prior, self.proposed = prior, proposed
        self.region, self.affected_file = region, affected_file
        extra = (f" LBA {lba}" if lba is not None else "")
        if affected_file is not None:
            extra += f" file={affected_file}"
        if self.names:
            extra += f" files={','.join(self.names)}"
        super().__init__(f"{kind} [{phase}]{extra}: {detail}; outcome={outcome}")

    def contextual(self, outcome, names, prior, proposed):
        return TransactionError(self.kind, self.phase, self.detail, lba=self.lba,
                                attempts=self.attempts, os_errno=self.os_errno,
                                outcome=outcome, names=names, prior=prior, proposed=proposed,
                                region=self.region, affected_file=self.affected_file)


class IO:
    """Actual syscall adapter, injectable only by trusted host tests."""
    def pread(self, fd, size, offset):
        return os.pread(fd, size, offset)

    def pwrite(self, fd, data, offset):
        return os.pwrite(fd, data, offset)

    def sync(self, fd):
        os.fsync(fd)

    def replace(self, dfd, source, target):
        os.replace(source, target, src_dir_fd=dfd, dst_dir_fd=dfd)

    def event(self, phase, lba=None):
        pass


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _validate_receipt(r):
    if (type(r) is not Receipt or type(r.generation) is not int
            or not 0 <= r.generation <= MAX_GENERATION
            or type(r.sectors) is not int or not 2 <= r.sectors <= MAX_SECTORS
            or type(r.image_name) is not str or type(r.sha256) is not str
            or not DIGEST.fullmatch(r.sha256)):
        raise ValueError("invalid generation receipt")
    match = IMAGE_NAME.fullmatch(r.image_name)
    if not match or int(match[1], 16) != r.generation:
        raise ValueError("invalid generation image name")


def _marker(r):
    _validate_receipt(r)
    return (json.dumps(dict(format=MAGIC, generation=r.generation,
                            image_name=r.image_name, sectors=r.sectors,
                            sha256=r.sha256), ensure_ascii=True,
                       sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def _parse_marker(raw):
    try:
        if not 0 < len(raw) <= MAX_MARKER:
            raise ValueError("marker size")
        d = json.loads(raw.decode("ascii"))
        if type(d) is not dict or set(d) != {"format", "generation", "image_name", "sectors", "sha256"} or d["format"] != MAGIC:
            raise ValueError("invalid marker fields")
        r = Receipt(d["generation"], d["image_name"], d["sectors"], d["sha256"])
        if _marker(r) != raw:
            raise ValueError("noncanonical marker")
        return r
    except (ValueError, TypeError, UnicodeError) as e:
        raise ValueError("invalid CURRENT marker") from e


def _blocked(values):
    if isinstance(values, (str, bytes)):
        raise ValueError("blocked LBAs must be a set of confirmed logical integers")
    result = frozenset(values)
    if any(type(x) is not int or not 0 <= x < MAX_SECTORS for x in result):
        raise ValueError("blocked LBA outside v1 range")
    return result


def _sig(i):
    return (i.st_dev, i.st_ino, i.st_size, i.st_mtime_ns, i.st_ctime_ns, i.st_nlink)


@contextmanager
def _regular(dfd, name, flags=os.O_RDONLY, *, links=1):
    """Linux metadata-only pin before opening; never open a device/FIFO."""
    if not hasattr(os, "O_PATH"):
        raise OSError(errno.ENOTSUP, "Linux O_PATH required")
    anchor = os.open(name, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dfd)
    try:
        info = os.fstat(anchor)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != links:
            raise OSError(errno.EINVAL, "not an exclusively named regular file")
        fd = os.open(f"/proc/self/fd/{anchor}", flags | os.O_CLOEXEC)
        try:
            actual = os.fstat(fd)
            if _sig(info) != _sig(actual):
                raise OSError(errno.EIO, "regular file identity changed")
            yield fd, actual
        finally:
            os.close(fd)
    finally:
        os.close(anchor)


class GenerationStore:
    """A trusted-directory store; all public methods acquire the local lock."""
    def __init__(self, root, *, retries=3, blocked_read_lbas=(),
                 blocked_write_lbas=(), io=None):
        if type(retries) is not int or not 1 <= retries <= 8:
            raise ValueError("retry attempts must be 1..8")
        self.root = Path(root)
        self.retries = retries
        self.blocked_read = _blocked(blocked_read_lbas)
        self.blocked_write = _blocked(blocked_write_lbas)
        self.io = io if io is not None else IO()

    @classmethod
    def initialize(cls, root, image, **kwargs):
        """Create a NEW directory; never replace an existing store/path."""
        parse_image(image)
        root = Path(root)
        root.mkdir(mode=0o700)
        dfd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            fd = os.open(LOCK, os.O_RDWR | os.O_CREAT | os.O_EXCL |
                         os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dfd)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            os.fsync(dfd)
        finally:
            os.close(dfd)
        s = cls(root, **kwargs)
        op = _Transaction(s)
        s._created_snapshot = op.run_initial(bytes(image))
        return s

    def read(self):
        return _Transaction(self).run_read()

    def read_retained(self, receipt):
        """Read a known retained generation, never change the active pointer."""
        return _Transaction(self).run_retained(receipt)

    def update(self, expected, updates, *, replace=False):
        return _Transaction(self).run_update(expected, updates, replace)

    def reconcile(self, failure):
        """Read-only reconciliation of an UNKNOWN commit; never retry/write.

        The exact proposed/prior receipts identify the visible generation.
        A later unrelated generation must not be interpreted as either.
        Storage read failure propagates; durability after an actual
        power loss is only established by verified recovery.
        """
        if not isinstance(failure, TransactionError) or failure.outcome != "UNKNOWN" or failure.proposed is None:
            raise ValueError("an uncertain transaction with a proposed receipt is required")
        try:
            found = self.read()
        except TransactionError as e:
            raise e.contextual("UNKNOWN", failure.names, failure.prior, failure.proposed) from e
        if found.receipt == failure.proposed:
            return "PROPOSED_VISIBLE", found
        if found.receipt == failure.prior:
            return "PRIOR_VISIBLE", found
        return "OTHER_GENERATION", found

    @contextmanager
    def _locked(self, exclusive):
        dfd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY |
                      os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            i = os.fstat(dfd)
            if i.st_uid != os.geteuid() or i.st_mode & 0o022:
                raise OSError(errno.EACCES, "store must be owned and not group/other writable")
            with _regular(dfd, LOCK, os.O_RDWR) as (lock, _):
                try:
                    fcntl.flock(lock, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
                except BlockingIOError as e:
                    raise TransactionError("BUSY", "lock", "another store operation is active",
                                           os_errno=e.errno) from e
                yield dfd
        finally:
            os.close(dfd)


class _Transaction:
    def __init__(self, store):
        self.s = store
        self.io = store.io
        self.phase = "lock"
        self.attempted = False
        self.names = ()
        self.prior = self.proposed = None
        self.layouts = {}
        self.layout = None

    def _event(self, phase):
        self.phase = phase
        self.io.event(phase)

    def _remember_layout(self, receipt, volume):
        start = 1+max(1,(len(volume.entries)+15)//16)
        self.layouts[receipt.sha256] = (start, tuple((e.first_lba,e.sectors,e.name) for e in volume.entries if e.sectors))

    def _error(self, kind, detail="", **kw):
        lba = kw.get("lba")
        region = affected = None
        if lba is not None:
            if lba == 0:
                region = "superblock"
            elif self.layout is not None:
                start, extents = self.layout
                if lba < start:
                    region = "directory"
                else:
                    for base, count, name in extents:
                        if base <= lba < base+count:
                            region, affected = "data", name
                            break
            if region is None:
                region = "unresolved"
        return TransactionError(kind, self.phase, detail, region=region, affected_file=affected, **kw)

    def _wrap(self, e):
        outcome = "UNKNOWN" if self.attempted else "UNCHANGED"
        if isinstance(e, TransactionError):
            return e.contextual(outcome, self.names, self.prior, self.proposed)
        if isinstance(e, OSError):
            kind = "IO"
            if e.errno in (errno.EROFS, errno.EACCES, errno.EPERM):
                kind = "WRITE_PROTECTED" if self.phase != "lock" else "ACCESS"
            elif e.errno == errno.ENOSPC:
                kind = "NO_SPACE"
            return TransactionError(kind, self.phase, str(e), os_errno=e.errno,
                                    outcome=outcome, names=self.names, prior=self.prior, proposed=self.proposed)
        return TransactionError("INVALID", self.phase, str(e),
                                outcome=outcome, names=self.names, prior=self.prior, proposed=self.proposed)

    def _retry(self, which, fd, data_or_size, offset, lba):
        size = len(data_or_size) if which == "write" else data_or_size
        for attempt in range(1, self.s.retries+1):
            try:
                value = (self.io.pwrite(fd, data_or_size, offset) if which == "write"
                         else self.io.pread(fd, size, offset))
                exact = value == size if which == "write" else len(value) == size
                if not exact:
                    raise OSError(errno.EIO, f"short {which} transfer")
                return value
            except OSError as e:
                if e.errno in TRANSIENT and attempt < self.s.retries:
                    continue
                kind = f"{which.upper()}_IO"
                if e.errno == errno.ETIMEDOUT:
                    kind = f"{which.upper()}_TIMEOUT"
                elif which == "write" and e.errno in (errno.EROFS, errno.EACCES, errno.EPERM):
                    kind = "WRITE_PROTECTED"
                elif which == "write" and e.errno == errno.ENOSPC:
                    kind = "NO_SPACE"
                raise self._error(kind, str(e), lba=lba, attempts=attempt,
                                  os_errno=e.errno) from e

    def _read_marker(self, dfd, name=CURRENT):
        with _regular(dfd, name) as (fd, info):
            if not 0 < info.st_size <= MAX_MARKER:
                raise self._error("INVALID_MARKER", "marker size")
            raw = self._retry("read", fd, info.st_size, 0, None)
            if _sig(info) != _sig(os.fstat(fd)):
                raise self._error("INVALID_MARKER", "marker changed during read")
        try:
            return _parse_marker(raw)
        except ValueError as e:
            raise self._error("INVALID_MARKER", str(e)) from e

    def _read_image(self, dfd, name, receipt, *, expected=None):
        self.layout = self.layouts.get(receipt.sha256)
        data = bytearray()
        with _regular(dfd, name) as (fd, info):
            try:
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError as e:
                raise self._error("IMAGE_LOCKED", "another cooperating provider holds an exclusive image lock", os_errno=e.errno) from e
            if IMAGE_NAME.fullmatch(name) and info.st_mode & 0o222:
                raise self._error("INVALID_IMAGE", "published generation is not read-only")
            if info.st_size != receipt.sectors*SECTOR:
                raise self._error("INVALID_IMAGE", "image length differs from receipt")
            for lba in range(receipt.sectors):
                if lba in self.s.blocked_read:
                    raise self._error("BLOCKED_READ", "confirmed blocked logical sector", lba=lba)
                word = self._retry("read", fd, SECTOR, lba*SECTOR, lba)
                if expected is not None and word != expected[lba*SECTOR:(lba+1)*SECTOR]:
                    raise self._error("VERIFY_MISMATCH", "independent sector readback differs", lba=lba, attempts=1)
                data.extend(word)
            if _sig(info) != _sig(os.fstat(fd)):
                raise self._error("INVALID_IMAGE", "image changed during read")
        raw = bytes(data)
        if _sha(raw) != receipt.sha256:
            raise self._error("INVALID_IMAGE", "image SHA-256 differs from receipt")
        try:
            volume = parse_image(raw)
        except FormatError as e:
            raise self._error("INVALID_IMAGE", str(e)) from e
        self._remember_layout(receipt,volume)
        return raw, info

    def _read_snapshot(self, dfd):
        r = self._read_marker(dfd)
        raw, _ = self._read_image(dfd, r.image_name, r)
        return Snapshot(r, raw)

    def _new_stage(self, dfd, prefix):
        name = prefix+secrets.token_hex(16)
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                     os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dfd)
        return name, fd

    def _cleanup(self, dfd, name):
        if name is not None:
            try:
                os.unlink(name, dir_fd=dfd)
            except OSError:
                # Best effort only for our unique temporary name.
                # Never remove a published generation or CURRENT.
                pass

    def _stage_generation(self, dfd, image, r):
        self.phase = "preflight"
        self._remember_layout(r,parse_image(image))
        self.layout = self.layouts[r.sha256]
        for lba in range(r.sectors):
            if lba in self.s.blocked_write:
                raise self._error("BLOCKED_WRITE", "v1 contiguous image cannot avoid confirmed blocked LBA", lba=lba)
            if lba in self.s.blocked_read:
                raise self._error("BLOCKED_READ", "cannot independently verify blocked LBA", lba=lba)
        self.phase = "image-write"
        name, fd = self._new_stage(dfd, ".stage-image-")
        try:
            try:
                for lba in range(r.sectors):
                    self._retry("write", fd, image[lba*SECTOR:(lba+1)*SECTOR], lba*SECTOR, lba)
                self.io.sync(fd)
                witnessed = os.fstat(fd)
            finally:
                os.close(fd)
            self._event("image-synced")
            self.phase = "image-readback"
            _, actual = self._read_image(dfd, name, r, expected=image)
            if (actual.st_dev, actual.st_ino, actual.st_size) != (witnessed.st_dev, witnessed.st_ino, witnessed.st_size):
                raise self._error("INVALID_IMAGE", "staged image identity changed")
            # Publish immutable regular generations with no write bits.
            # Root/noncooperative processes can bypass permissions; never
            # use this as a substitute for the read-only HPS contract.
            self.phase = "image-seal"
            with _regular(dfd, name) as (sealed, info):
                if _sig(info) != _sig(actual):
                    raise self._error("INVALID_IMAGE", "image changed before seal")
                os.fchmod(sealed, 0o400)
                self.io.sync(sealed)
                actual = os.fstat(sealed)
            self._event("image-verified")
            before = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            if _sig(before) != _sig(actual):
                raise self._error("INVALID_IMAGE", "staged image replaced before publication")
            os.link(name, r.image_name, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
            self._event("generation-linked")
            os.unlink(name, dir_fd=dfd)
            name = None
            self.io.sync(dfd)
            self._event("generation-dir-synced")
            self.phase = "generation-reopen"
            self._read_image(dfd, r.image_name, r, expected=image)
        finally:
            self._cleanup(dfd, name)

    def _stage_pointer(self, dfd, r):
        self.phase = "pointer-write"
        name, fd = self._new_stage(dfd, ".stage-current-")
        try:
            try:
                self._retry("write", fd, _marker(r), 0, None)
                self.io.sync(fd)
                witnessed = os.fstat(fd)
            finally:
                os.close(fd)
            self._event("pointer-synced")
            self.phase = "pointer-readback"
            got = self._read_marker(dfd, name)
            actual = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            if got != r or _sig(actual) != _sig(witnessed):
                raise self._error("VERIFY_MISMATCH", "staged CURRENT differs")
            self._event("pointer-verified")
            return name, actual
        except BaseException:
            self._cleanup(dfd, name)
            raise

    def _publish(self, dfd, image, old):
        generation = 0 if old is None else old.receipt.generation+1
        if generation > MAX_GENERATION:
            raise self._error("GENERATION_EXHAUSTED", "generation counter cannot wrap")
        r = Receipt(generation, f"GEN-{generation:016X}-{secrets.token_hex(16)}.IMG",
                    len(image)//SECTOR, _sha(image))
        self.proposed = r
        self._stage_generation(dfd, image, r)
        name, info = self._stage_pointer(dfd, r)
        try:
            self._event("before-commit")
            if old is not None:
                # Revalidate that the prior marker and bytes remain exact.
                self.phase = "prior-recheck"
                if self._read_marker(dfd) != old.receipt:
                    raise self._error("STALE_GENERATION", "CURRENT changed before commit")
                self._read_image(dfd, old.receipt.image_name, old.receipt, expected=old.image)
            # A generation remains independently qualified immediately
            # before the only publication point as well as after it.
            self.phase = "generation-precommit-recheck"
            self._read_image(dfd, r.image_name, r, expected=image)
            if _sig(os.stat(name, dir_fd=dfd, follow_symlinks=False)) != _sig(info):
                raise self._error("INVALID_MARKER", "staged pointer replaced")
            self.phase = "pointer-commit"
            self.attempted = True  # even a failed syscall may be uncertain
            if old is None:
                os.link(name, CURRENT, src_dir_fd=dfd, dst_dir_fd=dfd, follow_symlinks=False)
                os.unlink(name, dir_fd=dfd)
            else:
                self.io.replace(dfd, name, CURRENT)
            name = None
            self._event("pointer-replaced")
            self.io.sync(dfd)
            self._event("pointer-dir-synced")
            self._event("before-final-read")
            if self._read_marker(dfd) != r:
                raise self._error("VERIFY_MISMATCH", "published CURRENT differs")
            raw, _ = self._read_image(dfd, r.image_name, r, expected=image)
            return Snapshot(r, raw)
        finally:
            self._cleanup(dfd, name)

    def run_read(self):
        try:
            with self.s._locked(False) as dfd:
                self.phase = "read-current"
                return self._read_snapshot(dfd)
        except (OSError, ValueError, TransactionError) as e:
            raise self._wrap(e) from e

    def run_retained(self, receipt):
        try:
            self.phase = "retained-receipt"
            _validate_receipt(receipt)
            with self.s._locked(False) as dfd:
                self.phase = "read-retained"
                raw, _ = self._read_image(dfd, receipt.image_name, receipt)
                return Snapshot(receipt, raw)
        except (OSError, ValueError, TransactionError) as e:
            raise self._wrap(e) from e

    def run_initial(self, image):
        try:
            with self.s._locked(True) as dfd:
                return self._publish(dfd, image, None)
        except (OSError, ValueError, TransactionError) as e:
            raise self._wrap(e) from e

    def run_update(self, expected, updates, replace):
        try:
            self.phase = "request"
            if not isinstance(updates, Mapping) or type(replace) is not bool:
                raise self._error("INVALID_REQUEST", "explicit canonical file/byte mapping and boolean replace required")
            # Snapshot caller data before taking the lock: no mutable
            # request object is consulted again during a transaction.
            updates = dict(updates)
            if not updates or any(type(n) is not str or not NAME.fullmatch(n) or not isinstance(d,bytes) for n,d in updates.items()):
                raise self._error("INVALID_REQUEST", "explicit canonical file/byte mapping and boolean replace required")
            self.names = tuple(sorted(updates))
            with self.s._locked(True) as dfd:
                self.phase = "read-current"
                old = self._read_snapshot(dfd)
                self.prior = old.receipt
                if type(expected) is not Receipt or expected != old.receipt:
                    raise self._error("STALE_GENERATION", "expected generation no longer current")
                self.phase = "prepare"
                image = update_copy(old.image, updates, replace=replace)
                if image == old.image:
                    return old
                return self._publish(dfd, image, old)
        except (OSError, ValueError, TransactionError) as e:
            raise self._wrap(e) from e


def receipt_token(r):
    """Stable compare-and-swap token, not an authorization credential."""
    _validate_receipt(r)
    return f"{r.generation}:{r.image_name}:{r.sectors}:{r.sha256}"


def parse_receipt_token(token):
    try:
        g, name, sectors, digest = token.split(":")
        if not re.fullmatch(r"0|[1-9][0-9]{0,19}",g, re.ASCII) or not re.fullmatch(r"[1-9][0-9]{0,4}",sectors,re.ASCII):
            raise ValueError("noncanonical number")
        r = Receipt(int(g),name,int(sectors),digest)
        _validate_receipt(r)
        if receipt_token(r) != token:
            raise ValueError("noncanonical token")
        return r
    except (AttributeError, ValueError) as e:
        raise ValueError("invalid expected generation token") from e


def _report(snap):
    r = snap.receipt
    return dict(generation=r.generation,image_name=r.image_name,sectors=r.sectors,
                sha256=r.sha256,expect=receipt_token(r),
                entries=[dict(name=e.name,size=e.size_bytes,first_lba=e.first_lba,sectors=e.sectors)
                         for e in parse_image(snap.image).entries])


def cli(argv=None):
    """Offline PC/HPS developer commands, never operate on physical media."""
    import argparse
    import sys
    from atlasfs import read_regular
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    init=sub.add_parser("init",help="provision NEW generation directory from a validated regular IMG")
    init.add_argument("store",type=Path);init.add_argument("source",type=Path)
    inspect=sub.add_parser("inspect",help="read and validate CURRENT and selected complete image")
    inspect.add_argument("store",type=Path)
    old=sub.add_parser("inspect-retained",help="read-only validation of a known retained receipt")
    old.add_argument("store",type=Path);old.add_argument("receipt")
    put=sub.add_parser("put",help="create a new committed generation from explicit input files")
    put.add_argument("store",type=Path);put.add_argument("--expect",required=True)
    put.add_argument("--replace",action="store_true");put.add_argument("files",nargs="+",metavar="NAME=SOURCE")
    args=p.parse_args(argv)
    try:
        if args.command=="init":
            s=GenerationStore.initialize(args.store,read_regular(args.source))
            snap=s._created_snapshot
        elif args.command=="inspect":
            snap=GenerationStore(args.store).read()
        elif args.command=="inspect-retained":
            snap=GenerationStore(args.store).read_retained(parse_receipt_token(args.receipt))
        else:
            expected=parse_receipt_token(args.expect)
            updates={}
            for item in args.files:
                n, sep, path = item.partition("=")
                if not sep or not path or not NAME.fullmatch(n) or n in updates:
                    raise ValueError("unique canonical NAME=SOURCE mappings required")
                updates[n]=read_regular(Path(path))
            snap=GenerationStore(args.store).update(expected,updates,replace=args.replace)
        print(json.dumps(_report(snap),indent=2))
        return 0
    except TransactionError as e:
        def tok(x):return None if x is None else receipt_token(x)
        print(json.dumps(dict(error=e.kind,phase=e.phase,lba=e.lba,attempts=e.attempts,
                              errno=e.os_errno,outcome=e.outcome,files=e.names,
                              region=e.region,affected_file=e.affected_file,
                              prior=tok(e.prior),proposed=tok(e.proposed),
                              detail=e.detail)),file=sys.stderr)
        return 3 if e.outcome=="UNKNOWN" else 2
    except (OSError,ValueError) as e:
        # CLI input/validation failures do not mutate a CURRENT marker.
        # An initializer may have created an incomplete, previously
        # nonexistent directory; it is not automatically removed.
        print(json.dumps(dict(error="INPUT",outcome="UNCHANGED",detail=str(e))),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(cli())
