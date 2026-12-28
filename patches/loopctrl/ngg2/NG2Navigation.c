/* NG-G2: the planner over observed cells, and the reading of what one input
 * did. No acknowledgement or planned input count is evidence of a step. */
#include "NG2Core.h"
#include <limits.h>
#include <stdlib.h>
#include <string.h>

#define W 224
#define H 104
#define N (W*H)
#define CELLS NG2_TILE_COUNT
#define INF_COST 1000000
static const int ddx[5] = {0,-1,1,0,0};
static const int ddy[5] = {0,0,0,-1,1};
/* Python min(tuple) compares direction names, not DIRECTIONS insertion order. */
static const int lexical[5] = {9,1,2,3,0};

static int index_of(int x,int y) {
    return x < -11 || x > 11 || y < -5 || y > 4 ? -1 : (y+5)*23+x+11;
}
static int px(int i) { return i%23-11; }
static int py(int i) { return i/23-5; }
static int tile(const NG2Scene *s,int x,int y) {
    int i=index_of(x,y); return i<0 ? NG2_TILE_UNKNOWN : s->tiles[i];
}
static int protected_at(const NG2Scene *s,int x,int y) {
    int i=index_of(x,y); return i>=0 && s->protected_cells[i]!=0;
}
static int valid_scene(const NG2Scene *s) {
    int i;
    if (!s || s->abi_version!=NG2_ABI_VERSION || s->struct_size!=sizeof(*s)
        || s->state!=NG2_FLOOR || s->goods<NG2_GOODS_UNKNOWN || s->goods>NG2_GOODS_VISIBLE) return 0;
    for (i=0;i<CELLS;++i)
        if (s->tiles[i]>NG2_TILE_ITEM || s->protected_cells[i]>1) return 0;
    return 1;
}
/* Returns the normal to the observed gold bracket. A vertical bracket wins
 * when both orientations exist, exactly as _gates' second assignment does. */
static int gate(const NG2Scene *s,int x,int y) {
    int k=tile(s,x,y),normal=0;
    if (k!=NG2_TILE_FLOOR && k!=NG2_TILE_DIRT && k!=NG2_TILE_STONE && k!=NG2_TILE_DOOR) return 0;
    if (tile(s,x-1,y)==NG2_TILE_GOLD && tile(s,x+1,y)==NG2_TILE_GOLD) normal=NG2_DOWN;
    if (tile(s,x,y-1)==NG2_TILE_GOLD && tile(s,x,y+1)==NG2_TILE_GOLD) normal=NG2_RIGHT;
    return normal;
}
static int gold_count(const NG2Scene *s) {
    int i,n=0; for (i=0;i<CELLS;++i) n+=s->tiles[i]==NG2_TILE_GOLD; return n;
}
typedef struct { int cost,length,first,order,done; } Path;
static int passage_clear(const NG2Scene *s,int x,int y) {
    int d;
    for (d=0;d<=4;++d)
        if (protected_at(s,x+ddx[d],y+ddy[d])) return 0;
    return 1;
}
static void path_search(const NG2Scene *s,int weighted,int clear_neighbours,Path out[CELLS]) {
    int i,serial=0,origin=index_of(0,0);
    for (i=0;i<CELLS;++i) { out[i].cost=INF_COST;out[i].length=0;out[i].first=0;out[i].order=INT_MAX;out[i].done=0; }
    out[origin].cost=0;out[origin].order=serial++;
    for (;;) {
        int best=-1,d;
        for (i=0;i<CELLS;++i)
            if (!out[i].done && out[i].cost<INF_COST &&
                (best<0 || out[i].cost<out[best].cost ||
                 (out[i].cost==out[best].cost && out[i].order<out[best].order))) best=i;
        if (best<0) break;
        out[best].done=1;
        for (d=1;d<=4;++d) {
            int x=px(best)+ddx[d],y=py(best)+ddy[d],next=index_of(x,y),k,total;
            if (next<0 || protected_at(s,x,y) ||
                (clear_neighbours && !passage_clear(s,x,y))) continue;
            k=tile(s,x,y);
            if (k!=NG2_TILE_FLOOR && !(weighted && k==NG2_TILE_DIRT)) continue;
            total=out[best].cost+(k==NG2_TILE_DIRT ? 2 : 1);
            if (total<out[next].cost) {
                out[next].cost=total;out[next].length=out[best].length+1;
                out[next].first=out[best].first ? out[best].first : d;
                out[next].order=serial++;
            }
        }
    }
}
static void paths(const NG2Scene *s,int weighted,Path out[CELLS]) {
    path_search(s,weighted,0,out);
}
static int lexpoint(int x,int y,int bx,int by) { return x<bx || (x==bx && y<by); }
static void decision(NG2Decision *out,int direction,int reason,int x,int y,const NG2Scene *s) {
    out->direction=direction;out->reason=reason;out->target_x=x;out->target_y=y;
    out->obstacle=direction ? tile(s,ddx[direction],ddy[direction]) : 0;
}
static int framing_overflow(int low,int high,int shift,int bound) {
    int before=-bound-low+shift,after=high-shift-bound;
    return (before>0 ? before : 0)+(after>0 ? after : 0);
}
/* ITEM positions hint where to frame an entered PARTIAL shop; they never
 * become traversal cells or evidence that an unread price is absent. */
