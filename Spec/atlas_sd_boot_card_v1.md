# Read-only SD CID and canonical layout consistency

The independently trusted boot provisioner still needs an actual
bootloader receipt. A card identification register (CID) is
**not** proof of boot origin, uniqueness or authentication; a
malicious or copied CID must not authorize access. This source-only
check accepts the binary 16-byte expected CID from that separate
trusted source and a read-only whole-block-device descriptor plus
independent parent device and kernel disk sequence. It never opens
a device path, mounts or modifies storage, issues a media write,
confers guest authority or establishes boot origin.

The pinned target Linux 5.15.1 source in drivers/mmc/core/sd.c
formats raw_cid[0..3] as four lower-case eight-hex-digit words and
one newline. Its MMC bus type attribute is SD for an SD card.
The adapter accepts exactly these 33 CID bytes, converts to binary,
rejects malformed spelling/length or all-zero/all-one values, and
zeroes the parser result on any failure. In two fresh observations,
it verifies the supplied descriptor is O_RDONLY, actually a block
device with expected dev_t and BLKGETDISKSEQ and 512-byte sectors.
The corresponding kernel sysfs directory must have the exact dev
attribute and no partition attribute. The card's kernel subsystem
must actually resolve to /sys/bus/mmc by directory identity, and
the type must be exactly SD. The observations require the same
card node and binary CID, matching the independent expected bytes.
No fallback to a path, filesystem label, generic virtual disk
or caller-chosen sysfs attribute is allowed.

The separate composite call binds these observations around the
existing double-observed canonical SD layout capture and returns
only the measured partition-3 and partition-4 device identities
and disk sequence; failure zeroes the result. CID and raw geometry
are independent checks. This remains a serialized source-only
measurement, not an atomic physical lock, physical driver or
trusted target boot receipt.

## Verification

`Tools/test_atlas_sd_cid.py`: exact x86 UBSan and ARM Cortex-A9
emulation output SHA-256
`366e595eeafebf25a66e77b2e218dd74bb510b085a20e0c39df813aded90e25e`.
513 accepted canonical variants and 7,968 refused single-byte
or short-length observations, plus long/null/all-zero/all-one
rejections. Five compiling parser weakenings rejected.

`Tools/test_atlas_sd_boot_card_system.py`: actual generic ARM
Linux 6.12.117 on QEMU vexpress-a9 with real PL181/MMCI driver
and an emulated SDHC card from a disposable 16-GiB sparse regular
file. Independent expected CID is a fixed artificial QEMU test
fixture, not a real user's card identifier. A second synthetic
regular-file disk presents exactly the same canonical layout via
virtio; the raw layout alone accepts it, the card check refuses it.
Actual MMC CID/type and partition IDs pass on the canonical image;
16 wrong CID bytes, wrong sequence/device, partition and regular
descriptors and identical non-MMC layout refused. A second VM
uses the same artificial CID and changed MBR byte; CID still
matches while composite canonical layout check refuses it. All
synthetic input prefixes remain byte-identical, and no data
partitions are created/written. QEMU SD snapshot is enabled;
no host devices or target board accessed.

Three actual compiling weakened guards fail in the VM: ignore
expected CID, ignore disk sequence, or accept failed canonical
MBR capture. Tests reach actual kernel/driver observations before
failure rather than merely failing compilation.

Remaining gate: the actual pinned DE10-Nano bootloader must
independently supply a trusted same-boot receipt identifying the
boot medium and exact authorized boot configuration. Neither
these CID observations nor a known CID constitute that proof.
