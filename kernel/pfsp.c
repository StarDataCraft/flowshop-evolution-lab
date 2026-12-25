/* Permutation flow-shop kernel: DSL interpreter, native reference IG, evaluator.
 * Cost model: 1 "cell" = one max-plus update of one (job,machine) entry. Every
 * statement costs >=20 cells (interpreter overhead, calibrated against wall time), so every program terminates within its budget.   */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#define MAXS 48
enum {S_SORT=1,S_INSERT,S_REMOVE,S_LSINS,S_LSSWAP,S_SHAKE,S_EVAL,S_ACCEPT,S_IF,S_REPEAT,S_RESTART};
enum {F_TOT=1,F_SD,F_SLOPE,F_FIRST,F_LAST,F_MAXP,F_POSQ,F_SAVE,F_POSF=10,F_GAPIN,F_SLACK,F_FSUM,F_FF,F_FFK,
      F_DELTA=20,F_GAPB,F_PROG,F_STAG,F_NN,F_MM,F_RND=30,F_LNR,
      O_ADD=40,O_SUB,O_MUL,O_DIV,O_MIN,O_MAX,O_NEG,O_ABS,O_GT,CONST=100};
typedef int32_t I;
typedef struct {
  int n,m,W; const I *p; double avgp; double *jf;          /* job features n*8 */
  uint64_t rng; int64_t cells,budget; double tlim,t0;
  int *cur,nc,*pool,np; I curval;
  int *inc,ninc,*incpool,nincp; I incval;
  int *best,nb; I bestval; int has;
  int64_t ck[4]; int stag; int64_t iters; int stop;
  I *e,*q,*f,*C; int *ord,*tmp; double *sc,*save; const double *K; double x[32];
} St;
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+1e-9*t.tv_nsec;}
static inline uint64_t rn(uint64_t *s){uint64_t z=(*s+=0x9E3779B97F4A7C15ULL);
  z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}
static inline double ru(uint64_t *s){return (double)(rn(s)>>11)*(1.0/9007199254740992.0);}
static inline int ri(uint64_t *s,int k){return (int)(rn(s)%(uint64_t)k);}

/* Independent evaluator: plain recurrence, shares nothing with the search code. */
int64_t eval_perm(int n,int m,const I*p,const int*perm,int len){
  int64_t*c=calloc(m,8),r; for(int k=0;k<len;k++){const I*pj=p+(size_t)perm[k]*m;int64_t prev=0;
    for(int i=0;i<m;i++){int64_t s=c[i]>prev?c[i]:prev;prev=c[i]=s+pj[i];}}
  r=c[m-1];free(c);(void)n;return r;}

static const int* expr_end(const int*c){return c+1+c[0];}
static int uses(const int*c,int tok){for(int i=1;i<=c[0];i++){if(c[i]==CONST){i++;continue;}if(c[i]==tok)return 1;}return 0;}
static int nodes(const int*c){int k=0;for(int i=1;i<=c[0];i++){if(c[i]==CONST)i++;k++;}return k;}
static double ev(St*S,const int*c){
  double s[MAXS];int t=0;
  for(int i=1;i<=c[0];i++){int o=c[i];
    if(o==CONST){s[t++]=S->K[c[++i]];}
    else if(o<30)s[t++]=S->x[o];
    else if(o==F_RND)s[t++]=ru(&S->rng);
    else if(o==F_LNR)s[t++]=log(ru(&S->rng)+1e-300);
    else if(o==O_NEG)s[t-1]=-s[t-1];
    else if(o==O_ABS)s[t-1]=fabs(s[t-1]);
    else{double b=s[--t],a=s[t-1],r=0;switch(o){case O_ADD:r=a+b;break;case O_SUB:r=a-b;break;case O_MUL:r=a*b;break;
      case O_DIV:r=fabs(b)<1e-9?a:a/b;break;case O_MIN:r=a<b?a:b;break;case O_MAX:r=a>b?a:b;break;case O_GT:r=a>b?1:0;}s[t-1]=r;}}
  return isfinite(s[0])?s[0]:0.0;}
static void state_x(St*S){S->x[F_DELTA]=(S->curval-S->incval)/S->avgp;S->x[F_GAPB]=(S->incval-S->bestval)/S->avgp;
  double pr=S->tlim>0?(now()-S->t0)/S->tlim:(double)S->cells/(double)S->budget;S->x[F_PROG]=pr>1?1:pr;
  S->x[F_STAG]=(double)S->stag/S->n;S->x[F_NN]=S->n/50.0;S->x[F_MM]=S->m/10.0;}