static int framing_vantage(const NG2Scene *s,int x,int y,const uint16_t *visits,
                           int passed,NG2Decision *out) {
    Path route[CELLS];int i,j,found=0,minx=11,maxx=-11,miny=4,maxy=-5,origin_loss;
    int best=-1,best_rank[7]={0};
    if(s->goods!=NG2_GOODS_PARTIAL)return 0;
    for(i=0;i<CELLS;++i)if(s->tiles[i]==NG2_TILE_ITEM){
        if(px(i)<minx)minx=px(i);
        if(px(i)>maxx)maxx=px(i);
        if(py(i)<miny)miny=py(i);
        if(py(i)>maxy)maxy=py(i);
        found=1;
    }
    if(!found)return 0;
    origin_loss=framing_overflow(minx,maxx,0,6)+framing_overflow(miny,maxy,0,2);
    if(!origin_loss)return 0;
    paths(s,0,route);
    for(i=0;i<CELLS;++i){
        int wx=x+px(i),wy=y+py(i),vertical,loss,rank[7];
        if(!route[i].length||route[i].cost==INF_COST||i==passed
            ||s->tiles[i]!=NG2_TILE_FLOOR||s->protected_cells[i]
            ||wx < -16||wx > 16||wy < -16||wy > 16)continue;
        vertical=framing_overflow(miny,maxy,py(i),2);
        loss=framing_overflow(minx,maxx,px(i),6)+vertical;
        if(loss>=origin_loss)continue;
        rank[0]=loss;rank[1]=vertical;rank[2]=route[i].length;
        rank[3]=visits[(wy+16)*33+wx+16];rank[4]=lexical[route[i].first];
        rank[5]=px(i);rank[6]=py(i);
        if(best>=0){
            for(j=0;j<7&&rank[j]==best_rank[j];++j){}
            if(j==7||rank[j]>best_rank[j])continue;
        }
        best=i;memcpy(best_rank,rank,sizeof(rank));
    }
    if(best<0)return 0;
    decision(out,route[best].first,8,px(best),py(best),s);return 1;
}
int ng2_choose(const NG2Scene *source,int32_t x,int32_t y,const uint16_t *visits,
               size_t count,const NG2Entrance *entrance,NG2Decision *out) {
    NG2Scene copy;
    const NG2Scene *s=source;
    Path route[CELLS];
    int i,d,passed=-1,best=-1,bestdir=0,bestcost=INF_COST,gx=0,gy=0,nearest=INF_COST,axis;
    if (!out) return 0;
    memset(out,0,sizeof(*out));
    if (!valid_scene(s) || !visits || count!=NG2_VISIT_COUNT || x < -16 || x > 16 || y < -16 || y > 16) return 0;
    if (s->goods==NG2_GOODS_VISIBLE) { out->reason=1;return 0; }
    for (d=0;d<=4;++d)
        if (protected_at(s,ddx[d],ddy[d]) && (!d || tile(s,ddx[d],ddy[d])!=NG2_TILE_GOLD)) {
            out->reason=2;return 0;
        }
    /* Below-grid evidence is not a GOLD cell or an unseen passage. It may
     * select only the observed DOWN floor at the initial position. Actual
     * displacement must reveal ordinary gold before another such choice. */
    if (!gold_count(s) && s->gold_state==NG2_GOLD_EDGE_DOWN) {
        if (s->goods!=NG2_GOODS_UNKNOWN || x || y || (entrance && entrance->valid)
            ||tile(s,0,0)!=NG2_TILE_FLOOR || tile(s,0,1)!=NG2_TILE_FLOOR) {
            out->reason=3;return 0;
        }
        for (i=0;i<CELLS;++i) if (s->protected_cells[i]) {out->reason=2;return 0;}
        decision(out,NG2_DOWN,9,0,1,s);return 1;
    }
    if (!gold_count(s) || tile(s,0,0)!=NG2_TILE_FLOOR) { out->reason=3;return 0; }
    if (entrance && entrance->valid) {
        int64_t rx=(int64_t)entrance->x-x,ry=(int64_t)entrance->y-y;
        d=entrance->direction;
        if (entrance->valid!=1 || d<1 || d>4 || entrance->x < -16 || entrance->x > 16 || entrance->y < -16 || entrance->y > 16 ||
            rx*ddx[d]+ry*ddy[d]>0) { out->reason=4;return 0; }
        passed=(rx>=-11 && rx<=11 && ry>=-5 && ry<=4) ? index_of((int)rx,(int)ry) : -1;
        copy=*source;s=&copy;
        for (i=0;i<CELLS;++i)
            if (copy.tiles[i]!=NG2_TILE_GOLD && px(i)*ddx[d]+py(i)*ddy[d]<0) copy.tiles[i]=NG2_TILE_UNKNOWN;
    }
    if(entrance&&entrance->valid&&framing_vantage(s,x,y,visits,passed,out))return 1;
    paths(s,1,route);
    /* scan() inserts origin first, then the rest in row-major order. */
    for (i=-1;i<CELLS;++i) {
        int p=i<0 ? index_of(0,0) : i,normal,side;
        if (i==index_of(0,0) || p==passed || s->protected_cells[p]) continue;
        normal=gate(s,px(p),py(p));
        if (!normal) continue;
        for (side=1;side>=-1;side-=2) {
            int nx=px(p)+side*ddx[normal],ny=py(p)+side*ddy[normal],n=index_of(nx,ny);
            if (n<0 || route[n].cost==INF_COST) continue;
            if (!route[n].length) {
                for (d=1;d<=4;++d) if (nx+ddx[d]==px(p) && ny+ddy[d]==py(p)) {
                    decision(out,d,5,px(p),py(p),s);return 1;
                }
            } else {
                int first=route[n].first;
                if (best<0 || route[n].cost<bestcost ||
                    (route[n].cost==bestcost && (lexical[first]<lexical[bestdir] ||
                     (first==bestdir && lexpoint(nx,ny,px(best),py(best)))))) {
                    best=n;bestdir=first;bestcost=route[n].cost;
                }
            }
        }
    }
    if (best>=0) { decision(out,bestdir,tile(s,ddx[bestdir],ddy[bestdir])==NG2_TILE_DIRT ? 6 : 7,px(best),py(best),s);return 1; }
    for (i=0;i<CELLS;++i) if (s->tiles[i]==NG2_TILE_GOLD) {
        int gap=abs(px(i))+abs(py(i));
        if (gap<nearest || (gap==nearest && lexpoint(px(i),py(i),gx,gy))) { nearest=gap;gx=px(i);gy=py(i); }
    }
    axis=abs(gy)>=abs(gx);
    paths(s,0,route);bestcost=INF_COST;
    for (i=0;i<CELLS;++i) {
        int k,gap=INF_COST,seen=0,wx=x+px(i),wy=y+py(i),score,axial,bestaxial;
        if (!route[i].length || route[i].cost==INF_COST || i==passed) continue;
        for (k=0;k<CELLS;++k) if (s->tiles[k]==NG2_TILE_GOLD) {
            int distance=abs(px(i)-px(k))+abs(py(i)-py(k)); if (distance<gap) gap=distance;
        }
        if (wx>=-16 && wx<=16 && wy>=-16 && wy<=16) seen=visits[(wy+16)*33+wx+16];
        score=3*gap+route[i].length+4*seen;
        axial=axis ? abs(py(i)-gy) : abs(px(i)-gx);
        bestaxial=best<0 ? INF_COST : (axis ? abs(py(best)-gy) : abs(px(best)-gx));
        d=route[i].first;
        if (best<0 || score<bestcost || (score==bestcost && (axial<bestaxial ||
            (axial==bestaxial && (lexical[d]<lexical[bestdir] ||
             (d==bestdir && lexpoint(px(i),py(i),px(best),py(best)))))))) {
            best=i;bestdir=d;bestcost=score;
        }
    }
    if (best>=0) { decision(out,bestdir,8,px(best),py(best),s);return 1; }
    return 0;
}

