"""Independent per-pixel oracle versus bounded packed-word/blitter planner."""
import random,unittest
try:from atlas_graphics import Rect, plan_fill, pixel_word, rgb332, LEGACY, WIDE_720
except ImportError: Rect=plan_fill=pixel_word=rgb332=None

class GraphicsTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(plan_fill,'graphics planner missing')
    def assert_fill(self,base,rect,color,clip=None,geometry=LEGACY):
        plan=plan_fill(base,rect,color,clip,geometry)
        # One surface plus guard words. Execute actual word plan semantics,
        # not clipping logic from the planner. Deterministic dirty bytes.
        before=bytearray((i*37+17)&255 for i in range(geometry.width*geometry.height))
        actual=bytearray(before)
        def byte_offset(addr):
            self.assertTrue(base<=addr<base+geometry.row_words*geometry.height)
            return 2*(addr-base)
        if plan.edge:
            e=plan.edge
            for y in range(e.height):
                offset=byte_offset(e.word+y*geometry.row_words)
                actual[offset+1]=e.color
        if plan.blit:
            b=plan.blit
            self.assertTrue(1<=b.width<=geometry.width and 1<=b.height<=geometry.height)
            for y in range(b.height):
                addr=b.word+y*geometry.row_words
                for x in range(b.width):
                    offset=byte_offset(addr+x//2)
                    actual[offset+x%2]=b.color
        # Direct independent raster oracle; byte layout high then low pixel.
        expected=before[:]
        for y in range(geometry.height):
            if not rect.y<=y<rect.y+rect.h or (clip and not clip.y<=y<clip.y+clip.h):continue
            for x in range(geometry.width):
                if rect.x<=x<rect.x+rect.w and (clip is None or clip.x<=x<clip.x+clip.w):
                    expected[y*geometry.width+x]=color
        self.assertEqual(actual,expected)
    def test_exact_addresses(self):
        for base in (0x10000,0x20000):
            self.assertEqual(pixel_word(base,0,0),(base,True,base>>12,0x7000))
            self.assertEqual(pixel_word(base,1,0),(base,False,base>>12,0x7000))
            self.assertEqual(pixel_word(base,511,255),(base+65535,False,(base+65535)>>12,0x7fff))
            self.assertEqual(pixel_word(base,0,16),(base+4096,True,(base+4096)>>12,0x7000))
            p=plan_fill(base,Rect(3,15,4,2),0x6a)
            self.assertEqual((p.edge.word,p.edge.height,p.edge.color),(base+15*256+1,2,0x6a))
            self.assertEqual((p.blit.word,p.blit.width,p.blit.height,p.blit.color),(base+15*256+2,3,2,0x6a))
            p=plan_fill(base,Rect(511,255,1,1),255)
            self.assertIsNotNone(p.edge);self.assertIsNone(p.blit)
    def test_rgb(self):
        for r,g,b,value in [(255,0,0,224),(0,255,0,28),(0,0,255,3),(255,255,255,255),(31,31,63,0),(32,32,64,37)]:
            self.assertEqual(rgb332(r,g,b),value)
    def test_all_edges(self):
        for base in (0x10000,0x20000):
            for r in [Rect(0,0,512,256),Rect(511,255,1,1),Rect(510,255,1,1),Rect(0,15,512,2),
                      Rect(-32768,-32768,32767,32767),Rect(-2,-3,6,6),Rect(510,254,32767,32767),
                      Rect(32767,0,32767,1),Rect(0,0,0,5),Rect(1,1,1,1),Rect(3,15,4,2)]:
                self.assert_fill(base,r,175)
    def test_differential_random(self):
        rng=random.Random(16)
        for _ in range(100):
            rect=Rect(rng.randrange(-600,700),rng.randrange(-300,350),rng.randrange(0,900),rng.randrange(0,500))
            clip=Rect(rng.randrange(-100,600),rng.randrange(-50,300),rng.randrange(0,700),rng.randrange(0,350))
            self.assert_fill(rng.choice((0x10000,0x20000)),rect,rng.randrange(256),clip)
    def test_wide_geometry(self):
        a,b=WIDE_720.bases
        self.assertLess(a+WIDE_720.row_words*WIDE_720.height,b+1)
        for base in (a,b):
            self.assertEqual(pixel_word(base,719,479,WIDE_720),
                 (base+172799,False,(base+172799)>>12,0x7000+((base+172799)&0xfff)))
            for r in (Rect(0,0,720,480),Rect(719,479,1,1),Rect(718,479,2,1),
                      Rect(-3,-2,30,20),Rect(701,460,40,40),Rect(3,15,4,2)):
                self.assert_fill(base,r,0x9a,geometry=WIDE_720)
        with self.assertRaises(ValueError):pixel_word(0x20000,0,0,WIDE_720)
        with self.assertRaises(ValueError):pixel_word(a,720,479,WIDE_720)
        with self.assertRaises(ValueError):pixel_word(a,719,480,WIDE_720)
    def test_native_854_geometry(self):
        from atlas_graphics import NATIVE_854
        a,b=NATIVE_854.bases
        self.assertEqual((NATIVE_854.width,NATIVE_854.height,NATIVE_854.row_words),(854,480,427))
        self.assertEqual((a,b),(0x40000,0x80000))
        span=204960
        self.assertLessEqual(span,a)
        self.assertLessEqual(a+span,b)
        self.assertLessEqual(b+span,0x100000)
        for base in (a,b):
            self.assertEqual(pixel_word(base,853,479,NATIVE_854),
                (base+span-1,False,(base+span-1)>>12,0x7000+((base+span-1)&0xfff)))
            self.assertEqual(pixel_word(base,0,1,NATIVE_854),(base+427,True,(base+427)>>12,0x7000+427))
            # Row 9 contains the first bank boundary after base.
            self.assertEqual(pixel_word(base,505,9,NATIVE_854),(base+4095,False,(base+4095)>>12,0x7fff))
            self.assertEqual(pixel_word(base,506,9,NATIVE_854),(base+4096,True,(base+4096)>>12,0x7000))
            for rect in (Rect(0,0,854,480),Rect(853,479,1,1),Rect(852,479,1,1),
                         Rect(852,479,32767,32767),Rect(505,9,4,2),Rect(-5,-3,14,12),
                         Rect(-32768,-32768,32767,32767),Rect(32767,0,32767,1)):
                self.assert_fill(base,rect,0x9a,geometry=NATIVE_854)
            for rect,clip in ((Rect(0,0,854,480),Rect(853,479,1,1)),
                              (Rect(0,0,854,480),Rect(1,1,851,477)),
                              (Rect(-3,-3,500,500),Rect(600,200,254,280))):
                self.assert_fill(base,rect,0x37,clip,geometry=NATIVE_854)
        for base in (0,0x10000,0x40001,0x720a0,0x100000):
            with self.assertRaises(ValueError):pixel_word(base,0,0,NATIVE_854)
        with self.assertRaises(ValueError):pixel_word(a,854,479,NATIVE_854)
        with self.assertRaises(ValueError):pixel_word(a,853,480,NATIVE_854)
        with self.assertRaises(ValueError):pixel_word(a,0,0,LEGACY)
        rng=random.Random(854)
        for _ in range(60):
            r=Rect(rng.randrange(-900,1000),rng.randrange(-500,600),rng.randrange(1100),rng.randrange(700))
            clip=Rect(rng.randrange(-200,900),rng.randrange(-100,500),rng.randrange(900),rng.randrange(500))
            self.assert_fill(rng.choice((a,b)),r,rng.randrange(256),clip,geometry=NATIVE_854)
    def test_rejects_bad_inputs(self):
        for base,rect,c in [(0,Rect(0,0,1,1),1),(0x10001,Rect(0,0,1,1),1),
                             (0x10000,Rect(32768,0,1,1),1),(0x10000,Rect(0,0,-1,1),1),
                             (0x10000,Rect(0,0,32768,1),1),(0x10000,Rect(0,0,1,1),256)]:
            with self.assertRaises(ValueError):plan_fill(base,rect,c)
        for x,y in [(-1,0),(512,0),(0,256)]:
            with self.assertRaises(ValueError):pixel_word(0x10000,x,y)
        with self.assertRaises(ValueError):rgb332(-1,0,0)
        with self.assertRaises(ValueError):plan_fill(0x10000,Rect(0,0,1,1),0,Rect(0,0,1,-1))
if __name__=='__main__':unittest.main()
