"""Actual RTL cold projection dump -> typed C capture -> C durable FWR.

The dumps originate in the isolated real synchronous CPU/bridge/window
test, not physical HPS. Owner77 and receipt are trusted test fixtures;
no actual hardware/authorization or real media.
"""
import argparse,struct
from pathlib import Path
from atlas_native_office_identity import expected_image
import atlas_sheet_exchange as sheet
import atlas_db_exchange as db
from test_atlas_app_state_capture import main as capture_test

def samples(paths):
    for profile,path,name,kind in zip(('sheet','db','db2'),paths,('SHEET.ASH','DB.ADB','DB2.ADB'),(1,2,2)):
        image=expected_image(profile)
        lines=path.read_text().splitlines();assert len(lines)%2==0 and len(lines)>=2
        lastver=0
        for i in range(0,len(lines),2):
            lo,hi,n,owner,mode,bank=map(lambda x:int(x,16),lines[i].split())
            assert owner==77 and mode in (1,2) and bank in (0,1)
            version=(hi<<16)|lo;assert version>lastver;lastver=version
            words=tuple(int(x,16) for x in lines[i+1].split())
            assert len(words)==512 and n==64+struct.unpack_from('<H',image,16)[0]
            assert words[:70]==(0,)*70 and words[n:]==(0,)*(512-n)
        assert mode==2
        model=sheet.snapshot(image,words[:n]) if kind==1 else db.snapshot(image,words[:n])
        if kind==1:
            assert model.values==(7,0,0,0,0,0,0,0,0)
            payload=sheet.encode_sheet(model)
        else:
            assert model==db.Database((4,None,None),(db.Child(1,7),None,None))
            payload=db.encode_db(model)
        yield name,image,struct.pack('<'+'H'*n,*words[:n]),payload,kind

def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);a=p.parse_args()
    capture_test(lambda:samples((a.sheet,a.db,a.db2)),owner=77)
    print('PASS three exact synchronous RTL projections through typed, owner-bound C capture and durable file fixture')
if __name__=='__main__':main()