static void charge(St*S,int64_t c){S->cells+=c;
  if(S->tlim>0){if(now()-S->t0>=S->tlim)S->stop=1;}else if(S->cells>=S->budget)S->stop=1;}

static void heads(St*S,const int*seq,int nc){int m=S->m,W=S->W;I*e=S->e;memset(e,0,W*sizeof(I));
  for(int k=0;k<nc;k++){const I*pj=S->p+(size_t)seq[k]*m;I*a=e+(size_t)k*W,*b=a+W;I v=0;b[0]=0;
    for(int i=0;i<m;i++){I s=a[i+1]>v?a[i+1]:v;v=s+pj[i];b[i+1]=v;}}}
static void tails(St*S,const int*seq,int nc){int m=S->m,W=S->W;I*q=S->q;memset(q+(size_t)nc*W,0,W*sizeof(I));
  for(int k=nc-1;k>=0;k--){const I*pj=S->p+(size_t)seq[k]*m;I*a=q+(size_t)(k+1)*W,*b=a-W;I v=0;b[m]=0;
    for(int i=m-1;i>=0;i--){I s=a[i]>v?a[i]:v;v=s+pj[i];b[i]=v;}}}
/* Taillard acceleration: best position for job in cur (which excludes it). */
static int best_insert(St*S,int job,const int*tie,double w,I*Cout){
  int m=S->m,W=S->W,nc=S->nc;const I*pj=S->p+(size_t)job*m;heads(S,S->cur,nc);tails(S,S->cur,nc);
  I bestC=INT32_MAX;
  for(int k=0;k<=nc;k++){const I*a=S->e+(size_t)k*W+1,*b=S->q+(size_t)k*W;I*f=S->f+(size_t)k*W;I v=0,c=0;
    for(int i=0;i<m;i++){I s=a[i]>v?a[i]:v;v=s+pj[i];f[i]=v;I t=v+b[i];if(t>c)c=t;}
    S->C[k]=c;if(c<bestC)bestC=c;}
  charge(S,(int64_t)m*(3*nc+1));
  int bp=-1;
  if(tie[0]==0){for(int k=0;k<=nc;k++)if(S->C[k]==bestC){bp=k;break;}}
  else{int ff=uses(tie,F_FF)||uses(tie,F_FFK);int need=uses(tie,F_GAPIN)||uses(tie,F_SLACK)||uses(tie,F_FSUM),nn=nodes(tie);double bv=0;
    memcpy(S->x+1,S->jf+(size_t)job*8,8*sizeof(double));int64_t cnt=0;
    for(int k=0;k<=nc;k++){if(w<=0&&S->C[k]!=bestC)continue;cnt++;
      S->x[F_POSF]=nc?(double)k/nc:0;
      if(need){const I*a=S->e+(size_t)k*W+1,*b=S->q+(size_t)k*W,*f=S->f+(size_t)k*W;int64_t g=0,sl=0,fs=0;
        for(int i=0;i<m;i++){g+=f[i]-pj[i]-a[i];sl+=S->C[k]-(f[i]+b[i]);fs+=f[i];}
        S->x[F_GAPIN]=g/S->avgp;S->x[F_SLACK]=sl/S->avgp;S->x[F_FSUM]=fs/S->avgp;}
      if(ff){ /* idle-time estimate of Fernandez-Viagas & Framinan (2014); FFK = switched off for the n-th job */
        const I*a=S->e+(size_t)k*W+1,*f=S->f+(size_t)k*W;int64_t it=0;
        if(k==nc){for(int i=0;i<m;i++)it+=f[i]-a[i]-pj[i];}
        else{const I*e1=a+W,*pl=S->p+(size_t)S->cur[k]*m;int64_t fp=0;for(int i=0;i<m;i++){it+=f[i]-e1[i]+pl[i]-pj[i]+(i&&fp>f[i]?fp-f[i]:0);fp=(fp>f[i]?fp:f[i])+pl[i];}}
        S->x[F_FF]=it/S->avgp;S->x[F_FFK]=nc+1==S->n?0:it/S->avgp;}
      double v=ev(S,tie);if(w>0)v=S->C[k]/S->avgp+w*v;
      if(bp<0||v<bv){bv=v;bp=k;}}
    charge(S,cnt*(4*nn+(need?2*m:0)+(ff?2*m:0)));}
  *Cout=S->C[bp];return bp;}