static int unlocalized_passage_view(const NG2Scene *s) {
    int i;
    if(s->gold_state!=NG2_GOLD_CANDIDATE||s->gold_peak<135)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    return 1;
}
static int passage_scene(const NG2Scene *s) {
    return valid_scene(s) && (s->gold_state==NG2_GOLD_CLEAR || unlocalized_passage_view(s)) &&
        s->goods==NG2_GOODS_UNKNOWN && !gold_count(s) &&
        tile(s,0,0)==NG2_TILE_FLOOR && passage_clear(s,0,0);
}
static int passage_wall(const NG2Scene *s,int x,int y) {
    int k=tile(s,x,y);
    return k==NG2_TILE_DIRT || k==NG2_TILE_STONE;
}
/* TEST178: the one rule of a passage (it replaces the ten of TEST090 to
 * TEST167).  The room around the start has a wall line above (y=-3) and one
 * on the left (x=-3); a passage is a gap in such a line.  The gap is a cell
 * that is not a wall (a floor, or still dark) with a wall on one side along
 * the line and a wall or a dark cell on the other.  That it leads out is seen
 * when the gap is a lit floor between two walls, when a wall or a floor is
 * drawn just outside the line at the gap (outside a room only what lies next
 * to a floor in sight is drawn), or when gold is in sight that lies in no
 * cell.  The floor beyond the room's corner is in sight only through the gap
 * next to that corner, so there it counts more than a wall reading of the gap
 * (the side of the wall above it is drawn over the gap's floor: TEST151,
 * TEST156).  The walk goes to a floor at or beside the cell inside the gap,
 * so one must be reachable.  Goods and protected cells come first, and no
 * cell changes meaning. */
