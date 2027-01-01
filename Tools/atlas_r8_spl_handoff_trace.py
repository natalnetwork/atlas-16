#!/usr/bin/env python3
"""R3 handoff-only trace, using the existing UART0 register convention.
Instrument a reconstructed, verified R2 source tree only. No changes to
clock/reset/DDR/bridge policy, no watchdog alteration; all polls bounded.
"""
import argparse,json,hashlib,re
from pathlib import Path
from prepare_atlas_isolated_uboot import replace_once
from review_atlas_uboot_source import require
SPL_C='common/spl/spl.c';CRT='arch/arm/lib/crt0.S';SOC='arch/arm/mach-socfpga/spl.c'
# UART 0 is already initialized in the observed R2 console path.
RAW='''/* Atlas16 R3 diagnostic UART only: independent of gd and driver model. */
#include <asm/io.h>
static void atlas_spl_raw_mark(const char *p)
{
    unsigned int n;
    while (*p) {
        for (n = 0; n < 100000u; ++n)
            if (readb((void *)(CONFIG_SYS_NS16550_COM1 + 5 * 4)) & 0x20)
                break;
        if (n == 100000u)
            return;
        writeb((unsigned char)*p++, (void *)CONFIG_SYS_NS16550_COM1);
    }
    for (n = 0; n < 100000u; ++n)
        if (readb((void *)(CONFIG_SYS_NS16550_COM1 + 5 * 4)) & 0x40)
            break;
}
void atlas_spl_trace_stack_live(void)
{
    atlas_spl_raw_mark("Atlas16 SPL HANDOFF 18 STACK LIVE\\r\\n");
}
void atlas_spl_trace_bss_clear(void)
{
    atlas_spl_raw_mark("Atlas16 SPL HANDOFF 19 BSS CLEARED\\r\\n");
}
'''
def mark(label):return '\tatlas_spl_raw_mark("Atlas16 SPL HANDOFF '+label+'\\r\\n");\n'
PATCHES={
 SPL_C:[
  ('DECLARE_GLOBAL_DATA_PTR;\n','DECLARE_GLOBAL_DATA_PTR;\n\n'+RAW),
  ('\tulong ptr = CONFIG_SPL_STACK_R_ADDR;\n','\tulong ptr = CONFIG_SPL_STACK_R_ADDR;\n'+mark('13 RELOCATE ENTER')),
  ('\tmemcpy(new_gd, (void *)gd, sizeof(gd_t));\n',mark('14 GD COPY BEGIN')+'\tmemcpy(new_gd, (void *)gd, sizeof(gd_t));\n'+mark('15 GD COPY RETURN')),
  ('\tdm_fixup_for_gd_move(new_gd);\n',mark('16 DM FIXUP BEGIN')+'\tdm_fixup_for_gd_move(new_gd);\n'+mark('17 DM FIXUP RETURN')),
  ('\tdebug(">>spl:board_init_r()\\n");',mark('20 BOARD_INIT_R ENTER')+'\tdebug(">>spl:board_init_r()\\n");'),
  ('\tif (!(gd->flags & GD_FLG_SPL_INIT)) {',mark('21 SPL_INIT BEGIN')+'\tif (!(gd->flags & GD_FLG_SPL_INIT)) {'),
  ('#ifndef CONFIG_PPC\n\t/*\n\t * timer_init()',mark('22 SPL_INIT RETURN')+'#ifndef CONFIG_PPC\n\t/*\n\t * timer_init()'),
  ('\tboard_boot_order(spl_boot_list);\n',mark('23 BOOT ORDER BEGIN')+'\tboard_boot_order(spl_boot_list);\n'+mark('24 BOOT ORDER RETURN'))],
 CRT:[('\tmovne\tr9, r0\n# endif','\tmovne\tr9, r0\n\tbl\tatlas_spl_trace_stack_live\n# endif'),
      ('\t/* call board_init_r(gd_t *id, ulong dest_addr) */','#ifdef CONFIG_SPL_BUILD\n\tbl\tatlas_spl_trace_bss_clear\n#endif\n\t/* call board_init_r(gd_t *id, ulong dest_addr) */')],
 SOC:[('\tsdram_size = sdram_calculate_size();\n','\tsdram_size = sdram_calculate_size();\n\tprintf("Atlas16 SPL SDRAM size bytes=%lu\\n", sdram_size);\n')]}
def sha(b):return hashlib.sha256(b).hexdigest()
def instrument(source):
    source=source.resolve(strict=True);mf=source/'atlas-pinned-boot-source.json';m=json.loads(mf.read_text())
    require(m['status']=='pinned_r8_spl_trace_diagnostic_only','R2 source required');require(all(sha((source/p).read_bytes())==h for p,h in m['source_sha256'].items()),'source drift')
    for p,rows in PATCHES.items():
        f=source/p;t=f.read_text();n=t
        for old,new in rows:n=replace_once(n,old,new)
        reverse=n
        for old,new in reversed(rows):reverse=replace_once(reverse,new,old)
        require(reverse==t,'non-marker change');f.write_text(n)
    m['status']='pinned_r8_spl_handoff_trace_diagnostic_only';m['source_sha256'].update({p:sha((source/p).read_bytes()) for p in PATCHES});mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    return m
HANDOFF_LABELS={13:'RELOCATE ENTER',14:'GD COPY BEGIN',15:'GD COPY RETURN',16:'DM FIXUP BEGIN',17:'DM FIXUP RETURN',18:'STACK LIVE',19:'BSS CLEARED',20:'BOARD_INIT_R ENTER',21:'SPL_INIT BEGIN',22:'SPL_INIT RETURN',23:'BOOT ORDER BEGIN',24:'BOOT ORDER RETURN'}
def analyze(raw):
    require(isinstance(raw,str) and 0<len(raw)<=2_000_000,'bounded trace required')
    attempts=[];bad=[];size=[]
    for line in raw.splitlines():
        line=line.strip()
        if line.startswith('U-Boot SPL '):attempts.append([])
        elif line.startswith('Atlas16 SPL SDRAM size bytes='):
            m=re.fullmatch(r'Atlas16 SPL SDRAM size bytes=(\d+)',line)
            if not m or not attempts:bad.append(line)
            else:size.append(int(m.group(1)))
        elif line.startswith('Atlas16 SPL HANDOFF '):
            m=re.fullmatch(r'Atlas16 SPL HANDOFF (\d{2}) (.+)',line)
            if not m or not attempts or HANDOFF_LABELS.get(int(m.group(1)))!=m.group(2) or int(m.group(1))!=13+len(attempts[-1]):bad.append(line)
            else:attempts[-1].append(int(m.group(1)))
    return {'attempts':len(attempts),'last_handoff_marker':[a[-1] if a else None for a in attempts],'reported_sdram_bytes':size,'valid_marker_order':bool(attempts) and not bad,'bad_markers':bad,'root_cause_proven':False,'physical_access_allowed':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(instrument(a.source),indent=2,sort_keys=True))
