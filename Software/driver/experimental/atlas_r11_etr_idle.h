#ifndef ATLAS_R11_ETR_IDLE_H
#define ATLAS_R11_ETR_IDLE_H
#include <linux/types.h>
/* Pure paired register evidence. No mapping, writes, or bridge authority. */
struct atlas_r11_etr_sample {
    __u32 clock_enable,misc_reset,mpu_reset;
    __u32 component[4],devid,integration,control,status;
};
int atlas_r11_etr_idle(const struct atlas_r11_etr_sample *,const struct atlas_r11_etr_sample *);
#endif
