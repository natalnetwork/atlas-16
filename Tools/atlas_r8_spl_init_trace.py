#!/usr/bin/env python3
"""R4 instrument exact observed spl_init boundary; raw, bounded UART only."""
from pathlib import Path
import argparse,json,hashlib
from prepare_atlas_isolated_uboot import replace_once
from review_atlas_uboot_source import require
C='common/spl/spl.c';D='drivers/core/root.c';F='lib/fdtdec.c'
PINS={D:'7581f5ca4405da3020467c5adc528302850017c4ec1d7079dbb85567f7dd8be5',F:'8b7755a96b3857acc7f64c2b38bcc436a64f31d8b34176f3e5ad75309f63e459'}
def raw(label):return '\tatlas_spl_raw_mark("Atlas16 SPL INIT '+label+'\\r\\n");\n'
def ret(label):return '\tatlas_spl_raw_value("Atlas16 SPL INIT '+label+'=", (unsigned int)ret);\n'
def guard(text):return '#ifdef CONFIG_SPL_BUILD\n'+text+'#endif\n'
DECL=guard('extern void atlas_spl_raw_mark(const char *);\nextern void atlas_spl_raw_value(const char *, unsigned int);\n')
VALUE='''void atlas_spl_raw_value(const char *prefix, unsigned int v)
{
    char text[11];
    unsigned int i;
    for (i=0;i<8;i++) {
        unsigned int d=(v>>(28-4*i))&15;
        text[i]=(char)(d<10?'0'+d:'a'+d-10);
    }
    text[8]='\\r';text[9]='\\n';text[10]=0;
    atlas_spl_raw_mark(prefix);atlas_spl_raw_mark(text);
}
'''
PATCH={
 C:[('static void atlas_spl_raw_mark(const char *p)','void atlas_spl_raw_mark(const char *p)'),
    ('void atlas_spl_trace_stack_live(void)\n{',VALUE+'void atlas_spl_trace_stack_live(void)\n{'),
    ('\t\tret = fdtdec_setup();\n','\t'+raw('25 FDT SETUP BEGIN')+'\t\tret = fdtdec_setup();\n\t'+ret('28 FDT SETUP RETURN')),
    ('\t\tret = dm_init_and_scan(!CONFIG_IS_ENABLED(OF_PLATDATA));\n','\t'+raw('29 DM INIT_SCAN BEGIN')+'\t\tret = dm_init_and_scan(!CONFIG_IS_ENABLED(OF_PLATDATA));\n\t'+ret('41 DM INIT_SCAN RETURN'))],
 F:[('DECLARE_GLOBAL_DATA_PTR;\n','DECLARE_GLOBAL_DATA_PTR;\n'+DECL),
    ('\treturn fdtdec_prepare_fdt();\n}',guard('\tatlas_spl_raw_value("Atlas16 SPL INIT 26 FDT POINTER=", (unsigned int)(uintptr_t)gd->fdt_blob);\n\tif (gd->fdt_blob == (void *)&__bss_end)\n\t\tatlas_spl_raw_value("Atlas16 SPL INIT 27 EXPECTED FDT MAGIC=", fdt_magic(gd->fdt_blob));\n')+'\treturn fdtdec_prepare_fdt();\n}')],
 D:[('DECLARE_GLOBAL_DATA_PTR;\n','DECLARE_GLOBAL_DATA_PTR;\n'+DECL),
    ('\tif (gd->dm_root) {\n\t\tdm_warn("Virtual root driver already exists!\\n");',guard('\tatlas_spl_raw_value("Atlas16 SPL INIT 30 DM ROOT=", (unsigned int)(uintptr_t)gd->dm_root);\n')+'\tif (gd->dm_root) {\n\t\tdm_warn("Virtual root driver already exists!\\n");'),
    ('\tret = device_bind_by_name(NULL, false, &root_info, &DM_ROOT_NON_CONST);\n',guard(raw('31 ROOT BIND BEGIN'))+'\tret = device_bind_by_name(NULL, false, &root_info, &DM_ROOT_NON_CONST);\n'+guard(ret('32 ROOT BIND RETURN'))),
    ('\tret = device_probe(DM_ROOT_NON_CONST);\n',guard(raw('33 ROOT PROBE BEGIN'))+'\tret = device_probe(DM_ROOT_NON_CONST);\n'+guard(ret('34 ROOT PROBE RETURN'))),
    ('\tret = dm_scan_platdata(pre_reloc_only);\n',guard(raw('35 PLATDATA BEGIN'))+'\tret = dm_scan_platdata(pre_reloc_only);\n'+guard(ret('36 PLATDATA RETURN'))),
    ('\t\tret = dm_scan_fdt(gd->fdt_blob, pre_reloc_only);\n',guard(raw('37 FDT SCAN BEGIN'))+'\t\tret = dm_scan_fdt(gd->fdt_blob, pre_reloc_only);\n'+guard(ret('38 FDT SCAN RETURN'))),
    ('\tret = dm_scan_other(pre_reloc_only);\n',guard(raw('39 OTHER SCAN BEGIN'))+'\tret = dm_scan_other(pre_reloc_only);\n'+guard(ret('40 OTHER SCAN RETURN')))]}
def sha(b):return hashlib.sha256(b).hexdigest()
def instrument(source):
    source=source.resolve(strict=True);mf=source/'atlas-pinned-boot-source.json';m=json.loads(mf.read_text());require(m['status']=='pinned_r8_spl_handoff_trace_diagnostic_only','exact R3 stage required')
    for p,h in {**m['source_sha256'],**PINS}.items():require(sha((source/p).read_bytes())==h,'source drift '+p)
    for p,rows in PATCH.items():
        f=source/p;t=f.read_text();n=t
        for a,b in rows:n=replace_once(n,a,b)
        rev=n
        for a,b in reversed(rows):rev=replace_once(rev,b,a)
        require(rev==t,'non-marker change');f.write_text(n)
    m['status']='pinned_r8_spl_init_trace_diagnostic_only';m['source_sha256'].update({p:sha((source/p).read_bytes()) for p in PATCH});mf.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args();print(json.dumps(instrument(a.source),indent=2,sort_keys=True))
