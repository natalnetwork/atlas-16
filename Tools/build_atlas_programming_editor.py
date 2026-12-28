#!/usr/bin/env python3
"""Build standalone AtlasEdit programming preview: native editor, host syntax assist."""
from pathlib import Path
import argparse,base64,json,html
from atlas_app import TEXT,GUI,BOTH
from atlas_edit_app import editor_image
from build_atx3_native import payload
ROOT=Path(__file__).resolve().parents[1]
def build(output):
    source=ROOT/"Software/apps"
    text=(source/"atlas_edit_programming_template.html").read_text()
    font=[int(line,16) for line in (ROOT/"Hardware/experimental/atlas_native12x21.hex").read_text().splitlines()]
    assert len(font)==8192
    images={name:base64.b64encode(editor_image(flag)).decode("ascii") for name,flag in (("text",TEXT),("gui",GUI),("both",BOTH))}
    settings=json.loads((source/"atlas_edit_languages.json").read_text())
    for key,value in {
        "@@VM@@":(source/"atlas_app_native.js").read_text(),
        "@@ROM@@":json.dumps(payload(),separators=(",",":")),
        "@@LANG@@":(source/"atlas_edit_languages.js").read_text(),
        "@@SETUP@@":json.dumps(settings,ensure_ascii=True,separators=(",",":")),
        "@@IMAGES@@":json.dumps(images,separators=(",",":")),
        "@@FONT@@":json.dumps(font,separators=(",",":")),
        "@@FONT_LICENSE@@":html.escape((ROOT/"Software/fonts/Liberation-OFL.txt").read_text()),
    }.items():
        assert text.count(key)==1;text=text.replace(key,value)
    Path(output).write_text(text)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);a=p.parse_args();build(a.output)
