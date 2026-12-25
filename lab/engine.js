// FlowDSL interpreter for the browser arena. Same semantics and cost model as kernel/pfsp.c,
// but a different random generator, so results match statistically rather than bit for bit.
function mulberry(a){return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function makespan(p,perm){const m=p[0].length,c=new Array(m).fill(0);for(const j of perm){let t=0;for(let i=0;i<m;i++){t=Math.max(t,c[i])+p[j][i];c[i]=t}}return c[m-1]}
function makeInstance(kind,n,m,seed){const r=mulberry(seed),u=(a,b)=>a+Math.floor(r()*(b-a+1)),jc=Array.from({length:n},()=>u(20,80)),mc=Array.from({length:m},()=>u(20,80));
  return Array.from({length:n},(_,j)=>Array.from({length:m},(_,i)=>kind==='jobcorr'?jc[j]+u(-19,19):kind==='machcorr'?mc[i]+u(-19,19):kind==='sparse'?(r()<.4?0:u(1,99)):kind==='bimodal'?(r()<.7?u(1,20):u(80,99)):u(1,99)))}
function solve(prog,p,seed,k){
  const n=p.length,m=p[0].length,W=m+1,R=mulberry(seed),ri=k=>Math.floor(R()*k),B=k*n*n*m;let sum=0;for(const r of p)for(const x of r)sum+=x;const av=sum/(n*m)||1;
  const jf=p.map(r=>{const mu=r.reduce((a,b)=>a+b,0)/m;return{TOT:mu/av,SD:Math.sqrt(r.reduce((a,x)=>a+(x-mu)**2,0)/m)/av,SLOPE:r.reduce((a,x,i)=>a+(2*i-(m-1))*x,0)/(m*m*av),FIRST:r[0]/av,LAST:r[m-1]/av,MAXP:Math.max(...r)/av}});
  const E=new Int32Array((n+2)*W),Q=new Int32Array((n+2)*W),F=new Int32Array((n+2)*W),C=new Int32Array(n+2);
  let cur=[],val=0,pool=[...Array(n).keys()],inc=[],incpool=[],incval=0,best=null,bestval=0,stag=0,stop=false,cells=0;
  const ch=c=>{cells+=c;if(cells>=B)stop=true},size=e=>1+e.slice(1).reduce((a,x)=>a+(Array.isArray(x)?size(x):0),0),has=(e,s)=>s.includes(e[0])||e.slice(1).some(x=>Array.isArray(x)&&has(x,s));
  const g=(e,x)=>{const o=e[0];if(o==='c')return e[1];if(o==='RND')return R();if(o==='LNR')return Math.log(R()+1e-300);if(e.length===1)return x[o];const a=g(e[1],x);if(o==='neg')return-a;if(o==='abs')return Math.abs(a);const b=g(e[2],x);
    return o==='+'?a+b:o==='-'?a-b:o==='*'?a*b:o==='/'?(Math.abs(b)<1e-9?a:a/b):o==='min'?Math.min(a,b):o==='max'?Math.max(a,b):a>b?1:0},ev=(e,x)=>{const v=g(e,x);return isFinite(v)?v:0};
  const heads=()=>{E.fill(0,0,W);for(let k=0;k<cur.length;k++){const pj=p[cur[k]],a=k*W,b=a+W;let v=0;E[b]=0;for(let i=0;i<m;i++){v=Math.max(E[a+i+1],v)+pj[i];E[b+i+1]=v}}};
  const tails=()=>{const nc=cur.length;Q.fill(0,nc*W,nc*W+W);for(let k=nc-1;k>=0;k--){const pj=p[cur[k]],b=k*W,a=b+W;let v=0;Q[b+m]=0;for(let i=m-1;i>=0;i--){v=Math.max(Q[a+i],v)+pj[i];Q[b+i]=v}}};
  const bi=(job,tie,w)=>{const nc=cur.length,pj=p[job];heads();tails();let lo=1e9;for(let k=0;k<=nc;k++){const a=k*W;let v=0,c=0;for(let i=0;i<m;i++){v=Math.max(E[a+i+1],v)+pj[i];F[a+i]=v;const t=v+Q[a+i];if(t>c)c=t}C[k]=c;if(c<lo)lo=c}ch(m*(3*nc+1));
    if(!tie){let k=0;while(C[k]!==lo)k++;return[k,lo]}const need=has(tie,['GAPIN','SLACK','FSUM']);let bp=-1,bv=0,cnt=0;const x={...jf[job]};
    for(let k=0;k<=nc;k++){if(!(w>0)&&C[k]!==lo)continue;cnt++;x.POSF=nc?k/nc:0;if(need){let gp=0,sl=0,fs=0;const a=k*W;for(let i=0;i<m;i++){gp+=F[a+i]-pj[i]-E[a+i+1];sl+=C[k]-F[a+i]-Q[a+i];fs+=F[a+i]}x.GAPIN=gp/av;x.SLACK=sl/av;x.FSUM=fs/av}
      let v=ev(tie,x);if(w>0)v=C[k]/av+w*v;if(bp<0||v<bv){bv=v;bp=k}}ch(cnt*(4*size(tie)+(need?2*m:0)));return[bp,C[bp]]};
  const sx=()=>({DELTA:(val-incval)/av,GAPB:(incval-bestval)/av,PROG:Math.min(1,cells/B),STAG:stag/n,NN:n/50,MM:m/10}),desc=(a,s)=>a.map((x,i)=>i).sort((x,y)=>s[y]-s[x]||x-y).map(i=>a[i]);
  const order=e=>{const nc=cur.length,sv=has(e,['SAVE']),c0=sv?makespan(p,cur):0;if(sv)ch(3*nc*m);ch(4*nc*size(e)+(nc*nc>>2));return desc(cur,cur.map((j,k)=>ev(e,{...jf[j],POSQ:k/nc,SAVE:sv?(c0-makespan(p,cur.filter((_,q)=>q!==k)))/av:0})))};
  const record=()=>{if(!best||val<bestval){best=cur.slice();bestval=val;stag=0}else stag++},setinc=()=>{inc=cur.slice();incpool=pool.slice();incval=val};
  const block=b=>{for(const s of b){if(stop)return;stmt(s)}};
  const stmt=s=>{const k=s[0];ch(20);
    if(k==='SORT'){const v=pool.map(j=>ev(s[1],jf[j]));ch(4*pool.length*size(s[1])+(pool.length**2>>2));pool=desc(pool,v)}
    else if(k==='INSERT'){while(pool.length&&!stop){const j=pool[0],[q,c]=bi(j,s[3],s[1]);pool.shift();cur.splice(q,0,j);val=c;if(s[2]&&cur.length>2){const nb=[];for(let z=Math.max(0,q-s[2]);z<=Math.min(cur.length-1,q+s[2]);z++)if(z!==q)nb.push(cur[z]);
      for(const y of nb){if(stop)break;const z=cur.indexOf(y);cur.splice(z,1);const[a,b]=bi(y,s[3],s[1]);if(b<val){cur.splice(a,0,y);val=b}else cur.splice(z,0,y)}}}}
    else if(k==='REMOVE'){const d=Math.min(cur.length,Math.max(0,Math.floor(ev(s[2],sx())+.5)));if(d<=0)return;if(s[1]===0)for(let t=0;t<d;t++)pool.push(cur.splice(ri(cur.length),1)[0]);else if(s[1]===1)pool.push(...cur.splice(ri(cur.length-d+1),d));else{const v=order(s[3]).slice(0,d);pool.push(...v);cur=cur.filter(j=>!v.includes(j))}ch(20*d)}
    else if(k==='LSINS'){if(cur.length<2)return;for(let t=0;t<(s[2]||50)&&!stop;t++){let imp=false,jobs;if(s[1]===2)jobs=order(s[5]);else{jobs=cur.slice();if(s[1]===0)for(let a=jobs.length-1;a>0;a--){const r=ri(a+1);[jobs[a],jobs[r]]=[jobs[r],jobs[a]]}}
      for(const j of jobs){if(stop)break;const z=cur.indexOf(j);cur.splice(z,1);const[a,c]=bi(j,s[4],0);if(c<val){cur.splice(a,0,j);val=c;imp=true}else if(c===val&&s[3])cur.splice(a,0,j);else cur.splice(z,0,j)}if(!imp)break}}
    else if(k==='LSSWAP'){const nc=cur.length;if(nc<2)return;for(let t=0;t<(s[1]||50)&&!stop;t++){let imp=false;for(let a=0;a<nc-1;a++){const q=cur.slice();[q[a],q[a+1]]=[q[a+1],q[a]];const c=makespan(p,q);if(c<val||(c===val&&s[2])){imp=imp||c<val;cur=q;val=c}}ch(4*nc*m);if(!imp)break}}
    else if(k==='SHAKE'){ch(20*s[1]);if(cur.length>1)for(let t=0;t<s[1];t++){const a=ri(cur.length),b=ri(cur.length);[cur[a],cur[b]]=[cur[b],cur[a]]}}
    else if(k==='EVAL'){ch(cur.length*m);val=cur.length?makespan(p,cur):0}
    else if(k==='ACCEPT'){record();const x=sx();ch(4*size(s[1])+2*n);if(val<=incval||ev(s[1],x)>0)setinc();else{cur=inc.slice();pool=incpool.slice();val=incval}}
    else if(k==='IF')block(ev(s[1],sx())>0?s[2]:s[3]);
    else if(k==='REPEAT'){for(let t=0;t<s[1]&&!stop;t++)block(s[2])}
    else if(k==='RESTART'){ch(4*n);if(!best)return;cur=best.slice();val=bestval;const h=new Set(best);pool=[...Array(n).keys()].filter(j=>!h.has(j));setinc();stag=0}};
  block(prog.init);if(!stop||!pool.length){record();setinc()}if(prog.loop.length)while(!stop)block(prog.loop);if(!pool.length&&cur.length===n&&(!best||val<bestval))record();
  const ok=best&&best.length===n&&new Set(best).size===n,truth=ok?makespan(p,best):null;return{perm:best||[],reported:bestval,truth,ok:ok&&truth===bestval}}
if(typeof self!=='undefined'&&typeof window==='undefined')self.onmessage=e=>{const{id,a,b,kind,n,m,k,count,seed}=e.data;for(let i=0;i<count;i++){const p=makeInstance(kind,n,m,seed*1000+i),x=solve(a,p,i*7+1,k),y=solve(b,p,i*7+1,k);self.postMessage({id,i,p:i?null:p,x,y})}self.postMessage({id,done:1})};
if(typeof module!=='undefined')module.exports={solve,makespan,makeInstance,mulberry};
