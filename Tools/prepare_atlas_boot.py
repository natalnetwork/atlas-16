#!/usr/bin/env python3
"""Build a NEW regular Atlas boot image from a pinned, unpacked MiSTer release.
Never opens or writes a block device. No live FPGA/DDR access.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,secrets,shutil,struct,subprocess,sys,tempfile
SECTOR=512
BOOT_START=2048
BOOT_SECTORS=4096
FAT_START=8192
FAT_SECTORS=768*1024*1024//SECTOR
PINS={
    'linux.img':'4acd6edaaeca7474b1f1be5e40dc0fb6828950dd6f8a033b4bcd8f26f8201a70',
    'zImage_dtb':'a6c7b1be0da9ba24a91bc1816737915d6a6cfba27c6c3025caded95167dc8dae',
    'uboot.img':'e2d46cf9fe1ec40ca2c9c7409870249f267e06f70e5736dc6d30b4e21fe62a64'}
PROFILE='diagnostic-ddr-v1'
ROOT_MARKER='/etc/atlas16-boot-profile'

def require(ok,msg):
    if not ok:raise ValueError(msg)
def regular(p):
    require(p.is_file() and not p.is_symlink(),f'expected regular input file: {p}')
    return p
def sha(p):
    h=hashlib.sha256()
    with regular(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def run(*args,**kw):
    return subprocess.run(list(map(str,args)),check=True,**kw)
def capture(*args):
    return run(*args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout
def split_zimage(b):
    require(len(b)>=48,'short zImage')
    magic,start,end=struct.unpack_from('<III',b,0x24)
    require(magic==0x016f2818 and start==0 and 48<=end<=len(b)-40,'invalid ARM zImage header')
    dmagic,total=struct.unpack_from('>2I',b,end)
    require(dmagic==0xd00dfeed and total>=40 and end+total==len(b),'invalid appended DTB location/length')
    return b[:end],b[end:]
def make_mbr():
    m=bytearray(SECTOR)
    def part(i,kind,start,count,active=0):
        struct.pack_into('<B3sB3sII',m,446+i*16,active,b'\xfe\xff\xff',kind,b'\xfe\xff\xff',start,count)
    part(0,0x0c,FAT_START,FAT_SECTORS,0x80)
    part(1,0xa2,BOOT_START,BOOT_SECTORS)
    m[510:]=b'\x55\xaa'
    return bytes(m)
def patch_dtb(src,out,work):
    kernel,dt=split_zimage(regular(src).read_bytes())
    p=work/'atlas.dtb';p.write_bytes(dt)
    def get(node,key,kind='s'):
        return capture('fdtget','-t',kind,p,node,key).strip()
    require(get('/','model')=='Terasic DE10-nano','unexpected boot DT board')
    require(get('/memory','reg','x')=='0 40000000','unexpected stock DDR range')
    require(get('/','#address-cells','x')==get('/','#size-cells','x')=='1','unexpected root cell width')
    nodes=capture('fdtget','-l',p,'/').splitlines()
    require('reserved-memory' not in nodes and 'atlas16-ddr-owner' not in nodes,'already has a memory reservation/profile')
    old=capture('dtc','-I','dtb','-O','dts',p)
    require(not re.search(r'(?:linux,)?phandle\s*=\s*<0x0*100>',old),'Atlas phandle already occupied')
    require('MiSTer_fb' in nodes,'stock framebuffer node missing')
    def create(n):run('fdtput','-c',p,n)
    def put(n,k,kind,*v):run('fdtput','-t',kind,p,n,k,*v)
    reserve='/reserved-memory';win=reserve+'/atlas16@30000000';owner='/atlas16-ddr-owner'
    create(reserve);put(reserve,'#address-cells','x','1');put(reserve,'#size-cells','x','1');put(reserve,'ranges','bx')
    create(win);put(win,'reg','x','30000000','08000000');put(win,'no-map','bx')
    put(win,'compatible','s','natalnetwork,atlas16-ddr-window');put(win,'phandle','x','100')
    create(owner);put(owner,'compatible','s','natalnetwork,atlas16-ddr-owner');put(owner,'memory-region','x','100')
    put('/MiSTer_fb','status','s','disabled')
    put('/soc/spi@fff00000/spiusb@0','status','s','disabled')
    put('/chosen','atlas16,boot-profile','s',PROFILE)
    require(get(win,'reg','x')=='30000000 8000000' and get(win,'no-map','bx')=='' and get(reserve,'ranges','bx')=='','bad no-map reservation')
    require(get(owner,'memory-region','x')==get(win,'phandle','x')=='100','wrong reservation phandle')
    require(get('/MiSTer_fb','status')==get('/soc/spi@fff00000/spiusb@0','status')=='disabled','MiSTer peripheral still enabled')
    require(get('/chosen','atlas16,boot-profile')==PROFILE,'missing boot marker')
    updated=p.read_bytes()
    require(struct.unpack_from('>2I',updated)==(0xd00dfeed,len(updated)),'invalid modified DTB')
    out.write_bytes(kernel+updated)
    require(split_zimage(out.read_bytes())==(kernel,updated),'invalid rebuilt zImage/DTB')

def branding_files(current):
    """Only alter known display/hostname metadata; retain kernel and base provenance."""
    choices={
        '/etc/issue':(b'Welcome to MiSTer (www.MiSTerFPGA.org)\n',b'Welcome to Atlas16\n'),
        '/etc/hosts':(b'127.0.0.1\tlocalhost\n127.0.1.1\tMiSTer\n',
                      b'127.0.0.1\tlocalhost\n127.0.1.1\tatlas16\n'),
        '/usr/lib/os-release':(
            b'NAME=Buildroot\nVERSION=-gba2b19c\nID=buildroot\nVERSION_ID=2021.02.4\nPRETTY_NAME="Buildroot 2021.02.4"\n',
            b'NAME="Atlas16 HPS"\nVERSION=-gba2b19c\nID=atlas16\nID_LIKE=buildroot\nVERSION_ID=2021.02.4\nPRETTY_NAME="Atlas16 HPS (Buildroot 2021.02.4)"\n'),
        '/etc/hostname':(b'atlas16\n',b'atlas16\n'),
    }
    require(set(current)==set(choices),'unexpected branding file set')
    for name,(before,after) in choices.items():
        require(current[name] in (before,after),'unexpected branding base metadata: '+name)
    return {name:after for name,(_,after) in choices.items()}

def patch_rootfs(src,out,work,password_file):
    shutil.copyfile(regular(src),out)
    run('e2fsck','-fn',out,stdout=subprocess.DEVNULL)
    def read(name):return capture('debugfs','-R',f'cat {name}',out)
    def mod(command):run('debugfs','-w','-R',command,out,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
    def replace(name,data,mode):
        # debugfs command parser sees a simple scratch filename; no shell.
        p=work/'edit';p.write_bytes(data);os.chmod(p,mode)
        mod(f'rm {name}');mod(f'write {p} {name}');mod(f'set_inode_field {name} mode 0{0o100000|mode:o}')
        require(read(name).encode()==data,f'rootfs verification failed: {name}')
        p.unlink()
    ini=read('/etc/inittab')
    launch='::sysinit:/media/fat/MiSTer &'
    require(ini.splitlines().count(launch)==1,'unexpected stock MiSTer init line')
    replace('/etc/inittab',ini.replace(launch,'# Atlas: no MiSTer process').encode(),0o644)
    for service in ('S50proftpd','S91smb','S99user','S45bluetooth'):
        mod(f'rm /etc/init.d/{service}')
    names=capture('debugfs','-R','ls -l /etc/init.d',out)
    require(all(x not in names for x in ('S50proftpd','S91smb','S99user','S45bluetooth')) and 'S50sshd' in names and 'S41dhcpcd' in names,'unexpected init service list')
    replace('/etc/hostname',b'atlas16\n',0o644)
    brand_names=('/etc/issue','/etc/hosts','/usr/lib/os-release','/etc/hostname')
    current={name:read(name).encode() for name in brand_names}
    for name,data in branding_files(current).items():
        if data!=current[name]:replace(name,data,0o644)
    # No stock default credentials or shared factory SSH host keys.
    password=secrets.token_urlsafe(15)
    hashed=run('openssl','passwd','-6','-stdin',input=password+'\n',stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout.strip()
    require(hashed.startswith('$6$'),'password hash generation failed')
    shadow=read('/etc/shadow');rows=shadow.splitlines(keepends=True)
    require(sum(s.startswith('root:') for s in rows)==1,'root account missing/duplicate')
    rows=[('root:'+hashed+':'+s.split(':',2)[2] if s.startswith('root:') else s) for s in rows]
    replace('/etc/shadow',''.join(rows).encode(),0o600)
    for key in ('rsa','ecdsa','ed25519','dsa'):
        for ext in ('','.pub'):mod(f'rm /etc/ssh/ssh_host_{key}_key{ext}')
    fingerprints=[]
    for key in ('rsa','ecdsa','ed25519'):
        p=work/f'host_{key}'
        run('ssh-keygen','-q','-t',key,'-N','','-f',p)
        fingerprints.append(capture('ssh-keygen','-lf',str(p)+'.pub').strip())
        for ext,mode in (('',0o600),('.pub',0o644)):
            source=Path(str(p)+ext);dest=f'/etc/ssh/ssh_host_{key}_key{ext}'
            mod(f'write {source} {dest}');mod(f'set_inode_field {dest} mode 0{0o100000|mode:o}')
            require(read(dest).encode()==source.read_bytes(),'new host key verification failed')
            source.unlink()
    marker=work/'marker';marker.write_text(PROFILE+'\n');mod(f'write {marker} {ROOT_MARKER}')
    require(read(ROOT_MARKER)==PROFILE+'\n','missing rootfs marker')
    run('e2fsck','-fn',out,stdout=subprocess.DEVNULL)
    # Keep secrets separate from image manifest, no stdout/commit or shared paths.
    fd=os.open(password_file,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:f.write('root password: '+password+'\n'+'\n'.join(fingerprints)+'\n')

def prepare(src,stage,password_file):
    require(not stage.exists() and not password_file.exists(),'refusing overwrite of staged files or password')
    for n,h in PINS.items():require(sha(src/n)==h,'incorrect source release file: '+n)
    stage.mkdir();(stage/'fat/linux').mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='atlas-boot-') as tmp:
        work=Path(tmp)
        patch_dtb(src/'zImage_dtb',stage/'fat/linux/zImage_dtb',work)
        patch_rootfs(src/'linux.img',stage/'fat/linux/linux.img',work,password_file)
    shutil.copyfile(src/'uboot.img',stage/'uboot.img')
    (stage/'fat/atlas16-boot-profile.txt').write_text(PROFILE+'\n128 MiB at 0x30000000; no DDR access until live review.\n')
    names=['uboot.img','fat/linux/zImage_dtb','fat/linux/linux.img','fat/atlas16-boot-profile.txt']
    (stage/'manifest.json').write_text(json.dumps({n:sha(stage/n) for n in names},indent=2)+'\n')
    print('Prepared independent boot staging tree. No bitstream yet; not bootable until assembly.')

def assemble(stage,rbf,output):
    require(not output.exists() and not output.is_symlink(),'refusing to overwrite any output')
    regular(rbf);require(100000<=rbf.stat().st_size<=10000000,'unexpected bitstream size')
    manifest=json.loads(regular(stage/'manifest.json').read_text())
    require(set(manifest)=={'uboot.img','fat/linux/zImage_dtb','fat/linux/linux.img','fat/atlas16-boot-profile.txt'},'unexpected staged manifest files')
    for n,h in manifest.items():require(sha(stage/n)==h,'staged file modified: '+n)
    with tempfile.TemporaryDirectory(prefix='atlas-fat-') as tmp:
        fat=Path(tmp)/'fat.img'
        with fat.open('xb') as f:f.truncate(FAT_SECTORS*SECTOR)
        run('mkfs.fat','-F','32','-n','ATLAS16','-h',str(FAT_START),fat)
        run('mcopy','-i',fat,'-s',stage/'fat/linux','::/')
        run('mcopy','-i',fat,stage/'fat/atlas16-boot-profile.txt','::/')
        # Pinned cold-boot U-Boot loads menu.rbf before reading Linux/u-boot.txt.
        # Only the verified diagnostic is placed under that name; no MiSTer core/app.
        run('mcopy','-i',fat,rbf,'::/menu.rbf')
        run('fsck.fat','-n',fat)
        for name,source in (('linux/zImage_dtb',stage/'fat/linux/zImage_dtb'),('linux/linux.img',stage/'fat/linux/linux.img'),('menu.rbf',rbf)):
            dest=Path(tmp)/'check';run('mcopy','-i',fat,'::/'+name,dest);require(sha(dest)==sha(source),'FAT readback mismatch '+name);dest.unlink()
        boot=regular(stage/'uboot.img');require(boot.stat().st_size<=BOOT_SECTORS*SECTOR,'bootloader partition too small')
        with output.open('xb') as f:
            f.truncate((FAT_START+FAT_SECTORS)*SECTOR)
            f.seek(0);f.write(make_mbr());f.seek(BOOT_START*SECTOR);f.write(boot.read_bytes())
            f.seek(FAT_START*SECTOR)
            with fat.open('rb') as g:shutil.copyfileobj(g,f,1024*1024)
        with output.open('rb') as f:
            require(f.read(SECTOR)==make_mbr(),'disk MBR readback mismatch')
            f.seek(BOOT_START*SECTOR);require(f.read(boot.stat().st_size)==boot.read_bytes(),'disk bootloader readback mismatch')
        print(json.dumps({'status':'offline_image_assembled','bytes':output.stat().st_size,'sha256':sha(output),'rbf_sha256':sha(rbf),'physical_access_allowed':False,'actual_boot_verified':False},indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('prepare');a.add_argument('source',type=Path);a.add_argument('stage',type=Path);a.add_argument('password_file',type=Path)
    a=sub.add_parser('assemble');a.add_argument('stage',type=Path);a.add_argument('rbf',type=Path);a.add_argument('output',type=Path)
    x=p.parse_args()
    try:
        if x.mode=='prepare':prepare(x.source.resolve(),x.stage.resolve(),x.password_file.resolve())
        else:assemble(x.stage.resolve(),x.rbf.resolve(),x.output.absolute())
    except (ValueError,OSError,subprocess.CalledProcessError) as e:sys.exit(f'FAIL: {e}')
if __name__=='__main__':main()
