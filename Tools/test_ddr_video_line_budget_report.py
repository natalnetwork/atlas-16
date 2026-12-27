#!/usr/bin/env python3
"""Negative controls for test evidence; deadline misses are not a pass."""
import unittest
from test_ddr_video_line_budget import classify

PASS="LINE BUDGET profile=60 D=4 W=2 load=2 rows=720 ontime=720 complete=720 missed=0 slack_min=10 late_max=0 video_req=14400 video_words=460800 video_native=28800 blit_done=10000 blit_writes=10001 blit_irq=0 cpu_reads=10000 sprite_words=2048 pcm_checks=3200 latency=6..12 cycles=833334\n"
FAIL=PASS.replace("ontime=720 complete=720 missed=0 slack_min=10 late_max=0 video_req=14400 video_words=460800 video_native=28800","ontime=2 complete=464 missed=718 slack_min=-284256 late_max=284256 video_req=9295 video_words=297424 video_native=18590")
CASE=(60,4,2,2)
class ParserTests(unittest.TestCase):
    def test_pass(self):self.assertEqual(classify(PASS,0,CASE)['verdict'],'LINE_PASS')
    def test_deadline(self):self.assertEqual(classify(FAIL,0,CASE)['verdict'],'LINE_DEADLINE')
    def test_backend(self):
        self.assertEqual(classify("LINE BACKEND prefetch=1\n"+PASS,0,CASE,True)['prefetch'],True)
        for log in (PASS,"LINE BACKEND prefetch=0\n"+PASS,"LINE BACKEND prefetch=1\nLINE BACKEND prefetch=1\n"+PASS):
            with self.assertRaises(ValueError):classify(log,0,CASE,True)
    def test_slots(self):
        log="LINE BACKEND prefetch=1\nLINE BUFFER slots=3\n"+PASS
        self.assertEqual(classify(log,0,CASE,True,3)['slots'],3)
        for bad in (log.replace("slots=3","slots=2"),log.replace("LINE BUFFER slots=3\n","")):
            with self.assertRaises(ValueError):classify(bad,0,CASE,True,3)
    def test_fallback(self):
        case=(54,4,2,2)
        log=PASS.replace("profile=60","profile=54").replace("rows=720 ontime=720 complete=720","rows=480 ontime=480 complete=480").replace("video_req=14400 video_words=460800 video_native=28800","video_req=6720 video_words=204960 video_native=13260")
        self.assertEqual(classify(log,0,case)['verdict'],'LINE_PASS')
        with self.assertRaises(ValueError):classify(log.replace("video_native=13260","video_native=12960"),0,case)
    def test_mutants(self):
        for log,code,case in (
            (PASS,1,CASE),(PASS+PASS,0,CASE),(PASS+"FATAL: other\n",0,CASE),
            (PASS.replace("video_native=28800","video_native=14400"),0,CASE),
            (PASS.replace("video_words=460800","video_words=460799"),0,CASE),
            (PASS.replace("missed=0","missed=1"),0,CASE),
            (PASS.replace("slack_min=10","slack_min=-1"),0,CASE),
            (PASS.replace("blit_writes=10001","blit_writes=9999"),0,CASE),
            (PASS.replace("sprite_words=2048","sprite_words=0"),0,CASE),
            (PASS.replace("pcm_checks=3200","pcm_checks=0"),0,CASE),
            (PASS.replace("latency=6..12","latency=6..13"),0,CASE),
            (PASS,0,(60,5,2,2)),
            (PASS.replace("cycles=833334","cycles=833333"),0,CASE)
        ):
            with self.subTest(log=log,code=code,case=case):
                with self.assertRaises(ValueError):classify(log,code,case)
if __name__=='__main__':unittest.main()
