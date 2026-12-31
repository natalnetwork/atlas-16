"""Valid AtlasFS images and bad-data boot config fixtures; no real media."""
import argparse,hashlib,json
from pathlib import Path
from atlasfs import build_image,parse_image

def main(disk,out):
    out.mkdir(parents=True,exist_ok=True);base=disk.read_bytes();files={e.name:e.data for e in parse_image(base).entries};assert 'ATLAS.CONF' not in files
    rows=[]
    for name,value,desktop in [('text',b'BOOT_MODE=TEXT',False),('desktop',b'BOOT_MODE=DESKTOP',True),('text-lf',b'BOOT_MODE=TEXT\n',False),('desktop-lf',b'BOOT_MODE=DESKTOP\n',True),('text-crlf',b'BOOT_MODE=TEXT\r\n',False),('desktop-crlf',b'BOOT_MODE=DESKTOP\r\n',True),('invalid',b'BOOT_MODE=GUI\n',False),('empty',b'',False),('duplicate',b'BOOT_MODE=DESKTOP\nBOOT_MODE=TEXT\n',False),('case',b'boot_mode=desktop',False),('nul',b'BOOT_MODE=TEXT\x00',False),('long',b'BOOT_MODE=DESKTOP'+b' '*4096,False)]:
        data=build_image(dict(files,**{'ATLAS.CONF':value}));assert parse_image(data);p=out/(name+'.img');p.write_bytes(data);rows.append({'name':name,'file':p.name,'sha256':hashlib.sha256(data).hexdigest(),'desktop':desktop,'marker':23130,'notice':78 if name in ('invalid','empty','duplicate','case','nul','long') else None})
    p=out/'absent.img';p.write_bytes(base);rows.append({'name':'absent','file':p.name,'sha256':hashlib.sha256(base).hexdigest(),'desktop':False,'marker':23130,'notice':None})
    d=bytearray((out/'desktop.img').read_bytes());entry=next(e for e in parse_image(d).entries if e.name=='ATLAS.CONF');d[entry.first_lba*512+2]^=1;p=out/'corrupt.img';p.write_bytes(d);rows.append({'name':'corrupt','file':p.name,'sha256':hashlib.sha256(d).hexdigest(),'desktop':False,'marker':23130,'notice':79})
    for name,value,desktop in [('font-missing-text',b'BOOT_MODE=TEXT',False),('font-missing-desktop',b'BOOT_MODE=DESKTOP',True)]:
        f=dict(files,**{'ATLAS.CONF':value});assert f.pop('ATLAS.FNT');data=build_image(f);p=out/(name+'.img');p.write_bytes(data);rows.append({'name':name,'file':p.name,'sha256':hashlib.sha256(data).hexdigest(),'desktop':desktop,'marker':23130,'notice':9 if not desktop else None,'font':0})
    bad=bytearray(base);bad[0]^=255;p=out/'bad-volume.img';p.write_bytes(bad);rows.append({'name':'mount error with external desktop','file':p.name,'sha256':hashlib.sha256(bad).hexdigest(),'desktop':False,'marker':23131,'notice':14,'mounted':0,'font':0})
    for name,file,marker,desktop in [('external desktop','absent.img',23131,True),('native text overrides external','text.img',23131,False),('invalid overrides external','invalid.img',23131,False),('manual desktop','absent.img',23132,True),('manual text','absent.img',0,False)]:
        rows.append({'name':name,'file':file,'sha256':hashlib.sha256((out/file).read_bytes()).hexdigest(),'marker':marker,'desktop':desktop,'notice':78 if name=='invalid overrides external' else None})
    (out/'vectors.json').write_text(json.dumps(rows,indent=2)+'\n');print('PASS',len(rows),'boot mode cases with exact media hashes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.disk,a.out)
