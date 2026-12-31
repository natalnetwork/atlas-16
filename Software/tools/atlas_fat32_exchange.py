"""Conservative FAT32 root-only 8.3 *disposable volume-image* reference.

Pure immutable bytes input; save returns a separate image. No device,
mount, partition, raw-disk write, external executable or filesystem
path is accepted here. Unsupported layouts are rejected, not repaired.
"""
from dataclasses import dataclass
import re
import struct
from types import MappingProxyType

SECTOR=512
MASK=0x0fffffff
BAD=0x0ffffff7
EOC=0x0ffffff8
MAX_IMAGE=128*1024*1024
MAX_FILE=4*1024*1024
MAX_FILES=256
SHORT=re.compile(r"[A-Z0-9_\-]{1,8}(?:\.[A-Z0-9_\-]{1,3})?\Z",re.ASCII)

class Fat32Error(ValueError):
    def __init__(self,code,message,lba=None):
        super().__init__(f"{code}: {message}"+(f" (LBA {lba})" if lba is not None else ""))
        self.code=code;self.lba=lba

def error(code,message,lba=None):
    raise Fat32Error(code,message,lba)

def u16(b,o):return struct.unpack_from("<H",b,o)[0]
def u32(b,o):return struct.unpack_from("<I",b,o)[0]

def short_name(name):
    if not isinstance(name,str) or not name.isascii():
        error("NAME","Only conservative 8.3 ASCII names are supported")
    name=name.upper()
    if not SHORT.fullmatch(name):
        error("NAME","Use 1–8 ASCII letters/digits/_/- plus optional 1–3 character extension")
    stem,_,ext=name.partition(".")
    return name,(stem.ljust(8)+ext.ljust(3)).encode("ascii")

@dataclass(frozen=True)
class Entry:
    name:str
    offset:int
    attributes:int
    size:int
    chain:tuple[int,...]

