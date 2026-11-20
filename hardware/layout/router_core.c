/* bass-(inter)face - prototype v1 - grid path search used by route.py (two copper layers, 45-degree moves, vias).
   Dijkstra/A* from a set of source cells to any cell flagged in `target`.  Nothing here decides WHAT is routed, in which
   order, on which layer or how wide: that is given per net by route.py.                                              */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

typedef struct { float f; int idx; } HN;
static HN *heap; static int hn, hcap;
static void hpush(float f, int idx){
    if(hn>=hcap){ hcap*=2; heap=(HN*)realloc(heap,sizeof(HN)*hcap); }
    int i=hn++; while(i>0){ int p=(i-1)/2; if(heap[p].f<=f) break; heap[i]=heap[p]; i=p; }
    heap[i].f=f; heap[i].idx=idx;
}
static HN hpop(void){
    HN top=heap[0]; HN last=heap[--hn]; int i=0;
    for(;;){ int c=2*i+1; if(c>=hn) break; if(c+1<hn && heap[c+1].f<heap[c].f) c++; if(last.f<=heap[c].f) break; heap[i]=heap[c]; i=c; }
    heap[i]=last; return top;
}
static const int DX[8]={1,1,0,-1,-1,-1,0,1};
static const int DY[8]={0,1,1,1,0,-1,-1,-1};

/* pass: 2*H*W (1 = track centre allowed), viaok: H*W, target: 2*H*W, cost: 2*H*W extra cost per step in 1/8 cell units (may be NULL)
   layer_mul: 6 floats = cost per cell for horizontal, vertical, diagonal steps on layer 0 and on layer 1 (preferred directions).
   src: nsrc*3 ints (layer,y,x).  tb: target bbox x0,y0,x1,y1 for the heuristic (pass x1<x0 to disable).
   out: path as (layer,y,x) triples from target back to source.  returns number of triples, -1 = no path, -2 = out too small */
int route(int W,int H,const uint8_t*pass,const uint8_t*viaok,const uint8_t*target,const uint8_t*cost,
          int nsrc,const int*src,float via_cost,float turn_cost,const float*layer_mul,const int*tb,int*out,int maxout,int max_expand)
{
    int N=2*W*H; float *g=(float*)malloc(sizeof(float)*N); int8_t *par=(int8_t*)malloc(N); uint8_t *closed=(uint8_t*)calloc(N,1);
    for(int i=0;i<N;i++) g[i]=1e30f;
    memset(par,-1,N);
    hcap=1<<16; hn=0; heap=(HN*)malloc(sizeof(HN)*hcap);
    int useh = tb && tb[2]>=tb[0];
    #define HEUR(x,y) (useh ? ({ int dx=(x)<tb[0]?tb[0]-(x):((x)>tb[2]?(x)-tb[2]:0); int dy=(y)<tb[1]?tb[1]-(y):((y)>tb[3]?(y)-tb[3]:0); \
                         (float)((dx>dy)?(dx+0.4142f*dy):(dy+0.4142f*dx)); }) : 0.0f)
    for(int i=0;i<nsrc;i++){ int l=src[3*i],y=src[3*i+1],x=src[3*i+2]; if(x<0||y<0||x>=W||y>=H) continue; int idx=(l*H+y)*W+x; if(g[idx]>0){ g[idx]=0; par[idx]=9; hpush(HEUR(x,y),idx);} }
    int found=-1, expanded=0;
    while(hn>0){
        HN t=hpop(); int idx=t.idx; if(closed[idx]) continue; closed[idx]=1;
        if(target[idx]){ found=idx; break; }
        if(++expanded>max_expand) break;
        int l=idx/(W*H), r=idx-l*W*H, y=r/W, x=r-y*W; float gc=g[idx]; int pd=par[idx];
        for(int d=0;d<8;d++){
            int nx=x+DX[d], ny=y+DY[d]; if(nx<0||ny<0||nx>=W||ny>=H) continue;
            int ni=(l*H+ny)*W+nx; if(closed[ni]) continue;
            if(!pass[ni] && !target[ni]) continue;
            if(cost && cost[ni]==255 && !target[ni]) continue;   /* 255 = closed for this net */
            if(d&1){ if(!pass[(l*H+y)*W+nx] || !pass[(l*H+ny)*W+x]) continue; }
            float step=((d&1)?1.41421356f*layer_mul[l*3+2]:(DY[d]==0?layer_mul[l*3]:layer_mul[l*3+1]));
            if(cost) step+=cost[ni]*0.125f;
            if(pd>=0 && pd<8 && pd!=d){ int dd=abs(pd-d); if(dd>4) dd=8-dd; step+=turn_cost*dd*dd; }
            float ng=gc+step;
            if(ng<g[ni]){ g[ni]=ng; par[ni]=(int8_t)d; hpush(ng+HEUR(nx,ny),ni); }
        }
        if(via_cost>=0 && viaok[y*W+x]){
            int ni=((1-l)*H+y)*W+x;
            if(!closed[ni] && (pass[ni]||target[ni])){ float ng=gc+via_cost; if(ng<g[ni]){ g[ni]=ng; par[ni]=8; hpush(ng+HEUR(x,y),ni);} }
        }
    }
    int n=-1;
    if(found>=0){
        n=0; int idx=found;
        for(;;){
            if(n>=maxout){ n=-2; break; }
            int l=idx/(W*H), r=idx-l*W*H, y=r/W, x=r-y*W;
            out[3*n]=l; out[3*n+1]=y; out[3*n+2]=x; n++;
            int p=par[idx]; if(p==9||p<0) break;
            if(p==8) idx=((1-l)*H+y)*W+x; else idx=(l*H+(y-DY[p]))*W+(x-DX[p]);
        }
    }
    free(g); free(par); free(closed); free(heap);
    return n;
}