uint32_t ng2_passage_candidates(const NG2Scene *s) {
    Path route[CELLS];uint32_t result=0;int side,k,i,j;
    if(!passage_scene(s))return 0;
    for(i=0;i<CELLS;++i)if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    path_search(s,0,1,route);
    for(side=0;side<2;++side)for(k=-2;k<=2;++k){
        int mx=side?-3:k,my=side?k:-3,dx=side?-1:0,dy=side?0:-1,ax=!side,ay=side,ox=mx+dx,oy=my+dy;
        int mouth=tile(s,mx,my),walls=0,flanks=0,dark=0,near=0,at=0,seen=unlocalized_passage_view(s);
        int beyond=k==-2&&tile(s,ox,oy)==NG2_TILE_UNKNOWN&&tile(s,ox-ax,oy-ay)==NG2_TILE_FLOOR;
        if(mouth!=NG2_TILE_FLOOR&&mouth!=NG2_TILE_UNKNOWN&&!(beyond&&passage_wall(s,mx,my)))continue;
        for(j=-3;j<=3;++j)walls+=passage_wall(s,side?-3:j,side?j:-3);
        for(j=-1;j<=1;++j){
            seen|=passage_wall(s,ox+j*ax,oy+j*ay)||tile(s,ox+j*ax,oy+j*ay)==NG2_TILE_FLOOR;
            if(j){flanks+=passage_wall(s,mx+j*ax,my+j*ay);dark+=tile(s,mx+j*ax,my+j*ay)==NG2_TILE_UNKNOWN;}
        }
        for(j=0;j<5;++j){
            int x=mx-dx+ddx[j],y=my-dy+ddy[j];
            if((x!=mx||y!=my)&&tile(s,x,y)==NG2_TILE_FLOOR&&route[index_of(x,y)].cost!=INF_COST){near=1;at|=!j;}
        }
        if(near&&flanks&&flanks+dark==2&&((flanks==2&&at&&mouth==NG2_TILE_FLOOR)||(walls>=3&&seen)))
            result|=UINT32_C(1)<<(side*5+k+2);
    }
    return result;
}
int ng2_choose_passage(const NG2Scene *s,int32_t x,int32_t y,
                       int32_t mouth_x,int32_t mouth_y,NG2Decision *out) {
    Path route[CELLS];int dx,dy,gx,gy,origin_gap,i,best=-1,best_gap=INF_COST;
    if (!out) return 0;
    memset(out,0,sizeof(*out));
    if (!passage_scene(s) || x < -16 || x > 16 || y < -16 || y > 16) return 0;
    if (mouth_y==-3 && mouth_x>=-2 && mouth_x<=2) {dx=0;dy=-1;}
    else if (mouth_x==-3 && mouth_y>=-2 && mouth_y<=2) {dx=-1;dy=0;}
    else return 0;
    /* The caller retains the initially detected world mouth. Re-running the
     * initial-room detector at a moved camera would invent another origin. */
    gx=mouth_x+dx-x;gy=mouth_y+dy-y;origin_gap=abs(gx)+abs(gy);
    if (!origin_gap) return 0;
    path_search(s,0,1,route);
    for (i=0;i<CELLS;++i) {
        int gap=abs(px(i)-gx)+abs(py(i)-gy),d=route[i].first;
        if (!route[i].length || route[i].cost==INF_COST || gap>=origin_gap) continue;
        if (best<0 || gap<best_gap || (gap==best_gap &&
            (route[i].length<route[best].length || (route[i].length==route[best].length &&
             (lexical[d]<lexical[route[best].first] ||
              (d==route[best].first && lexpoint(px(i),py(i),px(best),py(best)))))))) {
            best=i;best_gap=gap;
        }
    }
    if (best<0) return 0;
    decision(out,route[best].first,10,px(best),py(best),s);
    return route[best].length;
}