class Fat32Image:
    def __init__(self,image,*,blocked_read=()):
        if not isinstance(image,bytes) or not SECTOR<=len(image)<=MAX_IMAGE or len(image)%SECTOR:
            error("BOUNDS","Require an immutable, sector-aligned FAT32 volume image at most 128 MiB")
        self.image=image;self.sectors=len(image)//SECTOR
        denied=self._blocked(blocked_read)
        self._check(0,SECTOR,denied,"BLOCKED_READ")
        b=image
        if b[510:512]!=b"\x55\xaa" or b[0] not in (0xeb,0xe9):
            error("BOOT","Missing FAT boot sector signature")
        self.spc=b[13];self.reserved=u16(b,14);self.fats=b[16]
        self.fat_sectors=u32(b,36);self.root=u32(b,44)
        if (u16(b,11)!=SECTOR or self.spc not in (1,2,4,8,16,32,64) or
            self.reserved<8 or self.fats!=2 or u16(b,17)!=0 or u16(b,19)!=0 or
            u16(b,22)!=0 or u32(b,28)!=0 or u32(b,32)!=self.sectors or u16(b,40)!=0 or u16(b,42)!=0):
            error("UNSUPPORTED","Require 512-byte, mirrored two-FAT FAT32 superfloppy layout")
        self.data_sector=self.reserved+self.fats*self.fat_sectors
        if self.fat_sectors==0 or self.data_sector>=self.sectors:
            error("GEOMETRY","FAT/data areas outside image")
        count=(self.sectors-self.data_sector)//self.spc
        self.max_cluster=count+1;self.cluster_bytes=self.spc*SECTOR
        if count<65525 or self.max_cluster>=0x0ffffff0 or (count+2)*4>self.fat_sectors*SECTOR:
            error("GEOMETRY","FAT32 cluster count or FAT table extent invalid")
        if not 2<=self.root<=self.max_cluster:
            error("GEOMETRY","Root cluster outside data area")
        fsi,backup=u16(b,48),u16(b,50)
        if not 0<fsi<self.reserved or not 1<backup<self.reserved or backup+fsi>=self.reserved or fsi==backup:
            error("UNSUPPORTED","Require primary and backup boot/FSInfo sectors")
        self.fsinfo_offsets=(fsi*SECTOR,(backup+fsi)*SECTOR)
        self._check(backup*SECTOR,SECTOR,denied,"BLOCKED_READ")
        if b[:SECTOR]!=b[backup*SECTOR:(backup+1)*SECTOR]:
            error("BOOT","Primary and backup boot sectors differ")
        for o in self.fsinfo_offsets:
            self._check(o,SECTOR,denied,"BLOCKED_READ")
            if u32(b,o)!=0x41615252 or u32(b,o+484)!=0x61417272 or u32(b,o+508)!=0xaa550000:
                error("FSINFO","Invalid primary or backup FSInfo signature",o//SECTOR)
        self.fat_offsets=tuple((self.reserved+i*self.fat_sectors)*SECTOR for i in range(2))
        n=self.fat_sectors*SECTOR
        for o in self.fat_offsets:self._check(o,n,denied,"BLOCKED_READ")
        x,y=self.fat_offsets
        if b[x:x+n]!=b[y:y+n]:
            error("FAT_MIRROR","The two FAT copies disagree")
        self.fat=tuple(v&MASK for v in struct.unpack_from(f"<{count+2}I",b,x))
        if self.fat[0]!=(0x0fffff00|b[21]) or self.fat[1]<EOC:
            error("FAT","Invalid reserved FAT entries or unclean volume")
        for c,v in enumerate(self.fat[2:],2):
            if v!=0 and v!=BAD and v<EOC and not 2<=v<=self.max_cluster:
                error("FAT",f"Reserved or out-of-range value in FAT entry {c}")
        self.root_chain=self._chain(self.root)
        if len(self.root_chain)>1024:
            error("UNSUPPORTED","Root chain exceeds bounded exchange profile")
        self.entries={};self._owned=set(self.root_chain);self._slots=[];self._first_free=None;ended=False;labels=0
        for c in self.root_chain:
            o=self.cluster_lba(c)*SECTOR
            self._check(o,self.cluster_bytes,denied,"BLOCKED_READ")
            for at in range(o,o+self.cluster_bytes,32):
                self._slots.append(at)
                if ended:continue
                head=b[at]
                if head==0:
                    if self._first_free is None:self._first_free=(at,True)
                    ended=True;continue
                if head==0xe5:
                    if self._first_free is None:self._first_free=(at,False)
                    continue
                attr=b[at+11]
                if attr==0x0f or attr&0x10:
                    error("UNSUPPORTED","Long filenames and subdirectories require a different exchange profile",at//SECTOR)
                if attr&0xc0:
                    error("UNSUPPORTED","Reserved directory attributes",at//SECTOR)
                start=(u16(b,at+20)<<16)|u16(b,at+26)
                size=u32(b,at+28)
                if attr&8:
                    labels+=1
                    if attr!=8 or size or start or labels>1:
                        error("DIRECTORY","Invalid volume label entry",at//SECTOR)
                    continue
                try:
                    stem=b[at:at+8].rstrip(b" ").decode("ascii");ext=b[at+8:at+11].rstrip(b" ").decode("ascii")
                    name,encoded=short_name(stem+("."+ext if ext else ""))
                except (UnicodeDecodeError,Fat32Error):
                    error("UNSUPPORTED","Non-conservative short name",at//SECTOR)
                if encoded!=b[at:at+11] or name in self.entries:
                    error("DIRECTORY","Ambiguous or duplicate short directory entry",at//SECTOR)
                if len(self.entries)>=MAX_FILES or size>MAX_FILE:
                    error("UNSUPPORTED","File count or size exceeds exchange profile",at//SECTOR)
                if not size:
                    if start:error("CHAIN","Empty file has allocated cluster",at//SECTOR)
                    chain=()
                else:
                    chain=self._chain(start)
                    if any(c0 in self._owned for c0 in chain):
                        error("CROSS_LINK","Two entries own the same cluster",at//SECTOR)
                    if len(chain)!=(size+self.cluster_bytes-1)//self.cluster_bytes:
                        error("CHAIN","File size and allocated cluster count disagree",at//SECTOR)
                    self._owned.update(chain)
                self.entries[name]=Entry(name,at,attr,size,chain)
        for c,v in enumerate(self.fat[2:],2):
            if v not in (0,BAD) and c not in self._owned:
                error("ORPHAN",f"Unowned allocated cluster {c}; image requires independent review")
        self.entries=MappingProxyType(self.entries);self._slots=tuple(self._slots);self._owned=frozenset(self._owned)
    def _blocked(self,values):
        out=set(values)
        if any(type(x) is not int or not 0<=x<self.sectors for x in out):
            error("BOUNDS","Blocked sector outside image")
        return out
    @staticmethod
    def _check(offset,length,blocked,code):
        if length:
            for lba in range(offset//SECTOR,(offset+length-1)//SECTOR+1):
                if lba in blocked:error(code,"Sector is temporarily unavailable",lba)
    def cluster_lba(self,c):
        if not 2<=c<=self.max_cluster:error("CHAIN","Cluster outside the data area")
        return self.data_sector+(c-2)*self.spc
    def _chain(self,c):
        result=[];seen=set()
        while True:
            if not 2<=c<=self.max_cluster or c in seen:
                error("CHAIN","Invalid or cyclic cluster chain")
            seen.add(c);result.append(c);v=self.fat[c]
            if v==BAD:error("BAD_CLUSTER",f"Chain references bad cluster {c}",self.cluster_lba(c))
            if v>=EOC:return tuple(result)
            if v==0:error("CHAIN","Chain runs through free cluster",self.cluster_lba(c))
            c=v
    def names(self):
        return tuple(sorted(self.entries))
    def read(self,name,*,blocked_read=()):
        name,_=short_name(name)
        if name not in self.entries:error("NOT_FOUND","File does not exist")
        e=self.entries[name];denied=self._blocked(blocked_read);parts=[];remain=e.size
        for c in e.chain:
            o=self.cluster_lba(c)*SECTOR;n=min(remain,self.cluster_bytes)
            self._check(o,n,denied,"BLOCKED_READ");parts.append(self.image[o:o+n]);remain-=n
        return b"".join(parts)
    def save(self,name,payload,*,replace=False,blocked_write=()):
        name,encoded=short_name(name)
        if not isinstance(payload,bytes) or len(payload)>MAX_FILE:
            error("BOUNDS","Require immutable file bytes, at most 4 MiB")
        if type(replace) is not bool:error("INVALID","Replacement policy must be explicit boolean")
        old=self.entries.get(name)
        if old is not None and not replace:error("EXISTS","File already exists; explicit replacement required")
        if old is not None and old.attributes&1:error("READ_ONLY","File has FAT read-only attribute")
        if old is None and (len(self.entries)>=MAX_FILES or self._first_free is None):
            error("NO_SPACE","No free directory slot (root extension not enabled)")
        denied=self._blocked(blocked_write)
        if old is not None and self.read(name)==payload:return self.image
        need=(len(payload)+self.cluster_bytes-1)//self.cluster_bytes
        selected=[]
        if need:
            for c,v in enumerate(self.fat[2:],2):
                if v!=0:continue
                lba=self.cluster_lba(c)
                if any(x in denied for x in range(lba,lba+self.spc)):continue
                selected.append(c)
                if len(selected)==need:break
        if len(selected)!=need:error("NO_SPACE","Not enough independently usable free clusters")
        # Work only on private copy. Allocate a different chain even when
        # replacing; do not free original until new directory entry exists.
        b=bytearray(self.image);fat=list(self.fat)
        def put(o,data):
            self._check(o,len(data),denied,"BLOCKED_WRITE")
            b[o:o+len(data)]=data
        def putfat(c,value):
            for fo in self.fat_offsets:
                o=fo+c*4;raw=u32(b,o)
                put(o,struct.pack("<I",(raw&0xf0000000)|value))
            fat[c]=value
        for i,c in enumerate(selected):
            o=self.cluster_lba(c)*SECTOR
            part=payload[i*self.cluster_bytes:(i+1)*self.cluster_bytes]
            put(o,part.ljust(self.cluster_bytes,b"\0"))
            putfat(c,selected[i+1] if i+1<len(selected) else 0x0fffffff)
        if old is None:
            at,terminator=self._first_free
            ent=bytearray(32);ent[:11]=encoded;ent[11]=0x20
            # Valid deterministic laboratory date: 1980-01-01. Real host
            # service should assign actual time, not this fixed example.
            struct.pack_into("<H",ent,16,0x21);struct.pack_into("<H",ent,18,0x21)
            if terminator:
                i=self._slots.index(at)
                if i+1<len(self._slots):put(self._slots[i+1],b"\0")
        else:
            at=old.offset;ent=bytearray(b[at:at+32]);ent[11]|=0x20
        start=selected[0] if selected else 0
        struct.pack_into("<H",ent,20,start>>16);struct.pack_into("<H",ent,26,start&65535)
        struct.pack_into("<H",ent,22,0);struct.pack_into("<H",ent,24,0x21)
        struct.pack_into("<I",ent,28,len(payload));put(at,ent)
        if old:
            for c in old.chain:putfat(c,0)
        free=sum(v==0 for v in fat[2:])
        nxt=next((c for c,v in enumerate(fat[2:],2) if v==0),0xffffffff)
        for o in self.fsinfo_offsets:put(o+488,struct.pack("<II",free,nxt))
        result=bytes(b);check=Fat32Image(result)
        if check.read(name)!=payload:error("VERIFY","New image readback failed")
        return result


def import_into_atlas(fat_image,atlas_image,name,*,replace=False,blocked_read=()):
    """Translate a selected FAT32 root file into a fresh AtlasFS image."""
    from atlasfs import update_copy,FormatError
    canonical,_=short_name(name)
    data=Fat32Image(fat_image,blocked_read=blocked_read).read(canonical,blocked_read=blocked_read)
    try:return update_copy(atlas_image,{canonical:data},replace=replace)
    except FormatError as exc:error("ATLASFS",str(exc))

def export_from_atlas(atlas_image,fat_image,name,*,replace=False,blocked_write=()):
    """Translate a selected AtlasFS file into a fresh FAT32 image."""
    from atlasfs import parse_image,FormatError
    canonical,_=short_name(name)
    try:files={e.name:e.data for e in parse_image(atlas_image).entries}
    except FormatError as exc:error("ATLASFS",str(exc))
    if canonical not in files:error("NOT_FOUND","AtlasFS file does not exist")
    return Fat32Image(fat_image).save(canonical,files[canonical],replace=replace,blocked_write=blocked_write)


def read_image_file(path,limit):
    """Linux regular-file input only; pinned metadata before byte read."""
    from pathlib import Path
    from atlasfs import read_regular
    import stat
    p=Path(path);s=p.stat(follow_symlinks=False)
    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:
        error("INPUT","Expected a single-link regular image (never a device or symlink)")
    signature=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    return read_regular(p,limit,expected_signature=signature)

def publish_copy(path,data,validate):
    """Publish a verified complete regular image under a NEW filename.
    Local private/test directory only, no overwrite or device operation.
    Directory-sync failure after link is uncertain: inspect, don't replay.
    """
    import os,stat,secrets
    from pathlib import Path
    validate(data)
    p=Path(path)
    if not p.name or p.name in (".",".."):
        error("OUTPUT","Require a new regular filename")
    parent=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    stage=None;fd=-1;linked=False
    try:
        info=os.fstat(parent)
        if info.st_uid!=os.geteuid() or info.st_mode&0o022:
            error("OUTPUT","Output directory must be owned and not group/world writable")
        try:os.stat(p.name,dir_fd=parent,follow_symlinks=False)
        except FileNotFoundError:pass
        else:error("EXISTS","Output filename already exists; choose a fresh name")
        token=".fat32-copy-"+secrets.token_hex(16)
        fd=os.open(token,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=parent)
        stage=token
        with os.fdopen(fd,"w+b") as stream:
            fd=-1
            if stream.write(data)!=len(data):error("WRITE_IO","Short image write")
            stream.flush();os.fsync(stream.fileno());stream.seek(0)
            for off in range(0,len(data),1024*1024):
                if stream.read(min(1024*1024,len(data)-off))!=data[off:off+1024*1024]:
                    error("VERIFY","Staged image readback differs")
            if stream.read(1):error("VERIFY","Staged image has trailing bytes")
            original=os.fstat(stream.fileno())
        observed=os.stat(stage,dir_fd=parent,follow_symlinks=False)
        if (observed.st_dev,observed.st_ino,observed.st_size,observed.st_nlink)!=(original.st_dev,original.st_ino,len(data),1):
            error("VERIFY","Staged image identity changed")
        os.link(stage,p.name,src_dir_fd=parent,dst_dir_fd=parent,follow_symlinks=False);linked=True
        os.unlink(stage,dir_fd=parent);stage=None
        os.fsync(parent)
    except OSError as exc:
        if linked:error("UNKNOWN",f"Complete output may already exist; inspect before retry: {exc}")
        raise
    finally:
        if fd>=0:os.close(fd)
        if stage is not None:
            try:os.unlink(stage,dir_fd=parent)
            except FileNotFoundError:pass
        os.close(parent)

def main(argv=None):
    """PC image interchange only, not a physical mounting utility."""
    import argparse,json,sys
    from atlasfs import MAX_BYTES,FormatError,parse_image
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    ls=sub.add_parser("list",help="list supported root files of a FAT32 volume image");ls.add_argument("fat")
    imp=sub.add_parser("import",help="FAT32 file -> new AtlasFS regular image")
    imp.add_argument("fat");imp.add_argument("atlas");imp.add_argument("name");imp.add_argument("output");imp.add_argument("--replace",action="store_true",help="replace file within COPY only")
    exp=sub.add_parser("export",help="AtlasFS file -> new FAT32 regular image")
    exp.add_argument("atlas");exp.add_argument("fat");exp.add_argument("name");exp.add_argument("output");exp.add_argument("--replace",action="store_true",help="replace file within COPY only")
    a=p.parse_args(argv)
    try:
        f=read_image_file(a.fat,MAX_IMAGE)
        if a.action=="list":
            v=Fat32Image(f);print(json.dumps([{"name":n,"bytes":v.entries[n].size} for n in v.names()],indent=2));return 0
        av=read_image_file(a.atlas,MAX_BYTES)
        if a.action=="import":
            result=import_into_atlas(f,av,a.name,replace=a.replace);validator=parse_image
        else:
            result=export_from_atlas(av,f,a.name,replace=a.replace);validator=Fat32Image
        publish_copy(a.output,result,validator)
        print(f"Verified new regular image: {a.output}");return 0
    except (Fat32Error,FormatError,OSError) as exc:
        print(str(exc),file=sys.stderr);return 1
if __name__=="__main__":
    raise SystemExit(main())
