"""Build the standalone OFFLINE host designer, including current BASIC compiler."""
from pathlib import Path
import argparse
ROOT=Path(__file__).resolve().parents[1]
def build(output):
    base=ROOT/'Software/simulator'
    template=(base/'atlas_resource_designer.html').read_text()
    for marker,name in [('<!-- ENGINE -->','atlas_resource_designer.js'),('<!-- COMPILER -->','atlas_basic_app_compiler.js')]:
        script=(base/name).read_text()
        assert template.count(marker)==1 and '</script' not in script.lower()
        template=template.replace(marker,'<script>\n'+script+'\n</script>')
    with output.open('x',encoding='utf-8') as f:f.write(template)
    print(f'{output.name}: {output.stat().st_size} bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);build(p.parse_args().output)
