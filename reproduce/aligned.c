#include <stdint.h>
#include <string.h>
/* A 5-bit column contains one bit in each of five 64-bit lanes. */
typedef struct {uint64_t lane[5];} state;
static inline int weight(state a){
    return __builtin_popcountll(a.lane[0]|a.lane[1]|a.lane[2]|a.lane[3]|a.lane[4]);
}
static inline state sum(state a,state b){
    for(int q=0;q<5;q++)a.lane[q]^=b.lane[q];
    return a;
}
int aligned3(const state *image,int *win){
    int best=65;
    for(int anchor=0;anchor<=32;anchor+=32)for(int a=0;a<31;a++){
        int i=anchor*31+a;state y=image[i];int cost=1+weight(y);
        if(cost<best){best=cost;win[0]=i;win[1]=win[2]=-1;}
        for(int j=0;j<64*31;j++){
            if(j/31==anchor)continue;
            state v=sum(y,image[j]);cost=2+weight(v);
            if(cost<best){best=cost;win[0]=i;win[1]=j;win[2]=-1;}
            for(int k=(j/31+1)*31;k<64*31;k++){
                if(k/31==anchor)continue;
                cost=3+weight(sum(v,image[k]));
                if(cost<best){best=cost;win[0]=i;win[1]=j;win[2]=k;}
            }
        }
    }
    return best;
}
