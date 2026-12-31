#ifndef ATLAS_HPS_TRANSPORT_UAPI_H
#define ATLAS_HPS_TRANSPORT_UAPI_H
/* Fixed-width Linux user/kernel ABI candidate. No physical addresses,
 * pointers, reset/control of the FPGA manager, or arbitrary offsets. */
#include <linux/ioctl.h>
#include <linux/types.h>
#define ATLAS_KIO_ABI 1u
#define ATLAS_KIO_MAGIC 0xa7
#define ATLAS_KIO_REQUIRE_FRESH 1u
enum atlas_kio_port {
    ATLAS_KIO_ATB2=1, ATLAS_KIO_AFSM=2, ATLAS_KIO_AFSB=3,
    ATLAS_KIO_AFGE=4, ATLAS_KIO_ADW1=5
};
struct atlas_kio_word {
    __u32 abi,port,word,value;
    __u32 reserved[4];
};
struct atlas_kio_receipt {
    __aligned_u64 event;
    __u8 kernel_boot[16],bitstream[32],qsys_map[32],exclusive_session[16];
};
struct atlas_kio_receipt_request {
    __u32 abi,flags;
    struct atlas_kio_receipt receipt;
    __u32 reserved[4];
};
struct atlas_kio_control {__u32 abi,reserved[3];};
#define ATLAS_KIO_READ    _IOWR(ATLAS_KIO_MAGIC,1,struct atlas_kio_word)
#define ATLAS_KIO_WRITE   _IOW(ATLAS_KIO_MAGIC,2,struct atlas_kio_word)
#define ATLAS_KIO_RECEIPT _IOWR(ATLAS_KIO_MAGIC,3,struct atlas_kio_receipt_request)
#define ATLAS_KIO_REVOKE  _IOW(ATLAS_KIO_MAGIC,4,struct atlas_kio_control)
#endif
