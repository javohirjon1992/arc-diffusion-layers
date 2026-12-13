/* Enumerate supports containing one of two orbit representatives.
   Each invocation owns all mutable state. Least-significant limb first. */
#include <stdint.h>
#include <string.h>
struct search {int n,w,k,best; const uint64_t *cols; uint64_t *witness;};
static void visit(struct search *s,int start,int anchor,int depth,uint64_t *x,const uint64_t *y){
    int cost=depth;
    for(int h=0;h<s->w;h++) cost+=__builtin_popcountll(y[h]);
    if(cost<s->best){s->best=cost;memcpy(s->witness,x,8*s->w);}
    if(depth==s->k)return;
    for(int j=start;j<s->n;j++){
        if(j==anchor)continue;
        uint64_t next[8],bit=UINT64_C(1)<<(j%64);
        for(int h=0;h<s->w;h++)next[h]=y[h]^s->cols[j*s->w+h];
        x[j/64]^=bit;
        visit(s,j+1,anchor,depth+1,x,next);
        x[j/64]^=bit;
    }
}
int run(int n,int word,int k,const uint64_t *cols,uint64_t *witness){
    struct search s={n,(n+63)/64,k,n+2,cols,witness};
    for(int j=0;j<=word;j+=word){
        uint64_t x[8]={0};x[j/64]=UINT64_C(1)<<(j%64);
        visit(&s,0,j,1,x,cols+j*s.w);
    }
    return s.best;
}
