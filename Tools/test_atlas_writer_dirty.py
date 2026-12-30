"""Differential replay of actual native ROM frames; fixture-only oracle."""
import hashlib,json,sys,unittest
from dataclasses import replace
from pathlib import Path
from atlas_writer_dirty import Frame, Receipt, plan, replay, stage_repair, caret_words, NWORDS

CAP=Path(sys.argv[1])
REPORT=Path(sys.argv[2]) if len(sys.argv)>2 else None
sys.argv=[sys.argv[0]]

def raw(i,kind):
    b=(CAP/f'{i}.{kind}').read_bytes()
    assert len(b)==NWORDS*2
    return tuple(int.from_bytes(b[j:j+2],'little') for j in range(0,len(b),2))

class TestDirty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=json.loads((CAP/'frames.json').read_text())
        cls.frames=[Frame.from_capture(x) for x in cls.meta]
        cls.front=[raw(i,'front') for i in range(len(cls.meta))]
        cls.paper=[raw(i,'paper') for i in range(len(cls.meta))]
        cls.back=[raw(i,'back') for i in range(len(cls.meta))]
        cls.receipts=[Receipt.capture(f,i+1,1,cls.paper[i]) for i,f in enumerate(cls.frames)]

    def candidate(self,i):
        return plan(self.receipts[i-2],self.receipts[i-1],self.frames[i],
                    epoch=1,target_generation=i-1,front_generation=i,
                    drained=True)

    def test_actual_native_surfaces(self):
        accepted=[];ledger=[]
        for i in range(2,len(self.frames)):
            self.assertEqual(self.back[i-1],self.front[i-2])
            p=self.candidate(i)
            entry=dict(frame=i,event=self.meta[i]['name'],target=self.frames[i].target,rect=self.frames[i].rect,
                       full_render_cycles=self.meta[i]['cycles'],full_render_blits=self.meta[i]['blits'],
                       decision='full' if p is None else 'partial' if p else 'present-only',
                       hashes={k:hashlib.sha256((CAP/f'{i}.{k}').read_bytes()).hexdigest() for k in ('front','back','paper')})
            ledger.append(entry)
            if p is None: continue
            entry['repair_word_operations']=len(p)
            accepted.append(i)
            reconstructed=replay(self.back[i-1],p)
            self.assertEqual(reconstructed,self.front[i])
            permitted=set(caret_words(self.frames[i-2].rect))|set(caret_words(self.frames[i].rect))
            for addr,(a,b) in enumerate(zip(self.back[i-1],reconstructed)):
                if a!=b:self.assertIn(addr,permitted)
            # Byte-level exact neighbor preservation, including odd x and glyph intersections.
            for addr,(a,b) in enumerate(zip(self.back[i-1],reconstructed)):
                mask=caret_words(self.frames[i-2].rect).get(addr,0)|caret_words(self.frames[i].rect).get(addr,0) if addr in permitted else 0
                self.assertEqual((a^b)&(~mask&65535),0)
            self.assertLessEqual(len(p),128)
        self.assertEqual(accepted,[5,6,7,8,12,13])
        self.assertEqual(self.candidate(6),())
        self.assertEqual(self.candidate(13),())
        evidence=dict(schema='atlas-writer-dirty-functional-v1',
           measurement='actual full native ROM functional guest counts; separate reference patch replay, no timed partial render',
           capture_count=len(self.frames),full_word_comparisons_per_replay=NWORDS,rows=ledger)
        pinned=Path(__file__).resolve().parents[1]/'Spec/atlas_writer_dirty_functional_v1.json'
        self.assertEqual(json.loads(json.dumps(evidence)),json.loads(pinned.read_text()),'fixed functional ledger drift')
        if REPORT:REPORT.write_text(json.dumps(evidence,indent=2)+'\n')

    def test_alternating_repair_receipts(self):
        # Actual back/front state is carried through a sequence of
        # partial publications; no oracle paper consulted for the next
        # underlay except on a deliberately forced full render.
        old=self.receipts[0]; active=self.receipts[1]
        pixels={old.frame.target:self.front[0],active.frame.target:self.front[1]}
        accepted=[]
        for i in range(2,len(self.frames)):
            f=self.frames[i]
            p=plan(old,active,f,epoch=1,target_generation=old.generation,
                   front_generation=active.generation,drained=True)
            if p is None:
                next_receipt=self.receipts[i];next_pixels=self.front[i]
            else:
                next_pixels,next_receipt=stage_repair(pixels[f.target],p,old,f,i+1,1)
                # Isolated fixture acknowledges here. Production must
                # not publish this receipt before successful PRESENT.
                accepted.append(i)
                self.assertEqual(next_receipt,self.receipts[i])
                self.assertEqual(next_pixels,self.front[i])
            pixels[f.target]=next_pixels
            self.assertEqual(pixels[active.frame.target],self.back[i])
            old,active=active,next_receipt
        self.assertEqual(accepted,[5,6,7,8,12,13])

    def test_fail_closed(self):
        a,b,c=self.receipts[3],self.receipts[4],self.frames[5]
        for kw in ({'epoch':2},{'target_generation':3},{'front_generation':4},{'drained':False}):
            args=dict(epoch=1,target_generation=4,front_generation=5,drained=True);args.update(kw)
            self.assertIsNone(plan(a,b,c,**args))
        args=dict(epoch=1,target_generation=4,front_generation=5,drained=True)
        for bad in (replace(a,epoch=2),replace(a,generation=3),replace(a,underlay=()),replace(a,underlay=((0,65535,65535),)),replace(a,frame=replace(a.frame,target=b.frame.target))):
            self.assertIsNone(plan(bad,b,c,**args))
        for bad in (replace(c,top=1),replace(c,font=c.font[:-1]+(0x1234,)),replace(c,menu=1),replace(c,syntax=1),replace(c,identity=1),replace(c,mode=1),replace(c,quarantine=1),replace(c,rect=(853,479,2,17)),replace(c,rect=(-1,0,2,17)),replace(c,rect=(32767,32767,2,17)),replace(c,rect=(36,66,2,17)),replace(c,target=b.frame.target),replace(c,frame=c.frame[:-1]+(99,))):
            self.assertIsNone(plan(a,b,bad,**args))

    def test_masks_and_limits(self):
        self.assertEqual(caret_words((0,0,2,1)),{0:65535})
        self.assertEqual(caret_words((1,0,2,1)),{0:255,1:65280})
        self.assertEqual(caret_words((852,479,2,1)),{NWORDS-1:65535})
        self.assertEqual(caret_words((505,9,2,1)),{4095:255,4096:65280})
        for r in ((853,479,2,1),(0,480,2,1),(-1,0,2,1),(0,0,2,33),(32767,0,2,1)):
            with self.assertRaises(ValueError):caret_words(r)

if __name__=='__main__':unittest.main()
