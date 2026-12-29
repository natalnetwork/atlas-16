"""Native assembled shell DIR masks, cache immutability and paged output."""
from pathlib import Path
import tempfile,random
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_console_oracle import ConsoleOracle
from test_atlas_shell_oracle import tick,screen_text
from test_atlas_shell_fs_oracle import command
from test_atlas_shell_dir_oracle import install_cache,finish
from fnmatch import fnmatchcase

def expected(names,mask):
    mask=mask.upper()
    return [n for n in names if fnmatchcase(n,mask) or
            (mask.endswith(".*") and "." not in n and fnmatchcase(n,mask[:-2]))]

def main():
    with tempfile.TemporaryDirectory() as d:
        build_boot(d,shell_dir=True,native_dir_glob=True)
        words=[int(line,16) for line in (Path(d)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(d)/"atlas_boot.asm").read_text().splitlines())
        count=0
        names=sorted({'A','W','W.C','WORLD.BAS','WORK.TXT','W1.BAS','W2.BAS',
                      'README','A.BAS','Z.C','A.B.C','B.BAS','TEST1.C','TEST2.C',
                      'TEST123.C','A-B_9.BAS','ABCD0123456789XY'}|
                     {f'F{i:03}.BAS' for i in range(55)}|
                     {f'F{i:03}.TMP' for i in range(55)})
        for plus in (False,True):
            m=ConsoleOracle(plus);m.ram[20]=2 if plus else 1;tick(m,words,labels)
            install_cache(m,names);snapshot=m.ram[6912:9216]
            for mask in ['*.bas','w*.*','TEST?.C','*.*','A*B*.*','*','?.C','A.B.C','W','ABCD0123456789XY','**.BAS','*0*?*.TMP']:
                wanted=expected(names,mask)
                command(m,words,labels,'dir '+mask);count+=1
                finish(m,words,labels,count,16)
                for first in range(0,len(wanted),16):
                    if first:
                        command(m,words,labels,'MORE');count+=1
                        finish(m,words,labels,count,16)
                    page=wanted[first:first+16]
                    for i,n in enumerate(page):
                        try:screen_text(m,i,0,n)
                        except AssertionError:
                            from atlas_console_font import font_words
                            a=m.active(); font=font_words(); rows=["".join(next((chr(c) for c in range(32,128) if all(a[(32+r*8+y)*32+x]==font[(c-32)*8+y] for y in range(8))),"?") for x in range(32)).rstrip() for r in range(19)]
                            raise AssertionError((mask,first,wanted,rows,m.ram[13995:14000],m.ram[13763:13779]))
                    if first+16<len(wanted):screen_text(m,len(page),0,'MORE')
                    else:screen_text(m,len(page),0,'ATLAS> ')
                command(m,words,labels,'MORE');count+=1;finish(m,words,labels,count,17)
                assert m.ram[6912:9216]==snapshot
            command(m,words,labels,'DIR ZZZ*.BAS');count+=1;finish(m,words,labels,count,18)
            command(m,words,labels,'MORE');count+=1;finish(m,words,labels,count,17)
            for cmd in ('DIR ','DIR A/B','DIR A B','DIR [X]','DIRX'):
                command(m,words,labels,cmd);count+=1;finish(m,words,labels,count,11)
                assert m.ram[189]==1 and m.ram[6912:9216]==snapshot and m.ram[43]==0
            command(m,words,labels,'DIR');count+=1;finish(m,words,labels,count,16)
            for i,n in enumerate(names[:16]):screen_text(m,i,0,n)
            assert m.ram[6912:9216]==snapshot
            count=0
        print('PASS native DIR masks, pagination, invalid patterns, no matches and unfiltered legacy path in both modes')
if __name__=='__main__':main()
