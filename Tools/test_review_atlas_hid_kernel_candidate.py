#!/usr/bin/env python3
"""Test the AFSM5 review's exact-delta and linked symbol gates."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from review_atlas_hid_kernel_candidate import (
    DELTA, DRIVER_FILES, LINKED_SYMBOLS, NEW_SYMBOL, source_delta, check_symbols, check_stage_diff
)
def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('unsafe review accepted')

def main():
    old = {'files':{n:'0'*64 for n in DRIVER_FILES},'boot_qualified':False}
    expected = {n:('1' if n in DELTA else '0')*64 for n in DRIVER_FILES}
    new = {'files':expected.copy(),'boot_qualified':False}
    assert set(source_delta(old,new,expected)) == DELTA
    cases = 1
    for name in sorted(DELTA):
        wrong = deepcopy(new)
        wrong['files'][name] = old['files'][name]
        reject(lambda:source_delta(old,wrong,expected))
        cases += 1
    wrong = deepcopy(new); wrong['boot_qualified'] = True
    reject(lambda:source_delta(old,wrong,expected)); cases += 1
    wrong = deepcopy(new); wrong['files']['Makefile'] = '2'*64
    reject(lambda:source_delta(old,wrong,wrong['files'])); cases += 1
    wrong = deepcopy(new); del wrong['files']['Kconfig']
    reject(lambda:source_delta(old,wrong,expected)); cases += 1
    def line(n,idx='2',bind='GLOBAL'):
        return f'  15:  00100100  24 FUNC {bind} DEFAULT {idx} {n}'
    linked = '\n'.join(line(s) for s in LINKED_SYMBOLS)
    legacy = '\n'.join(line(s) for s in LINKED_SYMBOLS if s != NEW_SYMBOL)
    check_symbols(legacy,linked); cases += 1
    for name in LINKED_SYMBOLS:
        reject(lambda:check_symbols(legacy,linked.replace(line(name),line(name,'UND'))))
        reject(lambda:check_symbols(legacy,linked.replace(line(name),line(name,'2','LOCAL'))))
        cases += 2
    reject(lambda:check_symbols(linked,linked)); cases += 1
    reject(lambda:check_symbols(legacy,linked+'\n'+line(NEW_SYMBOL))); cases += 1
    with TemporaryDirectory() as td:
        oldroot, newroot = Path(td)/'old',Path(td)/'new'
        paths = {'atlas16-source-manifest.json'} | {'drivers/fpga/atlas16/'+n for n in DELTA}
        for path in paths|{'unmodified.c'}:
            for root in (oldroot,newroot):
                dest=root/path; dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_text('new' if root==newroot and path in paths else 'prior')
        assert check_stage_diff(oldroot,newroot)==8; cases += 1
        (newroot/'unmodified.c').write_text('unexpected')
        reject(lambda:check_stage_diff(oldroot,newroot)); cases += 1
        (newroot/'unmodified.c').write_text('prior')
        (newroot/'extra').symlink_to('unmodified.c')
        reject(lambda:check_stage_diff(oldroot,newroot)); cases += 1
    print(f'PASS AFSM5 kernel review gates: {cases} cases')

if __name__ == '__main__':
    main()