static void ins(int*a,int*n,int k,int j){memmove(a+k+1,a+k,(*n-k)*sizeof(int));a[k]=j;(*n)++;}
static int del(int*a,int*n,int k){int j=a[k];memmove(a+k,a+k+1,(*n-k-1)*sizeof(int));(*n)--;return j;}
static void jobx(St*S,int j){memcpy(S->x+1,S->jf+(size_t)j*8,8*sizeof(double));}
/* stable descending order of items by score -> ord holds indices */
static void sortdesc(St*S,int k){for(int a=0;a<k;a++){double v=S->sc[a];int b=a;while(b>0&&S->sc[S->ord[b-1]]<v){S->ord[b]=S->ord[b-1];b--;}S->ord[b]=a;}}
static void score_seq(St*S,const int*ex){int nc=S->nc,m=S->m,W=S->W;int sv=uses(ex,F_SAVE);
  if(sv){heads(S,S->cur,nc);tails(S,S->cur,nc);charge(S,(int64_t)3*nc*m);I C=S->q[0];
    for(int k=0;k<nc;k++){I c=0;const I*a=S->e+(size_t)k*W+1,*b=S->q+(size_t)(k+1)*W;for(int i=0;i<m;i++)if(a[i]+b[i]>c)c=a[i]+b[i];S->save[k]=(C-c)/S->avgp;}}
  charge(S,(int64_t)4*nc*nodes(ex)+(int64_t)nc*nc/4);
  for(int k=0;k<nc;k++){jobx(S,S->cur[k]);S->x[F_POSQ]=(double)k/nc;S->x[F_SAVE]=sv?S->save[k]:0;S->sc[k]=ev(S,ex);}
  sortdesc(S,nc);}
static void ckpt(St*S){static const double fr[3]={1/30.,.1,1/3.};for(int i=0;i<3;i++)if(S->ck[i]<0&&S->has&&S->cells>=fr[i]*S->budget)S->ck[i]=S->bestval;}
static void record(St*S){ckpt(S);if(!S->has||S->curval<S->bestval){S->has=1;S->bestval=S->curval;S->nb=S->nc;memcpy(S->best,S->cur,S->nc*sizeof(int));S->stag=0;}else S->stag++;}
static void setinc(St*S){S->incval=S->curval;S->ninc=S->nc;memcpy(S->inc,S->cur,S->nc*sizeof(int));S->nincp=S->np;memcpy(S->incpool,S->pool,S->np*sizeof(int));}

