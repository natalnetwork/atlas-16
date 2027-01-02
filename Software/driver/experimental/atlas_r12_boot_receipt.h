#ifndef ATLAS_R12_BOOT_RECEIPT_H
#define ATLAS_R12_BOOT_RECEIPT_H
/* Controlled diagnostic receipt, not a credential or access grant.
 * The expected challenge is a per-image operator interlock, not a secret.
 * No implicit approval from a previous boot or a static DT marker. */
#define ATLAS_R12_TOKEN_LEN 16u
#define ATLAS_R12_RECEIPT_LEN 32u
enum atlas_r12_token_result {ATLAS_R12_REJECT=-1,ATLAS_R12_WAIT=0,ATLAS_R12_ACCEPT=1};
enum {
    ATLAS_R12_BOOT_PINNED_IMAGES=1u,
    ATLAS_R12_BOOT_FINAL_MMC=2u,
    ATLAS_R12_BOOT_CPU1_ISOLATED=4u,
    ATLAS_R12_BOOT_OPERATOR_TOKEN=8u,
    ATLAS_R12_BOOT_REQUIRED=15u
};
struct atlas_r12_token_state {
    unsigned started,used,failed,count,accepted;
    char expected[ATLAS_R12_TOKEN_LEN];
};
int atlas_r12_token_begin(struct atlas_r12_token_state *,const char *);
enum atlas_r12_token_result atlas_r12_token_byte(struct atlas_r12_token_state *,const char *,unsigned char);
void atlas_r12_token_expire(struct atlas_r12_token_state *);
int atlas_r12_boot_receipt_make(unsigned char *,struct atlas_r12_token_state *,const char *,unsigned,unsigned,unsigned);
int atlas_r12_boot_receipt_validate(const unsigned char *,const char *);
#endif
