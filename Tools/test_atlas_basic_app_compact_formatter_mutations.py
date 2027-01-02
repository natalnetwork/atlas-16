"""Executing weakened formatter variants are detected by signed/unsigned tests."""
import importlib.util,tempfile
from pathlib import Path
from atlas_app import AppMachine,AppError,TEXT
from test_atlas_basic_app_compact_formatter import source,signed
from test_atx3_native_event import ROOT
def main():
    s=(ROOT/'Software/sdk/atlas_basic_app.py').read_text()
    variants=[
        ('missing residue bias','self.load(residue);self.push(0x8000);self.xor();self.store(residue)\n            self.push(10000^0x8000)',
         'self.load(residue);self.store(residue)\n            self.push(10000^0x8000)'),
        ('no required units zero','more=self.jump_if_zero();append_digit();finished=self.jump();self.patch(more)','more=self.jump_if_zero();finished=self.jump();self.patch(more)'),
        ('skip hundreds power','self.patch(high_second);self.push(100^0x8000)','self.patch(high_second);self.push(10^0x8000)'),
        ('subtract biased power','self.load(residue);self.load(power);self.push(0x8000);self.xor();self.sub();self.store(residue)',
         'self.load(residue);self.load(power);self.sub();self.store(residue)'),
    ]
    with tempfile.TemporaryDirectory() as td:
        for i,(name,old,new) in enumerate(variants):
            assert s.count(old)==1,name
            path=Path(td)/f'm{i}.py';path.write_text(s.replace(old,new))
            spec=importlib.util.spec_from_file_location(f'm{i}',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
            rejected=False
            for v in (0,1,100,9999,32768,65535):
                raw=m.compile_app(source(v),compact_formatter=True)
                try:a=AppMachine(raw,TEXT)
                except AppError:rejected=True;break
                if [l.text for l in a.frame.labels]!=[str(signed(v)),str(v),str(signed(v))]:
                    rejected=True;break
            assert rejected,name
            print('PASS compiling mutation rejected:',name)
        fast_variants=[
            ('fast missing bias','if self.fast_formatter:\n                # Bias once:', 'if False:\n                # Bias once:'),
            ('fast double bias','if not self.fast_formatter:self.push(0x8000);self.xor()', 'self.push(0x8000);self.xor()'),
        ]
        for i,(name,old,new) in enumerate(fast_variants):
            assert s.count(old)==1,name
            path=Path(td)/f'f{i}.py';path.write_text(s.replace(old,new))
            spec=importlib.util.spec_from_file_location(f'f{i}',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
            rejected=False
            for v in (0,1,100,9999,32768,65535):
                raw=m.compile_app(source(v),fast_formatter=True)
                try:a=AppMachine(raw,TEXT)
                except AppError:rejected=True;break
                if [l.text for l in a.frame.labels]!=[str(signed(v)),str(v),str(signed(v))]:
                    rejected=True;break
            assert rejected,name
            print('PASS compiling mutation rejected:',name)
if __name__=='__main__':main()
