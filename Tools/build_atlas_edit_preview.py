#!/usr/bin/env python3
"""Bundle genuine ATX3 app profiles with the browser reference VM, not native ROM."""
from pathlib import Path
import argparse,base64,json,html
from atlas_app import TEXT,GUI,BOTH
from atlas_edit_app import editor_image
ROOT=Path(__file__).resolve().parents[1]
def build(output):
    source=ROOT/"Software/apps"
    text=(source/"atlas_edit_preview_template.html").read_text()
    bits=[int(line,16) for line in (ROOT/"Hardware/experimental/atlas_native12x21.hex").read_text().splitlines()]
    assert len(bits)==8192
    images={name:base64.b64encode(editor_image(flag)).decode("ascii") for name,flag in (("text",TEXT),("gui",GUI),("both",BOTH))}
    for key,value in {"@@VM@@":(source/"atlas_app_reference.js").read_text(),
                      "@@IMAGES@@":json.dumps(images,separators=(",",":")),
                      "@@FONT@@":json.dumps(bits,separators=(",",":")),
                      "@@FONT_LICENSE@@":html.escape((ROOT/"Software/fonts/Liberation-OFL.txt").read_text())}.items():
        assert text.count(key)==1;text=text.replace(key,value)
    Path(output).write_text(text)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);a=p.parse_args();build(a.output)
