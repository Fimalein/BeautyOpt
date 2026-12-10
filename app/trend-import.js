"use strict";
const TrendImport=(()=>{
 const month=s=>typeof s==="string"&&/^\d{4}-(0[1-9]|1[0-2])$/.test(s)?Number(s.slice(0,4))*12+Number(s.slice(5))-1:null;
 function csvLine(line){
  const cells=[];let field="",quoted=false,closed=false;
  for(let i=0;i<line.length;i++){
   const ch=line[i];
   if(quoted){if(ch==='"'){if(line[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}else field+=ch;}
   else if(ch===","){cells.push(field);field="";closed=false;}
   else if(closed)throw Error("Unexpected text after quoted field");
   else if(ch==='"'){if(field)throw Error("Unexpected quote");quoted=true;}
   else field+=ch;
  }
  if(quoted)throw Error("Unclosed quote or multiline field");
  cells.push(field);return cells;
 }
 function convert(csv,meta,validate){
  if(typeof csv!=="string"||csv.length>65536)throw Error("CSV too large");
  const keys=["region","query","column","start","end","exported","scope","sourceUrl"];
  if(!meta||Object.keys(meta).length!==keys.length||keys.some(k=>!Object.hasOwn(meta,k)||typeof meta[k]!=="string"||!meta[k].trim()||meta[k].length>600))throw Error("Missing export metadata");
  const start=month(meta.start),end=month(meta.end);
  if(start===null||end===null||end-start+1<6||end-start+1>240)throw Error("Invalid expected monthly range");
  const date=new Date(meta.exported+"T00:00:00Z");
  if(!/^\d{4}-\d{2}-\d{2}$/.test(meta.exported)||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==meta.exported||month(meta.exported.slice(0,7))<=end)throw Error("Export date must follow last complete month");
  if(!/^https:\/\/trends\.google\.com\/trends\/explore(?:\?[^\s#]*)?$/.test(meta.sourceUrl))throw Error("Require Google Trends Explore URL");
  const rows=csv.replace(/^\uFEFF/,"").split(/\r?\n/).filter(l=>l.trim()!=="");
  const headers=rows.map((l,i)=>({i,cells:csvLine(l)})).filter(r=>["Month","月"].includes(r.cells[0].trim()));
  if(headers.length!==1)throw Error("Require one monthly Month/ 月 header; weekly/daily exports unsupported");
  const header=headers[0],names=header.cells.slice(1);
  if(!names.length||names.length>5||new Set(names).size!==names.length||names.some(n=>!n.trim()))throw Error("Ambiguous columns");
  const j=header.cells.indexOf(meta.column);
  if(j<1)throw Error("Selected column must match header exactly");
  const observations=[],counts={suppressed:0,missing:0,zero:0};
  for(const line of rows.slice(header.i+1)){
   const row=csvLine(line);
   if(row.length!==header.cells.length||month(row[0])!==start+observations.length)throw Error("Unexpected, missing or nonmonthly row");
   const raw=row[j].trim();let value=null;
   if(raw==="<1")counts.suppressed++;
   else if(raw==="")counts.missing++;
   else if(/^\d{1,3}$/.test(raw)&&Number(raw)<=100){value=Number(raw);if(value===0)counts.zero++;}
   else throw Error("Unrecognized Google Trends index");
   observations.push({month:row[0],value});
  }
  if(observations.length!==end-start+1)throw Error("Incomplete expected window");
  const scope=JSON.stringify({period:[meta.start,meta.end],columns:names,selected:meta.column,filters:meta.scope,exported:meta.exported});
  const provenance="Data source: Google Trends (https://www.google.com/trends); user-supplied CSV; "+meta.sourceUrl+"; <1="+counts.suppressed+", blank="+counts.missing+", zero="+counts.zero;
  const series=validate({schemaVersion:1,metric:"relative_index",provider:"google_trends",region:meta.region,query:meta.query,scope,provenance,observations});
  return {series,counts};
 }
 return Object.freeze({convert});
})();
if(typeof module!=="undefined")module.exports=TrendImport;
