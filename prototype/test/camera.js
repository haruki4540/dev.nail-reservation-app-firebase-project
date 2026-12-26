// 自動操縦で遊ばせ、カメラの動きを測る。酔いにくさの目安。使い方は docs/handoff.md
//   node prototype/test/camera.js 120        … 毎秒120コマで進める(省略時は60)
//   node prototype/test/camera.js 60 2       … 酔い対策の強さ。0なし、1弱め、2強め(省略時は初期設定)
//   SEEDS=6 を付けると、乱数を変えた6回分をまとめる(省略時は4)。1回だけでは動きの偶然で数字が大きく変わる
// 数字は 中央値/上位10%/上位1%。回転と傾きは度/秒、移動は毎秒の距離、角加速は度/秒^2。縦揺れは毎秒0.1〜2回の上下の揺れ幅(画面の縦に対する%)。水平からのずれは画面の横の傾き(度)。画面内は敵と自機が映っている時間の割合
const{chromium}=require('playwright'),fs=require('fs');const file=require('path').resolve(__dirname,process.env.PG||'../stage1.html'),hz=+process.argv[2]||60,cmf=process.argv[3];
const N=+process.env.SEEDS||4,ALL={go:{A:{},V:{}},goBoss:{A:{},V:{}}};
const one=async seed=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:420,height:194}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.addInitScript(c=>{if(c!=null)localStorage.setItem('replabo-cmf',+c+1)},cmf);
await p.addInitScript(sd=>{window.__test=1;let s=sd;Math.random=()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296}},seed);
if(process.env.THREE_JS)await p.route('**/three.min.js',r=>r.fulfill({body:fs.readFileSync(process.env.THREE_JS,'utf8'),contentType:'text/javascript'}));
await p.goto('file://'+file);await p.waitForFunction(()=>window.__g,null,{timeout:60000});
for(const mode of['go','goBoss']){const r=await p.evaluate(([mode,hz])=>{const g=__g,T=i=>{g.press(i);g.release(i)},seq=[0,0,1,0,1,0,1,0,0,0,0,0,0,0,1,1,0,4];let vy=0,lo=0,hi=0,K=0,t=0,nxt=0,pq=null,pp=null,pw=null;const A={},V={};let pr={};const every=(k,n)=>{if(t>=(pr[k]||0)){pr[k]=t+n;return 1}};
g[mode]();for(let i=0;i<(mode==='go'?60:50)*hz;i++){t+=1/hz;const s=g.s,G=s.G;if(s.st==='end')break;
if(s.st==='fly'){const q=s.pl.q.clone().invert();let e0=null,m=1e9;for(const e of s.en){const d=e.p.distanceTo(s.pl.p);if(d<m){m=d;e0=e}}const c=x=>Math.max(-1,Math.min(1,x));if(e0){const v=e0.p.clone().sub(s.pl.p).applyQuaternion(q);g.inp.x=c(v.z>0?(v.x<0?-1:1):v.x/-v.z*3);g.inp.y=c(v.y/Math.abs(v.z||1)*3)}g.inp.h[0]=1;if(every('r',.4)&&s.eb.some(b=>b.p.distanceTo(s.pl.p)<10))T(3);if(t>12&&every('lp',11))T(4);else if(t>6&&every('fe',7))T(6)}
else if(s.st==='duel'){g.inp.x=g.inp.y=0;if(G.cue){if(G.cue.red){if(G.cue.l<.2&&every('d',.3))T(3)}else if(G.cue.l<.09&&every('p',.2))T(2)}else if(G.e==='beam'){g.inp.x=1}else if(!['tell','rush','roar'].includes(G.e)&&every('a',13/60))T(seq[K++%seq.length]);if(every('rep',4.3))T(5);if(G.ug>=100)T(6)}
g.tick(1/hz);const c=g.cam,q=c.quaternion.clone(),k=s.st==='duel'&&G.m==='ult'?'ult':s.st;const s2=g.s.st;if(s2==='duel'&&!g.s.G.win){V.n=(V.n||0)+1;for(const[n,o]of[['敵',s.fo.p],['自機',s.pl.p]]){const v=o.clone().project(c);if(Math.abs(v.x)<.95&&Math.abs(v.y)<.95&&v.z<1)V[n]=(V[n]||0)+1}}
if(pq&&s2===s.st){const w=2*Math.acos(Math.min(1,Math.abs(q.dot(pq))))*hz*57.3,dq=pq.clone().invert().multiply(q),roll=Math.abs(2*dq.z*Math.sign(dq.w))*hz*57.3,sp=c.position.distanceTo(pp)*hz;const pit=2*dq.x*Math.sign(dq.w),up=c.position.clone().sub(pp).applyQuaternion(q.clone().invert()).y;vy+=pit*.6+up/20;lo+=(vy-lo)*(1-Math.exp(-6.28*.1/hz));hi+=(vy-lo-hi)*(1-Math.exp(-6.28*2/hz));(A[k]??=[]).push([w,roll,sp,pw==null?0:Math.abs(w-pw)*hz,Math.abs(hi)*100,Math.abs(Math.asin(new c.position.constructor(1,0,0).applyQuaternion(q).y))*57.3])}
pw=pq?2*Math.acos(Math.min(1,Math.abs(q.dot(pq))))*hz*57.3:null;pq=q;pp=c.position.clone()}
return{A,V}},[mode,hz]);const Z=ALL[mode];for(const k in r.A)Z.A[k]=(Z.A[k]||[]).concat(r.A[k]);for(const k in r.V)Z.V[k]=(Z.V[k]||0)+r.V[k]}
await b.close()};
(async()=>{const Q=[...Array(N).keys()];await Promise.all([1,2,3].map(async()=>{while(Q.length)await one(7+Q.shift()*101)}));
const L=['回転','傾き','移動','角加速','縦揺れ','水平からのずれ'];for(const m in ALL){const{A,V}=ALL[m];for(const k in A){const o={秒:Math.round(A[k].length/hz)};L.forEach((n,j)=>{const a=A[k].map(x=>x[j]).sort((x,y)=>x-y);o[n]=[.5,.9,.99].map(q=>+a[a.length*q|0].toFixed(0)).join('/')});console.log(m,k,JSON.stringify(o))}if(V.n)console.log(m,'画面内',`敵 ${(V.敵/V.n*100).toFixed(1)}%`,`自機 ${(V.自機/V.n*100).toFixed(1)}%`)}})()
