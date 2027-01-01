/* GPL-2.0-only — isolation diagnostic with exact image pins. */
#include "atlas_isolated_boot_gate.h"
const struct atlas_boot_image atlas_isolated_images[2]={
    {"ATLAS16/ISOLINUX.BIN",0x02000000UL,7177968UL,{0x9d,0x00,0x67,0x26,0x63,0xc4,0xb8,0x3c,0xae,0xbd,0xb6,0x7d,0x6f,0xe1,0x55,0x25,0x8c,0xb6,0xba,0xc5,0x78,0xfc,0x19,0xbe,0x22,0xf6,0xc9,0x3e,0x8e,0x83,0x07,0xc2}},
    {"ATLAS16/ISOLINUX.DTB",0x03f00000UL,20766UL,{0x42,0xd8,0x1b,0x1c,0xd7,0x44,0x82,0xd2,0xc9,0xa7,0xf4,0x4e,0x30,0x09,0x34,0x6e,0xa3,0x34,0x8c,0x00,0xc3,0x0b,0x80,0x06,0xd3,0xc9,0x97,0xb2,0x71,0xc7,0x82,0x09}},
};
int atlas_isolated_boot(const struct atlas_boot_ops *o)
{
    unsigned i,j;
    if(!o||!o->context||!o->observe_isolated||!o->size||!o->read||!o->digest||!o->launch)return -1;
    if(o->observe_isolated(o->context))return -2;
    for(i=0;i<2;++i){
        const struct atlas_boot_image *p=&atlas_isolated_images[i];
        unsigned long length=0,actual=0;
        unsigned char hash[32]={0};
        if(o->size(o->context,p->path,&length)||length!=p->bytes)return -(3+3*(int)i);
        if(o->read(o->context,p->path,p->address,p->bytes,&actual)||actual!=p->bytes)return -(4+3*(int)i);
        if(o->digest(o->context,p->address,p->bytes,hash))return -(5+3*(int)i);
        for(j=0;j<32;++j)if(hash[j]!=p->sha256[j])return -(5+3*(int)i);
    }
    if(o->observe_isolated(o->context))return -9;
    o->launch(o->context,atlas_isolated_images[0].address,atlas_isolated_images[1].address);
    return -10;
}
