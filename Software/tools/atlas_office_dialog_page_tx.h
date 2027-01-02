#ifndef ATLAS_OFFICE_DIALOG_PAGE_TX_H
#define ATLAS_OFFICE_DIALOG_PAGE_TX_H
#include <stdint.h>
#include <stddef.h>
/* ADP1 source-only relative window. All context fields and page SHA256
 * are supplied by independent trusted code/notice/catalog admission.
 * No physical mapping, local CPU RAM write, selection or file grant. */
typedef struct {
    uint64_t boot,generation;
    uint32_t serial,ticket;
    uint16_t owner,keyseq,first;
    uint8_t profile,mode,bank,save,rows,live,host_drained,cpu_drained,host_fresh,cpu_fresh,published;
    uint8_t page_sha256[32];
} atlas_office_page_context;
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
    int (*observe)(void *,const uint8_t rom_sha256[32],atlas_office_page_context *);
} atlas_office_page_tx_io;
typedef struct atlas_office_page_tx atlas_office_page_tx;
enum { ATLAS_PAGE_PUBLISHED=0,ATLAS_PAGE_ERROR=-1,ATLAS_PAGE_INVALID=-2,ATLAS_PAGE_BUSY=-3 };
atlas_office_page_tx *atlas_office_dialog_page_tx_create(const atlas_office_page_tx_io *,unsigned poll_limit);
/* Explicit cold native capture test profile; never a physical mapping. */
atlas_office_page_tx *atlas_office_dialog_page_tx_create_capture_fixture(const atlas_office_page_tx_io *,unsigned poll_limit);
/* Explicit source-only normal key/metadata dialog fixture pin. */
atlas_office_page_tx *atlas_office_dialog_page_tx_create_hot_fixture(const atlas_office_page_tx_io *,unsigned poll_limit);
atlas_office_page_tx *atlas_office_dialog_page_tx_create_aon1_fixture(const atlas_office_page_tx_io *,unsigned poll_limit);
/* Exact 208-byte immutable page. Success only means the CPU-domain
 * transport has a verified published page, not a verified native RAM
 * capture, visible dialog or storage capability. A known invalid local
 * page has no bus effect. An ambiguous transaction poisons this client. */
int atlas_office_dialog_page_tx_send(atlas_office_page_tx *,const void *,size_t);
void atlas_office_dialog_page_tx_destroy(atlas_office_page_tx *);
#endif
