/* Host-only classifier tests: raw observations do not grant access. */
#include "atlas_hps_manager_readback.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 struct atlas_manager_readback a={.stat=(8u<<3)|1,.control=0,.monitor=0x800},b=a;
 assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_COLD_RESET);
 a.stat=b.stat=(8u<<3)|2;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_WAIT_CONFIG);
 a.stat=b.stat=(8u<<3)|4;a.monitor=b.monitor=0x807;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_OPERATING_BITS);
 a.monitor=b.monitor=0;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_NO_POWER);
 for(unsigned m=0;m<32;m++) {a.stat=b.stat=(m<<3)|1;a.monitor=b.monitor=0x800;a.control=b.control=0;int valid=m<16&&(m%4)!=3;assert(atlas_manager_classify(&a,&b)==(valid?ATLAS_MGR_COLD_RESET:ATLAS_MGR_UNKNOWN));}
 a.stat=b.stat=(8u<<3)|1;a.monitor=b.monitor=0x800;b.stat ^=1;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_UNKNOWN);b=a;b.control=0x100;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_UNKNOWN);a=b;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_UNKNOWN);a.control=b.control=0;a.monitor=b.monitor=0x808;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_UNKNOWN);a.monitor=b.monitor=0x802;assert(atlas_manager_classify(&a,&b)==ATLAS_MGR_UNKNOWN);printf("PASS 41 manager readback classifications; zero authorization effects\n");}