static void block(St*S,const int*c);
static void stmt(St*S,const int*c){
  int op=c[0];charge(S,20);
  switch(op){
  case S_SORT:{for(int k=0;k<S->np;k++){jobx(S,S->pool[k]);S->x[F_POSQ]=0;S->x[F_SAVE]=0;S->sc[k]=ev(S,c+1);}
    charge(S,(int64_t)4*S->np*nodes(c+1)+(int64_t)S->np*S->np/4);sortdesc(S,S->np);for(int k=0;k<S->np;k++)S->tmp[k]=S->pool[S->ord[k]];memcpy(S->pool,S->tmp,S->np*sizeof(int));break;}
  case S_INSERT:{double w=c[1]/100.0;int re=c[2];const int*tie=c+3;int done=0,tot=S->np;
    while(done<tot&&!S->stop){int j=S->pool[done];I C;int p=best_insert(S,j,tie,w,&C);ins(S->cur,&S->nc,p,j);S->curval=C;done++;
      if(re>0&&S->nc>2){int a=p-re<0?0:p-re,b=p+re>=S->nc?S->nc-1:p+re,cnt=0;for(int k=a;k<=b;k++)if(k!=p)S->tmp[cnt++]=S->cur[k];
        for(int t=0;t<cnt&&!S->stop;t++){int k=0;while(S->cur[k]!=S->tmp[t])k++;int jj=del(S->cur,&S->nc,k);int pp=best_insert(S,jj,tie,w,&C);
          if(C<S->curval){ins(S->cur,&S->nc,pp,jj);S->curval=C;}else ins(S->cur,&S->nc,k,jj);}}}
    memmove(S->pool,S->pool+done,(tot-done)*sizeof(int));S->np=tot-done;break;}
  case S_REMOVE:{int sel=c[1];const int*de=c+2,*se=expr_end(de);state_x(S);double dv=ev(S,de);int d=dv<0?0:dv>S->nc?S->nc:(int)floor(dv+0.5);if(d>S->nc)d=S->nc;
    if(d<=0)break;
    if(sel==0){for(int t=0;t<d;t++)S->pool[S->np++]=del(S->cur,&S->nc,ri(&S->rng,S->nc));}
    else if(sel==1){int s=ri(&S->rng,S->nc-d+1);for(int t=0;t<d;t++)S->pool[S->np++]=del(S->cur,&S->nc,s);}
    else{score_seq(S,se);for(int t=0;t<d;t++)S->tmp[t]=S->cur[S->ord[t]];
      for(int t=0;t<d;t++){int k=0;while(S->cur[k]!=S->tmp[t])k++;S->pool[S->np++]=del(S->cur,&S->nc,k);}}
    charge(S,20*d);break;}
  case S_LSINS:{int om=c[1],mp=c[2],neu=c[3];const int*tie=c+4,*oe=expr_end(tie);if(mp<=0)mp=50;if(S->nc<2)break;
    int nc=S->nc,*jobs=malloc(nc*sizeof(int));
    for(int pass=0;pass<mp&&!S->stop;pass++){int imp=0;
      if(om==2){score_seq(S,oe);for(int k=0;k<nc;k++)jobs[k]=S->cur[S->ord[k]];}
      else{memcpy(jobs,S->cur,nc*sizeof(int));if(om==0)for(int k=nc-1;k>0;k--){int r=ri(&S->rng,k+1),t=jobs[k];jobs[k]=jobs[r];jobs[r]=t;}}
      for(int t=0;t<nc&&!S->stop;t++){int k=0;while(S->cur[k]!=jobs[t])k++;del(S->cur,&S->nc,k);I C;int p=best_insert(S,jobs[t],tie,0,&C);
        if(C<S->curval){ins(S->cur,&S->nc,p,jobs[t]);S->curval=C;imp=1;}
        else if(C==S->curval&&neu)ins(S->cur,&S->nc,p,jobs[t]);
        else ins(S->cur,&S->nc,k,jobs[t]);}
      if(!imp)break;}
    free(jobs);break;}
  case S_LSSWAP:{int mp=c[1],neu=c[2],m=S->m,W=S->W,nc=S->nc;if(mp<=0)mp=50;if(nc<2)break;
    for(int pass=0;pass<mp&&!S->stop;pass++){int imp=0;tails(S,S->cur,nc);memset(S->e,0,W*sizeof(I));
      for(int k=0;k+1<nc;k++){I*a=S->e+(size_t)k*W;const I*b=S->q+(size_t)(k+2)*W;int x=S->cur[k],y=S->cur[k+1];const I*px=S->p+(size_t)x*m,*py=S->p+(size_t)y*m;
        I v=0,u=0,C=0;for(int i=0;i<m;i++){v=(a[i+1]>v?a[i+1]:v)+py[i];u=(u>v?u:v)+px[i];if(u+b[i]>C)C=u+b[i];}
        if(C<S->curval||(C==S->curval&&neu)){if(C<S->curval)imp=1;S->curval=C;S->cur[k]=y;S->cur[k+1]=x;}
        const I*pj=S->p+(size_t)S->cur[k]*m;I*d=a+W;v=0;d[0]=0;for(int i=0;i<m;i++){v=(a[i+1]>v?a[i+1]:v)+pj[i];d[i+1]=v;}}
      charge(S,(int64_t)4*nc*m);if(!imp)break;}
    break;}
  case S_SHAKE:{int k=c[1];charge(S,20*k);if(S->nc<2)break;while(k--){int a=ri(&S->rng,S->nc),b=ri(&S->rng,S->nc),t=S->cur[a];S->cur[a]=S->cur[b];S->cur[b]=t;}break;}
  case S_EVAL:{charge(S,(int64_t)S->nc*S->m);heads(S,S->cur,S->nc);S->curval=S->e[(size_t)S->nc*S->W+S->m];break;}
  case S_ACCEPT:{record(S);state_x(S);charge(S,4*nodes(c+1)+2*S->n);if(S->curval<=S->incval||ev(S,c+1)>0)setinc(S);
    else{S->nc=S->ninc;memcpy(S->cur,S->inc,S->nc*sizeof(int));S->np=S->nincp;memcpy(S->pool,S->incpool,S->np*sizeof(int));S->curval=S->incval;}break;}
  case S_IF:{const int*ex=c+1;const int*A=expr_end(ex);const int*B=A+1+A[0];state_x(S);if(ev(S,ex)>0)block(S,A+1);else block(S,B+1);break;}
  case S_REPEAT:{for(int r=0;r<c[1]&&!S->stop;r++)block(S,c+3);break;}
  case S_RESTART:{charge(S,4*S->n);if(!S->has)break;S->nc=S->nb;memcpy(S->cur,S->best,S->nc*sizeof(int));S->curval=S->bestval;
    /* pool := jobs not in best */ char*in=calloc(S->n,1);for(int k=0;k<S->nc;k++)in[S->cur[k]]=1;S->np=0;for(int j=0;j<S->n;j++)if(!in[j])S->pool[S->np++]=j;free(in);
    setinc(S);S->stag=0;break;}
  }}
