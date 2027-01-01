#ifndef ATLAS_INTERNAL_JOURNAL_SCOPE_H
#define ATLAS_INTERNAL_JOURNAL_SCOPE_H
#include "atlas_vfat_retained_status.h"
/* Trusted privileged adapter for a previously provisioned internal ext4
 * volume. Expected identity is supplied by the independent provisioner,
 * never from guest, label, or inferred from this API. Opens only fixed
 * private directories; never mounts or writes a block device. */
typedef struct atlas_internal_journal_scope atlas_internal_journal_scope;
int atlas_internal_journal_scope_open(uint64_t,uint32_t,uint32_t,atlas_internal_journal_scope **);
int atlas_internal_journal_scope_check(atlas_internal_journal_scope *);
int atlas_internal_journal_scope_status(atlas_internal_journal_scope *,struct atlas_vfat_retained_status *);
void atlas_internal_journal_scope_close(atlas_internal_journal_scope *);
#endif
