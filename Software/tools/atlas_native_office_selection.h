#ifndef ATLAS_NATIVE_OFFICE_SELECTION_H
#define ATLAS_NATIVE_OFFICE_SELECTION_H
#include "atlas_native_office_intent_client.h"
#include "atlas_file_store.h"
/* Offline trusted file-choice broker. A notice is not a storage grant.
 * Own one broker per boot and coordinated ROM reset generation. Caller
 * owns the guarded store and independently qualified notice callback. */
typedef struct atlas_office_selection atlas_office_selection;
typedef struct {
    void *context;
    int (*observe)(void *,uint32_t expected_serial,atlas_office_intent_notice *);
} atlas_office_selection_source;
typedef struct {
    atlas_office_intent_notice notice;
    atlas_fwr_receipt receipt;
    uint16_t count;
    char names[ATLAS_FWR_MAX_FILES][17];
} atlas_office_selection_view;
typedef struct {
    atlas_office_intent_notice notice;
    atlas_fwr_receipt receipt;
    char name[17];
    uint8_t replace;
} atlas_office_selection_plan;
atlas_office_selection *atlas_office_selection_create(atlas_store *,const atlas_office_selection_source *,uint64_t boot,uint64_t reset_generation);
/* Exact notice discovery + guarded filtered catalog; no document payload exposed.
 * A new view spends the notice serial, even if canceled or stale. */
uint16_t atlas_office_selection_begin(atlas_office_selection *,const atlas_fwr_receipt *,atlas_office_selection_view *);
/* Four-row, 104-word canonical little-endian private catalog page.
 * Each page is independently receipt/notice checked; no document bytes,
 * arbitrary addresses, permission or job creation. Exact output length. */
enum { ATLAS_OFFICE_DIALOG_ROWS=4,ATLAS_OFFICE_DIALOG_WORDS=104,ATLAS_OFFICE_DIALOG_BYTES=208 };
uint16_t atlas_office_selection_page(atlas_office_selection *,uint32_t serial,uint16_t first,void *out,size_t size);
/* Trusted user-choice entry, NOT guest-callable. Existing SAVE requires
 * explicit replace=1; OPEN and new SAVE require replace=0. Output is
 * a one-shot plan only; no grant, file read/write or native job launch.
 * Receipt and exact notice are revalidated before returning it. */
uint16_t atlas_office_selection_choose(atlas_office_selection *,uint32_t serial,const char *name,int replace,atlas_office_selection_plan *);
uint16_t atlas_office_selection_cancel(atlas_office_selection *,uint32_t serial);
void atlas_office_selection_destroy(atlas_office_selection *);
#endif
