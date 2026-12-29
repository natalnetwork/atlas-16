/* Explicit emulator-only boot configuration. No host paths, no implicit
 * local file fetch; the user selects any alternate regular image. */
const DEFAULT_ATLAS_CONF="DEFAULT_PARTITION=APPS12.IMG\nAUTO_MOUNT=1";
function parseAtlasConf(raw){
 if(raw.length>1024||/[^\x09\x0a\x0d\x20-\x7e]/.test(raw))throw Error("ATLAS.CONF: ASCII, max. 1024 Bytes");
 const keys={};
 for(const line of raw.split(/\r?\n/)){
   const t=line.trim();if(!t||t.startsWith("#")||t.startsWith(";"))continue;
   const m=/^([A-Z_]+)=(.+)$/.exec(t);
   if(!m||!["DEFAULT_PARTITION","AUTO_MOUNT"].includes(m[1])||Object.hasOwn(keys,m[1]))throw Error("ATLAS.CONF: ungültiger oder doppelter Schlüssel");
   keys[m[1]]=m[2].trim();
 }
 if(!/^[A-Za-z0-9_.-]{1,64}\.img$/i.test(keys.DEFAULT_PARTITION||"")||!["0","1"].includes(keys.AUTO_MOUNT))throw Error("ATLAS.CONF: DEFAULT_PARTITION=Name.IMG und AUTO_MOUNT=0/1 benötigt");
 return Object.freeze({partition:keys.DEFAULT_PARTITION,auto:keys.AUTO_MOUNT==="1"});
}
let atlasBootConfig=parseAtlasConf(DEFAULT_ATLAS_CONF),atlasDiskName="APPS12.IMG",atlasDiskExplicit=false;
function applyAtlasBootConfig(){
 const match=atlasDiskName.toUpperCase()===atlasBootConfig.partition.toUpperCase()||atlasDiskExplicit;
 cpu.mem[14463]=atlasBootConfig.auto&&match?23130:0;
 const el=document.getElementById("atlasConfStatus");
 if(el)el.textContent=(atlasBootConfig.auto?"Automount: ":"Manuell: ")+(match?atlasDiskName:"Bitte "+atlasBootConfig.partition+" auswählen");
}
$("atlasConfFile").onchange=async e=>{
 const f=e.target.files[0];if(!f)return;
 if(appActive()||cpu.mem[14051]){$("error").textContent="ATLAS.CONF erst in der Textkonsole laden (ungespeicherte Dokumente sichern).";return;}
 try{if(f.size>1024)throw Error("ATLAS.CONF zu groß");atlasBootConfig=parseAtlasConf(await f.text());atlasDiskExplicit=false;reset();}
 catch(err){$("error").textContent=err.message;}
};
