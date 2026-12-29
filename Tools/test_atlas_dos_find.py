"""AtlasDOS isolated native directory iterator, independently computed fixtures."""
import random,struct,sys,unittest
from pathlib import Path
from fnmatch import fnmatchcase
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from hackasm import first_pass,second_pass
from hack_ref import Hack

# Trusted operations: mount=5, unmount=6, owner teardown=4.
# Untrusted request data: OPEN=1, STEP=2, CLOSE=3.
OK,END,SCAN,BAD_MASK,BAD_HANDLE,NO_MOUNT,FULL,EXHAUSTED,BAD_REQUEST,CORRUPT=range(1,11)
def packed(name):
    return [len(name),*struct.unpack('<8H',name.encode().ljust(16,b'\0'))]
def matches(name,mask):
    return fnmatchcase(name,mask.upper()) or (mask.endswith('.*') and '.' not in name and fnmatchcase(name,mask[:-2].upper()))

def fixtures():
    names=sorted({'A','W','W.C','WORLD.BAS','WORK.TXT','W1.BAS','W2.BAS','README','ABCD0123456789XY','A-B_9.BAS','TEST1.C','TEST2.C','TEST123.C','A.B.C','B.BAS'}|{f'F{i:03}.BAS' for i in range(50)}|{f'F{i:03}.TMP' for i in range(50)})
    max_names=sorted([f'F{i:03}.BAS' if i%2 else f'F{i:03}.C' for i in range(256)])
    rows=[]
    def case(names,initial=0):
        seq=[];rows.append((names,initial,seq));return seq
    def add(seq,op,owner=0,token=0,count=0,mask='',status=OK,out=0,index=0,name=None):
        data=list(map(ord,mask)) if isinstance(mask,str) else mask
        assert len(data)<=21
        seq.append(([op,owner,token,count,len(data),*data[:20],*([0]*(20-len(data[:20])))],
                    [status,out,index,*(packed(name) if name else [0]*9)]))
    def iterate(seq,names,owner,token,mask):
        for i,n in enumerate(names):
            matched=matches(n,mask)
            add(seq,2,owner,token,status=OK if matched else SCAN,index=i if matched else 0,name=n if matched else None)
        add(seq,2,owner,token,status=END)
        add(seq,2,owner,token,status=END)
    s=case(names)
    add(s,1,1,mask='*',status=NO_MOUNT)
    add(s,5,count=len(names))
    add(s,1,1,mask='*.bas',out=1)
    add(s,1,2,mask='w*.*',out=2)
    add(s,1,1,mask='TEST?.C',out=3)
    add(s,1,3,mask='A*B*.*',out=4)
    add(s,1,3,mask='*',status=FULL)
    add(s,2,1,2,status=BAD_HANDLE);add(s,3,2,1,status=BAD_HANDLE)
    # Interleave two independent filters and leave the other cursors untouched.
    for i,n in enumerate(names):
        for who,tok,mask in [(1,1,'*.bas'),(2,2,'w*.*')]:
            hit=matches(n,mask);add(s,2,who,tok,status=OK if hit else SCAN,index=i if hit else 0,name=n if hit else None)
    add(s,2,1,1,status=END);add(s,2,2,2,status=END)
    iterate(s,names,1,3,'TEST?.C');iterate(s,names,3,4,'A*B*.*')
    add(s,3,1,1);add(s,3,1,1,status=BAD_HANDLE)
    add(s,1,4,mask='*.*',out=5);add(s,2,1,1,status=BAD_HANDLE)
    add(s,4,1);add(s,2,1,3,status=BAD_HANDLE);add(s,3,2,2)
    add(s,6);add(s,2,4,5,status=NO_MOUNT);add(s,5,count=len(names))
    add(s,2,4,5,status=BAD_HANDLE);add(s,1,4,mask='*',out=6)
    add(s,5,count=257,status=CORRUPT);add(s,2,4,6,status=NO_MOUNT)
    s=case(max_names);add(s,5,count=len(max_names));add(s,1,65535,mask='F*.BAS',out=1);iterate(s,max_names,65535,1,'F*.BAS')
    s=case([])
    add(s,5,count=0)
    for mask in ['', ' ', 'A/B', '[X]', 'A B','A\\B', 'A'*21, [0], [65535],[256], [128]]:
        add(s,1,9,mask=mask,status=BAD_MASK)
    add(s,1,0,mask='*',status=BAD_REQUEST);add(s,8,1,status=BAD_REQUEST)
    add(s,1,9,mask='*',out=1);add(s,2,9,1,status=END);add(s,3,9,0,status=BAD_HANDLE)
    s=case(names,65534);add(s,5,count=len(names));add(s,1,1,mask='*',out=65535)
    add(s,1,2,mask='*',status=EXHAUSTED);add(s,3,1,65535);add(s,1,1,mask='*',status=EXHAUSTED)
    add(s,5,count=len(names));add(s,1,1,mask='*',status=EXHAUSTED)
    # Different mask forms including 20-character patterns.
    s=case(names);add(s,5,count=len(names))
    for j,mask in enumerate(['w*.*','*.*','**.BAS','A*B*.*','?.C','ABCD0123456789XY','*0*?*.TMP','*'*20,'ZZZZ.*'],1):
        add(s,1,8,mask=mask,out=j);iterate(s,names,8,j,mask);add(s,3,8,j)
    return rows