/* block: [count, (len, stmt...)*] */
static void block(St*S,const int*c){int k=c[0];c++;while(k--&&!S->stop){stmt(S,c+1);c+=1+c[0];}}

static void features(int n,int m,const I*p,double*jf,double*avgp){int64_t T=0;for(int i=0;i<n*m;i++)T+=p[i];double av=(double)T/(n*m);if(av<=0)av=1;*avgp=av;
  for(int j=0;j<n;j++){const I*q=p+(size_t)j*m;int64_t s=0,mx=0,sl=0;for(int i=0;i<m;i++){s+=q[i];if(q[i]>mx)mx=q[i];sl+=(int64_t)(2*i-(m-1))*q[i];}
    double mu=(double)s/m,v=0;for(int i=0;i<m;i++){double d=q[i]-mu;v+=d*d;}
    double*x=jf+(size_t)j*8;x[0]=mu/av;x[1]=sqrt(v/m)/av;x[2]=(double)sl/((double)m*m*av);x[3]=q[0]/av;x[4]=q[m-1]/av;x[5]=mx/av;x[6]=x[7]=0;}}

/* code = [len, init-block..., len, loop-block...]; out = reported, nb, cells, iters, ck0..2 */
int run_prog(int n,int m,const I*p,const int*code,const double*K,uint64_t seed,int64_t budget,double tlim,int*perm,int64_t*out){
  St s,*S=&s;memset(S,0,sizeof s);S->n=n;S->m=m;S->W=m+1;S->p=p;S->K=K;S->rng=seed;S->budget=budget;S->tlim=tlim;S->t0=now();
  size_t sz=(size_t)(n+2)*(m+1);I*mat=calloc(3*sz+n+2,sizeof(I));int*iv=calloc(8*(size_t)(n+1),sizeof(int));double*dv=calloc((size_t)10*(n+1),sizeof(double));
  if(!mat||!iv||!dv){free(mat);free(iv);free(dv);return 2;}
  S->e=mat;S->q=mat+sz;S->f=mat+2*sz;S->C=mat+3*sz;S->cur=iv;S->pool=iv+(n+1);S->inc=iv+2*(n+1);S->incpool=iv+3*(n+1);S->best=iv+4*(n+1);S->ord=iv+5*(n+1);S->tmp=iv+6*(n+1);
  S->jf=dv;S->sc=dv+8*(n+1);S->save=dv+9*(n+1);S->ck[0]=S->ck[1]=S->ck[2]=-1;
  features(n,m,p,S->jf,&S->avgp);for(int j=0;j<n;j++)S->pool[j]=j;S->np=n;
  block(S,code+1);
  if(!S->stop||S->np==0){record(S);setinc(S);}
  const int*lp=code+1+code[0];
  if(lp[1]>0)while(!S->stop){block(S,lp+1);S->iters++;}
  if(S->np==0&&S->nc==n&&(!S->has||S->curval<S->bestval))record(S);
  out[0]=S->has?S->bestval:-1;out[1]=S->nb;out[2]=S->cells;out[3]=S->iters;for(int i=0;i<3;i++)out[4+i]=S->ck[i]<0?out[0]:S->ck[i];
  memcpy(perm,S->best,S->nb*sizeof(int));free(mat);free(iv);free(dv);return S->has?0:1;}

