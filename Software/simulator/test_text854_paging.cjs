/* Native ROM directory pagination on the text-mode character plane. */
const assert=require('node:assert/strict'),fs=require('node:fs');
const {AtlasTextCPU}=require('./text854_core.js');
const c=new AtlasTextCPU(true);c.load(fs.readFileSync(process.argv[2],'utf8').trim().split(/\s+/).map(s=>parseInt(s,16)));c.setDisk(new Uint8Array(fs.readFileSync(process.argv[3])));
function until(pred,max=4000000){for(let i=0;i<max;i++){c.step();if(pred())return;}throw Error('budget PC '+c.pc);}
function press(k){let old=c.mem[24];c.keyboard=k;until(()=>c.mem[156]!==old);c.keyboard=0;until(()=>c.mem[23]===0);}
function command(s,num,outcome){let old=c.textPublishes;for(const k of s)press(k.charCodeAt(0));press(128);until(()=>c.mem[155]===1&&c.mem[187]===num&&!c.mem[13619]&&!c.textPending&&c.textPublishes>old);assert.equal(c.mem[188],outcome);}
function at(row,col,s){assert.equal(String.fromCharCode(...c.textFront.slice(row*106+col,row*106+col+s.length).map(x=>x&255)),s);}
until(()=>c.textValid&&c.mem[155]===1);command('MOUNT',1,6);assert.equal(c.mem[245],256);
command('DIR',2,16);assert.equal(c.mem[246],112);for(let i=0;i<112;i++)at(i>>2,(i%4)*26,`F${String(i).padStart(3,'0')}`);at(28,0,'MORE');at(29,0,'ATLAS> ');
command('MORE',3,16);assert.equal(c.mem[246],224);for(let i=0;i<112;i++)at(i>>2,(i%4)*26,`F${String(i+112).padStart(3,'0')}`);at(28,0,'MORE');
command('MORE',4,16);assert.equal(c.mem[246],256);for(let i=0;i<32;i++)at(i>>2,(i%4)*26,`F${String(i+224).padStart(3,'0')}`);at(8,0,'ATLAS> ');
command('MORE',5,17);at(9,0,'END OF DIRECTORY');assert.equal(c.textReject,false);assert.equal(c.unmodeledWrites,0);
console.log('PASS 256 real cached names in 112+112+32 four-column pages, boundaries, final MORE and prompt');
