#!/usr/bin/env python3
"""Exact R8 handoff -> isolated offline CV25 conversion, no boot/board access."""
import argparse,json,os,re,subprocess,tempfile
from pathlib import Path
from atlas_document45_r8_assembly import load,validate,HANDOFF,ENTITY,sha
from verify_atlas_cv25_converter import verify_sources,verify_runtime_packages,require

NEW={
'iocsr_config.h':'d0045ec2d23a99d02dc088287386c683542b8cc376e663a9fddcf98dbfd9acd3',
'pinmux_config.h':'0955a3caa284f85afccbeecc8479b49f1242f64899c5c155f5d76061e1eaac28',
'pll_config.h':'c12f07bf3fbb22aa031b5bc5fc4e125959571bba87d60235587aac0dcd4e4e8e',
'sdram_config.h':'eb1511ff4479a8b0c9a922d95de18c72e84a18e5f67c1daa6814254026b8e31e'}
OLD={
'iocsr_config.h':'c115cbaee53256744d29f9377be7334bddc217affed66b2d1fe5cec5e4de56d3',
'pinmux_config.h':'cb1d064f5b882f07820957a092ed1ac34afa5333982ce26dca87945d9e06f2df',
'pll_config.h':'82c30499098cbf01a604f7ffa39c2a96316f0c0dfbee2c71069829838f2c9f2f',
'sdram_config.h':'bed6c1abdfb594d5a26ea5dabba7b95b86eb8a0620593b020408316f1806438e'}
def normalize(raw):
    # Only legacy C macro namespace spelling; all numbers and arrays stay intact.
    b=re.sub(rb'(^#define[ \t]+)CFG_HPS_',rb'\g<1>CONFIG_HPS_',raw,flags=re.M)
    require(b'CFG_HPS_' not in b,'unexpected non-definition namespace use')
    return b
def defines(raw):
    result={}
    for l in normalize(raw).decode().splitlines():
        m=re.fullmatch(r'\s*#define\s+([A-Za-z0-9_]+)\s+(.*?)\s*',l)
        if m:
            k=m[1];v=re.sub(r'/\*.*?\*/','',m[2]).strip().strip('()')
            try:v=int(v,0)
            except ValueError:pass
            require(k not in result,'duplicate define');result[k]=v
    return result
def arrays(raw):
    s=re.sub(r'/\*.*?\*/','',raw.decode(),flags=re.S);out={}
    for m in re.finditer(r'(\w+)\s*\[[^\]]*\]\s*=\s*\{([^}]+)\}',s,re.S):
        require(m[1] not in out,'duplicate array')
        out[m[1]]=[int(x.strip(),0) for x in m[2].split(',') if x.strip()]
    return out
def review_qts(old,new):
    require({n:sha(b) for n,b in old.items()}==OLD and {n:sha(b) for n,b in new.items()}==NEW,'exact QTS source/output mismatch')
    a,b=defines(old['sdram_config.h']),defines(new['sdram_config.h'])
    require(len(a)==157 and len(b)==158 and set(b)-set(a)=={'AFI_CLK_FREQ'} and b['AFI_CLK_FREQ']==401 and set(a)<=set(b),'DDR definition inventory')
    require({k for k in a if a[k]!=b[k]}=={'REG_FILE_INIT_SEQ_SIGNATURE'} and a['REG_FILE_INIT_SEQ_SIGNATURE']==0x555504a0 and b['REG_FILE_INIT_SEQ_SIGNATURE']==0x555504fb,'unexpected DDR changes')
    require(sum(k.startswith('CONFIG_HPS_SDR_CTRLCFG_') for k in b)==70 and b['CONFIG_HPS_SDR_CTRLCFG_FPGAPORTRST']==0x1ff,'DDR handoff declaration')
    require(arrays(old['sdram_config.h'])==arrays(new['sdram_config.h']) and sorted(map(len,arrays(new['sdram_config.h']).values()))==[36,127],'sequencer ROM differs')
    pll=defines(new['pll_config.h']);require(len(pll)==68 and pll==defines(old['pll_config.h']),'PLL mismatch')
    require(defines(new['iocsr_config.h'])==defines(old['iocsr_config.h']) and len(defines(new['iocsr_config.h']))==4,'scan lengths mismatch')
    def delta(name):
        x,y=arrays(old[name]),arrays(new[name])
        require(set(x)==set(y) and all(len(x[k])==len(y[k]) for k in x),'changed array geometry')
        return {k:[i for i,(u,v) in enumerate(zip(x[k],y[k])) if u!=v] for k in x}
    pins=delta('pinmux_config.h');scans=delta('iocsr_config.h')
    require(sum(map(len,pins.values()))==5 and sorted(map(len,scans.values()))==[1,7,12,29],'unexpected I/O differences')
    return dict(ddr_controller_defines=70,pll_defines=68,pinmux_changed_words=5,iocsr_changed_words=49,pinmux_changed_indices=pins,iocsr_changed_indices=scans,
                normalized_qts_sha256={n:sha(normalize(raw)) for n,raw in new.items()},generated_qts_sha256=NEW,boot_qualified=False,physical_access_allowed=False)
