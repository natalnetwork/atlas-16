#!/usr/bin/env python3
"""Actual offline 0.7 browser guest, all nine programs plus fresh dynamic array."""
import argparse
from pathlib import Path
from test_basic_compiler06_browser import run,CASES
SHA='b3318ed93a602ac3482524acf10f22dc584da7596dee2f9a3b5bcd8fdb8c6a89'
KIT='Atlas-BASIC-Compiler-0.7-Testkit/'
ARRAY_CASES=CASES+[
 ('BCARRAY',55,b'Squares:\n0\n1\n4\n9\n16\n25\nSum:\n55\n'),
 ('BCARRERR',None,None),
]
CUSTOM='DIM A(3)\nFOR I = 0 TO 2\nA(I)=I*20+10\nPRINT A(I)\nNEXT I\nEXIT 42\n'
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('archive',type=Path);a.add_argument('chrome',type=Path);args=a.parse_args()
 run(args.archive,args.chrome,expected_sha=SHA,prefix=KIT,cases=ARRAY_CASES,program=CUSTOM)
