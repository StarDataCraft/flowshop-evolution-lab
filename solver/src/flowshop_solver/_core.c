/* Iterated greedy with slack tie-breaking (the "minimal" evolved algorithm). */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#ifdef _WIN32
#include <windows.h>
static double now(void){return GetTickCount64()*1e-3;}
#else
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+1e-9*t.tv_nsec;}
#endif
typedef int64_t I;
typedef struct{int n,m,W,len;const I*p;I*e,*q,*f,*C;int*a;uint64_t s;double end;}S;
static uint64_t rn(S*s){uint64_t z=(s->s+=0x9E3779B97F4A7C15ULL);z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}
/* Best position for job j. Ties: first position, or the one with most total slack. */
static int best(S*s,int j,int slack,I*out){
  int m=s->m,W=s->W,n=s->len;const I*pj=s->p+(size_t)j*m;I lo=INT64_MAX;
  memset(s->e,0,W*sizeof(I));memset(s->q+(size_t)n*W,0,W*sizeof(I));
  for(int k=0;k<n;k++){const I*x=s->p+(size_t)s->a[k]*m;I*a=s->e+(size_t)k*W,*b=a+W,v=0;b[0]=0;for(int i=0;i<m;i++){I h=a[i+1]>v?a[i+1]:v;b[i+1]=v=h+x[i];}}
  for(int k=n-1;k>=0;k--){const I*x=s->p+(size_t)s->a[k]*m;I*b=s->q+(size_t)k*W,*a=b+W,v=0;b[m]=0;for(int i=m-1;i>=0;i--){I h=a[i]>v?a[i]:v;b[i]=v=h+x[i];}}
  for(int k=0;k<=n;k++){const I*a=s->e+(size_t)k*W+1,*b=s->q+(size_t)k*W;I*f=s->f+(size_t)k*W,v=0,c=0;for(int i=0;i<m;i++){I h=a[i]>v?a[i]:v;f[i]=v=h+pj[i];if(v+b[i]>c)c=v+b[i];}s->C[k]=c;if(c<lo)lo=c;}
  int bp=-1;I bs=-1;
  for(int k=0;k<=n;k++){if(s->C[k]!=lo)continue;if(!slack){bp=k;break;}I z=0;const I*b=s->q+(size_t)k*W,*f=s->f+(size_t)k*W;for(int i=0;i<m;i++)z+=lo-f[i]-b[i];if(z>bs){bs=z;bp=k;}}
  *out=lo;return bp;}
static void put(S*s,int k,int j){memmove(s->a+k+1,s->a+k,(s->len-k)*sizeof(int));s->a[k]=j;s->len++;}
static int cut(S*s,int k){int j=s->a[k];memmove(s->a+k,s->a+k+1,(s->len-k-1)*sizeof(int));s->len--;return j;}
static void local(S*s,I*c,int once,int neutral,int*o){
  int n=s->len;if(n<2)return;
  for(int r=0;r<(once?1:50);r++){int imp=0;memcpy(o,s->a,n*sizeof(int));for(int k=n-1;k>0;k--){int z=(int)(rn(s)%(k+1)),t=o[k];o[k]=o[z];o[z]=t;}
    for(int t=0;t<n;t++){int k=0;while(s->a[k]!=o[t])k++;cut(s,k);I v;int b=best(s,o[t],neutral,&v);if(v<*c){put(s,b,o[t]);*c=v;imp=1;}else if(v==*c&&neutral)put(s,b,o[t]);else put(s,k,o[t]);if(now()>=s->end)return;}
    if(!imp)return;}}
static PyObject*solve(PyObject*self,PyObject*args){
  Py_buffer b;int n,m;double sec;unsigned long long seed;(void)self;if(!PyArg_ParseTuple(args,"y*iidK",&b,&n,&m,&sec,&seed))return NULL;
  if(n<1||m<1||(size_t)b.len!=(size_t)n*m*sizeof(I)){PyBuffer_Release(&b);PyErr_SetString(PyExc_ValueError,"bad table size");return NULL;}
  S st,*s=&st;memset(s,0,sizeof st);s->n=n;s->m=m;s->W=m+1;s->p=(const I*)b.buf;s->s=seed;size_t z=(size_t)(n+2)*(m+1);
  I*M=calloc(3*z+2*n+4,sizeof(I));int*v=calloc(5*(size_t)(n+2),sizeof(int));if(!M||!v){free(M);free(v);PyBuffer_Release(&b);return PyErr_NoMemory();}
  I c=0,bc,ic;long it=0;int*o=v+(n+2),*inc=o+(n+2),*top=inc+(n+2),*ord=top+(n+2);
  Py_BEGIN_ALLOW_THREADS
  s->e=M;s->q=M+z;s->f=M+2*z;s->C=M+3*z;I*tot=M+3*z+n+2;s->a=v;s->end=now()+sec;
  for(int j=0;j<n;j++){for(int i=0;i<m;i++)tot[j]+=s->p[(size_t)j*m+i];int k=j;while(k>0&&tot[ord[k-1]]<tot[j]){ord[k]=ord[k-1];k--;}ord[k]=j;}
  for(int t=0;t<n;t++){int k=best(s,ord[t],0,&c);put(s,k,ord[t]);}
  local(s,&c,0,1,o);bc=ic=c;memcpy(inc,s->a,n*sizeof(int));memcpy(top,s->a,n*sizeof(int));
  while(n>2&&now()<s->end){it++;int r[2];r[0]=cut(s,(int)(rn(s)%s->len));r[1]=cut(s,(int)(rn(s)%s->len));
    I pc=0;{I u[1];(void)u;/* makespan of the partial sequence */I*h=s->e;memset(h,0,s->W*sizeof(I));for(int k=0;k<s->len;k++){const I*x=s->p+(size_t)s->a[k]*m;I w=0;for(int i=0;i<m;i++){I y=h[i+1]>w?h[i+1]:w;h[i+1]=w=y+x[i];}}pc=h[m];}
    local(s,&pc,1,0,o);for(int t=0;t<2;t++){int k=best(s,r[t],0,&c);put(s,k,r[t]);}
    local(s,&c,0,1,o);if(c<bc){bc=c;memcpy(top,s->a,n*sizeof(int));}
    if(c<=ic){ic=c;memcpy(inc,s->a,n*sizeof(int));}else{c=ic;memcpy(s->a,inc,n*sizeof(int));}}
  Py_END_ALLOW_THREADS
  PyObject*L=PyList_New(n);if(L)for(int k=0;k<n;k++)PyList_SET_ITEM(L,k,PyLong_FromLong(top[k]));
  free(M);free(v);PyBuffer_Release(&b);return L?Py_BuildValue("NLl",L,(long long)bc,it):NULL;}
static PyMethodDef F[]={{"solve",solve,METH_VARARGS,"solve(int64 bytes, n, m, seconds, seed)"},{0}};
static struct PyModuleDef D={PyModuleDef_HEAD_INIT,"_core",0,-1,F,0,0,0,0};
PyMODINIT_FUNC PyInit__core(void){return PyModule_Create(&D);}
