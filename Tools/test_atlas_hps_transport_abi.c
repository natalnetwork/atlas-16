/* Compile, not run; compare exact command IDs and layouts on 32/64-bit. */
#include "atlas_hps_transport_uapi.h"
_Static_assert(sizeof(struct atlas_kio_word)==32,"word ABI");
_Static_assert(sizeof(struct atlas_kio_receipt)==104,"receipt ABI");
_Static_assert(sizeof(struct atlas_kio_receipt_request)==128,"request ABI");
_Static_assert(sizeof(struct atlas_kio_control)==16,"control ABI");
_Static_assert(__builtin_offsetof(struct atlas_kio_receipt_request,receipt)==8,"receipt offset");
_Static_assert(ATLAS_KIO_READ==0xc020a701ul,"read ioctl");
_Static_assert(ATLAS_KIO_WRITE==0x4020a702ul,"write ioctl");
_Static_assert(ATLAS_KIO_RECEIPT==0xc080a703ul,"receipt ioctl");
_Static_assert(ATLAS_KIO_REVOKE==0x4010a704ul,"revoke ioctl");
