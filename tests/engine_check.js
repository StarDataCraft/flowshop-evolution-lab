// Compares the browser engine with C-kernel numbers on the same matrices (statistical, fresh RNG).
const fs=require('fs'),{solve}=require('../lab/engine.js'),D=JSON.parse(fs.readFileSync(process.argv[2]));
for(const a in D.algos){let s=0,bad=0,c=0;D.inst.forEach((p,i)=>{for(let q=0;q<4;q++){const r=solve(D.algos[a],p,i*10+q+1,60);if(!r.ok)bad++;s+=r.truth/D.c[a][i]-1;c++}});console.log(a.padEnd(20),'js vs C',(100*s/c).toFixed(3)+'%','bad',bad)}
