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
