/*
 * Read-only HPS mailbox probe for the dedicated Atlas-16 diagnostic profile.
 * The only MMIO aperture is the generated 0xFF209000/128-byte mailbox.
 * The default build is strictly read-only; a separately compiled
 * controlled-test profile is available only after live ownership review.
 * Neither build maps DDR memory itself.
 * This is intentionally NOT proof that the reserved data window is safe
 * for writes. Boot evidence and owner review precede even this probe.
 */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <unistd.h>
#include <stdbool.h>
#include <stdlib.h>
#include <signal.h>
#include <time.h>
#include <dirent.h>
#include <poll.h>
#include <sys/file.h>
#include <sys/sysmacros.h>
#include "atlas_ddr_diag_host.h"

/* A separately reviewed image may use a distinct CLI label and its own
 * compile-time bitstream identity. The default R1 spelling is preserved. */
#ifndef ATLAS_RUN_OPTION
#define ATLAS_RUN_OPTION "--run-confirmed-r1"
#endif

#if defined(__arm__) && !defined(__aarch64__)
#include "atlas_hps_live_gate.h"
static int read_word(void *ctx,unsigned a,uint32_t *value){
    /* All addresses word-indexed; no generic read operator. */
    if(a!=0&&a!=1&&a!=11&&a!=30&&a!=31)return -1;
    volatile const uint32_t *p=ctx;
    __asm__ volatile("dmb sy" ::: "memory");
    *value=p[a];
    __asm__ volatile("dmb sy" ::: "memory");
    return 0;
}
#ifdef ATLAS_ENABLE_DIAG_WRITE
#ifndef ATLAS_EXPECTED_RBF_SHA256
#define ATLAS_EXPECTED_RBF_SHA256 ""
#endif
static int read_scan_word(void *ctx,unsigned a,uint32_t *value){
    if(a>11&&a!=30&&a!=31)return -1;
    volatile const uint32_t *p=ctx;
    __asm__ volatile("dmb sy" ::: "memory");
    *value=p[a];
    __asm__ volatile("dmb sy" ::: "memory");return 0;
}
static int write_scan_word(void *ctx,unsigned a,uint32_t value){
    /* Exact dedicated window and commands: no arbitrary write primitive. */
    if(!((a==3&&value==UINT32_C(0x30000000))||
         (a==0&&(value==UINT32_C(0xa716dd11)||value==UINT32_C(0xa716dd13)||value==UINT32_C(0xa716dd12)))))return -1;
    volatile uint32_t *p=ctx;
    __asm__ volatile("dmb sy" ::: "memory");p[a]=value;__asm__ volatile("dsb sy" ::: "memory");return 0;
}
static volatile sig_atomic_t stopped=0;
static void handle_stop(int sig){(void)sig;stopped=1;}
static bool progress(void *context,const atlas_ddr_diag_stats *st){
    (void)context;
    printf("written=%u verified=%u errors=%u position=0x%08x phase=%u\n",st->written,st->verified,st->errors,st->position,st->phases&3u);
    fflush(stdout);
    struct timespec delay={1,0};if(!stopped)nanosleep(&delay,NULL);return !stopped;
}
static int controlled_run(const char *boot_id,const char *rbf_sha){
    /* Central review must supply the actual live boot identifier and actual
     * known RBF hash; local proof is rechecked, not inferred from user flags. */
    if(geteuid()!=0||strcmp(rbf_sha,ATLAS_EXPECTED_RBF_SHA256)||!boot_profile()||!boot_id_matches(boot_id)||!expected_rbf_matches(rbf_sha)||!other_ddr_users_absent()){
        fputs("FAIL: dedicated boot/window/bitstream or owner checks failed; no MMIO opened.\n",stderr);return 3;
    }
    int lock=open("/tmp/atlas16-ddr-scan.lock",O_CREAT|O_RDWR|O_CLOEXEC|O_NOFOLLOW,0600);
    if(lock<0||flock(lock,LOCK_EX|LOCK_NB)){if(lock>=0)close(lock);fputs("FAIL: another diagnostic owner or lock failure.\n",stderr);return 3;}
    int fd=open("/dev/mem",O_RDONLY|O_SYNC|O_CLOEXEC|O_NOFOLLOW);
    struct stat s;
    if(fd<0||fstat(fd,&s)||!S_ISCHR(s.st_mode)||major(s.st_rdev)!=1||minor(s.st_rdev)!=1){
        if(fd>=0){close(fd);}close(lock);fputs("FAIL: read-only mailbox device unavailable.\n",stderr);return 4;
    }
    void *p=mmap(NULL,MAP_SIZE,PROT_READ,MAP_SHARED,fd,MAILBOX_PHYS);close(fd);
    if(p==MAP_FAILED){close(lock);perror("read-only mailbox mmap");return 4;}
    atlas_sector_bus bus={p,read_word,NULL};atlas_ddr_probe_result probe;
    atlas_ddr_diag_result rc=atlas_ddr_diag_probe(bus,&probe);munmap(p,MAP_SIZE);
    if(rc!=ATLAS_DDR_OK){close(lock);fputs("FAIL: guard not closed; no writable MMIO opened.\n",stderr);return 5;}
    if(!boot_profile()||!boot_id_matches(boot_id)||!expected_rbf_matches(rbf_sha)||!other_ddr_users_absent()){
        close(lock);fputs("FAIL: boot or owner changed during probe.\n",stderr);return 3;
    }
    fd=open("/dev/mem",O_RDWR|O_SYNC|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0||fstat(fd,&s)||!S_ISCHR(s.st_mode)||major(s.st_rdev)!=1||minor(s.st_rdev)!=1){
        if(fd>=0){close(fd);}close(lock);fputs("FAIL: writable mailbox device unavailable.\n",stderr);return 4;
    }
    p=mmap(NULL,MAP_SIZE,PROT_READ|PROT_WRITE,MAP_SHARED,fd,MAILBOX_PHYS);close(fd);
    if(p==MAP_FAILED){close(lock);perror("diagnostic mailbox mmap");return 4;}
    struct sigaction action={0};action.sa_handler=handle_stop;sigemptyset(&action.sa_mask);
    sigaction(SIGINT,&action,NULL);sigaction(SIGTERM,&action,NULL);sigaction(SIGHUP,&action,NULL);
    bus=(atlas_sector_bus){p,read_scan_word,write_scan_word};
    atlas_ddr_window_proof proof={.byte_base=UINT32_C(0x30000000),.size_bytes=UINT32_C(0x08000000),.kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};
    atlas_ddr_diag_session session=ATLAS_DDR_DIAG_SESSION_INIT;atlas_ddr_diag_stats stats={0};
    rc=stopped?ATLAS_DDR_CANCELLED:atlas_ddr_diag_execute(&session,bus,proof,10000,1800,progress,NULL,&stats);
    printf("terminal_result=%d written=%u verified=%u errors=%u first_addr=0x%08x first_expected=0x%04x first_actual=0x%04x last_addr=0x%08x last_expected=0x%04x last_actual=0x%04x\n",
        rc,stats.written,stats.verified,stats.errors,stats.first_addr,stats.first_data>>16,stats.first_data&0xffff,stats.last_addr,stats.last_data>>16,stats.last_data&0xffff);fflush(stdout);
    if(session.reservation_required&&(rc==ATLAS_DDR_PASS||rc==ATLAS_DDR_TEST_ERRORS)&&!stopped){
        puts("Result held on HDMI for inspection. Press Enter to revoke (60-second maximum).");fflush(stdout);
        struct pollfd term={.fd=STDIN_FILENO,.events=POLLIN};(void)poll(&term,1,60000);
    }
    atlas_ddr_diag_result rev=ATLAS_DDR_OK;
    if(session.reservation_required)rev=atlas_ddr_diag_revoke(&session,100000);
    munmap(p,MAP_SIZE);close(lock);
    if(rev!=ATLAS_DDR_OK||session.reservation_required){fputs("FAIL: revoke uncertain; KEEP memory exclusively reserved and do not reload the FPGA.\n",stderr);return 6;}
    printf("revoke_result=%d reservation_retained_by_boot_profile=yes\n",rev);
    if(rc==ATLAS_DDR_PASS){puts("PASS: full 128 MiB / four patterns checked and diagnostic drained.");return 0;}
    return 5;
}
#endif
#endif
int main(int argc,char **argv){
#ifdef ATLAS_ENABLE_DIAG_WRITE
    bool run_mode=argc==5&&!strcmp(argv[1],ATLAS_RUN_OPTION)&&!strcmp(argv[4],"--erase-verified-atlas-window");
#else
    bool run_mode=false;
#endif
    if(!run_mode&&(argc!=2||strcmp(argv[1],"--inspect-diagnostic-mailbox"))){
        fprintf(stderr,"usage: %s --inspect-diagnostic-mailbox\n",argv[0]);
#ifdef ATLAS_ENABLE_DIAG_WRITE
        fprintf(stderr,"or: %s %s BOOT-ID EXPECTED-RBF-SHA256 --erase-verified-atlas-window\n",argv[0],ATLAS_RUN_OPTION);
#endif
        return 2;
    }
#if defined(__arm__) && !defined(__aarch64__)
#ifdef ATLAS_ENABLE_DIAG_WRITE
    if(run_mode)return controlled_run(argv[2],argv[3]);
#endif
    if(geteuid()!=0||!boot_profile()){
        fputs("FAIL: dedicated Atlas boot/kernel/resource/bridge markers not established; no MMIO opened.\n",stderr);return 3;
    }
    int fd=open("/dev/mem",O_RDONLY|O_SYNC|O_CLOEXEC|O_NOFOLLOW);
    struct stat s;
    if(fd<0||fstat(fd,&s)||!S_ISCHR(s.st_mode)){
        fputs("FAIL: read-only /dev/mem unavailable.\n",stderr);if(fd>=0)close(fd);return 4;
    }
    void *p=mmap(NULL,MAP_SIZE,PROT_READ,MAP_SHARED,fd,MAILBOX_PHYS);close(fd);
    if(p==MAP_FAILED){perror("read-only diagnostic mailbox mmap");return 4;}
    atlas_sector_bus bus={p,read_word,NULL};atlas_ddr_probe_result result;
    atlas_ddr_diag_result rc=atlas_ddr_diag_probe(bus,&result);
    munmap(p,MAP_SIZE);
    printf("probe_result=%d status=0x%08x line_base=0x%08x\n",rc,result.status,result.line_base);
    if(rc!=ATLAS_DDR_OK){fputs("FAIL: not a stable disabled diagnostic mailbox; no MMIO writes.\n",stderr);return 5;}
    puts("PASS: verified diagnostic identity, stable disabled guard, drained and quiescent; no MMIO writes. NOT authorization to access DDR data.");
    return 0;
#else
    fputs("FAIL: this read-only probe runs only on the Cyclone V ARM HPS; no MMIO opened.\n",stderr);return 3;
#endif
}
