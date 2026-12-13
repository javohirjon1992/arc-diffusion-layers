/* Bit and cell branch-number search.
   cols: N columns of W unsigned 64-bit words each. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static int g_N, g_W, g_best;
static const uint64_t *g_cols;

static inline int pc(const uint64_t *v, int W){ int s=0; for(int i=0;i<W;i++) s+=__builtin_popcountll(v[i]); return s; }

static void rec_bit(int start, int depth, int maxw, uint64_t *acc){
    for(int j=start;j<g_N;j++){
        uint64_t *nxt = acc + g_W;
        const uint64_t *c = g_cols + (size_t)j*g_W;
        for(int i=0;i<g_W;i++) nxt[i]=acc[i]^c[i];
        int v = pc(nxt,g_W) + depth + 1;
        if(v < g_best) g_best = v;
        if(depth+1 < maxw && depth+2 < g_best) rec_bit(j+1, depth+1, maxw, nxt);
    }
}

int bn_bits(const uint64_t *cols, int N, int W, int maxw, int cur_best){
    g_N=N; g_W=W; g_cols=cols; g_best=cur_best>0?cur_best:1000000;
    uint64_t *acc = calloc((size_t)(maxw+1)*W, sizeof(uint64_t));
    rec_bit(0,0,maxw,acc);
    free(acc);
    return g_best;
}

/* Cell search with s-bit cells, nc = N/s */
static int c_s, c_nc, c_nv;
static uint64_t *c_img; /* [nc][nv][W] */

static inline int cellw(const uint64_t *v){
    int t=0; uint64_t m=(c_s==64)?~0ULL:((1ULL<<c_s)-1);
    for(int i=0;i<g_W;i++){ uint64_t x=v[i]; for(int k=0;k<64/c_s;k++){ if(x & m) t++; x >>= c_s; } }
    return t;
}

static void rec_cell(int start, int depth, int maxw, uint64_t *acc){
    for(int c=start;c<c_nc;c++){
        uint64_t *nxt = acc + g_W;
        for(int v=0; v<c_nv; v++){
            const uint64_t *im = c_img + ((size_t)c*c_nv + v)*g_W;
            for(int i=0;i<g_W;i++) nxt[i]=acc[i]^im[i];
            int val = cellw(nxt) + depth + 1;
            if(val < g_best) g_best = val;
            if(depth+1 < maxw && depth+2 < g_best) rec_cell(c+1, depth+1, maxw, nxt);
        }
    }
}

int bn_cells(const uint64_t *cols, int N, int W, int s, int maxw, int cur_best){
    g_N=N; g_W=W; g_cols=cols; g_best=cur_best>0?cur_best:1000000;
    c_s=s; c_nc=N/s; c_nv=(1<<s)-1;
    c_img = calloc((size_t)c_nc*c_nv*W, sizeof(uint64_t));
    for(int c=0;c<c_nc;c++) for(int v=1; v<=c_nv; v++){
        uint64_t *im = c_img + ((size_t)c*c_nv + (v-1))*W;
        for(int b=0;b<s;b++) if((v>>b)&1){ const uint64_t *col=cols+(size_t)(c*s+b)*W; for(int i=0;i<W;i++) im[i]^=col[i]; }
    }
    uint64_t *acc = calloc((size_t)(maxw+1)*W, sizeof(uint64_t));
    rec_cell(0,0,maxw,acc);
    free(acc); free(c_img);
    return g_best;
}
