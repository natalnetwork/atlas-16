"""Build exact, deterministic minimal isolated ARM initramfs (no boot)."""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
SOURCE=Path(__file__).resolve().parents[1]/'Software/boot/atlas_hps_isolated_init.S'
LINKER=SOURCE.with_suffix('.ld')
CMDLINE='console=ttyS0,115200n8 rdinit=/init panic=0'
MESSAGE=b'Atlas16 isolation-only userspace; no device admission.\n'
def require(condition,message):
 if not condition:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def elf_validate(data):
 require(len(data)>=52 and data[:16]==b'\x7fELF\x01\x01\x01'+b'\0'*9,'not canonical ELF32 LE')
 ty,machine,version,entry,po,so,flags,eh,pe,pn,se,sn,si=struct.unpack_from('<HHIIIIIHHHHHH',data,16)
 require((ty,machine,version,eh,pe)==(2,40,1,52,32) and flags>>24==5,'not ARM EABI5 static executable')
 require(entry==0x10000 and pn==2 and po+pn*pe<=len(data),'invalid ARM entry / program headers')
 code=None;stack=0
 for i in range(pn):
  t,off,va,pa,fs,ms,fl,align=struct.unpack_from('<8I',data,po+i*pe)
  require(t in (1,0x6474e551) and off+fs<=len(data) and fs<=ms,'dynamic/invalid segment')
  require(not(fl&1 and fl&2),'writable executable')
  if t==0x6474e551:
   require(fl==6 and fs==ms==0,'unexpected stack descriptor');stack+=1
  elif t==1:
   require(code is None and va==entry and fs==ms and fl==5 and align==4096 and off==4096,'ambiguous entry segment')
   code=data[off+entry-va:off+fs]
 require(code is not None and stack==1,'missing entry or stack')
 # Exact allowed executable body: write to fd 1, then pause loop.
 # ARM instructions asserted independently of source text and compiler.
 expected=struct.pack('<8I',0xe3a00001,0xe28f1014,0xe3a02000|len(MESSAGE),
    0xe3a07004,0xef000000,0xe3a0701d,0xef000000,0xeafffffc)+MESSAGE+b'\0'
 require(code==expected,'unexpected isolated init instructions or payload')
 return entry
def record(name,mode,ino,body=b'',rmajor=0,rminor=0,nlink=1):
 n=name.encode('ascii')+b'\0'
 fields=(ino,mode,0,0,nlink,0,len(body),0,0,rmajor,rminor,len(n),0)
 data=b'070701'+b''.join(f'{v:08x}'.encode() for v in fields)+n
 data+=b'\0'*(-len(data)%4)+body
 return data+b'\0'*(-len(data)%4)
def archive(elf):
 elf_validate(elf)
 raw=(record('dev',0o40755,1,nlink=2)+record('dev/console',0o20600,2,rmajor=5,rminor=1)+
      record('init',0o100500,3,elf)+record('TRAILER!!!',0,0))
 return raw+b'\0'*(-len(raw)%512)
def validate(raw,elf):
 require(raw==archive(elf),'not exact isolated archive')
def verify_config(text,source):
 values={}
 for line in text.splitlines():
  if line.startswith('CONFIG_') and '=' in line:k,v=line.split('=',1)
  elif line.startswith('# CONFIG_') and line.endswith(' is not set'):k,v=line[2:-11],'n'
  else:continue
  require(k not in values,'duplicate config symbol');values[k]=v
 wanted={'CONFIG_DEFAULT_HOSTNAME':'"Atlas16"','CONFIG_BLK_DEV_INITRD':'y','CONFIG_INITRAMFS_FORCE':'y','CONFIG_CMDLINE_FORCE':'y',
  'CONFIG_INITRAMFS_SOURCE':'"'+source+'"','CONFIG_CMDLINE':'"'+CMDLINE+'"','CONFIG_INITRAMFS_COMPRESSION_NONE':'y',
  'CONFIG_BOOT_CONFIG':'n','CONFIG_DEVTMPFS_MOUNT':'n','CONFIG_BINFMT_SCRIPT':'n'}
 for k,v in wanted.items():require(values.get(k,'n')==v,'wrong isolated config '+k)
def build(out,cross_prefix):
 require(not out.exists() and not out.is_symlink(),'output exists')
 out.mkdir()
 obj=out/'init.o';elf=out/'init';cpio=out/'atlas-isolated.cpio'
 subprocess.run([cross_prefix+'as','-march=armv7-a','-o',str(obj),str(SOURCE)],check=True)
 subprocess.run([cross_prefix+'ld','-m','armelf_linux_eabi','--build-id=none','-nostdlib','-static','-z','max-page-size=4096','-T',str(LINKER),'-e','_start','-o',str(elf),str(obj)],check=True)
 payload=elf.read_bytes();data=archive(payload);validate(data,payload);cpio.write_bytes(data)
 m={'status':'isolated_initramfs_built_only','physical_access_allowed':False,'boot_qualified':False,
    'source_sha256':sha(SOURCE.read_bytes()),'linker_sha256':sha(LINKER.read_bytes()),'init_sha256':sha(payload),'archive_sha256':sha(data),
    'archive_bytes':len(data),'init_bytes':len(payload),'cmdline':CMDLINE,'entries':['dev','dev/console','init']}
 (out/'atlas-isolated-initramfs.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');return m
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);p.add_argument('--cross-prefix',required=True);a=p.parse_args()
 print(json.dumps(build(a.out,a.cross_prefix),indent=2,sort_keys=True))