/* ---- Native Ruiz-Stuetzle IG, written separately from the interpreter. ---- */
int native_ig(int n,int m,const I*p,int d,double T,uint64_t seed,int64_t budget,double tlim,int*perm,int64_t*out){
  int W=m+2;I*E=calloc((size_t)(n+2)*W,4),*Q=calloc((size_t)(n+2)*W,4),*L=calloc(n+1,4);int*a=malloc(4*(n+1)*sizeof(int)),*b=a+n+1,*o=b+n+1,*rem=o+n+1;
  double t0=now();int64_t cells=0;double sum=0;for(int i=0;i<n*m;i++)sum+=p[i];double temp=T*sum/(n*m)/10;
  for(int j=0;j<n;j++){int64_t s=0;for(int i=0;i<m;i++)s+=p[j*m+i];int k=j;while(k>0&&L[k-1]<s){L[k]=L[k-1];o[k]=o[k-1];k--;}L[k]=(I)s;o[k]=j;}
  int len=0;I c=0;
#define OVER (tlim>0?now()-t0>=tlim:cells>=budget)
#define PLACE(J,CO,PO) do{ for(int k=1;k<=len;k++){I*x=E+(k-1)*W,*y=E+k*W;y[0]=0;for(int i=1;i<=m;i++)y[i]=(x[i]>y[i-1]?x[i]:y[i-1])+p[a[k-1]*m+i-1];}\
  for(int i=0;i<W;i++)Q[(len+1)*W+i]=0;for(int k=len;k>=1;k--){I*x=Q+(k+1)*W,*y=Q+k*W;y[m+1]=0;for(int i=m;i>=1;i--)y[i]=(x[i]>y[i+1]?x[i]:y[i+1])+p[a[k-1]*m+i-1];}\
  CO=INT32_MAX;PO=0;for(int k=0;k<=len;k++){I v=0,mx=0;for(int i=1;i<=m;i++){I h=E[k*W+i];v=(h>v?h:v)+p[(J)*m+i-1];if(v+Q[(k+1)*W+i]>mx)mx=v+Q[(k+1)*W+i];}if(mx<CO){CO=mx;PO=k;}}cells+=(int64_t)m*(3*len+1);}while(0)
#define PUT(P,J) do{for(int z=len;z>(P);z--)a[z]=a[z-1];a[P]=J;len++;}while(0)
#define CUT(P) do{for(int z=(P);z<len-1;z++)a[z]=a[z+1];len--;}while(0)
#define LS do{int imp=1;while(imp&&!OVER){imp=0;for(int k=0;k<n;k++)o[k]=a[k];for(int k=n-1;k>0;k--){int r=ri(&seed,k+1),t=o[k];o[k]=o[r];o[r]=t;}\
  for(int t=0;t<n&&!OVER;t++){int k=0;while(a[k]!=o[t])k++;CUT(k);I C2;int P2;PLACE(o[t],C2,P2);if(C2<c){PUT(P2,o[t]);c=C2;imp=1;}else PUT(k,o[t]);}}}while(0)
  {int*init=malloc(n*sizeof(int));memcpy(init,o,n*sizeof(int));for(int t=0;t<n;t++){I C2;int P2;PLACE(init[t],C2,P2);PUT(P2,init[t]);c=C2;}free(init);}
  LS;I bc=c,ic=c;memcpy(b,a,n*sizeof(int));memcpy(perm,a,n*sizeof(int));int64_t it=0;if(d>=n)d=n-1;
  while(!OVER&&n>1){for(int t=0;t<d;t++){int k=ri(&seed,len);rem[t]=a[k];CUT(k);}for(int t=0;t<d;t++){I C2;int P2;PLACE(rem[t],C2,P2);PUT(P2,rem[t]);c=C2;}
    LS;it++;if(c<=ic||ru(&seed)<=exp(-(c-ic)/temp)){ic=c;memcpy(b,a,n*sizeof(int));if(c<bc){bc=c;memcpy(perm,a,n*sizeof(int));}}else{memcpy(a,b,n*sizeof(int));c=ic;}}
  out[0]=bc;out[1]=n;out[2]=cells;out[3]=it;free(E);free(Q);free(L);free(a);return 0;}
