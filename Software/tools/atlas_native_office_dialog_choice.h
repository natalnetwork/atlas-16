#ifndef ATLAS_NATIVE_OFFICE_DIALOG_CHOICE_H
#define ATLAS_NATIVE_OFFICE_DIALOG_CHOICE_H
#include "atlas_native_office_selection.h"
/* Source-only one-shot binding between a guarded issued page and an
 * independently observed native decision. No guest-supplied filename,
 * overwrite confirmation, grant, native job or physical mapping. */
typedef struct {
    uint32_t serial,ticket;
    uint16_t owner,index;
    uint8_t profile,mode,bank,save,canceled;
} atlas_office_dialog_result;
typedef struct {
    void *context;
    /* 1 coherent exact result, 0 none, -1 ambiguous. A trusted adapter
     * must independently qualify current ROM/page/notice and scope;
     * this API is not a guest-callable command. */
    int (*observe)(void *,uint32_t serial,uint32_t ticket,atlas_office_dialog_result *);
} atlas_office_dialog_choice_source;
typedef struct atlas_office_dialog_choice atlas_office_dialog_choice;
atlas_office_dialog_choice *atlas_office_dialog_choice_create(atlas_office_selection *,const atlas_office_dialog_choice_source *);
/* Externally trusted monotonic nonzero ticket, one page per notice in
 * this first keyboard-modal profile. No physical transfer is implied. */
uint16_t atlas_office_dialog_choice_issue(atlas_office_dialog_choice *,uint32_t serial,uint32_t ticket,uint16_t first,void *,size_t);
/* Exact row proposal from two independent equal observations. OPEN
 * may return a read-only plan; SAVE existing row does not authorize
 * overwrite, and is explicitly refused until a separate confirmation.
 * Cancel reports FWR_ABORTED, no plan. No automatic operation follows. */
uint16_t atlas_office_dialog_choice_resolve(atlas_office_dialog_choice *,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *);
/* Private source-only confirmation adapter for existing SAVE rows.
 * A separate trusted observer must independently prove that the exact
 * filename was actually shown and a later explicit user confirmation
 * (or rejection) retired. This structure is NOT a guest authorization,
 * a native UI implementation, a file grant, or a write request. */
typedef struct {
    atlas_office_dialog_result selection;
    uint32_t nonce;
    uint16_t key_sequence;
    uint8_t approved;
    char name[17];
} atlas_office_save_confirmation;
typedef struct {
    void *context;
    /* 1 coherent completed decision; 0 not observed; other ambiguous. */
    int (*observe)(void *,uint32_t serial,uint32_t ticket,atlas_office_save_confirmation *);
} atlas_office_save_confirmation_source;
atlas_office_dialog_choice *atlas_office_dialog_choice_create_with_confirmation(atlas_office_selection *,
    const atlas_office_dialog_choice_source *,const atlas_office_save_confirmation_source *);
/* Existing SAVE only. A positive one-shot plan requires exact independent
 * row and confirmation, newer nonzero nonce and key sequence, unchanged
 * catalog/receipt/notice, and explicit approval. A normal row Enter
 * still refuses overwrite; no filename is accepted from the caller. */
uint16_t atlas_office_dialog_choice_resolve_overwrite(atlas_office_dialog_choice *,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *);
/* Private source fixture NEW target sentinel, disjoint from valid catalog
 * rows and cancel (511). Only the dedicated SAVE API recognizes it.
 * Name comes from two exact independent named confirmation observations,
 * never a caller parameter; existing filename is refused, never replaced.
 * A future native new-name input/confirmation UI must prove the event. */
enum { ATLAS_OFFICE_SAVE_NEW_TARGET=510 };
uint16_t atlas_office_dialog_choice_resolve_new_save(atlas_office_dialog_choice *,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *);
void atlas_office_dialog_choice_destroy(atlas_office_dialog_choice *);
#endif
