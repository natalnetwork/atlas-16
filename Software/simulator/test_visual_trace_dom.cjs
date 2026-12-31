/* Run actual embedded JavaScript against a minimal UI DOM contract. */
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[2],"utf8");
class Element{
 constructor(){this.textContent="";this.children=[];this.hidden=false;this.className="";this.classList={toggle:(n,on)=>{let names=this.className.split(/\s+/).filter(x=>x&&x!==n);if(on)names.push(n);this.className=names.join(" ");}};}
 replaceChildren(){this.children=[];} append(...els){this.children.push(...els);}
}
const ids=new Map(Array.from(html.matchAll(/\bid="([^"]+)"/g),m=>[m[1],new Element()]));
const context=vm.createContext({document:{getElementById:id=>ids.get(id),createElement:()=>new Element()}});
for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(m[1],context);
const t=id=>ids.get(id).textContent,click=id=>ids.get(id).onclick();
assert.match(t("registers"),/Retirements 0$/);click("trigger");assert.match(t("status"),/PC 3/);assert.match(t("registers"),/Retirements 3$/);
click("step");assert.match(t("registers"),/D 0x0008/);assert.equal(t("out"),"0x0008");assert.match(t("io"),/Kein Speicherzugriff/);
click("step");click("step");assert.equal(t("mem"),"RAM[20] = 8");assert.equal(t("io"),"WRITE 0x0014 = 8");assert.match(ids.get("bus").className,/hot/);
click("zoom");assert.equal(ids.get("details").hidden,true);click("zoom");assert.equal(ids.get("details").hidden,false);
click("reset");assert.equal(t("mem"),"RAM[20] = 0");assert.match(t("registers"),/Retirements 0$/);
console.log("PASS actual embedded JS: trigger, CPU retirement, ALU values, RAM write, detail, reset (DOM contract, not browser rendering)");
