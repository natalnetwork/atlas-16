#ifndef ATLAS_ISOLATED_BOOT_GATE_H
#define ATLAS_ISOLATED_BOOT_GATE_H
/* Private, fixed two-file diagnostic contract; no FPGA image or writes. */
struct atlas_boot_image {
    const char *path;
    unsigned long address,bytes;
    unsigned char sha256[32];
};
struct atlas_boot_ops {
    void *context;
    int (*observe_isolated)(void *);
    int (*size)(void *,const char *,unsigned long *);
    int (*read)(void *,const char *,unsigned long,unsigned long,unsigned long *);
    int (*digest)(void *,unsigned long,unsigned long,unsigned char *);
    int (*launch)(void *,unsigned long,unsigned long);
};
extern const struct atlas_boot_image atlas_isolated_images[2];
/* Returns only on refusal or when the attempted boot unexpectedly returns. */
int atlas_isolated_boot(const struct atlas_boot_ops *);
#endif
