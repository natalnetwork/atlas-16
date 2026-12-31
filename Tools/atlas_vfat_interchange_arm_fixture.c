/* Compile for x86 and ARM Cortex-A9. The external directory is a disposable
 * regular POSIX fixture guarded by the independent private witness, not a
 * vfat mount or physical USB medium. No privileged operations. */
#include "atlas_vfat_interchange.h"
#include "atlas_vfat_release.h"
#include "atlas_file_mount_witness.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int nibble(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
int main(int argc,char **argv){
    assert(argc==4&&strlen(argv[3])==64);
    uint8_t expected[32];
    for(unsigned i=0;i<32;i++){
        int a=nibble(argv[3][2*i]),b=nibble(argv[3][2*i+1]);assert(a>=0&&b>=0);
        expected[i]=(uint8_t)(a*16+b);
    }
    const char evidence[]="42 19 8:17 / /media/ATLAS rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n";
    assert(atlas_vfat_mountinfo_check(evidence,sizeof evidence-1,"/media/ATLAS",42,8,17)==AVM_OK);
    assert(atlas_vfat_mountinfo_check(evidence,sizeof evidence-1,"/media/ATLAS",43,8,17)==AVM_CHANGED);
    const char mounted[]="19 12 0:34 / / rw - overlay overlay rw\n42 19 8:17 / /media/ATLAS rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n";
    const char absent[]="19 12 0:34 / / rw - overlay overlay rw\n";
    const char alias[]="19 12 0:34 / / rw - overlay overlay rw\n43 19 8:17 / /mnt/ALIAS rw - vfat /dev/sdb1 rw\n";
    assert(atlas_vfat_release_mountinfo_check(mounted,sizeof mounted-1,"/media/ATLAS",42,8,17)==AVR_PRESENT);
    assert(atlas_vfat_release_mountinfo_check(absent,sizeof absent-1,"/media/ATLAS",42,8,17)==AVR_ABSENT_SCOPE_ONLY);
    assert(atlas_vfat_release_mountinfo_check(alias,sizeof alias-1,"/media/ATLAS",42,8,17)==AVR_DEVICE_ALIAS);
    assert(atlas_vfat_release_observe(NULL)==AVR_NOT_PREPARED);
    atlas_vfat_mount *vf=NULL;
    assert(atlas_vfat_mount_open(argv[2],42,8,17,&vf)==AVM_WRONG_FS&&!vf);
    atlas_mount_witness *internal=NULL,*external=NULL;
    assert(atlas_mount_witness_open(argv[1],&internal)==AMW_OK);
    assert(atlas_mount_witness_open(argv[2],&external)==AMW_OK);
    int src=atlas_mount_witness_dup_fd(internal),dst=atlas_mount_witness_dup_fd(external);
    assert(src>=0&&dst>=0);
    atlas_store *s=NULL;
    assert(atlas_store_open_guarded(src,3,NULL,0,NULL,0,NULL,NULL,atlas_mount_witness_guard,internal,&s)==FWR_OK);
    close(src);
    atlas_vfat_exchange *v=NULL;
    assert(atlas_vfat_exchange_open_guarded(dst,atlas_mount_witness_guard,external,&v).code==AVX_OK);close(dst);
    atlas_durable_backend backend;
    assert(atlas_store_backend(s,&backend)==0);
    atlas_fwr_result original;
    assert(backend.inspect(backend.context,&original)==0&&original.code==FWR_OK&&original.outcome==FWR_NONE);
    struct atlas_interchange_export out;
    assert(atlas_vfat_interchange_export(s,&original.receipt,"BIG.BIN",v,"PCBIG.BIN",&out)==AVI_COMPLETE);
    assert(out.length==AVX_MAX_FILE&&out.destination.code==AVX_OK&&out.source.code==FWR_OK);
    for(unsigned i=0;i<32;i++)printf("%02x",out.digest[i]);
    putchar('\n');
    assert(atlas_vfat_interchange_export(s,&original.receipt,"BIG.BIN",v,"PCBIG.BIN",&out)==AVI_DEST_FAILED&&out.destination.code==AVX_EXISTS);
    atlas_fwr_receipt forged=original.receipt;forged.digest[0]^=1;
    assert(atlas_vfat_interchange_export(s,&forged,"BIG.BIN",v,"DENIED",&out)==AVI_SOURCE_FAILED&&out.source.code==FWR_STALE_GENERATION);
    uint8_t *bytes=malloc(AVX_MAX_FILE),digest[32];assert(bytes);
    size_t n=0;
    assert(atlas_vfat_interchange_prepare_import(v,"PC.BAS",expected,bytes,AVX_MAX_FILE,&n,digest).code==AVX_OK);
    assert(n==515&&!memcmp(expected,digest,32));
    assert(fwrite(bytes,1,n,stdout)==n);
    expected[0]^=1;
    memset(bytes,0x55,n);
    assert(atlas_vfat_interchange_prepare_import(v,"PC.BAS",expected,bytes,AVX_MAX_FILE,&n,digest).code==AVX_VERIFY&&!n);
    for(unsigned i=0;i<515;i++)assert(bytes[i]==0x55);
    assert(atlas_vfat_exchange_prepare_eject(v).code==AVX_OK);
    assert(atlas_vfat_interchange_prepare_import(v,"PC.BAS",NULL,bytes,AVX_MAX_FILE,&n,digest).code==AVX_LOST&&!n);
    free(bytes);atlas_vfat_exchange_close(v);atlas_store_close(s);
    atlas_mount_witness_close(external);atlas_mount_witness_close(internal);return 0;
}