/* The one reading of a step (TEST178; it replaces the 73-candidate winner and
 * its twelve special readings of TEST081 to TEST167).  Two independent parts
 * of the picture say where the camera went, and the reading is what both
 * allow:
 *  - the blocks: a camera move shifts every part of the picture by the same
 *    amount, while a light, a dark area or something newly in sight changes
 *    only some parts.  Each tile-sized block of the play area is compared
 *    with its own mean and contrast, so neither the gain of the whole screen
 *    nor the number of textured pixels matters.  A block votes for every
 *    shift at which it correlates by at least 0.6;
 *  - the tile map: the walls and floors known in both pictures.  At a
 *    whole-tile shift at which they differ by more than a seventh the blocks
 *    have no vote (a repeating wall matches at several shifts); where they
 *    differ by at most a tenth the tile map agrees.
 * A shift is read when it has twice the votes of any other shift and half of
 * the blocks that could be compared, with at least four votes, or two where
 * the tile map agrees.  With the tile map, and for no shift at all, a block
 * that matches at no shift does not count: its content changed in place. */
#define SHIFTS 73             /* none, and 1 to 18 pixels in four directions */
#define TILE 9                /* a cell of the picture in signature pixels */
#define MAP_CELLS 16          /* the fewest cells by which the tile map speaks */
#define BLOCKS_X ((179-40+TILE-1)/TILE)
#define BLOCKS_Y ((79-20+TILE-1)/TILE)
#define BLOCKS (BLOCKS_X*BLOCKS_Y)

static int clamp(int v,int high) { return v<0 ? 0 : (v>=high ? high-1 : v); }

/* A picture without its slow changes of brightness; 0 where it is dark. */
static void detail(const unsigned char raw[N],unsigned char out[N]) {
    unsigned char row[N];
    int x,y;
    for (y=0;y<H;++y) for (x=0;x<W;++x)
        row[y*W+x]=(unsigned char)((raw[y*W+clamp(x-1,W)]+raw[y*W+x]+raw[y*W+clamp(x+1,W)]+1)/3);
    for (y=0;y<H;++y) for (x=0;x<W;++x) {
        int at=y*W+x,blur=(row[clamp(y-1,H)*W+x]+row[at]+row[clamp(y+1,H)*W+x]+1)/3,v=(int)raw[at]-blur+128;
        out[at]=raw[at]<=6 ? 0 : (unsigned char)(v<0 ? 0 : (v>255 ? 255 : v));
    }
}

