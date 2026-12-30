"""End-to-end test of the fixture target selector using actual linked binaries."""
import argparse
import subprocess
import struct
import tempfile
from pathlib import Path
from ne2000_host_test_target import ARM_FLAGS, verify_arm_executable, test_command, target_flags

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cc',required=True,help='ARMv7 Linux hard-float compiler executable')
    p.add_argument('--qemu-arm',required=True)
    p.add_argument('--native-cc',default='gcc')
    a=p.parse_args()
    checks=0
    with tempfile.TemporaryDirectory(prefix='atlas-target-check-') as td:
        d=Path(td);c=d/'fixture.c'
        c.write_text('#include <stdio.h>\nint main(void){puts("ATLAS-ARM-FIXTURE");return 0;}\n')
        def compile(cc,flags,name):
            out=d/name
            subprocess.run([cc,*flags,str(c),'-o',str(out)],check=True)
            return out
        arm=compile(a.cc,ARM_FLAGS,'static-arm')
        dynamic=compile(a.cc,ARM_FLAGS[1:],'dynamic-arm')
        native=compile(a.native_cc,(), 'native')
        assert verify_arm_executable(arm)==arm;checks+=1
        assert subprocess.check_output(test_command(a,arm),text=True,timeout=10)=='ATLAS-ARM-FIXTURE\n';checks+=1
        data=arm.read_bytes()
        phoff=struct.unpack_from('<I',data,28)[0]
        def mutated(off,fmt,v,name):
            out=d/name;b=bytearray(data);struct.pack_into(fmt,b,off,v);out.write_bytes(b);return out
        truncated=d/'truncated';truncated.write_bytes(data[:55])
        malformed=d/'not-elf';malformed.write_bytes(b'not elf')
        cases=[native,dynamic,truncated,malformed,
               mutated(18,'<H',62,'wrong-machine'),
               mutated(36,'<I',0x05000200,'soft-float'),
               mutated(36,'<I',0x04000400,'wrong-eabi'),
               mutated(16,'<H',1,'object-not-executable'),
               mutated(28,'<I',0xFFFFFFFF,'bad-phoff'),
               mutated(42,'<H',31,'bad-phsize'),
               mutated(44,'<H',0,'no-phdr'),
               mutated(phoff,'<I',3,'interpreter'),
               mutated(phoff,'<I',2,'dynamic-segment')]
        for candidate in cases:
            try:
                test_command(a,candidate)
            except ValueError:
                checks+=1
            else:
                raise AssertionError(f'incompatible artifact accepted: {candidate.name}')
        # Native mode is independent and must retain its sanitizer flags.
        native_mode=argparse.Namespace(qemu_arm=None,sanitize=True)
        assert target_flags(p,native_mode)==['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'];checks+=1
        assert test_command(native_mode,native,'arg')==[str(native),'arg'];checks+=1
    print(f'PASS target selector {checks} checks; actual static ARM executable ran, incompatible artifacts refused before runner')

if __name__=='__main__':main()
