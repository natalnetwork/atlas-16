"""Resource designer: generated BASIC must compile identically and run natively."""
import json,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/sdk')]
from atlas_basic_app import compile_app
from atlas_app import AppMachine,GUI,START,ACTION
from test_atx3_native_event import Native,assembled

ENGINE=ROOT/'Software/simulator/atlas_resource_designer.js'
COMPILER=ROOT/'Software/simulator/atlas_basic_app_compiler.js'
NODE=r'''
const fs=require('fs'),assert=require('assert'),d=require(process.argv[1]),c=require(process.argv[2]);
const mk=()=>d.newProject('FORM.BAS','surface');
let p=mk();
p=d.add(p,{kind:'label',name:'HEAD',parent:0,x:20,y:12,w:120,h:18,text:'Hello "Atlas"'});
p=d.add(p,{kind:'button',name:'OK',parent:0,x:20,y:36,w:100,h:30,text:'OK'});
p=d.add(p,{kind:'textview',name:'INFO',parent:0,x:140,y:36,w:240,h:120,text:'Ready'});
const stable=d.canonical(p);assert.deepEqual(d.parse(stable),p);
let result=d.generate(p,c.compile);assert(result.ok,result.diagnostics);assert.equal(result.language,'Atlas BASIC');
assert(result.source.includes('LABEL 20,12,"Hello ""Atlas"""'));assert(result.source.includes('BUTTON 20,36,100,30,2,"OK"'));assert(result.source.includes('TEXTVIEW 140,36,240,120,"Ready",0'));
assert.equal(result.bytes.length>24,true);
for(const [target,lang] of [['WORK.c','Atlas C'],['WORK.py','Atlas Python'],['WORK.jack','Jack'],['WORK.asm','Hack Assembly']]){
 let r=d.generate({...p,target},c.compile);assert.equal(r.language,lang);assert(!r.ok);assert.equal(r.source,null);
}
let r=d.generate({...p,root:{...p.root,kind:'messagebox'}},c.compile);assert(!r.ok);assert.match(r.diagnostics.join(' '),/messagebox/);
let q=d.add(p,{kind:'checkbox',name:'CHECK',parent:0,x:10,y:180,w:100,h:20,text:'Check'});assert(!d.generate(q,c.compile).ok);
let old=p.nextId,del=d.remove(p,2);del=d.add(del,{kind:'button',name:'NEW',parent:0,x:10,y:180,w:100,h:20,text:'New'});assert.equal(del.nodes.at(-1).id,old);
for(const bad of [
 {...p,nextId:2},
 {...p,target:'../BAD.BAS'},
 {...p,nodes:[...p.nodes,{...p.nodes[0]}]},
 {...p,nodes:[{...p.nodes[0],x:853,w:2}]},
 {...p,nodes:[{...p.nodes[0],name:'X;evil'}]},
 {...p,nodes:[{...p.nodes[0],parent:1}]},
 {...p,nodes:[{...p.nodes[0],text:'bad\0'}]},
 {...p,nodes:[{...p.nodes[0],extra:'bad'}]}
])assert.throws(()=>d.canonical(bad));
let group=d.add(mk(),{kind:'group',name:'GRP',parent:0,x:10,y:15,w:100,h:80,text:''});
group=d.add(group,{kind:'button',name:'CHILD',parent:1,x:4,y:5,w:50,h:30,text:'Child'});
assert(d.generate(group,c.compile).source.includes('BUTTON 14,20,50,30,2,"Child"'));
assert.throws(()=>d.update(group,1,{parent:2}));
assert.equal(d.remove(group,1).nodes.length,0);
// Resize handles operate against the original geometry, including opposite
// anchor, containment and child constraints. No mutation until commit.
assert.deepEqual(d.resizeGeometry(p,2,'se',25,15),{x:20,y:36,w:125,h:45});
assert.deepEqual(d.resizeGeometry(p,2,'nw',10,5),{x:30,y:41,w:90,h:25});
assert.deepEqual(d.resizeGeometry(p,2,'e',10000,300),{x:20,y:36,w:834,h:30});
assert.deepEqual(d.resizeGeometry(p,2,'w',1000,0),{x:119,y:36,w:1,h:30});
assert.deepEqual(d.resizeGeometry(p,2,'n',0,-1000),{x:20,y:0,w:100,h:66});
assert.deepEqual(d.resizeGeometry(group,1,'se',-1000,-1000),{x:10,y:15,w:54,h:35});
assert.deepEqual(d.resizeGeometry(group,1,'nw',1000,1000),{x:56,y:60,w:54,h:35});
assert.deepEqual(d.resizeGeometry(group,2,'se',1000,1000),{x:4,y:5,w:96,h:75});
assert.throws(()=>d.resizeGeometry(p,2,'bogus',0,0));
assert.throws(()=>d.resizeGeometry(p,2,'se',Infinity,0));
assert.equal(d.canonical(p),stable);


// Batch layout uses the selected siblings' bounding rectangle. The source
// project, unrelated objects, dimensions and identities stay untouched.
const xy=q=>q.nodes.map(n=>[n.id,n.x,n.y,n.w,n.h]);
assert.deepEqual(xy(d.arrange(p,[1,2,3],'left')),[[1,20,12,120,18],[2,20,36,100,30],[3,20,36,240,120]]);
assert.deepEqual(xy(d.arrange(p,[1,2,3],'right')),[[1,260,12,120,18],[2,280,36,100,30],[3,140,36,240,120]]);
assert.deepEqual(xy(d.arrange(p,[1,2,3],'hcenter')),[[1,140,12,120,18],[2,150,36,100,30],[3,80,36,240,120]]);
assert.deepEqual(xy(d.arrange(p,[1,2,3],'top')).map(n=>n[2]),[12,12,12]);
assert.deepEqual(xy(d.arrange(p,[1,2,3],'bottom')).map(n=>n[2]),[138,126,36]);
assert.deepEqual(xy(d.arrange(p,[1,2,3],'vcenter')).map(n=>n[2]),[75,69,24]);
let dist=d.update(d.update(p,2,{x:180,y:80}),3,{x:400,y:220});
assert.deepEqual(xy(d.arrange(dist,[3,1,2],'hspace')).map(n=>n[1]),[20,220,400]);
assert.deepEqual(xy(d.arrange(dist,[1,3,2],'vspace')).map(n=>n[2]),[12,110,220]);
assert.throws(()=>d.arrange(p,[1,2,3],'hspace'),/space/i);
assert.throws(()=>d.arrange(p,[1,2],'vspace'));
assert.throws(()=>d.arrange(group,[1,2],'left'),/parent/i);
assert.throws(()=>d.arrange(p,[1,1],'left'));
assert.throws(()=>d.arrange(p,[1,99],'left'));
assert.equal(d.canonical(p),stable);
assert.deepEqual(d.reorder(p,1,'front').nodes.map(n=>n.id),[2,3,1]);
assert.deepEqual(d.reorder(p,3,'back').nodes.map(n=>n.id),[3,1,2]);
let nested=d.add(group,{kind:'button',parent:0,name:'OTHER',x:10,y:15,w:100,h:80,text:'Other'});
assert.deepEqual(d.absolute(d.reorder(nested,1,'front')).map(n=>n.id),[3,1,2]);
assert.deepEqual(d.absolute(d.reorder(nested,1,'front')).map(n=>n.absX),[10,10,14]);
assert(d.generate(d.reorder(nested,1,'front'),c.compile).source.indexOf('"Other"')<d.generate(d.reorder(nested,1,'front'),c.compile).source.indexOf('"Child"'));
let menu=d.newProject('MENU.BAS','menu');
const obj=(kind,parent,name)=>({kind,parent,name,x:0,y:0,w:40,h:20,text:''});
assert.throws(()=>d.add(menu,obj('button',0,'BAD')),/parent/i);
menu=d.add(menu,obj('menu-title',0,'FILE'));
menu=d.add(menu,{...obj('menu-item',1,'OPEN'),w:30,h:10});
assert.throws(()=>d.add(menu,obj('menu-item',0,'BAD')),/parent/i);
assert.throws(()=>d.add(menu,obj('label',1,'BAD')),/parent/i);
assert.throws(()=>d.add(p,obj('menu-title',0,'BAD')),/parent/i);
assert.throws(()=>d.update(menu,2,{parent:0}),/parent/i);
assert.throws(()=>d.parse(JSON.stringify({...menu,nodes:menu.nodes.map(n=>n.id===2?{...n,parent:0}:n)})),/parent/i);
assert.deepEqual(d.allowedParents(menu,'menu-item'),[1]);
assert.deepEqual(d.allowedParents(menu,'menu-title'),[0]);
assert.deepEqual(d.allowedParents(group,'button'),[0,1]);
assert.deepEqual(d.allowedParents(group,'group',1),[0]);

let too=d.add(p,{kind:'textview',name:'SECOND',parent:0,x:20,y:200,w:100,h:30,text:'More'});assert(!d.generate(too,c.compile).ok);
console.log(JSON.stringify({source:result.source,bytes:Array.from(result.bytes),project:p}));
'''

class Designer(unittest.TestCase):
    def test_roundtrip_and_native(self):
        raw=subprocess.check_output(['node','-e',NODE,str(ENGINE),str(COMPILER)],text=True)
        data=json.loads(raw);source=data['source'];image=compile_app(source)
        self.assertEqual(image,bytes(data['bytes']))
        a=AppMachine(image,GUI);rom,l=assembled();n=Native(rom,l,image)
        n.event(START,GUI,0,1,a)
        self.assertEqual([(x.x,x.y,x.text) for x in a.frame.labels],[(20,12,'Hello "Atlas"')])
        self.assertEqual([(x.x,x.y,x.w,x.h,x.action,x.text) for x in a.frame.buttons],[(20,36,100,30,2,'OK')])
        self.assertEqual((a.frame.viewport,a.frame.view.text),((140,36,240,120),'Ready'))
        a.action(2);n.event(ACTION,GUI,2,1,a)
        self.assertEqual(a._locals[0],2)
        print('PASS canonical resource project; browser/Python ATX3 parity; actual native START and ACTION')
if __name__=='__main__':unittest.main()
