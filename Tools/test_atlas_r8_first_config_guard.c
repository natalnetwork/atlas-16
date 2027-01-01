/* Host-only cold initial configuration policy; no actual load. */
#include "atlas_hps_manager_readback.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 struct atlas_manager_readback a={0x50,0x200,0xb01},b=a;
 assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_POWERUP_BITS);
 assert(atlas_manager_first_config_cold(&a,&b));
 for(unsigned bit=0;bit<32;bit++){
  struct atlas_manager_readback x=a;x.stat^=1u<<bit;assert(!atlas_manager_first_config_cold(&x,&x)&&!atlas_manager_first_config_cold(&a,&x));
  x=a;x.control^=1u<<bit;assert(!atlas_manager_first_config_cold(&x,&x)&&!atlas_manager_first_config_cold(&a,&x));
  x=a;x.monitor^=1u<<bit;assert(!atlas_manager_first_config_cold(&x,&x)&&!atlas_manager_first_config_cold(&a,&x));
 }
 assert(!atlas_manager_first_config_cold(0,&a)&&!atlas_manager_first_config_cold(&a,0));
 a.stat=b.stat=0x54;a.control=b.control=0x2c0;a.monitor=b.monitor=0xb03;
 assert(atlas_manager_first_config_operating(&a,&b));a.monitor=b.monitor=0xb07;assert(atlas_manager_first_config_operating(&a,&b));
 a.monitor=b.monitor=0xb01;assert(!atlas_manager_first_config_operating(&a,&b));a.monitor=b.monitor=0xb0b;assert(!atlas_manager_first_config_operating(&a,&b));a.monitor=b.monitor=0xb03;a.control=b.control=0x3c0;assert(!atlas_manager_first_config_operating(&a,&b));a.control=b.control=0x2c1;assert(!atlas_manager_first_config_operating(&a,&b));a.control=b.control=0x2c0;b.stat=0x50;assert(!atlas_manager_first_config_operating(&a,&b));
 printf("PASS exact cold tuple; 194 cold and five operating refusals; two done observations\n");}
