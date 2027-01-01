# DOS2aj3e — admitted internal journal status (host-only)

The protected FAT32 transaction flow must not infer the result of an
interrupted external write from a retained intent, an absent intent, or
an API return from a stale mount. The existing immutable intent reader
is now connected to the existing independently admitted Linux directory
witness by `atlas_vfat_retained_status_observe`.

The trusted internal-journal broker must supply an already-admitted
`atlas_mount_witness` and its matching journal directory descriptor;
neither comes from a guest command, external medium, or arbitrary path.
The adapter performs no mount, device access, recovery, write or deletion.
The existing guard checks the descriptor, pathname, mount namespace,
device, inode and mount ID on entry and every protected observation;
identity loss is sticky. The underlying reader uses a shared nonblocking
lock and read-only no-atime opens. An additional guard checks the identity
again after a successful read.

The host result has four unsigned 32-bit fields (version 1, code,
profile, flags). Code is the existing AVI_INTENT result; profile is
REPLACE or CREATE only if a verified retained record was readable.
The flags always indicate OUTCOME_UNKNOWN and DO_NOT_RETRY; only
a readable retained record sets RETAINED_PRESENT. Even NOT_FOUND is
not proof that no external write happened. The result contains no
filename, external path, receipt, transaction ID, digest or data.
The existing plain-language diagnostic catalog is the source for
a future native presentation. This is a C host structure, not a
new guest syscall or a wire-format grant, and carries no recovery
authority.

Actual unprivileged Linux tests use separate temporary private
directories with real mount witnesses and immutable intent records.
They check absent, replace/create, busy lock, null/invalid input,
wrong directory, sticky revoke, corrupt record, replacement/rename,
and no modification of the contents. Existing mount, new-intent,
and diagnostic regressions remain intact. No real FAT32 medium,
ARM system integration, target provisioning, native presentation,
or physical recovery/RC1 admission is claimed.