/* The play area without the player and the text the game writes over it. */
static int play_area(int x,int y) {
    return x>=40 && x<179 && y>=20 && y<79 && !(x>=90 && x<139 && y>=36);
}

/* textured[k]: block k could be compared at this shift; matched[k]: it voted. */
static int block_votes(const unsigned char a[N],const unsigned char b[N],int sx,int sy,
                       unsigned char textured[BLOCKS],unsigned char matched[BLOCKS]) {
    int k,votes=0;
    for (k=0;k<BLOCKS;++k) {
        int x0=40+k%BLOCKS_X*TILE,y0=20+k/BLOCKS_X*TILE,x,y;
        int64_t c=0,sa=0,sb=0,qa=0,qb=0,ab=0,va,vb,cov;
        textured[k]=0;
        for (y=y0;y<y0+TILE;++y) for (x=x0;x<x0+TILE;++x) {
            int64_t av,bv;
            if (!play_area(x,y) || !play_area(x+sx,y+sy)) continue;
            av=a[y*W+x];bv=b[(y+sy)*W+x+sx];
            if (av<=6 || bv<=6) continue;
            ++c;sa+=av;sb+=bv;qa+=av*av;qb+=bv*bv;ab+=av*bv;
        }
        if (c<40) continue;
        va=c*qa-sa*sa;vb=c*qb-sb*sb;
        if (va<9*c*c || vb<9*c*c) continue;
        textured[k]=1;cov=c*ab-sa*sb;
        if (cov>0 && 25*cov*cov>=9*va*vb) { ++votes;matched[k]=1; }
    }
    return votes;
}

/* The fixed parts of the screen that cover cells.  The beat heart is not
 * shown in the game as the user sets it (TEST155). */
static int covered_cell(int x,int y) {
    static const int fixed[][4]={{0,0,143,140},{663,0,896,80},{717,315,896,414},
        {0,380,896,414},{429,0,465,45},{866,45,896,290}};
    int cx=448+36*x,cy=207+36*y;size_t i;
    if(index_of(x,y)<0)return 1;
    for(i=0;i<sizeof(fixed)/sizeof(fixed[0]);++i)
        if(cx-12<fixed[i][2]&&cx+13>fixed[i][0]&&cy-12<fixed[i][3]&&cy+13>fixed[i][1])return 1;
    return 0;
}

static int wall_or_floor(int kind) {
    return kind==NG2_TILE_FLOOR || kind==NG2_TILE_STONE || kind==NG2_TILE_DIRT;
}

/* Walls and floors known in both pictures at a whole-tile shift, and how many
 * of them differ.  A door opens and light changes the gold, so neither is
 * compared. */
static void tile_map(const NG2Scene *a,const NG2Scene *b,int tx,int ty,int *known,int *differ) {
    int i;
    *known=*differ=0;
    for (i=0;i<CELLS;++i) {
        int x=px(i),y=py(i),old=a->tiles[i],latest=tile(b,x+tx,y+ty);
        if (!wall_or_floor(old) || !wall_or_floor(latest) || covered_cell(x,y) || covered_cell(x+tx,y+ty)) continue;
        ++*known;*differ+=latest!=old;
    }
}

static int tile_map_refutes(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int known,differ;
    tile_map(a,b,tx,ty,&known,&differ);
    return known>=MAP_CELLS && 7*differ>known;
}

/* The camera stayed: what happened to the cell the player pushed. */
static int still_kind(const NG2Scene *before,const NG2Scene *after,int direction) {
    int dx=ddx[direction],dy=ddy[direction];
    if (tile(before,dx,dy)==NG2_TILE_DOOR && tile(after,dx,dy)==NG2_TILE_FLOOR && gate(after,dx,dy)) return NG2_DOOR_OPENED;
    if (tile(before,dx,dy)==NG2_TILE_DIRT && tile(after,dx,dy)==NG2_TILE_FLOOR &&
        !protected_at(before,dx,dy) && !protected_at(after,dx,dy)) return NG2_TERRAIN_OPENED;
    return NG2_BLOCKED;
}

