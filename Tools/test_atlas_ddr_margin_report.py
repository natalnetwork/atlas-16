#!/usr/bin/env python3
"""Parser negative controls: do not infer a passing timing margin from partial logs."""
import unittest
from atlas_ddr_margin import classify

def frames(n=4,missing=0):
    lines=[]
    for frame in range(1,n+1):
        color=int(frame in (2,3))
        pixels=345600 if color else 131072
        miss=missing if frame==3 else 0
        beats=172800 if color else 8192
        commands=5760 if color else 256
        lines.append(f"DDR FRAME {frame} mode={color} hits={pixels-miss} misses={miss} video_requests={commands} video_responses={beats} competitors=100/100 cycles=834132 native_reads=160540 model_checks=160540 delay=4")
        lines.append(f"SERVICE FRAME {frame} delay=4 wait_window=2 latency_min=6 latency_max=12 wait_max=2 wait_total=987 native_responses=160539 pcm_checks=3200 sprite_miss=0")
    return "\n".join(lines)+"\n"

PASS="PASS 720x480 DDR + PCM + SPRITES Q=32 raster_checks=6362865 pixels=953344 model_checks=160540 audio_beats=6420 samples=3202/3202/3202/3202 audio_checks=12808\n"
class MarginTests(unittest.TestCase):
    def test_pass(self):
        result=classify(frames()+PASS,0,4,2)
        self.assertEqual(result["verdict"],"PASS")
        self.assertEqual(result["frames"][2]["misses"],0)
    def test_miss(self):
        result=classify(frames(3,12)+"FATAL: fixture: stressed color must be miss-free and both competitors served check=2\n",1,4,2)
        self.assertEqual(result["verdict"],"VIDEO_DEADLINE")
        self.assertEqual(result["frames"][2]["misses"],12)
    def test_pcm(self):
        self.assertEqual(classify("FATAL: fixture: PCM underrun/fault under competing load\n",1,4,2)["verdict"],"PCM_DEADLINE")
    def test_alignment(self):
        evidence=frames()+''.join(f"ALIGN FRAME {i} align=1 actual={n} expected={n}\n" for i,n in enumerate((512,11040,11040,512),1))
        self.assertEqual(classify(evidence+PASS,0,4,2,True)["verdict"],"PASS")
        for damaged in (evidence.replace("actual=11040","actual=13680"),
                        evidence.replace("expected=11040","expected=13680"),
                        evidence.replace("align=1","align=0"),frames(),
                        evidence.replace("ALIGN FRAME 3","ALIGN FRAME 2")):
            self.assertEqual(classify(damaged+PASS,0,4,2,True)["verdict"],"UNEXPECTED_FAILURE")
    def test_mutants(self):
        for log,code,d,w in (
            (frames(3)+PASS,0,4,2), # partial frame accounting
            (frames()+PASS,1,4,2), # erroneous exit
            (frames()+PASS,0,4,3), # wrong service profile
            (frames()+PASS.replace("Q=32","Q=16"),0,4,2),
            (frames(3,12)+"FATAL: fixture: sprite color/tag independent scoreboard\n",1,4,2), # data mismatch not deadline
            (frames(3)+"FATAL: fixture: stressed color must be miss-free and both competitors served\n",1,4,2), # no actual missing pixels
            (frames()+PASS.replace("samples=3202/3202/3202/3202","samples=3202/1/3202/3202"),0,4,2),
            (frames()+PASS.replace("audio_checks=12808","audio_checks=1"),0,4,2),
            (frames()+PASS+"FATAL: another failure\n",0,4,2),
            (frames()+PASS.replace("pixels=953344","pixels=10"),0,4,2),
            (frames().replace("latency_max=12","latency_max=99")+PASS,0,4,2),
            (frames().replace("wait_max=2","wait_max=4")+PASS,0,4,2),
            (frames().replace("competitors=100/100","competitors=100/0")+PASS,0,4,2),
        ):
            with self.subTest(log=log[-150:],code=code,d=d,w=w):
                self.assertEqual(classify(log,code,d,w)["verdict"],"UNEXPECTED_FAILURE")

if __name__=="__main__":unittest.main()
