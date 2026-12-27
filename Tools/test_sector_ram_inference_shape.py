"""Static inference-shape gate; actual M10K mapping still requires Quartus."""
import re
from pathlib import Path
s=(Path(__file__).resolve().parents[1]/'Hardware/atlas_sector_transport.sv').read_text()
s=re.sub(r'//[^\n]*','',s)
references=re.findall(r'\bram\s*\[\s*([^\]]+)\s*\]',s)
assert sorted(references)==['0:255','ram_addr','ram_addr'], references
assert re.search(r'ram\[ram_addr\]\s*<=\s*ram_wdata',s)
assert re.search(r'ram_q\s*<=\s*ram\[ram_addr\]',s)
print('PASS one addressed single-clock read and write; no Quartus inference claim')