def assembled(*,fast_decode=True):
    from atlas_dos_find import source
    lines=source(fast_decode=fast_decode).splitlines();labels=first_pass(lines);words=[int(x,2) for x in second_pass(lines,labels)]
    return words,labels

class Guarded(Hack):
    def read(self,a):
        assert 32<=a<=120 or 256<=a<384 or 6912<=a<9216,(self.pc,'read',a)
        return super().read(a)
    def write(self,a,v):
        assert 59<=a<=120 or 256<=a<384,(self.pc,'write',a)
        return super().write(a,v)

class TestNativeFind(unittest.TestCase):
    def test_actual_validated_cache_producer(self):
        import tempfile
        from build_atlas_os_boot import build_boot
        from atlasfs import build_image
        words,l=assembled()
        names=['A','REPORT.TXT','TEST1.BAS','TEST2.BAS','Z']
        image=build_image({name:b'X' for name in names})
        header=struct.unpack_from('<256H',image)
        with tempfile.TemporaryDirectory() as td:
            build_boot(td,shell_dir=True,native_dir_glob=True)
            base=Path(td)
            parser=[int(x,16) for x in (base/'atlas_boot.hex').read_text().splitlines()]
            labels=first_pass((base/'atlas_boot.asm').read_text().splitlines())
            for corrupt in (False,True):
                producer=Hack()
                producer.ram[44]=7
                producer.ram[45:50]=[header[4],header[6],header[7],header[8],header[9]]
                producer.ram[54:58]=[1,header[7],header[8],0]
                producer.ram[244]=6912
                for lba in range(1,header[6]+1):
                    producer.ram[3840:4096]=struct.unpack_from('<256H',image,lba*512)
                    if corrupt:producer.ram[3855]=1 # reserved field
                    producer.pc=labels['DIR_PARSE']
                    for _ in range(200000):
                        producer.step(parser[producer.pc])
                        if producer.pc in (labels['DIR_SUBMIT'],labels['KEY_POLL']):break
                    else:self.fail('parser bound')
                    if producer.pc==labels['KEY_POLL']:break
                guest=Guarded()
                guest.ram[6912:9216]=producer.ram[6912:9216]
                if not corrupt:
                    self.assertEqual((producer.ram[44],producer.ram[245]),(8,len(names)))
                    self.assertEqual(guest.ram[6912:6912+9*len(names)],[w for n in names for w in packed(n)])
                    req=[5,0,0,len(names),0]+[0]*20
                    self._call(guest,words,l,req,[OK]+[0]*11)
                    req=[1,19,0,0,5]+list(map(ord,'*.BAS'))+[0]*15
                    self._call(guest,words,l,req,[OK,1]+[0]*10)
                    for i,n in enumerate(names):
                        req=[2,19,1,0,0]+[0]*20
                        want=[OK,0,i,*packed(n)] if matches(n,'*.BAS') else [SCAN]+[0]*11
                        self._call(guest,words,l,req,want)
                else:
                    self.assertEqual((producer.ram[44],producer.ram[245]),(4,0))
                    self._call(guest,words,l,[6,0,0,0,0]+[0]*20,[OK]+[0]*11)
                    self._call(guest,words,l,[1,19,0,0,1,42]+[0]*19,[NO_MOUNT]+[0]*11)

    def _call(self,m,words,l,req,want):
        m.ram[32:57]=req;m.pc=l['DOS_CALL']
        for i in range(30000):
            m.step(words[m.pc])
            if m.pc==l['DOS_RETURN']:break
        else:self.fail(('timeout',req))
        self.assertEqual(m.ram[59:71],want,(req,want))
        return i+1

    def test_malformed_cache_length_fail_closed(self):
        words,l=assembled();m=Guarded()
        m.ram[6912:6921]=packed('A')
        self._call(m,words,l,[5,0,0,1,0]+[0]*20,[OK]+[0]*11)
        self._call(m,words,l,[1,1,0,0,1,42]+[0]*19,[OK,1]+[0]*10)
        m.ram[6912]=17
        self._call(m,words,l,[2,1,1,0,0]+[0]*20,[CORRUPT]+[0]*11)
        self._call(m,words,l,[2,1,1,0,0]+[0]*20,[NO_MOUNT]+[0]*11)
        self.assertEqual(m.ram[72:75],[1,0,0])
        self.assertEqual(m.ram[256],0)
        m.ram[6912:6921]=packed('AB')
        m.ram[6913] |= 0x8000
        self._call(m,words,l,[5,0,0,1,0]+[0]*20,[OK]+[0]*11)
        self._call(m,words,l,[1,1,0,0,1,42]+[0]*19,[OK,2]+[0]*10)
        self._call(m,words,l,[2,1,2,0,0]+[0]*20,[CORRUPT]+[0]*11)
        self.assertEqual(m.ram[72:75],[2,0,0])
    def run_vectors(self,fast_decode):
        words,l=assembled(fast_decode=fast_decode);steps=0;calls=0
        for names,initial,seq in fixtures():
            m=Guarded();m.ram[:]=[0xdead]*16384;m.ram[72:75]=[initial,0,0];m.ram[256:384]=[0]*128
            for i,n in enumerate(names):m.ram[6912+9*i:6921+9*i]=packed(n)
            cache=m.ram[6912:9216]
            for inp,out in seq:
                m.ram[32:57]=inp;m.pc=l['DOS_CALL']
                for i in range(30000):
                    m.step(words[m.pc])
                    if m.pc==l['DOS_RETURN']:break
                else:self.fail(('timeout',inp))
                self.assertEqual(m.ram[59:71],out,(inp,out))
                self.assertEqual(m.ram[6912:9216],cache)
                self.assertEqual(m.ram[32:57],inp)
                steps+=i+1;calls+=1
        return calls,steps,len(words)

    def test_native(self):
        calls,fast,size=self.run_vectors(True)
        baseline_calls,baseline,base_size=self.run_vectors(False)
        self.assertEqual(calls,baseline_calls)
        self.assertLess(fast*3,baseline)
        print('PASS native isolated AtlasDOS',calls,'calls,',fast,'vs',baseline,'Hack instructions,',size,'vs',base_size,'ROM words')

if __name__=='__main__':unittest.main()