/* The camera made the step: may the player stand there?  A player never walks
 * into a wall, so a wall reading of that one cell was wrong where the whole
 * tile map agrees with the step (TEST165: a torch flame over a floor).  Gold,
 * goods and protected cells are never entered. */
static int may_enter(const NG2Scene *before,int direction,int agreed) {
    int dx=ddx[direction],dy=ddy[direction],kind=tile(before,dx,dy);
    return !protected_at(before,dx,dy) &&
        (kind==NG2_TILE_FLOOR || (agreed && kind!=NG2_TILE_GOLD && kind!=NG2_TILE_ITEM));
}

int ng2_motion(const NG2Scene *before,const NG2Scene *after,int32_t direction,NG2Motion *out) {
    unsigned char *a,*b,textured[SHIFTS][BLOCKS],matched[BLOCKS]={0};
    int votes[SHIFTS],sx[SHIFTS],sy[SHIFTS],n,k,best=0,other=0,known,differ,whole,agreed,half=0;
    if (!out) return 0;
    memset(out,0,sizeof(*out));
    if (!valid_scene(before) || !valid_scene(after) || direction<1 || direction>4) return 0;
    if (tile(before,0,0)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        protected_at(before,0,0) || protected_at(after,0,0)) return 1;
    a=(unsigned char *)malloc(2*N);
    if (!a) return 0;
    b=a+N;detail(before->signature,a);detail(after->signature,b);
    for (n=0;n<SHIFTS;++n) {
        int amount=(n+3)/4,d=n ? (n-1)%4+1 : 0;
        sx[n]=amount*ddx[d];sy[n]=amount*ddy[d];
        votes[n]=block_votes(a,b,sx[n],sy[n],textured[n],matched);
        if (votes[n] && !(amount%TILE) && tile_map_refutes(before,after,sx[n]/TILE,sy[n]/TILE)) votes[n]=0;
        if (votes[n]>votes[best]) best=n;
    }
    free(a);
    for (n=0;n<SHIFTS;++n) if (n!=best && votes[n]>other) other=votes[n];
    whole=!(sx[best]%TILE) && !(sy[best]%TILE);
    tile_map(before,after,sx[best]/TILE,sy[best]/TILE,&known,&differ);
    agreed=whole && known>=MAP_CELLS && 10*differ<=known;
    for (k=0;k<BLOCKS;++k) half+=textured[best][k] && (matched[k] || !(agreed || !best));
    if (votes[best]<(agreed ? 2 : 4) || votes[best]<2*other || 2*votes[best]<half) return 1;
    if (!best) out->kind=still_kind(before,after,direction);
    else if (sx[best]==-TILE*ddx[direction] && sy[best]==-TILE*ddy[direction]) {
        if (!may_enter(before,direction,agreed)) return 1;
        out->kind=NG2_MOVED;out->dx=ddx[direction];out->dy=ddy[direction];
    } else if (agreed) {
        out->kind=NG2_UNEXPECTED;out->dx=-sx[best]/TILE;out->dy=-sy[best]/TILE;
    }
    return 1;
}

int ng2_entered_gate(const NG2Scene *before,const NG2Scene *after,int32_t direction,
                     int32_t x,int32_t y,int32_t motion,NG2Entrance *out) {
    int dx,dy;
    if (!out) return 0;
    memset(out,0,sizeof(*out));
    if (!valid_scene(before) || !valid_scene(after) || direction<1 || direction>4 || x < -16 || x > 16 || y < -16 || y > 16) return 0;
    dx=ddx[direction];dy=ddy[direction];
    if (motion!=NG2_MOVED || tile(before,dx,dy)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        !gate(before,dx,dy) || !gate(after,0,0) || protected_at(before,dx,dy) || protected_at(after,0,0)) return 0;
    if (x+dx < -16 || x+dx > 16 || y+dy < -16 || y+dy > 16) return 0;
    out->valid=1;out->x=x+dx;out->y=y+dy;out->direction=direction;return 1;
}
