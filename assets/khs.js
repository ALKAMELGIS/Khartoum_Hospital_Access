/* Shared pieces for the landing page, the story and the map.
   Palette: atlas travel-time ramp (teal → indigo), war pink, Okabe-Ito blue/vermilion for facilities (symbol system E). */
(function(){
const C={bg:"#eceff1",ink:"#16212b",ink2:"#53606b",ink3:"#8a95a0",line:"#d3dbe2",
  t5:"#a6e8cf",t10:"#43dea8",t15:"#3f8fa6",t99:"#42358f",cream:"#e8f0ec",
  blue:"#0072B2",rec:"#D55E00",grey:"#9aa3ab",war:"#f42f95",indigo:"#42358f",tealD:"#3f8fa6"};
const CLS=[5,10,15,Infinity];
const tcol=t=>t<=5?C.t5:t<=10?C.t10:t<=15?C.t15:C.t99;
const dcol=d=>d<=0.005?C.cream:d<=2?C.t10:d<=4?C.t15:C.t99;

async function load(base){
  const r=await fetch(base+"data/khartoum.json");const D=await r.json();
  const n=D.dem.pop.length,m=D.codes.length;D.n=n;D.m=m;
  D.Tm=new Float32Array(D.T.length);for(let i=0;i<D.T.length;i++)D.Tm[i]=D.T[i]/100;
  D.idx=Object.fromEntries(D.codes.map((c,j)=>[c,j]));
  D.P=D.dem.pop.reduce((a,b)=>a+b,0);
  D.H=D.codes.filter(c=>c[0]==="H");
  D.cand=D.codes.filter(c=>c[0]==="C"&&c!=="C28");          // Royal Care removed in the wartime scenarios
  D.byCode=Object.fromEntries(D.fac.map(f=>[f.code,f]));
  return D;
}
// open set for a scenario + extra sites
function openSet(D,scen,extra){
  const closed=scen==="S0"?[]:D.closed[scen==="S1"?"S1":"S1b"];
  return D.H.filter(c=>!closed.includes(c)).concat(extra||[]);
}
// nearest time and facility for every neighbourhood
function solve(D,open){
  const J=open.map(c=>D.idx[c]),t=new Float32Array(D.n),near=new Array(D.n);
  for(let i=0;i<D.n;i++){let b=1e9,bj=-1;for(const j of J){const v=D.Tm[i*D.m+j];if(v<b){b=v;bj=j}}t[i]=b;near[i]=D.codes[bj]}
  return {t,near};
}
function stats(D,S,cut){
  const pop=D.dem.pop;let w=0,c=0;const sh=[0,0,0,0],cnt=[0,0,0,0];
  for(let i=0;i<D.n;i++){const t=S.t[i];w+=pop[i]*t;if(t<=cut)c+=pop[i];const k=t<=5?0:t<=10?1:t<=15?2:3;sh[k]+=pop[i];cnt[k]++}
  return {cov:c/D.P*100,mean:w/D.P,share:sh.map(v=>v/D.P*100),count:cnt,max:Math.max(...S.t)};
}
// facility symbols (system E)
function hospital(g,x,y,o){
  o=o||{};const s=o.size||15,closed=!!o.closed,h=s/2;const G=g.append("g").attr("class","sym").attr("transform",`translate(${x},${y})`);
  G.append("rect").attr("x",-h-1.5).attr("y",-h-1.5).attr("width",s+3).attr("height",s+3).attr("fill","#fff").attr("opacity",.85);
  G.append("rect").attr("x",-h).attr("y",-h).attr("width",s).attr("height",s).attr("fill",closed?"#fff":C.blue).attr("stroke",closed?C.grey:"#fff").attr("stroke-width",closed?1.4:1);
  G.append("text").attr("y",s*0.29).attr("text-anchor","middle").attr("fill",closed?C.grey:"#fff").style("font",`700 ${Math.round(s*.68)}px "Source Sans 3",sans-serif`).text("H");
  if(closed){G.append("circle").attr("cx",h).attr("cy",-h).attr("r",s*.3).attr("fill","#333").attr("stroke","#fff").attr("stroke-width",1);
    const k=s*.13;G.append("path").attr("d",`M${h-k},${-h-k}l${2*k},${2*k}M${h+k},${-h-k}l${-2*k},${2*k}`).attr("stroke","#fff").attr("stroke-width",1.2)}
  return G;
}
function star(g,x,y,o){
  o=o||{};const rec=!!o.rec,a=o.area||(rec?300:95);const G=g.append("g").attr("class","sym").attr("transform",`translate(${x},${y})`);
  const p=d3.symbol(d3.symbolStar,a)();
  if(rec){G.append("path").attr("d",p).attr("fill","none").attr("stroke","#fff").attr("stroke-width",4).attr("stroke-linejoin","round");
    G.append("path").attr("d",p).attr("fill",C.rec).attr("stroke","#1a1a1a").attr("stroke-width",.8).attr("stroke-linejoin","round")}
  else G.append("path").attr("d",p).attr("fill","#fff").attr("stroke",o.col||C.grey).attr("stroke-width",1.2).attr("stroke-linejoin","round");
  return G;
}
function glow(svg,id){
  const f=svg.append("defs").append("filter").attr("id",id).attr("x","-30%").attr("y","-30%").attr("width","160%").attr("height","160%");
  f.append("feGaussianBlur").attr("stdDeviation",16);return `url(#${id})`;
}
const fmt=(v,d=1)=>v.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
const fint=v=>Math.round(v).toLocaleString("en-US");
function lang(){let q=new URLSearchParams(location.search).get("lang"),s=null;try{s=localStorage.getItem("kh_lang")}catch(e){}
  const L=(q||s)==="ar"?"ar":"en";try{localStorage.setItem("kh_lang",L)}catch(e){}document.documentElement.lang=L;document.documentElement.dir=L==="ar"?"rtl":"ltr";return L}
function switchLang(L){try{localStorage.setItem("kh_lang",L==="ar"?"en":"ar")}catch(e){}const u=new URL(location.href);u.searchParams.set("lang",L==="ar"?"en":"ar");location.replace(u.toString())}
window.KH={C,CLS,tcol,dcol,load,openSet,solve,stats,hospital,star,glow,fmt,fint,lang,switchLang};
})();
