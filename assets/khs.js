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

/* Grey street basemap (Esri World Light Gray Canvas) aligned to a d3.geoMercator projection.
   g: group in base (untransformed) coordinates; w,h: viewport; t: current d3 zoom transform. */
const TILE="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}";
function tiles(g,proj,w,h,t){
  t=t||d3.zoomIdentity;const S=proj.scale(),[tx,ty]=proj.translate();
  const W=2*Math.PI*S*t.k,z=Math.max(0,Math.min(16,Math.ceil(Math.log2(W/256)))),n=2**z,ts=W/n;
  const ox=t.k*(tx-Math.PI*S)+t.x,oy=t.k*(ty-Math.PI*S)+t.y,L=[];
  for(let i=Math.floor(-ox/ts);i<=Math.floor((w-ox)/ts);i++)for(let j=Math.floor(-oy/ts);j<=Math.floor((h-oy)/ts);j++){
    if(j<0||j>=n)continue;const x=((i%n)+n)%n;L.push({k:`${z}/${x}/${j}`,z,x,y:j,i})}
  const bs=ts/t.k,bx=tx-Math.PI*S,by=ty-Math.PI*S;
  g.selectAll("image").data(L,d=>d.k).join(e=>e.append("image").attr("href",d=>TILE.replace("{z}",d.z).replace("{x}",d.x).replace("{y}",d.y))
      .attr("preserveAspectRatio","none").style("opacity",0).call(e=>e.transition().duration(300).style("opacity",1)))
    .attr("x",d=>bx+d.i*bs-.25/t.k).attr("y",d=>by+d.y*bs-.25/t.k).attr("width",bs+.5/t.k).attr("height",bs+.5/t.k);
}
/* basemap + faded surroundings + soft glow + translucent locality, in the atlas style */
function basemap(g,proj,path,loc,w,h,id){
  const tg=g.append("g").attr("class","tiles").style("filter","grayscale(1) contrast(.92)");tiles(tg,proj,w,h);
  g.append("path").attr("d",`M-20000,-20000H20000V20000H-20000Z`+path(loc)).attr("fill-rule","evenodd").attr("fill","#eceff1").attr("opacity",.62);
  const gl=glow(g,id);g.append("path").datum(loc).attr("d",path).attr("fill","none").attr("stroke","#1d2a2a").attr("stroke-width",6).attr("opacity",.10).attr("filter",gl);
  g.append("path").datum(loc).attr("d",path).attr("fill","#fff").attr("fill-opacity",.16).attr("stroke","#5f6b72").attr("stroke-width",1.1).attr("vector-effect","non-scaling-stroke");
  return tg;
}
function credit(sel){sel.html('Basemap: Esri, HERE, Garmin, © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors')}

/* author signature: © line + LinkedIn and résumé icons */
const SIG_CSS=`.sig{display:inline-flex;align-items:center;gap:10px;font:600 13px var(--sans,system-ui);color:#53606b;flex-wrap:wrap}
.sig .who b{color:#16212b;font-weight:700}.sig .ic{display:inline-flex;gap:6px}
.sig .ic a{width:26px;height:26px;display:inline-grid;place-items:center;border:1px solid #d3dbe2;background:#fff;color:#16212b;transition:background .2s,color .2s,border-color .2s}
.sig .ic a:hover{background:#0A66C2;border-color:#0A66C2;color:#fff}.sig .ic a.cv:hover{background:#16212b;border-color:#16212b}
.sig .ic svg{width:14px;height:14px;display:block}.sig a:focus-visible{outline:2px solid #0072B2;outline-offset:2px}`;
function sig(el,opt){opt=opt||{};
  if(!document.getElementById("sigcss")){const st=document.createElement("style");st.id="sigcss";st.textContent=SIG_CSS;document.head.appendChild(st)}
  const ar=document.documentElement.lang==="ar";
  const who=ar?'© 2026 <b>محمد الكامل</b> · أخصائي أول نظم معلومات جغرافية':'© 2026 <b>Mohamed Alkamel</b> · Senior GIS Specialist';
  const li='<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.75h4V21H3zM9.5 9.75h3.8v1.6h.06c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.77 2.65 4.77 6.1V21h-4v-5c0-1.2-.02-2.73-1.66-2.73-1.67 0-1.92 1.3-1.92 2.64V21h-4z"/></svg>';
  const cv='<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c.6-3.9 3.9-6 8-6s7.4 2.1 8 6"/></svg>';
  el.innerHTML=`<span class="sig"><span class="who">${who}</span><span class="ic"><a href="https://www.linkedin.com/in/alkamelgis/" target="_blank" rel="noopener" title="LinkedIn" aria-label="${ar?"حساب لينكدإن":"LinkedIn profile"}">${li}</a><a class="cv" href="https://alkamelgis.github.io/Resume/" target="_blank" rel="noopener" title="${ar?"السيرة الذاتية":"Résumé"}" aria-label="${ar?"السيرة الذاتية":"Résumé and profile"}">${cv}</a></span></span>`;
}
const fmt=(v,d=1)=>v.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
const fint=v=>Math.round(v).toLocaleString("en-US");
function lang(){let q=new URLSearchParams(location.search).get("lang"),s=null;try{s=localStorage.getItem("kh_lang")}catch(e){}
  const L=(q||s)==="ar"?"ar":"en";try{localStorage.setItem("kh_lang",L)}catch(e){}document.documentElement.lang=L;document.documentElement.dir=L==="ar"?"rtl":"ltr";return L}
function switchLang(L){try{localStorage.setItem("kh_lang",L==="ar"?"en":"ar")}catch(e){}const u=new URL(location.href);u.searchParams.set("lang",L==="ar"?"en":"ar");location.replace(u.toString())}
window.KH={sig,tiles,basemap,credit,C,CLS,tcol,dcol,load,openSet,solve,stats,hospital,star,glow,fmt,fint,lang,switchLang};
})();