def read_qts(root):
    require(root.is_dir() and not root.is_symlink() and {x.name for x in root.iterdir()}==set(NEW),'QTS directory inventory')
    files={}
    for n in NEW:
        p=root/n;require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=50000,'QTS file type or size')
        files[n]=p.read_bytes()
    return files
def convert(context,rows,converter,packages,output):
    r=validate(context,rows);require(r['artifact_verified'] and r['exact_xml_semantics_match'] and r['exact_sequencer_match'] and r['hiof_count']==1 and not r['physical_access_allowed'],'unqualified handoff artifact')
    source=verify_sources(converter);debs=verify_runtime_packages(packages)
    require(not output.exists() and not output.is_symlink(),'refuse overwrite')
    names={'hps.xml','emif.xml','sequencer_auto.h','sequencer_defines.h','sequencer_auto_ac_init.c','sequencer_auto_inst_init.c',ENTITY+'.hiof'}
    with tempfile.TemporaryDirectory(prefix='atlas-r8-cv25-') as td:
        d=Path(td)
        for n in ('input','output','source','runtime','work'):(d/n).mkdir()
        for n,b in source.items():(d/'source'/n).write_bytes(b)
        for n,b in debs.items():
            p=d/n;p.write_bytes(b);subprocess.run(['/usr/bin/dpkg-deb','-x',str(p),str(d/'runtime')],check=True,timeout=60)
        for n in names:(d/'input'/n).write_bytes(rows[HANDOFF+n])
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(d/'work'),'PYTHONHOME':str(d/'runtime/usr'),'PYTHONDONTWRITEBYTECODE':'1'}
        cmd=[str(d/'runtime/usr/bin/python2.7'),'-B','-s',str(d/'source/cv_bsp_generator.py'),'-i',str(d/'input'),'-o',str(d/'output')]
        p=subprocess.run(cmd,cwd=d/'work',env=env,capture_output=True,text=True,timeout=90)
        require(p.returncode==0 and not p.stderr and '***Error' not in p.stdout,'vendor conversion failed')
        require(all((d/'input'/n).read_bytes()==rows[HANDOFF+n] for n in names) and all((d/'source'/n).read_bytes()==b for n,b in source.items()) and not any((d/'work').iterdir()),'unexpected conversion side effect')
        files=read_qts(d/'output');require({n:sha(b) for n,b in files.items()}==NEW,'unexpected generated QTS member')
        output.mkdir()
        for n,b in files.items():(output/n).write_bytes(b)
    return dict(status='offline_cv25_conversion_only',generated_qts_sha256=NEW,boot_qualified=False,physical_access_allowed=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('kit','fit','coverage','coverkit','assembly','converter','packages','output'):p.add_argument(n,type=Path)
    a=p.parse_args();ctx,rows=load(a.kit,a.fit,a.coverage,a.coverkit,a.assembly)
    print(json.dumps(convert(ctx,rows,a.converter,a.packages,a.output),sort_keys=True,indent=2))
