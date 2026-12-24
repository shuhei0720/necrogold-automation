/* NG-G2: the observed-cell planner and the original 73-candidate, single-input
 * motion verifier. Thresholds and Pillow's two-pass integer blur are preserved.
 * No acknowledgement or planned input count is evidence of displacement.
 */
#include "NG2Core.h"
#include <limits.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define W 224
#define H 104
#define N (W*H)
#define CELLS NG2_TILE_COUNT
#define INF_COST 1000000
/* The TEST142 general rules (block-consensus motion and the passage wall
 * gap) are on in every product build.  Host tests of the earlier rules' own
 * guards compile a copy that defines NG2_TEST_EARLIER_RULES_ONLY, so they
 * keep testing those rules alone (tests/native_layers.py). */
#ifdef NG2_TEST_EARLIER_RULES_ONLY
#define TEST142_RULES 0
#else
#define TEST142_RULES 1
#endif
/* TEST165: one cell's wall reading does not outweigh the camera's own proof
 * of the sent step.  Tests of the earlier rule (a move needs a FLOOR reading
 * of its destination) build with NG2_TEST_WITHOUT_STEP_PROOF
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_STEP_PROOF
#define TEST165_RULES 0
#else
#define TEST165_RULES 1
#endif
/* TEST167: gold in sight that lies in no cell is the outside evidence of a
 * wall gap (FR-167-FAR-GOLD-GAP).  The test of the earlier guard (the gap
 * rule needs a clear gold state) builds with NG2_TEST_WITHOUT_FAR_GOLD_GAP
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_FAR_GOLD_GAP
#define TEST167_RULES 0
#else
#define TEST167_RULES 1
#endif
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
/* A corner's observed mouth/outside can merit a closer FLOOR view while its
 * inboard remains UNKNOWN. This hypothesis never makes that cell traversable. */
static int passage_corner_vantage(const NG2Scene *s,const Path route[CELLS],int side,int k) {
    int mx=side ? -3 : k,my=side ? k : -3,dx=side ? -1 : 0,dy=side ? 0 : -1;
    int ix=mx-dx,iy=my-dy,inboard=index_of(ix,iy),vx,vy,vantage,walls=0,j;
    if ((k!=-2 && k!=2) || tile(s,ix,iy)!=NG2_TILE_UNKNOWN ||
        inboard<0 || route[inboard].cost!=INF_COST ||
        tile(s,mx,my)!=NG2_TILE_FLOOR || tile(s,mx+dx,my+dy)!=NG2_TILE_FLOOR ||
        !passage_wall(s,mx+dy,my-dx) || !passage_wall(s,mx-dy,my+dx) ||
        !passage_clear(s,mx,my) || !passage_clear(s,mx+dx,my+dy) ||
        !passage_clear(s,ix,iy)) return 0;
    vx=ix+(side ? 0 : (k<0 ? 1 : -1));
    vy=iy+(side ? (k<0 ? 1 : -1) : 0);
    vantage=index_of(vx,vy);
    if (vantage<0 || tile(s,vx,vy)!=NG2_TILE_FLOOR || !passage_clear(s,vx,vy) ||
        route[vantage].cost==INF_COST || route[vantage].length!=3) return 0;
    for (j=-3;j<=3;++j) walls+=passage_wall(s,side ? -3 : j,side ? j : -3);
    return walls>=3;
}
/* A marked upper-left shadow can merit a closer observed FLOOR view beside
 * its long brown wall. The four dark cells remain UNKNOWN; this grants only
 * a fixed initial-world hypothesis, never floor or gold beyond the vantage. */
static int passage_shadow_vantage(const NG2Scene *s,const Path route[CELLS]) {
    int i,x,y,vantage=index_of(-2,-1);
    if(s->gold_state!=NG2_GOLD_CLEAR
        ||tile(s,-2,-3)!=NG2_TILE_UNKNOWN||tile(s,-2,-4)!=NG2_TILE_UNKNOWN
        ||tile(s,-2,-2)!=NG2_TILE_UNKNOWN||tile(s,-1,-2)!=NG2_TILE_UNKNOWN
        ||tile(s,-1,-3)!=NG2_TILE_DIRT)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(y=-4;y<=1;++y)if(tile(s,-3,y)!=NG2_TILE_DIRT)return 0;
    for(y=-1;y<=0;++y)for(x=-2;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    return route[vantage].cost!=INF_COST&&route[vantage].length==3;
}
/* The marked split upper-left roof has a dark bend between independently
 * observed wall segments. Only the current three-step FLOOR vantage is
 * authorized; the six hidden cells remain UNKNOWN and no shop is inferred. */
static int passage_split_shadow_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int dark[][2]={{-2,-4},{-2,-3},{-1,-3},{-3,-2},{-2,-2},{-1,-2}};
    static const int walls[][2]={{-4,-3},{-3,-3},{0,-3},{1,-3},{2,-3},{-3,-1},{-3,0}};
    int i,x,y,vantage=index_of(-2,-1);
    if(s->gold_state!=NG2_GOLD_CLEAR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(i=0;i<(int)(sizeof(dark)/sizeof(dark[0]));++i)
        if(tile(s,dark[i][0],dark[i][1])!=NG2_TILE_UNKNOWN)return 0;
    for(i=0;i<(int)(sizeof(walls)/sizeof(walls[0]));++i)
        if(!passage_wall(s,walls[i][0],walls[i][1]))return 0;
    for(y=-1;y<=0;++y)for(x=-2;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    if(tile(s,0,-2)!=NG2_TILE_FLOOR||tile(s,1,-2)!=NG2_TILE_FLOOR)return 0;
    return route[vantage].cost!=INF_COST&&route[vantage].length==3;
}
/* Observed upper-left boundary ends can support a closer FLOOR view when
 * the portal remains dark or its outside floor appears around a corner.
 * Keep both fixed mouths and every UNKNOWN cell; this is not a shop proof. */
static uint32_t passage_occluded_corner_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int inside[][2]={{-2,-2},{-2,-1},{-1,-2}};
    int i,x,y,roof=0,left=0,upper=index_of(-1,-2),side=index_of(-2,-1);
    uint32_t result=0;
    if(s->gold_state!=NG2_GOLD_CLEAR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(y=-1;y<=0;++y)for(x=-1;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    if(!((route[upper].cost!=INF_COST&&route[upper].length==3)
        ||(route[side].cost!=INF_COST&&route[side].length==3)))return 0;
    if(tile(s,-2,-3)==NG2_TILE_UNKNOWN&&tile(s,-2,-4)==NG2_TILE_UNKNOWN
        &&(passage_wall(s,-3,-4)||tile(s,-3,-4)==NG2_TILE_FLOOR)) {
        for(x=-1;x<=2;++x)roof+=passage_wall(s,x,-3);
        for(y=-3;y<=3;++y)left+=passage_wall(s,-3,y);
        for(i=0;i<(int)(sizeof(inside)/sizeof(inside[0]));++i) {
            int kind=tile(s,inside[i][0],inside[i][1]);
            if(kind!=NG2_TILE_UNKNOWN&&kind!=NG2_TILE_FLOOR)break;
        }
        /* A visible exterior FLOOR is weaker than the historical wall end.
         * Require the whole observed roof/left boundary for that fringe. */
        if((passage_wall(s,-3,-4)?roof>=2&&left>=2:roof==4&&left==7)
            &&(passage_wall(s,1,-3)||passage_wall(s,2,-3))
            &&i==(int)(sizeof(inside)/sizeof(inside[0])))result|=UINT32_C(1);
    }
    if(tile(s,-3,-2)==NG2_TILE_FLOOR&&tile(s,-4,-2)==NG2_TILE_UNKNOWN
        &&tile(s,-4,-3)==NG2_TILE_FLOOR&&tile(s,-3,-1)==NG2_TILE_UNKNOWN
        &&tile(s,-2,-2)==NG2_TILE_FLOOR&&passage_wall(s,-3,-3)
        &&passage_wall(s,-2,-3)&&passage_wall(s,-1,-3))result|=UINT32_C(1)<<5;
    /* The exterior fringe can remain visible above a completely opaque
     * corner. Approach only the existing inside FLOOR; keep that wall and
     * its direct outside UNKNOWN rather than inferring a connected route. */
    if(tile(s,-4,-3)==NG2_TILE_FLOOR&&tile(s,-4,-2)==NG2_TILE_UNKNOWN
        &&passage_wall(s,-3,-3)&&passage_wall(s,-2,-3)&&passage_wall(s,-1,-3)
        &&passage_wall(s,-3,-2)&&passage_wall(s,-3,-1)
        &&tile(s,-2,-2)==NG2_TILE_FLOOR)result|=UINT32_C(1)<<5;
    /* A wall-separated exterior FLOOR bend can justify the current inside
     * view. Keep both opaque cells and the dark lower flank nontraversable;
     * the outside L, cap and roof authorize only the existing three floors. */
    if(passage_wall(s,-3,-1)&&passage_wall(s,-3,-2)
        &&passage_wall(s,-3,-3)&&passage_wall(s,-2,-3)&&passage_wall(s,-1,-3)
        &&tile(s,-4,-1)==NG2_TILE_FLOOR&&tile(s,-4,-2)==NG2_TILE_FLOOR
        &&tile(s,-5,-2)==NG2_TILE_FLOOR&&passage_wall(s,-5,-1)
        &&(tile(s,-3,0)==NG2_TILE_UNKNOWN||passage_wall(s,-3,0))
        &&tile(s,-2,-1)==NG2_TILE_FLOOR
        &&route[side].cost!=INF_COST&&route[side].length==3
        &&route[index_of(-4,-1)].cost==INF_COST)result|=UINT32_C(1)<<6;
    return result;
}
/* An observed upper-left FLOOR mouth can remain disconnected by a dark
 * inboard and outside. Its two observed flanks and the independent outer,
 * opposite-roof and left boundary walls support only a closer FLOOR view. */
static int passage_observed_upper_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int inside[][2]={{-2,-2},{-2,-1},{-1,-2}};
    int i,x,y,roof=0,left=0,vantage=index_of(-1,-2);
    if(s->gold_state!=NG2_GOLD_CLEAR
        ||tile(s,-2,-3)!=NG2_TILE_FLOOR||tile(s,-2,-4)!=NG2_TILE_UNKNOWN
        ||!passage_wall(s,-3,-4)||!passage_wall(s,-3,-3)||!passage_wall(s,-1,-3))return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(y=-1;y<=0;++y)for(x=-1;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<(int)(sizeof(inside)/sizeof(inside[0]));++i){
        int kind=tile(s,inside[i][0],inside[i][1]);
        if(kind!=NG2_TILE_UNKNOWN&&kind!=NG2_TILE_FLOOR)return 0;
    }
    for(x=-1;x<=2;++x)roof+=passage_wall(s,x,-3);
    for(y=-3;y<=3;++y)left+=passage_wall(s,-3,y);
    return roof>=2&&left>=2&&(passage_wall(s,1,-3)||passage_wall(s,2,-3))
        &&tile(s,-1,-2)==NG2_TILE_FLOOR&&passage_clear(s,-2,-3)
        &&passage_clear(s,-2,-4)&&passage_clear(s,-2,-2)
        &&route[vantage].cost!=INF_COST&&route[vantage].length==3;
}
/* A split upper-left roof can show both mouth flanks and a horizontal outer
 * cap while the vertical cap and inboard stay dark. Independent opposite
 * roof/side walls support only the existing three-step inside FLOOR view. */
static int passage_split_roof_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int walls[][2]={{-4,-3},{-3,-3},{-1,-3},{3,-3},{-3,-1},{-3,0},{3,-1},{3,0}};
    static const int dark[][2]={{-2,-4},{-2,-3},{-2,-2},{-3,-2}};
    int i,x,y,vantage=index_of(-2,-1);
    if(s->gold_state!=NG2_GOLD_CLEAR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(i=0;i<(int)(sizeof(walls)/sizeof(walls[0]));++i)
        if(!passage_wall(s,walls[i][0],walls[i][1]))return 0;
    for(i=0;i<(int)(sizeof(dark)/sizeof(dark[0]));++i)
        if(tile(s,dark[i][0],dark[i][1])!=NG2_TILE_UNKNOWN)return 0;
    for(y=-1;y<=0;++y)for(x=-2;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    return tile(s,-1,-2)==NG2_TILE_FLOOR&&tile(s,0,-2)==NG2_TILE_FLOOR
        &&route[vantage].cost!=INF_COST&&route[vantage].length==3;
}
/* Independent left boundary ends can support a nearer observed FLOOR view.
 * All dark cells retain their meaning; the initial world mouth is fixed and
 * the unchanged chooser must stop before unobserved terrain. */
static int passage_left_view_support(const NG2Scene *s,const Path route[CELLS],
    const int walls[][2],int wall_count,const int dark[][2],int dark_count,int vy) {
    int i,x,y,vantage=index_of(-2,vy);
    if(s->gold_state!=NG2_GOLD_CLEAR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(i=0;i<wall_count;++i)if(!passage_wall(s,walls[i][0],walls[i][1]))return 0;
    for(i=0;i<dark_count;++i)if(tile(s,dark[i][0],dark[i][1])!=NG2_TILE_UNKNOWN)return 0;
    for(y=-1;y<=0;++y)for(x=-1;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    return tile(s,-2,0)==NG2_TILE_FLOOR&&tile(s,-2,vy)==NG2_TILE_FLOOR
        &&route[vantage].cost!=INF_COST&&route[vantage].length==3;
}
static int passage_observed_left_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int walls[][2]={{-4,-3},{-3,-3},{-2,-3},{-3,-1},{-3,0},{-3,1},{-3,2}};
    static const int dark[][2]={{-4,-2},{-2,-2}};
    return tile(s,-3,-2)==NG2_TILE_FLOOR
        &&passage_left_view_support(s,route,walls,7,dark,2,-1);
}
static int passage_split_left_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int walls[][2]={{-3,-3},{-3,-2},{-5,1},{-5,2},{-4,2},{-3,2},{-3,3}};
    static const int dark[][2]={{-3,-1},{-3,0},{-3,1},{-4,1}};
    return passage_left_view_support(s,route,walls,7,dark,4,1);
}
/* A left FLOOR mouth can be separated from its inside view by a dark bend.
 * Independent roof and lower boundary walls support only the known inside
 * three-step FLOOR approach; the outside and connecting cells stay UNKNOWN. */
static int passage_dark_side_mouth_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int walls[][2]={{-4,-3},{-3,-3},{-2,-3},{-1,-3},{-3,1},{-3,2},{-3,3}};
    static const int dark[][2]={{-4,-2},{-2,-2},{-3,-1},{-3,0}};
    int i,x,y,vantage=index_of(-2,-1);
    if(s->gold_state!=NG2_GOLD_CLEAR||tile(s,-3,-2)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(i=0;i<(int)(sizeof(walls)/sizeof(walls[0]));++i)
        if(!passage_wall(s,walls[i][0],walls[i][1]))return 0;
    for(i=0;i<(int)(sizeof(dark)/sizeof(dark[0]));++i)
        if(tile(s,dark[i][0],dark[i][1])!=NG2_TILE_UNKNOWN)return 0;
    for(y=-1;y<=0;++y)for(x=-2;x<=0;++x)
        if(tile(s,x,y)!=NG2_TILE_FLOOR)return 0;
    return tile(s,-1,-2)==NG2_TILE_FLOOR
        &&route[vantage].cost!=INF_COST&&route[vantage].length==3;
}
/* The lower-left exterior FLOOR can be visible beyond an opaque boundary.
 * Keep that disconnected floor and the mouth's wall unchanged; only the
 * current short inside FLOOR approach gains this fixed-world hypothesis. */
static int passage_lower_fringe_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int walls[][2]={{-3,1},{-3,2},{-3,3},{-4,3},{-2,3}};
    static const int floors[][2]={{-4,2},{-2,2},{-1,0},{0,0},{-1,1},{0,1}};
    int i,vantage=index_of(-2,1),inboard=index_of(-2,2),outside=index_of(-4,2);
    if(s->gold_state!=NG2_GOLD_CLEAR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(i=0;i<(int)(sizeof(walls)/sizeof(walls[0]));++i)
        if(!passage_wall(s,walls[i][0],walls[i][1]))return 0;
    for(i=0;i<(int)(sizeof(floors)/sizeof(floors[0]));++i)
        if(tile(s,floors[i][0],floors[i][1])!=NG2_TILE_FLOOR)return 0;
    return route[vantage].cost!=INF_COST&&route[vantage].length<=3
        &&route[inboard].cost!=INF_COST&&route[inboard].length<=4
        &&route[outside].cost==INF_COST;
}
/* An opaque upper-left mouth can sit below an observed exterior wall cap.
 * Independent complete roof/left boundaries and the short inside FLOOR
 * route merit a closer view; neither the mouth nor dark outside is opened. */
static int passage_capped_left_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int floors[][2]={{-2,-2},{-2,-1},{-1,-2},{-1,-1},{0,-1},{-1,0},{0,0}};
    int i,x,y,vantage=index_of(-2,-1),inboard=index_of(-2,-2);
    if(s->gold_state!=NG2_GOLD_CLEAR||!passage_wall(s,-4,-3)
        ||tile(s,-4,-2)!=NG2_TILE_UNKNOWN||tile(s,-4,-1)!=NG2_TILE_UNKNOWN)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(x=-3;x<=2;++x)if(!passage_wall(s,x,-3))return 0;
    for(y=-3;y<=3;++y)if(!passage_wall(s,-3,y))return 0;
    for(i=0;i<(int)(sizeof(floors)/sizeof(floors[0]));++i)
        if(tile(s,floors[i][0],floors[i][1])!=NG2_TILE_FLOOR)return 0;
    return route[vantage].cost!=INF_COST&&route[vantage].length==3
        &&route[inboard].cost!=INF_COST&&route[inboard].length==4;
}
/* A positively observed left mouth can remain disconnected below a split
 * roof. Independent roof ends/left walls authorize only the three inside
 * FLOOR steps; the dark inboard and outside never become traversable. */
static int passage_split_roof_left_vantage(const NG2Scene *s,const Path route[CELLS]) {
    static const int walls[][2]={{-4,-3},{-3,-3},{1,-3},{2,-3},{3,-3},
        {-3,-1},{-3,0},{-3,1},{-3,2},{-3,3}};
    static const int floors[][2]={{-2,-1},{-2,0},{-1,-2},{-1,-1},{-1,0},{0,-1},{0,0}};
    static const int dark[][2]={{-2,-2},{-4,-2},{-4,-1},{-2,-3},{-1,-3},{0,-3}};
    int i,vantage=index_of(-2,-1),inboard=index_of(-2,-2),mouth=index_of(-3,-2);
    if(s->gold_state!=NG2_GOLD_CLEAR||tile(s,-3,-2)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i)
        if(s->protected_cells[i]||s->tiles[i]==NG2_TILE_ITEM)return 0;
    for(i=0;i<(int)(sizeof(walls)/sizeof(walls[0]));++i)
        if(!passage_wall(s,walls[i][0],walls[i][1]))return 0;
    for(i=0;i<(int)(sizeof(floors)/sizeof(floors[0]));++i)
        if(tile(s,floors[i][0],floors[i][1])!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<(int)(sizeof(dark)/sizeof(dark[0]));++i)
        if(tile(s,dark[i][0],dark[i][1])!=NG2_TILE_UNKNOWN)return 0;
    return route[vantage].cost!=INF_COST&&route[vantage].length==3
        &&route[inboard].cost==INF_COST&&route[mouth].cost==INF_COST;
}
/* TEST142 general rule for a passage mouth in the room's upper (y=-3) or
 * left (x=-3) wall line.  The line is a real wall line (at least three
 * walls), the mouth is not a wall (FLOOR, or UNKNOWN because it is dark) and
 * has a wall on both sides along the line, the cell straight outside is not
 * a wall, and a wall is observed just outside the line beside the mouth: a
 * wall outside a room is drawn only when a floor next to it is seen, so it
 * is the passage's own wall.  A dark mouth must also be the only reading of
 * the dark corner: when its inboard cell touches a cell of the other wall
 * line that is not a wall, the dark area may be that line's passage (the
 * marked TEST095 split roof), so the dark gap alone decides nothing.  The
 * rule only lets the existing approach walk on observed floors toward the
 * mouth, so an observed FLOOR at or beside the inboard cell must be
 * reachable.  Like every other passage hypothesis it needs a passage view
 * (passage_scene) and no item or protected cell anywhere: goods come first.
 * No cell changes meaning.
 *
 * TEST167 (FR-167-FAR-GOLD-GAP, 6c71684e): the view is a passage view as for
 * the earlier passage rules, a clear gold state or gold in sight that lies
 * in no cell (unlocalized_passage_view).  That gold is drawn outside the
 * room, so something lit lies outside and the room has a way out: it is
 * outside evidence like the wall beside the mouth, which a dark surrounding
 * does not show.  Every other condition is unchanged. */
static int passage_wall_gap(const NG2Scene *s,const Path route[CELLS],int side,int k) {
    int mx=side ? -3 : k,my=side ? k : -3,dx=side ? -1 : 0,dy=side ? 0 : -1;
    int ax=dy,ay=-dx,ix=mx-dx,iy=my-dy,j,walls=0,d,i;
    int mouth=tile(s,mx,my),outside=tile(s,mx+dx,my+dy),inboard=tile(s,ix,iy);
    int far_gold=TEST167_RULES && unlocalized_passage_view(s);
    if (s->gold_state!=NG2_GOLD_CLEAR && !far_gold) return 0;
    for (i=0;i<CELLS;++i)
        if (s->protected_cells[i] || s->tiles[i]==NG2_TILE_ITEM) return 0;
    if ((mouth!=NG2_TILE_FLOOR && mouth!=NG2_TILE_UNKNOWN) ||
        (outside!=NG2_TILE_FLOOR && outside!=NG2_TILE_UNKNOWN) ||
        (inboard!=NG2_TILE_FLOOR && inboard!=NG2_TILE_UNKNOWN) ||
        !passage_wall(s,mx+ax,my+ay) || !passage_wall(s,mx-ax,my-ay) ||
        !(far_gold || passage_wall(s,mx+dx+ax,my+dy+ay) || passage_wall(s,mx+dx-ax,my+dy-ay))) return 0;
    for (j=-3;j<=3;++j) walls+=passage_wall(s,side ? -3 : j,side ? j : -3);
    if (walls<3) return 0;
    /* The other line passes beside the inboard only for the corner mouth. */
    if (mouth==NG2_TILE_UNKNOWN && k==-2 && !passage_wall(s,side ? ix : -3,side ? -3 : iy)) return 0;
    for (d=0;d<5;++d) {
        int vx=ix+ddx[d],vy=iy+ddy[d],v=index_of(vx,vy);
        if ((vx==mx && vy==my) || v<0 || tile(s,vx,vy)!=NG2_TILE_FLOOR) continue;
        if (route[v].cost!=INF_COST) return 1;
    }
    return 0;
}
uint32_t ng2_passage_candidates(const NG2Scene *s) {
    Path route[CELLS];uint32_t result=0;int side,k;
    if (!passage_scene(s)) return 0;
    path_search(s,0,1,route);
    if(passage_shadow_vantage(s,route)||passage_split_shadow_vantage(s,route))result|=UINT32_C(1);
    result|=passage_occluded_corner_vantage(s,route);
    if(passage_observed_upper_vantage(s,route))result|=UINT32_C(1);
    if(passage_split_roof_vantage(s,route))result|=UINT32_C(1);
    if(passage_observed_left_vantage(s,route))result|=UINT32_C(1)<<5;
    if(passage_dark_side_mouth_vantage(s,route))result|=UINT32_C(1)<<5;
    if(passage_split_left_vantage(s,route))result|=UINT32_C(1)<<8;
    if(passage_lower_fringe_vantage(s,route))result|=UINT32_C(1)<<9;
    for (side=0;side<2;++side) for (k=-2;k<=2;++k) {
        int mx=side ? -3 : k,my=side ? k : -3,dx=side ? -1 : 0,dy=side ? 0 : -1;
        int inboard=index_of(mx-dx,my-dy),mouth=tile(s,mx,my);
        int first=passage_wall(s,mx+dy,my-dx),second=passage_wall(s,mx-dy,my+dx),walls=0,j;
        if (passage_corner_vantage(s,route,side,k) || (TEST142_RULES && passage_wall_gap(s,route,side,k)))
            result|=UINT32_C(1)<<(side*5+k+2);
        if (inboard<0 || route[inboard].cost==INF_COST ||
            !passage_clear(s,mx,my) || !passage_clear(s,mx+dx,my+dy)) continue;
        if (mouth==NG2_TILE_FLOOR) {
            if (!first || !second) {
                int a=tile(s,mx+dy,my-dx),b=tile(s,mx-dy,my+dx);
                int outer_corner=0,sign,cx=mx+2*dx,cy=my+2*dy;
                /* A lit FLOOR neck can have two dark mouth flanks while
                 * its cap and one complete outer wall corner are observed.
                 * This grants the same bounded FLOOR view, never either
                 * dark flank or a gold/shop classification. */
                if(a==NG2_TILE_UNKNOWN&&b==NG2_TILE_UNKNOWN
                    &&passage_clear(s,mx+dy,my-dx)&&passage_clear(s,mx-dy,my+dx)
                    &&passage_wall(s,cx,cy)&&passage_clear(s,cx,cy)) {
                    for(sign=-1;sign<=1;sign+=2) {
                        int ox=mx+dx+sign*dy,oy=my+dy-sign*dx;
                        int wx=cx+sign*dy,wy=cy-sign*dx;
                        if(passage_wall(s,ox,oy)&&passage_wall(s,wx,wy)
                            &&passage_clear(s,ox,oy)&&passage_clear(s,wx,wy))outer_corner=1;
                    }
                }
                if(!((first&&b==NG2_TILE_UNKNOWN)||(second&&a==NG2_TILE_UNKNOWN)||outer_corner)
                    ||tile(s,mx+dx,my+dy)!=NG2_TILE_FLOOR)continue;
                for(j=-3;j<=3;++j)walls+=passage_wall(s,side?-3:j,side?j:-3);
                if(walls<3)continue;
            }
        } else if (mouth==NG2_TILE_UNKNOWN) {
            if ((!first && !second) || tile(s,mx+dx,my+dy)!=NG2_TILE_FLOOR) continue;
            for (j=-3;j<=3;++j) walls+=passage_wall(s,side ? -3 : j,side ? j : -3);
            if (walls<3) continue;
        } else continue;
        result|=UINT32_C(1)<<(side*5+k+2);
    }
    if(result)return result;
    if(passage_capped_left_vantage(s,route))return UINT32_C(1)<<5;
    return passage_split_roof_left_vantage(s,route)?UINT32_C(1)<<5:0;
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

typedef struct { unsigned char normalized[N],texture[N],positive[N],detail[N],blur[N]; } View;
typedef struct { double score;int sx,sy; } Candidate;
static int clamp(int v,int high) { return v<0 ? 0 : (v>=high ? high-1 : v); }
static void view(const unsigned char raw[N],View *out) {
    unsigned char horizontal[N];
    int x,y;
    for (y=0;y<H;++y) for (x=0;x<W;++x)
        horizontal[y*W+x]=(unsigned char)((raw[y*W+clamp(x-1,W)]+raw[y*W+x]+raw[y*W+clamp(x+1,W)]+1)/3);
    for (y=0;y<H;++y) for (x=0;x<W;++x) {
        int at=y*W+x,values[9],a,b,n=0,blur,detail,median;
        for (a=-1;a<=1;++a) for (b=-1;b<=1;++b) values[n++]=raw[clamp(y+a,H)*W+clamp(x+b,W)];
        for (a=1;a<9;++a) { int v=values[a];b=a;while (b>0 && values[b-1]>v) {values[b]=values[b-1];--b;}values[b]=v; }
        median=values[4];blur=(horizontal[clamp(y-1,H)*W+x]+horizontal[at]+horizontal[clamp(y+1,H)*W+x]+1)/3;
        out->blur[at]=(unsigned char)blur;
        detail=(int)raw[at]-blur+128;
        out->normalized[at]=raw[at]<=6 ? 0 : (unsigned char)(detail<0 ? 0 : (detail>255 ? 255 : detail));
        out->texture[at]=(unsigned char)(raw[at]>6 && abs((int)raw[at]-median)>=3);
        out->positive[at]=(unsigned char)((int)raw[at]-median>=3);
        out->detail[at]=(unsigned char)(raw[at]>6 && abs((int)raw[at]-median)>=6);
    }
}
static int mask(int x,int y,int expanded) {
    if (x<40 || x>=179 || y<20 || y>=79) return 0;
    if (!expanded) return !(x>=90 && x<139 && y>=36);
    return !(x>=103 && x<122 && y>=43 && y<61) && !(x>=115 && x<154 && y>=38 && y<80);
}
static unsigned char even_round(double v) {
    unsigned int n=(unsigned int)v;double f=v-n;
    if (f>.5 || (f==.5 && (n&1u))) ++n;
    return (unsigned char)(n>255 ? 255 : n);
}
static double intensity(const View *a,const View *b,int sx,int sy) {
    uint32_t count=0,sa=0,sb=0,qa=0,qb=0,total=0;
    int x,y;double contrast,ma,mb,gain;unsigned char lut[256];
    for (y=20;y<79;++y) for (x=40;x<179;++x) {
        unsigned int av,bv;
        if (!mask(x,y,0) || !mask(x+sx,y+sy,0)) continue;
        av=a->normalized[y*W+x];bv=b->normalized[(y+sy)*W+x+sx];
        if (av<=6 || bv<=6) continue;
        ++count;sa+=av;sb+=bv;qa+=av*av;qb+=bv*bv;
    }
    if (count<300) return INFINITY;
    contrast=(sqrt(((double)qa-(double)sa*sa/count)/count)+sqrt(((double)qb-(double)sb*sb/count)/count))/2;
    ma=(double)sa/count;mb=(double)sb/count;
    if (contrast<2.5 || ma<6 || mb<6) return INFINITY;
    gain=ma/mb;if (gain<.65) gain=.65;else if (gain>1.55) gain=1.55;
    for (x=0;x<256;++x) { volatile double product=(double)x*gain;lut[x]=even_round(product); }
    for (y=20;y<79;++y) for (x=40;x<179;++x) {
        int av,bv;
        if (!mask(x,y,0) || !mask(x+sx,y+sy,0)) continue;
        av=a->normalized[y*W+x];bv=b->normalized[(y+sy)*W+x+sx];
        if (av>6 && bv>6) total+=(uint32_t)abs(av-(int)lut[bv]);
    }
    return (double)total/count/contrast;
}
static int ranked(const void *left,const void *right) {
    const Candidate *a=(const Candidate *)left,*b=(const Candidate *)right;
    if (a->score<b->score) return -1;
    if (a->score>b->score) return 1;
    return a->sx!=b->sx ? (a->sx<b->sx ? -1 : 1) : (a->sy<b->sy ? -1 : a->sy>b->sy);
}
static void texture_match(const View *a,const View *b,int sx,int sy,int expanded,int *support,int *bad,int regions[3]) {
    int x,y;*support=0;*bad=0;
    if (regions) regions[0]=regions[1]=regions[2]=0;
    for (y=20;y<79;++y) for (x=40;x<179;++x) {
        int old=y*W+x,other;
        if (!mask(x,y,expanded) || !mask(x+sx,y+sy,expanded)) continue;
        other=(y+sy)*W+x+sx;
        if (!a->texture[old] || !b->texture[other]) continue;
        ++*support;*bad+=a->positive[old]!=b->positive[other];
        if (regions) {
            if (y<36) ++regions[0];
            else if (x<90) ++regions[1];
            else if (x>=139) ++regions[2];
        }
    }
}
static int translated_gold(const NG2Scene *a,const NG2Scene *b,int tx,int ty,int exact) {
    int i,ac=gold_count(a),bc=gold_count(b);
    if (exact && ac!=bc) return 0;
    for (i=0;i<CELLS;++i) if (a->tiles[i]==NG2_TILE_GOLD && tile(b,px(i)+tx,py(i)+ty)!=NG2_TILE_GOLD) return 0;
    return 1;
}
static int closed_translation(const NG2Scene *a,const NG2Scene *b,int sx,int sy) {
    int i,tx=sx/9,ty=sy/9;
    if ((sx==0 && sy==0) || sx%9 || sy%9 || gold_count(a)<2 || !translated_gold(a,b,tx,ty,1)) return 0;
    for (i=0;i<CELLS;++i)
        if (a->tiles[i]==NG2_TILE_DOOR && gate(a,px(i),py(i)) &&
            tile(b,px(i)+tx,py(i)+ty)==NG2_TILE_DOOR && gate(b,px(i)+tx,py(i)+ty)) return 1;
    return 0;
}
static int partial_match(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int i,j,gx=0,gy=0,anchors[CELLS],n=0;
    for (i=0;i<CELLS;++i) if (a->tiles[i]==NG2_TILE_GOLD) {gx=px(i);gy=py(i);}
    if (tile(b,gx+tx,gy+ty)!=NG2_TILE_GOLD) return 0;
    for (i=0;i<CELLS;++i) {
        if (a->tiles[i]==NG2_TILE_STONE) {
            int k=tile(b,px(i)+tx,py(i)+ty);
            if (k!=NG2_TILE_STONE && k!=NG2_TILE_UNKNOWN) return 0;
            if (k==NG2_TILE_STONE) anchors[n++]=i;
        }
        if (b->tiles[i]==NG2_TILE_STONE) {
            int k=tile(a,px(i)-tx,py(i)-ty);
            if (k!=NG2_TILE_STONE && k!=NG2_TILE_UNKNOWN) return 0;
        }
    }
    for (i=0;i<n;++i) for (j=i+1;j<n;++j)
        if ((px(anchors[i])-gx)*(py(anchors[j])-gy)!=(py(anchors[i])-gy)*(px(anchors[j])-gx)) return 1;
    return 0;
}
static int partial_translation(const NG2Scene *a,const NG2Scene *b,int sx,int sy) {
    int amount,d,n=0,tx=0,ty=0;
    if (abs(sx)+abs(sy)!=9 || (sx!=0 && sy!=0) || gold_count(a)!=1 || gold_count(b)<=1) return 0;
    if (partial_match(a,b,0,0)) ++n;
    for (amount=1;amount<=2;++amount) for (d=1;d<=4;++d)
        if (partial_match(a,b,amount*ddx[d],amount*ddy[d])) {++n;tx=amount*ddx[d];ty=amount*ddy[d];}
    return n==1 && tx==sx/9 && ty==sy/9;
}
static int unique_gate_translation(const NG2Scene *a,const NG2Scene *b,int sx,int sy) {
    int amount,d,matches=0,tx=0,ty=0;
    if (gold_count(a)<2) return 0;
    for (amount=0;amount<=2;++amount) for (d=1;d<=(amount ? 4 : 1);++d) {
        int x=amount*ddx[d],y=amount*ddy[d],i;
        if (!translated_gold(a,b,x,y,0)) continue;
        for (i=0;i<CELLS;++i) {
            int ak=a->tiles[i],bk=tile(b,px(i)+x,py(i)+y);
            if (gate(a,px(i),py(i)) && gate(b,px(i)+x,py(i)+y) &&
                ((ak==NG2_TILE_DOOR && (bk==NG2_TILE_DOOR || bk==NG2_TILE_FLOOR)) ||
                 (ak==NG2_TILE_FLOOR && bk==NG2_TILE_FLOOR))) {++matches;tx=x;ty=y;break;}
        }
    }
    return matches==1 && sx==tx*9 && sy==ty*9;
}
static int texture_strength(int support,int opposite,int required_percent) {
    return support>=300 && (required_percent==95 ? 20 : 4)*opposite<=support;
}
static int texture_lead(int support,int opposite,int count,int bad) {
    return count<300 || 20*((int64_t)bad*support-(int64_t)opposite*count)>=3*(int64_t)count*support;
}
static int strong_texture(const View *a,const View *b,const Candidate c[73],int expanded,int require_regions) {
    int support,bad,regions[3],k;
    texture_match(a,b,c[0].sx,c[0].sy,expanded,&support,&bad,regions);
    if (!texture_strength(support,bad,95)) return 0;
    if (require_regions && (int)(regions[0]>=100)+(int)(regions[1]>=100)+(int)(regions[2]>=100)<2) return 0;
    for (k=1;k<73;++k) {
        int count,opposite;
        texture_match(a,b,c[k].sx,c[k].sy,expanded,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return 0;
    }
    return 1;
}
/* The camera stayed: what happened to the cell the player pushed. */
static int still_kind(const NG2Scene *before,const NG2Scene *after,int direction) {
    int dx=ddx[direction],dy=ddy[direction];
    if (tile(before,dx,dy)==NG2_TILE_DOOR && tile(after,dx,dy)==NG2_TILE_FLOOR && gate(after,dx,dy)) return NG2_DOOR_OPENED;
    if (tile(before,dx,dy)==NG2_TILE_DIRT && tile(after,dx,dy)==NG2_TILE_FLOOR &&
        !protected_at(before,dx,dy) && !protected_at(after,dx,dy)) return NG2_TERRAIN_OPENED;
    return NG2_BLOCKED;
}
static void evaluate_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                            const View views[2],Candidate candidates[73],NG2Motion *out) {
    int support,bad,sx,sy,amount;
    double best;
    qsort(candidates,73,sizeof(*candidates),ranked);
    best=candidates[0].score;sx=candidates[0].sx;sy=candidates[0].sy;
    if (!isfinite(best) || candidates[1].score-best<.08) return;
    if (best>.45 && !((closed_translation(before,after,sx,sy) || partial_translation(before,after,sx,sy)) &&
                      strong_texture(&views[0],&views[1],candidates,0,1))) return;
    texture_match(&views[0],&views[1],sx,sy,0,&support,&bad,NULL);
    if (support<300) {
        if (best>.45 || !unique_gate_translation(before,after,sx,sy) || !strong_texture(&views[0],&views[1],candidates,1,0)) return;
    } else if (!texture_strength(support,bad,75)) return;
    if (sx==0 && sy==0) {
        out->kind=still_kind(before,after,direction);
    } else if (sx==-9*ddx[direction] && sy==-9*ddy[direction]) {
        out->kind=NG2_MOVED;out->dx=ddx[direction];out->dy=ddy[direction];
    } else {
        out->kind=NG2_UNEXPECTED;
        if (sx%9==0 && sy%9==0) { out->dx=-sx/9;out->dy=-sy/9; }
        for (amount=1;amount<9;++amount)
            if (sx==-amount*ddx[direction] && sy==-amount*ddy[direction]) out->kind=NG2_TWEEN;
    }
}
static void gate_detail_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                               View views[2],const Candidate candidates[73],NG2Motion *out) {
    int i,dx=ddx[direction],dy=ddy[direction];
    if (out->kind!=NG2_MOTION_UNKNOWN || before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        before->gold_state!=NG2_GOLD_CANDIDATE || after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        tile(before,dx,dy)!=NG2_TILE_FLOOR || tile(after,dx,dy)!=NG2_TILE_FLOOR ||
        !isfinite(candidates[0].score) || candidates[0].score<=.45 ||
        candidates[1].score-candidates[0].score<.08 ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy ||
        !closed_translation(before,after,candidates[0].sx,candidates[0].sy) ||
        !unique_gate_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    for (i=0;i<CELLS;++i) if (before->protected_cells[i] || after->protected_cells[i]) return;
    /* The original classifier and its three evidence planes are unchanged.
     * Only an unresolved, exact closed-gate translation may additionally use
     * stronger terrain detail. Reuse every original support/95%/15pp/region
     * requirement and all 73 original intensity candidates. */
    memcpy(views[0].texture,views[0].detail,N);
    memcpy(views[1].texture,views[1].detail,N);
    if (!strong_texture(&views[0],&views[1],candidates,0,1)) return;
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}
/* A just-opened narrow passage may expose merchandise while leaving too
 * little terrain inside the ordinary mask. This separate zero-motion proof
 * adds the observed lower terrain strip; it never changes the MOVE mask. */
static int opening_mask(int x,int y) {
    if (x<40 || x>=179 || y<20 || y>=85) return 0;
    return !(x>=103 && x<122 && y>=43 && y<61) &&
           !(x>=115 && x<154 && y>=38 && y<80);
}
static void opening_texture(const View *a,const View *b,int sx,int sy,
                            int *support,int *bad,int regions[2]) {
    int x,y;*support=0;*bad=0;
    if (regions) regions[0]=regions[1]=0;
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int old=y*W+x,other;
        if (!opening_mask(x,y) || !opening_mask(x+sx,y+sy)) continue;
        other=(y+sy)*W+x+sx;
        if (!a->detail[old] || !b->detail[other]) continue;
        ++*support;*bad+=a->positive[old]!=b->positive[other];
        if (regions) ++regions[y<65 ? 0 : 1];
    }
}
static void opening_detail_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                  const View views[2],const Candidate candidates[73],NG2Motion *out) {
    int dx=ddx[direction],dy=ddy[direction],support,bad,regions[2],k;
    if (out->kind!=NG2_MOTION_UNKNOWN || before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods>NG2_GOODS_PARTIAL || after->goods>NG2_GOODS_PARTIAL ||
        after->goods<before->goods || before->gold_state!=NG2_GOLD_CANDIDATE ||
        after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        tile(before,dx,dy)!=NG2_TILE_DOOR || tile(after,dx,dy)!=NG2_TILE_FLOOR ||
        protected_at(before,0,0) || protected_at(after,0,0) ||
        protected_at(before,dx,dy) || protected_at(after,dx,dy) ||
        !gate(before,dx,dy) || gate(before,dx,dy)!=gate(after,dx,dy) ||
        !isfinite(candidates[0].score) || candidates[0].score>.45 ||
        candidates[1].score-candidates[0].score<.08 ||
        candidates[0].sx || candidates[0].sy || !unique_gate_translation(before,after,0,0)) return;
    opening_texture(&views[0],&views[1],0,0,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return;
    for (k=1;k<73;++k) {
        int count,opposite;
        opening_texture(&views[0],&views[1],candidates[k].sx,candidates[k].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return;
    }
    out->kind=NG2_DOOR_OPENED;
}
/* An observed clear-floor passage has no gold bracket. Two fully preserved
 * stone anchors plus a non-collinear dirt anchor identify one translation;
 * they never manufacture an unobserved next cell or a motion credit. */
static int observed_terrain_translation(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int i,first=-1,second=-1,ac=0;
    for (i=0;i<CELLS;++i) {
        ac+=a->tiles[i]==NG2_TILE_STONE;
        if (a->tiles[i]!=NG2_TILE_STONE) continue;
        if (tile(b,px(i)+tx,py(i)+ty)!=NG2_TILE_STONE) return 0;
        if (first<0) first=i;else if (second<0) second=i;
    }
    /* Only the old stone set supplies anchors. Newly illuminated stone is
     * allowed, but cannot add evidence or make two translations unique. */
    if (ac<2) return 0;
    for (i=0;i<CELLS;++i) if (a->tiles[i]==NG2_TILE_DIRT &&
        tile(b,px(i)+tx,py(i)+ty)==NG2_TILE_DIRT &&
        (px(second)-px(first))*(py(i)-py(first))!=
        (py(second)-py(first))*(px(i)-px(first))) return 1;
    return 0;
}
static int unique_terrain_translation(const NG2Scene *a,const NG2Scene *b,int sx,int sy) {
    int amount,d,matches=0,tx=0,ty=0;
    for (amount=0;amount<=2;++amount) for (d=1;d<=(amount ? 4 : 1);++d) {
        int x=amount*ddx[d],y=amount*ddy[d];
        if (observed_terrain_translation(a,b,x,y)) {++matches;tx=x;ty=y;}
    }
    return matches==1 && sx==tx*9 && sy==ty*9;
}
static void passage_detail_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                 View views[2],const Candidate candidates[73],NG2Motion *out) {
    int i,dx=ddx[direction],dy=ddy[direction];
    if (out->kind!=NG2_MOTION_UNKNOWN || before->goods!=NG2_GOODS_UNKNOWN ||
        after->goods!=NG2_GOODS_UNKNOWN || before->gold_state!=NG2_GOLD_CLEAR ||
        after->gold_state!=NG2_GOLD_CLEAR || tile(before,0,0)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        !isfinite(candidates[0].score) ||
        candidates[1].score-candidates[0].score<.08 ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy ||
        !unique_terrain_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    for (i=0;i<CELLS;++i) if (before->protected_cells[i] || after->protected_cells[i] ||
        before->tiles[i]==NG2_TILE_GOLD || after->tiles[i]==NG2_TILE_GOLD ||
        before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    memcpy(views[0].texture,views[0].detail,N);
    memcpy(views[1].texture,views[1].detail,N);
    if (!strong_texture(&views[0],&views[1],candidates,1,1)) return;
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}
/* This additional opening-only plane uses a central half-gradient with the
 * original six-gray contrast unit. Both frames must select the same stronger
 * axis; compare that axis's sign. It is independent of the median-detail
 * plane, whose score, mask and thresholds remain unchanged. */
static int gradient_pixel_known(const NG2Scene *a,const NG2Scene *b,int x,int y,int sx,int sy) {
    static const int ox[5]={0,-1,1,0,0},oy[5]={0,0,0,-1,1};
    int i;
    if (!opening_mask(x,y) || !opening_mask(x+sx,y+sy) ||
        (x>=101 && x<123 && y>=80) ||
        (x+sx>=101 && x+sx<123 && y+sy>=80)) return 0;
    for (i=0;i<5;++i) {
        /* Nonnegative numerators over this bounded mask implement floor
         * at the original 36px lattice, centered at (448,207) raw pixels. */
        int ax=(4*(x+ox[i])-34)/36-11,ay=(4*(y+oy[i])-9)/36-5;
        int bx=(4*(x+sx+ox[i])-34)/36-11,by=(4*(y+sy+oy[i])-9)/36-5;
        int old=tile(a,ax,ay),latest=tile(b,bx,by);
        if (!old || old!=latest || old==NG2_TILE_DOOR || old==NG2_TILE_ITEM ||
            protected_at(a,ax,ay) || protected_at(b,bx,by)) return 0;
    }
    return 1;
}
static void gradient_texture(const NG2Scene *a,const NG2Scene *b,int sx,int sy,
                             int *support,int *bad,int regions[2]) {
    int x,y;*support=0;*bad=0;
    if (regions) regions[0]=regions[1]=0;
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int old=y*W+x,other=(y+sy)*W+x+sx,ah,av,bh,bv,axis,first,second;
        /* A centered derivative must not count the same boundary edge as
         * independent evidence in both terrain bands. */
        if (y==64 || y==65 || y+sy==64 || y+sy==65) continue;
        if (!gradient_pixel_known(a,b,x,y,sx,sy)) continue;
        ah=(int)a->signature[old+1]-a->signature[old-1];
        av=(int)a->signature[old+W]-a->signature[old-W];
        bh=(int)b->signature[other+1]-b->signature[other-1];
        bv=(int)b->signature[other+W]-b->signature[other-W];
        axis=abs(ah)>=abs(av);
        if (axis!=(abs(bh)>=abs(bv))) continue;
        first=axis ? ah : av;second=axis ? bh : bv;
        if (abs(first)<2*6 || abs(second)<2*6) continue;
        ++*support;*bad+=(first>0)!=(second>0);
        if (regions) ++regions[y<65 ? 0 : 1];
    }
}
static void opening_gradient_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                    const Candidate candidates[73],NG2Motion *out) {
    int dx=ddx[direction],dy=ddy[direction],support,bad,regions[2],k;
    if (out->kind!=NG2_MOTION_UNKNOWN || before->goods>NG2_GOODS_PARTIAL ||
        after->goods>NG2_GOODS_PARTIAL || after->goods<before->goods ||
        before->gold_state!=NG2_GOLD_CANDIDATE || after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        tile(before,dx,dy)!=NG2_TILE_DOOR || tile(after,dx,dy)!=NG2_TILE_FLOOR ||
        protected_at(before,0,0) || protected_at(after,0,0) ||
        protected_at(before,dx,dy) || protected_at(after,dx,dy) ||
        !gate(before,dx,dy) || gate(before,dx,dy)!=gate(after,dx,dy) ||
        !isfinite(candidates[0].score) || candidates[1].score-candidates[0].score<.08 ||
        candidates[0].sx || candidates[0].sy || !unique_gate_translation(before,after,0,0)) return;
    gradient_texture(before,after,0,0,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return;
    for (k=1;k<73;++k) {
        int count,opposite;
        gradient_texture(before,after,candidates[k].sx,candidates[k].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return;
    }
    out->kind=NG2_DOOR_OPENED;
}
typedef struct { uint16_t materials;unsigned char axis; signed char sign; } GradientFeature;
typedef struct {
    GradientFeature before[N],after[N];
    uint16_t indices[N];int count;
} StaticGradientCache;
static void static_gradient_features(const NG2Scene *s,GradientFeature features[N],
                                     uint16_t *indices,int *count) {
    static const int ox[5]={0,-1,1,0,0},oy[5]={0,0,0,-1,1};
    int x,y;
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int at=y*W+x,i,materials=0,ah,av,axis,strong;
        if (!opening_mask(x,y) || (x>=101 && x<123 && y>=80)) continue;
        for (i=0;i<5;++i) {
            int gx=(4*(x+ox[i])-34)/36-11,gy=(4*(y+oy[i])-9)/36-5;
            int kind=tile(s,gx,gy);
            if (!kind || kind==NG2_TILE_DOOR || kind==NG2_TILE_ITEM || protected_at(s,gx,gy)) break;
            materials|=kind<<(3*i);
        }
        if (i!=5) continue;
        ah=(int)s->signature[at+1]-s->signature[at-1];
        av=(int)s->signature[at+W]-s->signature[at-W];
        axis=abs(ah)>=abs(av);strong=axis ? ah : av;
        if (abs(strong)<2*6) continue;
        features[at].materials=(uint16_t)materials;
        features[at].axis=(unsigned char)axis;
        features[at].sign=(signed char)(strong>0 ? 1 : -1);
        if (indices) indices[(*count)++]=(uint16_t)at;
    }
}
static void static_gradient_texture(const StaticGradientCache *cache,int sx,int sy,
                                    int *support,int *bad,int regions[2]) {
    int i;*support=0;*bad=0;
    if (regions) regions[0]=regions[1]=0;
    /* The original five-dependency, central-gradient predicate is factored
     * into per-frame features. Only old strong pixels can support a match;
     * all 73 shifts still compare identical material, axis, sign and bands. */
    for (i=0;i<cache->count;++i) {
        int at=cache->indices[i],y=at/W,other=at+sy*W+sx;
        const GradientFeature *a=&cache->before[at],*b=&cache->after[other];
        if (y==64 || y==65 || y+sy==64 || y+sy==65 ||
            a->materials!=b->materials || a->axis!=b->axis) continue;
        ++*support;*bad+=a->sign!=b->sign;
        if (regions) ++regions[y<65 ? 0 : 1];
    }
}
/* Additional zero-only evidence for an unchanged observed floor. Keep the
 * original raw phase limits; the existing independent gradient plane may
 * replace insufficient median texture, never displacement or an opening. */
static void static_floor_gradient_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                         const Candidate candidates[73],NG2Motion *out) {
    int dx=ddx[direction],dy=ddy[direction],i,x,y,center,support,bad,regions[2],k,gold=0;
    StaticGradientCache *cache;
    if (out->kind!=NG2_MOTION_UNKNOWN || before->goods!=NG2_GOODS_UNKNOWN ||
        after->goods!=NG2_GOODS_UNKNOWN || before->gold_state!=NG2_GOLD_CANDIDATE ||
        after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        tile(before,dx,dy)!=NG2_TILE_FLOOR || tile(after,dx,dy)!=NG2_TILE_FLOOR ||
        protected_at(before,0,0) || protected_at(after,0,0) ||
        protected_at(before,dx,dy) || protected_at(after,dx,dy) ||
        !isfinite(candidates[0].score) || candidates[0].score>.45 ||
        candidates[1].score-candidates[0].score<.08 ||
        candidates[0].sx || candidates[0].sy) return;
    for (i=0;i<CELLS;++i) {
        if ((before->tiles[i]==NG2_TILE_GOLD)!=(after->tiles[i]==NG2_TILE_GOLD) ||
            before->protected_cells[i]!=after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
        gold+=before->tiles[i]==NG2_TILE_GOLD;
    }
    if (!gold) return;
    for (center=0;center<2;++center) for (y=-1;y<=1;++y) for (x=-1;x<=1;++x)
        if (tile(before,x+center*dx,y+center*dy)!=tile(after,x+center*dx,y+center*dy)) return;
    cache=(StaticGradientCache *)calloc(1,sizeof(*cache));
    if (!cache) return;
    static_gradient_features(before,cache->before,cache->indices,&cache->count);
    static_gradient_features(after,cache->after,NULL,NULL);
    static_gradient_texture(cache,0,0,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) {free(cache);return;}
    for (k=1;k<73;++k) {
        int count,opposite;
        static_gradient_texture(cache,candidates[k].sx,candidates[k].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) {free(cache);return;}
    }
    free(cache);
    out->kind=NG2_BLOCKED;
}

/* A complete old L supplies a two-dimensional observed shape: three floor
 * cells and two perpendicular, three-cell wall arms. New-only corners never
 * supply anchors; an old corner that disappears supplies no match. */
static int supported_corner(const NG2Scene *s,int x,int y,int sx,int sy) {
    int i;
    if (tile(s,x,y)!=NG2_TILE_FLOOR || tile(s,x-sx,y)!=NG2_TILE_FLOOR ||
        tile(s,x,y-sy)!=NG2_TILE_FLOOR) return 0;
    for (i=0;i<3;++i)
        if (!passage_wall(s,x-i*sx,y+sy) || !passage_wall(s,x+sx,y-i*sy)) return 0;
    return 1;
}
static int corner_translation(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int p,sx,sy,i;
    for (p=0;p<CELLS;++p) for (sy=-1;sy<=1;sy+=2) for (sx=-1;sx<=1;sx+=2) {
        int x=px(p),y=py(p),same=1;
        if (!supported_corner(a,x,y,sx,sy) || !supported_corner(b,x+tx,y+ty,sx,sy)) continue;
        for (i=0;i<3;++i)
            if (tile(a,x-i*sx,y+sy)!=tile(b,x-i*sx+tx,y+sy+ty) ||
                tile(a,x+sx,y-i*sy)!=tile(b,x+sx+tx,y-i*sy+ty)) same=0;
        if (same) return 1;
    }
    return 0;
}
static int unique_corner_translation(const NG2Scene *a,const NG2Scene *b,int sx,int sy) {
    int amount,d,matches=0,tx=0,ty=0;
    for (amount=0;amount<=2;++amount) for (d=1;d<=(amount ? 4 : 1);++d) {
        int x=amount*ddx[d],y=amount*ddy[d];
        if (corner_translation(a,b,x,y)) {++matches;tx=x;ty=y;}
    }
    return matches==1 && sx==9*tx && sy==9*ty;
}

/* This mask observes world pixels, including the starting room's lettering.
 * Fixed HUD, the player and the bottom-centre box remain excluded. The box
 * is where earlier builds drew the beat heart; the heart is no longer shown
 * (TEST155), and the motion masks keep ignoring the box: ignoring pixels
 * assumes nothing about them. Legacy masks are unchanged. */
static int world_mask(int x,int y) {
    return x>=40 && x<179 && y>=20 && y<85 &&
        !(x>=103 && x<122 && y>=43 && y<61) && !(x>=101 && x<123 && y>=80);
}
static int world_kernel_known(const NG2Scene *a,const NG2Scene *b,int x,int y,int sx,int sy) {
    int ox,oy;
    /* The union of the four 3x3 blur kernels used by a central derivative
     * has 21 dependencies (the four 5x5 corners are unused). Every dependency
     * must be observed in both frames as the same material, outside UI. */
    for (oy=-2;oy<=2;++oy) for (ox=-2;ox<=2;++ox) {
        int ax,ay,bx,by,old,latest;
        if (abs(ox)==2 && abs(oy)==2) continue;
        if (!world_mask(x+ox,y+oy) || !world_mask(x+sx+ox,y+sy+oy)) return 0;
        ax=(4*(x+ox)-34)/36-11;ay=(4*(y+oy)-9)/36-5;
        bx=(4*(x+sx+ox)-34)/36-11;by=(4*(y+sy+oy)-9)/36-5;
        old=tile(a,ax,ay);latest=tile(b,bx,by);
        if (!old || old!=latest || old==NG2_TILE_DOOR || old==NG2_TILE_ITEM ||
            protected_at(a,ax,ay) || protected_at(b,bx,by)) return 0;
    }
    return 1;
}
static void world_blur_texture(const NG2Scene *a,const NG2Scene *b,const View views[2],
                               int sx,int sy,int *support,int *bad,int regions[2]) {
    int x,y;*support=0;*bad=0;
    if (regions) regions[0]=regions[1]=0;
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int old=y*W+x,other=(y+sy)*W+x+sx,ah,av,bh,bv,axis,first,second;
        /* Camera-centered upper/lower bands use fixed y=52. Radius-two
         * dependencies cannot overlap across their boundary. */
        if ((y>=50 && y<54) || (y+sy>=50 && y+sy<54) ||
            !world_kernel_known(a,b,x,y,sx,sy)) continue;
        ah=(int)views[0].blur[old+1]-views[0].blur[old-1];
        av=(int)views[0].blur[old+W]-views[0].blur[old-W];
        bh=(int)views[1].blur[other+1]-views[1].blur[other-1];
        bv=(int)views[1].blur[other+W]-views[1].blur[other-W];
        axis=abs(ah)>=abs(av);
        if (axis!=(abs(bh)>=abs(bv))) continue;
        first=axis ? ah : av;second=axis ? bh : bv;
        if (abs(first)<2*6 || abs(second)<2*6) continue;
        ++*support;*bad+=(first>0)!=(second>0);
        if (regions) ++regions[y<52 ? 0 : 1];
    }
}
static int phase_band_mask(int x,int y,int band) {
    int ox,oy;
    if ((band==0 && x>=110) || (band==1 && x<114)) return 0;
    /* Normalized intensity depends on a 3x3 raw neighborhood. Check the
     * entire dependency in both frames, including player/UI exclusions. */
    for (oy=-1;oy<=1;++oy) for (ox=-1;ox<=1;++ox)
        if (!opening_mask(x+ox,y+oy) ||
            (x+ox>=101 && x+ox<123 && y+oy>=80)) return 0;
    return 1;
}
static double phase_band_intensity(const View *a,const View *b,int sx,int sy,int band) {
    uint32_t count=0,sa=0,sb=0,qa=0,qb=0,total=0;
    int x,y;double contrast,ma,mb,gain;unsigned char lut[256];
    /* Preserve intensity()'s score arithmetic and limits. Only its spatial
     * support is restricted to an independent, dependency-safe raw band. */
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        unsigned int av,bv;
        if (!phase_band_mask(x,y,band) || !phase_band_mask(x+sx,y+sy,band)) continue;
        av=a->normalized[y*W+x];bv=b->normalized[(y+sy)*W+x+sx];
        if (av<=6 || bv<=6) continue;
        ++count;sa+=av;sb+=bv;qa+=av*av;qb+=bv*bv;
    }
    if (count<300) return INFINITY;
    contrast=(sqrt(((double)qa-(double)sa*sa/count)/count)+sqrt(((double)qb-(double)sb*sb/count)/count))/2;
    ma=(double)sa/count;mb=(double)sb/count;
    if (contrast<2.5 || ma<6 || mb<6) return INFINITY;
    gain=ma/mb;if (gain<.65) gain=.65;else if (gain>1.55) gain=1.55;
    for (x=0;x<256;++x) { volatile double product=(double)x*gain;lut[x]=even_round(product); }
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int av,bv;
        if (!phase_band_mask(x,y,band) || !phase_band_mask(x+sx,y+sy,band)) continue;
        av=a->normalized[y*W+x];bv=b->normalized[(y+sy)*W+x+sx];
        if (av>6 && bv>6) total+=(uint32_t)abs(av-(int)lut[bv]);
    }
    return (double)total/count/contrast;
}
static int independent_phase(const View views[2],const Candidate candidates[73]) {
    int band,k;
    for (band=0;band<2;++band) {
        double best=phase_band_intensity(&views[0],&views[1],candidates[0].sx,candidates[0].sy,band);
        if (!isfinite(best)) return 0;
        for (k=1;k<73;++k)
            if (phase_band_intensity(&views[0],&views[1],candidates[k].sx,candidates[k].sy,band)-best<.08) return 0;
    }
    return 1;
}
static void corner_blur_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                               const View views[2],const Candidate candidates[73],NG2Motion *out) {
    int i,k,dx=ddx[direction],dy=ddy[direction],support,bad,regions[2];
    if (out->kind!=NG2_MOTION_UNKNOWN || before->goods!=NG2_GOODS_UNKNOWN ||
        after->goods!=NG2_GOODS_UNKNOWN || before->gold_state!=NG2_GOLD_CLEAR ||
        after->gold_state!=NG2_GOLD_CLEAR || tile(before,0,0)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        !isfinite(candidates[0].score) || candidates[1].score-candidates[0].score<.08 ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy) return;
    for (i=0;i<CELLS;++i) if (before->protected_cells[i] || after->protected_cells[i] ||
        before->tiles[i]==NG2_TILE_GOLD || after->tiles[i]==NG2_TILE_GOLD ||
        before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    if (!unique_corner_translation(before,after,candidates[0].sx,candidates[0].sy) ||
        !independent_phase(views,candidates)) return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return;
    for (k=1;k<73;++k) {
        int count,opposite;
        world_blur_texture(before,after,views,candidates[k].sx,candidates[k].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return;
    }
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A fixed per-frame axis uses only its actual center/endpoints. The old
 * five-dependency maximum-axis and y65 planes remain unchanged. */
typedef struct { uint16_t materials;unsigned char axis; signed char sign; } ClosedGateAxisFeature;
typedef struct {
    ClosedGateAxisFeature before[N],after[N];
    uint16_t indices[N];int count;
} ClosedGateAxisCache;
static int closed_gate_axis_mask(int x,int y) {
    return opening_mask(x,y) && !(x>=101 && x<123 && y>=80);
}
static void closed_gate_axis_features(const NG2Scene *s,ClosedGateAxisFeature features[N],
                                      uint16_t *indices,int *count) {
    int x,y;
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int axis;
        /* Freeze the first eligible axis in this frame, before comparing
         * another frame or any displacement candidate. One pixel, one vote. */
        for (axis=1;axis<=2;++axis) {
            int i,materials=0,delta,ox=axis==1,oy=axis==2;
            for (i=0;i<3;++i) {
                int step=i==0 ? 0 : (i==1 ? -1 : 1),xx=x+step*ox,yy=y+step*oy;
                int gx=(4*xx-34)/36-11,gy=(4*yy-9)/36-5,kind=tile(s,gx,gy);
                if (!closed_gate_axis_mask(xx,yy) || !kind || kind==NG2_TILE_DOOR ||
                    kind==NG2_TILE_ITEM || protected_at(s,gx,gy)) break;
                materials|=kind<<(3*i);
            }
            if (i!=3) continue;
            delta=(int)s->signature[(y+oy)*W+x+ox]-s->signature[(y-oy)*W+x-ox];
            if (abs(delta)<2*6) continue;
            features[y*W+x].materials=(uint16_t)materials;
            features[y*W+x].axis=(unsigned char)axis;
            features[y*W+x].sign=(signed char)(delta>0 ? 1 : -1);
            if (indices) indices[(*count)++]=(uint16_t)(y*W+x);
            break;
        }
    }
}
static void closed_gate_axis_texture(const ClosedGateAxisCache *cache,int sx,int sy,
                                     int *support,int *bad,int regions[2]) {
    int i;*support=0;*bad=0;
    if (regions) regions[0]=regions[1]=0;
    for (i=0;i<cache->count;++i) {
        int at=cache->indices[i],y=at/W,other=at+sy*W+sx;
        const ClosedGateAxisFeature *a=&cache->before[at],*b=&cache->after[other];
        /* Radius-one dependencies cannot overlap across camera-center52. */
        if (y==51 || y==52 || y+sy==51 || y+sy==52 ||
            a->axis!=b->axis || a->materials!=b->materials) continue;
        ++*support;*bad+=a->sign!=b->sign;
        if (regions) ++regions[y<52 ? 0 : 1];
    }
}
static int closed_gate_axis_strong(const ClosedGateAxisCache *cache,const Candidate candidates[73]) {
    int support,bad,regions[2],k;
    closed_gate_axis_texture(cache,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return 0;
    for (k=1;k<73;++k) {
        int count,opposite;
        closed_gate_axis_texture(cache,candidates[k].sx,candidates[k].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return 0;
    }
    return 1;
}
static void closed_gate_axis_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                    const Candidate candidates[73],NG2Motion *out) {
    int dx=ddx[direction],dy=ddy[direction],normal=dx ? NG2_RIGHT : NG2_DOWN,i;
    ClosedGateAxisCache *cache;
    if (out->kind!=NG2_MOTION_UNKNOWN || before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        before->gold_state!=NG2_GOLD_CANDIDATE || after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || tile(before,2*dx,2*dy)!=NG2_TILE_DOOR ||
        tile(after,dx,dy)!=NG2_TILE_DOOR || gate(before,2*dx,2*dy)!=normal || gate(after,dx,dy)!=normal ||
        !isfinite(candidates[0].score) || candidates[0].score<=.45 ||
        !(candidates[1].score-candidates[0].score>=.08) ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy ||
        !closed_translation(before,after,candidates[0].sx,candidates[0].sy) ||
        !unique_gate_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    for (i=0;i<CELLS;++i)
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    cache=(ClosedGateAxisCache *)calloc(1,sizeof(*cache));
    if (!cache) return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    if (closed_gate_axis_strong(cache,candidates)) {
        out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
    }
    free(cache);
}

/* An old singleton may become one leaf of a newly visible closed gate.
 * Only previously UNKNOWN door/opposite-leaf cells establish this new
 * geometry. Surviving old STONE anchors, not new or changed cells, support it. */
static int revealed_gate_match(const NG2Scene *before,const NG2Scene *after,int tx,int ty) {
    int i,j,gx=0,gy=0,door=-1,normal=0,cx,cy,ax,ay,other_x,other_y;
    if (gold_count(before)!=1 || gold_count(after)!=2) return 0;
    for (i=0;i<CELLS;++i) {
        if (before->tiles[i]==NG2_TILE_GOLD) {gx=px(i);gy=py(i);}
        if (after->tiles[i]==NG2_TILE_DOOR && gate(after,px(i),py(i))) {
            if (door>=0) return 0;
            door=i;normal=gate(after,px(i),py(i));
        }
    }
    if (door<0) return 0;
    cx=px(door);cy=py(door);ax=gx+tx;ay=gy+ty;
    if (tile(after,ax,ay)!=NG2_TILE_GOLD) return 0;
    if (normal==NG2_DOWN) {
        if (ay!=cy || abs(ax-cx)!=1) return 0;
    } else if (normal==NG2_RIGHT) {
        if (ax!=cx || abs(ay-cy)!=1) return 0;
    } else return 0;
    other_x=2*cx-ax;other_y=2*cy-ay;
    if (tile(before,cx-tx,cy-ty)!=NG2_TILE_UNKNOWN ||
        tile(before,other_x-tx,other_y-ty)!=NG2_TILE_UNKNOWN) return 0;
    for (i=0;i<CELLS;++i) {
        if (before->tiles[i]!=NG2_TILE_STONE || tile(after,px(i)+tx,py(i)+ty)!=NG2_TILE_STONE) continue;
        for (j=i+1;j<CELLS;++j) {
            if (before->tiles[j]!=NG2_TILE_STONE || tile(after,px(j)+tx,py(j)+ty)!=NG2_TILE_STONE) continue;
            if ((px(i)-gx)*(py(j)-gy)!=(py(i)-gy)*(px(j)-gx)) return 1;
        }
    }
    return 0;
}
static int unique_revealed_gate_translation(const NG2Scene *before,const NG2Scene *after,int sx,int sy) {
    int amount,d,matches=0,tx=0,ty=0;
    /* Each candidate independently tests all old anchor pairs. A different
     * surviving pair cannot hide a second possible camera displacement. */
    for (amount=0;amount<=2;++amount) for (d=1;d<=(amount ? 4 : 1);++d) {
        int x=amount*ddx[d],y=amount*ddy[d];
        if (revealed_gate_match(before,after,x,y)) {++matches;tx=x;ty=y;}
    }
    return matches==1 && sx==9*tx && sy==9*ty;
}
static void revealed_gate_axis_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                      const Candidate candidates[73],NG2Motion *out) {
    int dx=ddx[direction],dy=ddy[direction],i;
    ClosedGateAxisCache *cache;
    if (out->kind!=NG2_MOTION_UNKNOWN || before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        before->gold_state!=NG2_GOLD_CANDIDATE || after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || !isfinite(candidates[0].score) || candidates[0].score>.45 ||
        !(candidates[1].score-candidates[0].score>=.08) ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy ||
        !unique_revealed_gate_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    for (i=0;i<CELLS;++i)
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    cache=(ClosedGateAxisCache *)calloc(1,sizeof(*cache));
    if (!cache) return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    if (closed_gate_axis_strong(cache,candidates)) {
        out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
    }
    free(cache);
}

/* A narrow closed-gate approach can leave no ordinary phase samples. This
 * additional proof keeps all old planes and limits unchanged: its phase uses
 * complete known 3x3 dependencies and independent fixed y65 bands; the existing
 * fixed-axis camera52 features independently require the full signed strength. */
static int sparse_gate_pixel(const NG2Scene *a,const NG2Scene *b,int x,int y,int sx,int sy) {
    int ox,oy;
    if (y==64 || y==65 || y+sy==64 || y+sy==65) return 0;
    for (oy=-1;oy<=1;++oy) for (ox=-1;ox<=1;++ox) {
        int ax=x+ox,ay=y+oy,bx=ax+sx,by=ay+sy;
        int gx=(4*ax-34)/36-11,gy=(4*ay-9)/36-5;
        int hx=(4*bx-34)/36-11,hy=(4*by-9)/36-5;
        int old=tile(a,gx,gy),latest=tile(b,hx,hy);
        if (!closed_gate_axis_mask(ax,ay) || !closed_gate_axis_mask(bx,by) ||
            !old || old!=latest || old==NG2_TILE_DOOR || old==NG2_TILE_ITEM ||
            protected_at(a,gx,gy) || protected_at(b,hx,hy)) return 0;
    }
    return 1;
}
static double sparse_gate_intensity(const NG2Scene *a,const NG2Scene *b,
                                   const View *av,const View *bv,int sx,int sy,
                                   int *support,int regions[2]) {
    uint32_t count=0,sa=0,sb=0,qa=0,qb=0,total=0;
    int x,y;double contrast,ma,mb,gain;unsigned char lut[256];
    if (support) *support=0;
    if (regions) regions[0]=regions[1]=0;
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        unsigned int first,second;
        if (!sparse_gate_pixel(a,b,x,y,sx,sy)) continue;
        first=av->normalized[y*W+x];second=bv->normalized[(y+sy)*W+x+sx];
        if (first<=6 || second<=6) continue;
        ++count;sa+=first;sb+=second;qa+=first*first;qb+=second*second;
        if (regions) ++regions[y<65 ? 0 : 1];
    }
    if (support) *support=(int)count;
    if (count<300) return INFINITY;
    contrast=(sqrt(((double)qa-(double)sa*sa/count)/count)+sqrt(((double)qb-(double)sb*sb/count)/count))/2;
    ma=(double)sa/count;mb=(double)sb/count;
    if (!isfinite(contrast) || contrast<2.5 || ma<6 || mb<6) return INFINITY;
    gain=ma/mb;if (gain<.65) gain=.65;else if (gain>1.55) gain=1.55;
    for (x=0;x<256;++x) { volatile double product=(double)x*gain;lut[x]=even_round(product); }
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int first,second;
        if (!sparse_gate_pixel(a,b,x,y,sx,sy)) continue;
        first=av->normalized[y*W+x];second=bv->normalized[(y+sy)*W+x+sx];
        if (first>6 && second>6) total+=(uint32_t)abs(first-(int)lut[second]);
    }
    return (double)total/count/contrast;
}
static int sparse_gate_anchors(const NG2Scene *a,const NG2Scene *b,int dx,int dy) {
    int i,j,gx=2*dx,gy=2*dy;
    for (i=0;i<CELLS;++i) {
        if (a->tiles[i]!=NG2_TILE_STONE || tile(b,px(i)-dx,py(i)-dy)!=NG2_TILE_STONE) continue;
        for (j=i+1;j<CELLS;++j) {
            if (a->tiles[j]!=NG2_TILE_STONE || tile(b,px(j)-dx,py(j)-dy)!=NG2_TILE_STONE) continue;
            if ((px(i)-gx)*(py(j)-gy)!=(py(i)-gy)*(px(j)-gx)) return 1;
        }
    }
    return 0;
}
static int sparse_gate_phase_valid(const Candidate c[73],int direction,int support,const int regions[2]) {
    int i;
    if (direction<1 || direction>4 || support<300 || regions[0]<100 || regions[1]<100 ||
        !isfinite(c[0].score) || c[0].score>.45 || !(c[1].score-c[0].score>=.08) ||
        c[0].sx!=-9*ddx[direction] || c[0].sy!=-9*ddy[direction]) return 0;
    for (i=0;i<73;++i) if (isnan(c[i].score) || c[i].score==-INFINITY) return 0;
    return 1;
}
static int sparse_gate_axis_strong(const ClosedGateAxisCache *cache,const Candidate c[73]) {
    int support,bad,k;
    closed_gate_axis_texture(cache,c[0].sx,c[0].sy,&support,&bad,NULL);
    if (!texture_strength(support,bad,95)) return 0;
    for (k=1;k<73;++k) {
        int count,opposite;
        closed_gate_axis_texture(cache,c[k].sx,c[k].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return 0;
    }
    return 1;
}
static void sparse_gate_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                               const View views[2],const Candidate legacy[73],NG2Motion *out) {
    Candidate c[73];ClosedGateAxisCache *cache;
    int dx=ddx[direction],dy=ddy[direction],normal=dx ? NG2_RIGHT : NG2_DOWN;
    int i,n=1,amount,d,support,regions[2];
    if (out->kind!=NG2_MOTION_UNKNOWN || before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->gold_state!=NG2_GOLD_CANDIDATE || after->gold_state!=NG2_GOLD_CANDIDATE ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || gold_count(before)!=2 || gold_count(after)!=2 ||
        tile(before,2*dx,2*dy)!=NG2_TILE_DOOR || tile(after,dx,dy)!=NG2_TILE_DOOR ||
        gate(before,2*dx,2*dy)!=normal || gate(after,dx,dy)!=normal ||
        !closed_translation(before,after,-9*dx,-9*dy) ||
        !unique_gate_translation(before,after,-9*dx,-9*dy) ||
        !sparse_gate_anchors(before,after,dx,dy)) return;
    for (i=0;i<73;++i) if (legacy[i].score!=INFINITY) return;
    for (i=0;i<CELLS;++i)
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    c[0].sx=c[0].sy=0;
    c[0].score=sparse_gate_intensity(before,after,&views[0],&views[1],0,0,NULL,NULL);
    for (amount=1;amount<=18;++amount) for (d=1;d<=4;++d) {
        c[n].sx=amount*ddx[d];c[n].sy=amount*ddy[d];
        c[n].score=sparse_gate_intensity(before,after,&views[0],&views[1],c[n].sx,c[n].sy,NULL,NULL);++n;
    }
    qsort(c,73,sizeof(*c),ranked);
    sparse_gate_intensity(before,after,&views[0],&views[1],c[0].sx,c[0].sy,&support,regions);
    if (!sparse_gate_phase_valid(c,direction,support,regions)) return;
    cache=(ClosedGateAxisCache *)calloc(1,sizeof(*cache));
    if (!cache) return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    if (sparse_gate_axis_strong(cache,c)) {
        out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
    }
    free(cache);
}

/* A side entrance can be revealed while a floor step aligns with its normal.
 * The old singleton and surviving old STONE anchors identify the translation;
 * both existing phase and signed-feature proofs must independently agree. */
static int side_gate_match(const NG2Scene *before,const NG2Scene *after,
                           int tx,int ty,int direction) {
    int i,j,gx=0,gy=0,door=-1,cx,cy,ax,ay,other_x,other_y,kind;
    int dx=ddx[direction],dy=ddy[direction],normal=dx ? NG2_DOWN : NG2_RIGHT;
    if (gold_count(before)!=1 || gold_count(after)!=2) return 0;
    for (i=0;i<CELLS;++i) {
        if (before->tiles[i]==NG2_TILE_GOLD) {gx=px(i);gy=py(i);}
        if (after->tiles[i]==NG2_TILE_DOOR && gate(after,px(i),py(i))) {
            if (door>=0) return 0;
            door=i;
        }
    }
    if (door<0) return 0;
    cx=px(door);cy=py(door);
    if (abs(cx)+abs(cy)!=2 || cx*dx+cy*dy || gate(after,cx,cy)!=normal) return 0;
    ax=gx+tx;ay=gy+ty;
    if (tile(after,ax,ay)!=NG2_TILE_GOLD) return 0;
    if (normal==NG2_DOWN) {
        if (ay!=cy || abs(ax-cx)!=1) return 0;
    } else if (ax!=cx || abs(ay-cy)!=1) return 0;
    other_x=2*cx-ax;other_y=2*cy-ay;
    kind=tile(before,cx-tx,cy-ty);
    if ((kind!=NG2_TILE_UNKNOWN && kind!=NG2_TILE_DIRT) ||
        tile(before,other_x-tx,other_y-ty)!=NG2_TILE_UNKNOWN) return 0;
    for (i=0;i<CELLS;++i) {
        if (before->tiles[i]!=NG2_TILE_STONE || tile(after,px(i)+tx,py(i)+ty)!=NG2_TILE_STONE) continue;
        for (j=i+1;j<CELLS;++j) {
            if (before->tiles[j]!=NG2_TILE_STONE || tile(after,px(j)+tx,py(j)+ty)!=NG2_TILE_STONE) continue;
            if ((px(i)-gx)*(py(j)-gy)!=(py(i)-gy)*(px(j)-gx)) return 1;
        }
    }
    return 0;
}
static int unique_side_gate_translation(const NG2Scene *before,const NG2Scene *after,
                                        int direction,int sx,int sy) {
    int amount,d,matches=0,tx=0,ty=0;
    for (amount=0;amount<=2;++amount) for (d=1;d<=(amount ? 4 : 1);++d) {
        int x=amount*ddx[d],y=amount*ddy[d];
        if (side_gate_match(before,after,x,y,direction)) {++matches;tx=x;ty=y;}
    }
    return matches==1 && sx==9*tx && sy==9*ty;
}
static void side_gate_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                             const View views[2],const Candidate legacy[73],NG2Motion *out) {
    Candidate phase[73];ClosedGateAxisCache *cache;
    int dx=ddx[direction],dy=ddy[direction],i,n=1,amount,d,support,regions[2];
    if (out->kind!=NG2_MOTION_UNKNOWN || before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->gold_state!=NG2_GOLD_CANDIDATE || after->gold_state!=NG2_GOLD_CANDIDATE ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || !isfinite(legacy[0].score) || legacy[0].score<=.45 ||
        !(legacy[1].score-legacy[0].score>=.08) ||
        legacy[0].sx!=-9*dx || legacy[0].sy!=-9*dy ||
        !unique_side_gate_translation(before,after,direction,legacy[0].sx,legacy[0].sy)) return;
    for (i=0;i<73;++i) if (isnan(legacy[i].score) || legacy[i].score==-INFINITY) return;
    for (i=0;i<CELLS;++i)
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    phase[0].sx=phase[0].sy=0;
    phase[0].score=sparse_gate_intensity(before,after,&views[0],&views[1],0,0,NULL,NULL);
    for (amount=1;amount<=18;++amount) for (d=1;d<=4;++d) {
        phase[n].sx=amount*ddx[d];phase[n].sy=amount*ddy[d];
        phase[n].score=sparse_gate_intensity(before,after,&views[0],&views[1],phase[n].sx,phase[n].sy,NULL,NULL);++n;
    }
    qsort(phase,73,sizeof(*phase),ranked);
    sparse_gate_intensity(before,after,&views[0],&views[1],phase[0].sx,phase[0].sy,&support,regions);
    if (!sparse_gate_phase_valid(phase,direction,support,regions)) return;
    cache=(ClosedGateAxisCache *)calloc(1,sizeof(*cache));
    if (!cache) return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    if (closed_gate_axis_strong(cache,legacy)) {
        out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
    }
    free(cache);
}

/* A clear-floor unit may retain the complete old terrain anchors without an
 * L-shaped corner. Keep both independent raw phases and the original blurred
 * world proof; this adds no gold, opening, entry or future-step authority. */
static void terrain_blur_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                const View views[2],const Candidate candidates[73],NG2Motion *out) {
    int dx,dy,i,band,support,bad,regions[2];
    if (out->kind!=NG2_MOTION_UNKNOWN || direction<1 || direction>4) return;
    dx=ddx[direction];dy=ddy[direction];
    if (before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        before->gold_state!=NG2_GOLD_CLEAR || after->gold_state!=NG2_GOLD_CLEAR ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || !isfinite(candidates[0].score) ||
        candidates[0].score<=.45 || !isfinite(candidates[1].score) ||
        !(candidates[1].score-candidates[0].score>=.08) ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy) return;
    for (i=0;i<CELLS;++i)
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_GOLD || after->tiles[i]==NG2_TILE_GOLD ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    for (i=0;i<73;++i)
        if (isnan(candidates[i].score) || candidates[i].score==-INFINITY) return;
    if (!unique_terrain_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    /* The runner-up must provide a finite competitor in each frozen band.
     * An unavailable phase cannot supply an infinite winning margin. */
    for (band=0;band<2;++band) {
        double first=phase_band_intensity(&views[0],&views[1],candidates[0].sx,candidates[0].sy,band);
        double second=phase_band_intensity(&views[0],&views[1],candidates[1].sx,candidates[1].sy,band);
        if (!isfinite(first) || !isfinite(second) || !(second-first>=.08)) return;
    }
    if (!independent_phase(views,candidates)) return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return;
    for (i=1;i<73;++i) {
        int count,opposite;
        world_blur_texture(before,after,views,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return;
    }
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* Correctly revealed floor can also support a nearby blurred-edge alias.
 * A preserved unique old L anchors the unit, the original blur plane proves
 * its 95% quality, and the sharper raw plane independently distinguishes all
 * 73 shifts at 75% quality and the original 15-point lead. No votes are pooled. */
static void corner_gradient_blur_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                        const View views[2],const Candidate candidates[73],NG2Motion *out) {
    StaticGradientCache *cache;
    int dx,dy,i,band,support,bad,regions[2];
    if (out->kind!=NG2_MOTION_UNKNOWN || direction<1 || direction>4) return;
    dx=ddx[direction];dy=ddy[direction];
    if (before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        before->gold_state!=NG2_GOLD_CLEAR || after->gold_state!=NG2_GOLD_CLEAR ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || !isfinite(candidates[0].score) ||
        candidates[0].score<=.45 || !isfinite(candidates[1].score) ||
        !(candidates[1].score-candidates[0].score>=.08) ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy) return;
    for (i=0;i<CELLS;++i)
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_GOLD || after->tiles[i]==NG2_TILE_GOLD ||
            before->tiles[i]==NG2_TILE_ITEM || after->tiles[i]==NG2_TILE_ITEM) return;
    for (i=0;i<73;++i)
        if (isnan(candidates[i].score) || candidates[i].score==-INFINITY) return;
    if (!unique_corner_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    for (band=0;band<2;++band) {
        double first=phase_band_intensity(&views[0],&views[1],candidates[0].sx,candidates[0].sy,band);
        double second=phase_band_intensity(&views[0],&views[1],candidates[1].sx,candidates[1].sy,band);
        if (!isfinite(first) || !isfinite(second) || !(second-first>=.08)) return;
    }
    if (!independent_phase(views,candidates)) return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return;
    cache=(StaticGradientCache *)calloc(1,sizeof(*cache));
    if (!cache) return;
    static_gradient_features(before,cache->before,cache->indices,&cache->count);
    static_gradient_features(after,cache->after,NULL,NULL);
    static_gradient_texture(cache,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if (!texture_strength(support,bad,75) || regions[0]<100 || regions[1]<100) {free(cache);return;}
    for (i=1;i<73;++i) {
        int count,opposite;
        static_gradient_texture(cache,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) {free(cache);return;}
    }
    free(cache);
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A past observed-floor unit may first reveal one gold cell. The new gold
 * must project to an in-grid UNKNOWN, and contributes no terrain or pixel
 * anchor. Preserve the complete old-terrain and independent blur proofs. */
static void first_gold_terrain_blur_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                           const View views[2],const Candidate candidates[73],NG2Motion *out) {
    int dx,dy,i,band,golds=0,gx=0,gy=0,support,bad,regions[2];
    if (out->kind!=NG2_MOTION_UNKNOWN || direction<1 || direction>4) return;
    dx=ddx[direction];dy=ddy[direction];
    if (before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        before->goods!=NG2_GOODS_UNKNOWN || after->goods!=NG2_GOODS_UNKNOWN ||
        before->gold_state!=NG2_GOLD_CLEAR || after->gold_state!=NG2_GOLD_CANDIDATE ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(before,dx,dy)!=NG2_TILE_FLOOR ||
        tile(after,0,0)!=NG2_TILE_FLOOR || !isfinite(candidates[0].score) ||
        candidates[0].score<=.45 || !isfinite(candidates[1].score) ||
        !(candidates[1].score-candidates[0].score>=.08) ||
        candidates[0].sx!=-9*dx || candidates[0].sy!=-9*dy) return;
    for (i=0;i<CELLS;++i) {
        if (before->protected_cells[i] || after->protected_cells[i] ||
            before->tiles[i]==NG2_TILE_GOLD || before->tiles[i]==NG2_TILE_ITEM ||
            after->tiles[i]==NG2_TILE_ITEM) return;
        if (after->tiles[i]==NG2_TILE_GOLD) {++golds;gx=px(i);gy=py(i);}
    }
    if (golds!=1 || index_of(gx+dx,gy+dy)<0 ||
        tile(before,gx+dx,gy+dy)!=NG2_TILE_UNKNOWN) return;
    for (i=0;i<73;++i)
        if (isnan(candidates[i].score) || candidates[i].score==-INFINITY) return;
    if (!unique_terrain_translation(before,after,candidates[0].sx,candidates[0].sy)) return;
    for (band=0;band<2;++band) {
        double first=phase_band_intensity(&views[0],&views[1],candidates[0].sx,candidates[0].sy,band);
        double second=phase_band_intensity(&views[0],&views[1],candidates[1].sx,candidates[1].sy,band);
        if (!isfinite(first) || !isfinite(second) || !(second-first>=.08)) return;
    }
    if (!independent_phase(views,candidates)) return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if (!texture_strength(support,bad,95) || regions[0]<100 || regions[1]<100) return;
    for (i=1;i<73;++i) {
        int count,opposite;
        world_blur_texture(before,after,views,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if (!texture_lead(support,bad,count,opposite)) return;
    }
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* This additional zero-only proof separates strength from disambiguation.
 * Raw phase and signed-axis competition exclude alternative displacements;
 * an independently blurred world supplies strength through lighting change.
 * Every old stage, threshold and nonzero result remains unchanged. */
static void stationary_blur_mask(unsigned char included[N]) {
    int x,y,ox,oy;
    memset(included,0,N);
    for(y=20;y<79;++y)for(x=40;x<179;++x){
        int known=1;
        for(oy=-1;oy<=1&&known;++oy)for(ox=-1;ox<=1;++ox)
            if(!mask(x+ox,y+oy,0)){known=0;break;}
        included[y*W+x]=(unsigned char)known;
    }
}
static double stationary_blur_phase(const View *a,const View *b,int sx,int sy,const unsigned char included[N]) {
    uint32_t count=0,sa=0,sb=0,qa=0,qb=0,total=0;
    int x,y;double contrast,ma,mb,gain;unsigned char lut[256];
    /* Preserve intensity()'s score arithmetic and limits. Only its spatial
     * support is restricted to an independent, dependency-safe raw band. */
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        unsigned int av,bv;
        if (!included[y*W+x] || !included[(y+sy)*W+x+sx]) continue;
        av=a->blur[y*W+x];bv=b->blur[(y+sy)*W+x+sx];
        if (av<=6 || bv<=6) continue;
        ++count;sa+=av;sb+=bv;qa+=av*av;qb+=bv*bv;
    }
    if (count<300) return INFINITY;
    contrast=(sqrt(((double)qa-(double)sa*sa/count)/count)+sqrt(((double)qb-(double)sb*sb/count)/count))/2;
    ma=(double)sa/count;mb=(double)sb/count;
    if (contrast<2.5 || ma<6 || mb<6) return INFINITY;
    gain=ma/mb;if (gain<.65) gain=.65;else if (gain>1.55) gain=1.55;
    for (x=0;x<256;++x) { volatile double product=(double)x*gain;lut[x]=even_round(product); }
    for (y=20;y<85;++y) for (x=40;x<179;++x) {
        int av,bv;
        if (!included[y*W+x] || !included[(y+sy)*W+x+sx]) continue;
        av=a->blur[y*W+x];bv=b->blur[(y+sy)*W+x+sx];
        if (av>6 && bv>6) total+=(uint32_t)abs(av-(int)lut[bv]);
    }
    return (double)total/count/contrast;
}

static void stationary_terrain_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                      const View views[2],const Candidate candidates[73],NG2Motion *out) {
    unsigned char included[N];
    ClosedGateAxisCache *cache;
    int i,x,y,center,stones=0,dirt=0,first=-1,second=-1,noncollinear=0,support,bad,regions[2];
    int dx,dy;double zero;
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4)return;
    dx=ddx[direction];dy=ddy[direction];
    if(before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->goods!=NG2_GOODS_UNKNOWN||after->goods!=NG2_GOODS_UNKNOWN
        ||before->gold_state!=NG2_GOLD_CLEAR||after->gold_state!=NG2_GOLD_CLEAR
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(after,0,0)!=NG2_TILE_FLOOR
        ||tile(before,dx,dy)!=NG2_TILE_FLOOR||tile(after,dx,dy)!=NG2_TILE_FLOOR)return;
    for(i=0;i<CELLS;++i){
        int a=before->tiles[i],b=after->tiles[i];
        if(before->protected_cells[i]||after->protected_cells[i]
            ||a==NG2_TILE_GOLD||b==NG2_TILE_GOLD||a==NG2_TILE_DOOR||b==NG2_TILE_DOOR
            ||a==NG2_TILE_ITEM||b==NG2_TILE_ITEM)return;
        if(a==NG2_TILE_STONE){
            if(b!=NG2_TILE_STONE)return;
            ++stones;if(first<0)first=i;else if(second<0)second=i;
        }
    }
    if(stones<2)return;
    for(i=0;i<CELLS;++i)if(before->tiles[i]==NG2_TILE_DIRT&&after->tiles[i]==NG2_TILE_DIRT){
        ++dirt;
        if((px(second)-px(first))*(py(i)-py(first))
            !=(py(second)-py(first))*(px(i)-px(first)))++noncollinear;
    }
    if(dirt<9||!noncollinear||!unique_terrain_translation(before,after,0,0))return;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x)
        if(tile(before,x+center*dx,y+center*dy)!=tile(after,x+center*dx,y+center*dy))return;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score))return;
    if(candidates[0].sx||candidates[0].sy||!(candidates[0].score>.45)
        ||!(candidates[1].score-candidates[0].score>=.08))return;
    stationary_blur_mask(included);
    zero=stationary_blur_phase(&views[0],&views[1],0,0,included);
    if(!isfinite(zero)||zero>.45)return;
    for(i=1;i<73;++i){
        double score=stationary_blur_phase(&views[0],&views[1],candidates[i].sx,candidates[i].sy,included);
        if(!isfinite(score)||!(score>zero))return;
    }
    world_blur_texture(before,after,views,0,0,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,0,0,&support,&bad,regions);
    if(!texture_strength(support,bad,75)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);out->kind=NG2_BLOCKED;
}

/* An already visible singleton can survive an observed floor unit without a
 * bracket. Its old terrain and all independent image planes must agree; the
 * single gold cell never substitutes for the terrain or pixel evidence. */
static void singleton_gold_terrain_blur_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                              const View views[2],const Candidate candidates[73],NG2Motion *out) {
    ClosedGateAxisCache *cache;
    int dx,dy,i,stones=0,dirt=0,first=-1,second=-1,noncollinear=0,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4)return;
    dx=ddx[direction];dy=ddy[direction];
    if(before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->goods!=NG2_GOODS_UNKNOWN||after->goods!=NG2_GOODS_UNKNOWN
        ||before->gold_state!=NG2_GOLD_CANDIDATE||after->gold_state!=NG2_GOLD_CANDIDATE
        ||gold_count(before)!=1||gold_count(after)!=1
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(after,0,0)!=NG2_TILE_FLOOR
        ||tile(before,dx,dy)!=NG2_TILE_FLOOR||tile(after,dx,dy)!=NG2_TILE_FLOOR)return;
    for(i=0;i<CELLS;++i){
        int a=before->tiles[i],b=after->tiles[i];
        if(before->protected_cells[i]||after->protected_cells[i]
            ||a==NG2_TILE_DOOR||b==NG2_TILE_DOOR||a==NG2_TILE_ITEM||b==NG2_TILE_ITEM)return;
        if(a==NG2_TILE_GOLD&&tile(after,px(i)-dx,py(i)-dy)!=NG2_TILE_GOLD)return;
        if(a==NG2_TILE_STONE){
            if(tile(after,px(i)-dx,py(i)-dy)!=NG2_TILE_STONE)return;
            ++stones;if(first<0)first=i;else if(second<0)second=i;
        }
    }
    if(stones<2)return;
    for(i=0;i<CELLS;++i)if(before->tiles[i]==NG2_TILE_DIRT
        &&tile(after,px(i)-dx,py(i)-dy)==NG2_TILE_DIRT){
        ++dirt;
        if((px(second)-px(first))*(py(i)-py(first))
            !=(py(second)-py(first))*(px(i)-px(first)))++noncollinear;
    }
    if(dirt<9||!noncollinear||!unique_terrain_translation(before,after,-9*dx,-9*dy))return;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score))return;
    if(candidates[0].sx!=-9*dx||candidates[0].sy!=-9*dy||!(candidates[0].score>.45)
        ||!(candidates[1].score-candidates[0].score>=.08)||!independent_phase(views,candidates))return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        world_blur_texture(before,after,views,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite))return;
    }
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,75)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* Material sampling omits the fixed HUD. TEST155 (FR-155-NO-HEART-NO-NAMES):
 * the beat heart is not shown in the game as the user sets it, so it has no
 * box, and the TEST090 rule for one old stone hidden behind it is gone. */
static int hud_sample_hidden(int x,int y) {
    static const int hud[][4]={{0,0,143,140},{663,0,896,80},{717,315,896,414},
        {0,380,896,414},{429,0,465,45},{866,45,896,290}};
    int cx=448+36*x,cy=207+36*y;size_t i;
    if(index_of(x,y)<0)return 1;
    for(i=0;i<sizeof(hud)/sizeof(hud[0]);++i)
        if(cx-12<hud[i][2]&&cx+13>hud[i][0]&&cy-12<hud[i][3]&&cy+13>hud[i][1])return 1;
    return 0;
}
/* A clear-floor unit can retain its entire observed stone set without an
 * L-shaped corner. This separate proof uses finite global raw competition,
 * blurred-world quality and independently competing signed axes. It never
 * treats a missing raw-band competitor as a winning margin. Every older
 * finite-band, blur-lead and HUD proof remains unchanged. */
static int visible_terrain_translation(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int i,first=-1,second=-1,stone=0,dirt=0,noncollinear=0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_STONE){
        int x=px(i),y=py(i);
        if(hud_sample_hidden(x,y)||hud_sample_hidden(x+tx,y+ty)
            ||tile(b,x+tx,y+ty)!=NG2_TILE_STONE)return 0;
        ++stone;if(first<0)first=i;else if(second<0)second=i;
    }
    if(stone<2)return 0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_DIRT
        &&!hud_sample_hidden(px(i),py(i))&&!hud_sample_hidden(px(i)+tx,py(i)+ty)
        &&tile(b,px(i)+tx,py(i)+ty)==NG2_TILE_DIRT){
        ++dirt;
        if((px(second)-px(first))*(py(i)-py(first))
            !=(py(second)-py(first))*(px(i)-px(first)))++noncollinear;
    }
    return dirt>=9&&noncollinear;
}
static int unique_visible_terrain_translation(const NG2Scene *a,const NG2Scene *b,int sx,int sy) {
    int amount,d,matches=0,tx=0,ty=0;
    for(amount=0;amount<=2;++amount)for(d=1;d<=(amount?4:1);++d){
        int x=amount*ddx[d],y=amount*ddy[d];
        if(visible_terrain_translation(a,b,x,y)){++matches;tx=x;ty=y;}
    }
    return matches==1&&sx==9*tx&&sy==9*ty;
}
static void terrain_axis_unit_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                     const View views[2],const Candidate candidates[73],NG2Motion *out) {
    ClosedGateAxisCache *cache;
    int dx,dy,i,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4)return;
    dx=ddx[direction];dy=ddy[direction];
    if(before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->gold_state!=NG2_GOLD_CLEAR||after->gold_state!=NG2_GOLD_CLEAR
        ||before->goods!=NG2_GOODS_UNKNOWN||after->goods!=NG2_GOODS_UNKNOWN
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(before,dx,dy)!=NG2_TILE_FLOOR
        ||tile(after,0,0)!=NG2_TILE_FLOOR||!isfinite(candidates[0].score)
        ||!(candidates[0].score>.45)||!isfinite(candidates[1].score)
        ||!(candidates[1].score-candidates[0].score>=.08)
        ||candidates[0].sx!=-9*dx||candidates[0].sy!=-9*dy)return;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score))return;
    for(i=0;i<CELLS;++i)if(before->protected_cells[i]||after->protected_cells[i]
        ||before->tiles[i]==NG2_TILE_GOLD||after->tiles[i]==NG2_TILE_GOLD
        ||before->tiles[i]==NG2_TILE_DOOR||after->tiles[i]==NG2_TILE_DOOR
        ||before->tiles[i]==NG2_TILE_ITEM||after->tiles[i]==NG2_TILE_ITEM)return;
    if(!unique_visible_terrain_translation(before,after,candidates[0].sx,candidates[0].sy))return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,75)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A known door may open without moving the camera while newly illuminated
 * merchandise changes the unblurred terrain texture. This zero-only proof
 * leaves every older stage and its 95% opening evidence unchanged.
 *
 * Raw winner/runner and the original detail competition reject ambiguity;
 * the dependency-safe blur contributes absolute zero quality only. An
 * unsupported (+INF) competitor is not affirmative displacement evidence. */
static void opening_blur_quality_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                        const View views[2],const Candidate candidates[73],NG2Motion *out) {
    unsigned char included[N];
    int dx=ddx[direction],dy=ddy[direction],support,bad,regions[2],i;
    double zero;
    if(out->kind!=NG2_MOTION_UNKNOWN||before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->goods>NG2_GOODS_PARTIAL||after->goods>NG2_GOODS_PARTIAL
        ||after->goods<before->goods||before->gold_state!=NG2_GOLD_CANDIDATE
        ||after->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(after,0,0)!=NG2_TILE_FLOOR
        ||tile(before,dx,dy)!=NG2_TILE_DOOR||tile(after,dx,dy)!=NG2_TILE_FLOOR
        ||protected_at(before,0,0)||protected_at(after,0,0)
        ||protected_at(before,dx,dy)||protected_at(after,dx,dy)
        ||!gate(before,dx,dy)||gate(before,dx,dy)!=gate(after,dx,dy)
        ||!unique_gate_translation(before,after,0,0)
        ||!isfinite(candidates[0].score)||!isfinite(candidates[1].score)
        ||!(candidates[1].score-candidates[0].score>=.08)
        ||candidates[0].sx||candidates[0].sy)return;
    for(i=0;i<73;++i)
        if(isnan(candidates[i].score)||candidates[i].score<0)return;
    opening_texture(&views[0],&views[1],0,0,&support,&bad,regions);
    if(!texture_strength(support,bad,75)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        opening_texture(&views[0],&views[1],candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite))return;
    }
    stationary_blur_mask(included);
    zero=stationary_blur_phase(&views[0],&views[1],0,0,included);
    if(!isfinite(zero)||zero>.45)return;
    out->kind=NG2_DOOR_OPENED;out->dx=out->dy=0;
}

/* A confirmed gold view can change illumination without camera movement.
 * Preserve exact old gold and all visible old terrain, then separate blurred
 * quality from signed-axis competition. A blurred one-pixel alias is never
 * counted as a winning margin. This additional proof is strictly zero-only. */
static int unique_gold_zero_translation(const NG2Scene *a,const NG2Scene *b) {
    int amount,d,matches=0,tx=0,ty=0;
    if(gold_count(a)!=2||gold_count(b)!=2)return 0;
    for(amount=0;amount<=2;++amount)for(d=1;d<=(amount?4:1);++d){
        int x=amount*ddx[d],y=amount*ddy[d];
        if(translated_gold(a,b,x,y,1)){++matches;tx=x;ty=y;}
    }
    return matches==1&&!tx&&!ty;
}
static void stationary_gold_axis_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                        const View views[2],const Candidate candidates[73],NG2Motion *out) {
    ClosedGateAxisCache *cache;int dx,dy,i,x,y,center,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4)return;
    dx=ddx[direction];dy=ddy[direction];
    if(before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->gold_state!=NG2_GOLD_CANDIDATE||after->gold_state!=NG2_GOLD_CANDIDATE
        ||before->goods!=NG2_GOODS_UNKNOWN||after->goods!=NG2_GOODS_UNKNOWN
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(after,0,0)!=NG2_TILE_FLOOR
        ||tile(before,dx,dy)!=NG2_TILE_FLOOR||tile(after,dx,dy)!=NG2_TILE_FLOOR)return;
    for(i=0;i<CELLS;++i)if(before->protected_cells[i]||after->protected_cells[i]
        ||before->tiles[i]==NG2_TILE_DOOR||after->tiles[i]==NG2_TILE_DOOR
        ||before->tiles[i]==NG2_TILE_ITEM||after->tiles[i]==NG2_TILE_ITEM)return;
    if(!unique_gold_zero_translation(before,after)
        ||!unique_visible_terrain_translation(before,after,0,0))return;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x)
        if(tile(before,x+center*dx,y+center*dy)!=tile(after,x+center*dx,y+center*dy))return;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score))return;
    if(candidates[0].sx||candidates[0].sy||!(candidates[0].score>.45)
        ||!(candidates[1].score-candidates[0].score>=.08))return;
    world_blur_texture(before,after,views,0,0,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,0,0,&support,&bad,regions);
    if(!texture_strength(support,bad,75)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);out->kind=NG2_BLOCKED;out->dx=out->dy=0;
}
/* A caller-owned, definitely-unsent stationary wait may need a zero-only
 * qualification when exactly one old STONE and independent 2D DIRT survive.
 * This private helper never changes the global Motion stages or any Scene. */
typedef struct {
    double blur_zero,blur_other[72];
    int world_support,world_bad,world_regions[2];
    int axis_support,axis_bad,axis_regions[2];
    int axis_other_support[72],axis_other_bad[72];
} ClearSingletonZeroEvidence;
static int clear_singleton_translation(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int i,stone=-1,stones=0,first=-1,dirt=0,noncollinear=0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_STONE){
        int x=px(i),y=py(i);
        if(hud_sample_hidden(x,y)||hud_sample_hidden(x+tx,y+ty)
            ||tile(b,x+tx,y+ty)!=NG2_TILE_STONE)return 0;
        stone=i;++stones;
    }
    if(stones!=1)return 0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_DIRT
        &&!hud_sample_hidden(px(i),py(i))&&!hud_sample_hidden(px(i)+tx,py(i)+ty)
        &&tile(b,px(i)+tx,py(i)+ty)==NG2_TILE_DIRT){
        ++dirt;
        if(first<0)first=i;
        else if((px(first)-px(stone))*(py(i)-py(stone))
            !=(py(first)-py(stone))*(px(i)-px(stone)))noncollinear=1;
    }
    return dirt>=9&&noncollinear;
}
static int clear_singleton_zero_scene(const NG2Scene *a,const NG2Scene *b,int direction) {
    int i,x,y,center,dx,dy,amount,d,matches=0,zx=0,zy=0;
    if(!valid_scene(a)||!valid_scene(b)||direction<1||direction>4
        ||a->gold_state!=NG2_GOLD_CLEAR||b->gold_state!=NG2_GOLD_CLEAR
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN)return 0;
    dx=ddx[direction];dy=ddy[direction];
    if(tile(a,0,0)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx,dy)!=NG2_TILE_FLOOR||tile(b,dx,dy)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_GOLD||b->tiles[i]==NG2_TILE_GOLD
        ||a->tiles[i]==NG2_TILE_DOOR||b->tiles[i]==NG2_TILE_DOOR
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM)return 0;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x)
        if(tile(a,x+center*dx,y+center*dy)!=tile(b,x+center*dx,y+center*dy))return 0;
    for(amount=0;amount<=2;++amount)for(d=1;d<=(amount?4:1);++d){
        int tx=amount*ddx[d],ty=amount*ddy[d];
        if(clear_singleton_translation(a,b,tx,ty)){++matches;zx=tx;zy=ty;}
    }
    return matches==1&&!zx&&!zy;
}
static int clear_singleton_zero_raw(const Candidate candidates[73]) {
    int i;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score))return 0;
    return !candidates[0].sx&&!candidates[0].sy&&candidates[0].score>.45
        &&candidates[1].score-candidates[0].score>=.08;
}
static int clear_singleton_zero_numeric(const ClearSingletonZeroEvidence *e) {
    int i;
    if(!isfinite(e->blur_zero)||e->blur_zero>.45)return 0;
    for(i=0;i<72;++i)if(!isfinite(e->blur_other[i])||!(e->blur_other[i]>e->blur_zero))return 0;
    if(!texture_strength(e->world_support,e->world_bad,95)
        ||e->world_regions[0]<100||e->world_regions[1]<100
        ||!texture_strength(e->axis_support,e->axis_bad,75)
        ||e->axis_regions[0]<100||e->axis_regions[1]<100)return 0;
    for(i=0;i<72;++i)if(!texture_lead(e->axis_support,e->axis_bad,
        e->axis_other_support[i],e->axis_other_bad[i]))return 0;
    return 1;
}
static int clear_singleton_zero_evidence(const NG2Scene *a,const NG2Scene *b,const View views[2],
                                          const Candidate candidates[73],ClearSingletonZeroEvidence *e) {
    ClosedGateAxisCache *cache;unsigned char included[N];int i;
    memset(e,0,sizeof(*e));stationary_blur_mask(included);
    e->blur_zero=stationary_blur_phase(views,views+1,0,0,included);
    for(i=1;i<73;++i)e->blur_other[i-1]=stationary_blur_phase(views,views+1,
        candidates[i].sx,candidates[i].sy,included);
    world_blur_texture(a,b,views,0,0,&e->world_support,&e->world_bad,e->world_regions);
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return 0;
    closed_gate_axis_features(a,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(b,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,0,0,&e->axis_support,&e->axis_bad,e->axis_regions);
    for(i=1;i<73;++i)closed_gate_axis_texture(cache,candidates[i].sx,candidates[i].sy,
        e->axis_other_support+i-1,e->axis_other_bad+i-1,NULL);
    free(cache);return 1;
}
int ng2_clear_singleton_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction) {
    View *views;Candidate candidates[73];ClearSingletonZeroEvidence evidence;
    int amount,d,n=1,result;
    if(!clear_singleton_zero_scene(a,b,direction))return 0;
    views=(View*)malloc(2*sizeof(*views));if(!views)return 0;
    view(a->signature,views);view(b->signature,views+1);
    candidates[0].sx=candidates[0].sy=0;candidates[0].score=intensity(views,views+1,0,0);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        candidates[n].sx=amount*ddx[d];candidates[n].sy=amount*ddy[d];
        candidates[n].score=intensity(views,views+1,candidates[n].sx,candidates[n].sy);++n;
    }
    qsort(candidates,73,sizeof(*candidates),ranked);
    result=clear_singleton_zero_raw(candidates)
        &&clear_singleton_zero_evidence(a,b,views,candidates,&evidence)
        &&clear_singleton_zero_numeric(&evidence);
    free(views);return result;
}
/* A definitely-unsent fixed-world wait can retain plural old terrain while
 * smooth illumination changes phase by one signature pixel (four display
 * pixels). Raw and supported signed axes must independently prefer zero.
 * This caller-owned qualification never writes a Motion or grants a step. */
static int clear_plural_zero_scene(const NG2Scene *a,const NG2Scene *b,int direction) {
    int i,x,y,center,dx,dy;
    if(!valid_scene(a)||!valid_scene(b)||direction<1||direction>4
        ||a->gold_state!=NG2_GOLD_CLEAR||b->gold_state!=NG2_GOLD_CLEAR
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN)return 0;
    dx=ddx[direction];dy=ddy[direction];
    if(tile(a,0,0)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx,dy)!=NG2_TILE_FLOOR||tile(b,dx,dy)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_GOLD||b->tiles[i]==NG2_TILE_GOLD
        ||a->tiles[i]==NG2_TILE_DOOR||b->tiles[i]==NG2_TILE_DOOR
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM)return 0;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x)
        if(tile(a,x+center*dx,y+center*dy)!=tile(b,x+center*dx,y+center*dy))return 0;
    return unique_visible_terrain_translation(a,b,0,0);
}
static int clear_plural_zero_numeric(const Candidate candidates[73],const ClearSingletonZeroEvidence *e) {
    int i,unit=-1;
    if(!isfinite(e->blur_zero)||e->blur_zero>.45)return 0;
    for(i=1;i<73;++i){
        double score=e->blur_other[i-1];
        if(!isfinite(score))return 0;
        if(score<=e->blur_zero){
            if(unit>=0||abs(candidates[i].sx)+abs(candidates[i].sy)!=1)return 0;
            unit=i-1;
        }
    }
    /* texture_lead accepts unsupported competitors; this one must instead
     * have positive support before its existing 15-point comparison. */
    if(unit<0||e->axis_other_support[unit]<300)return 0;
    if(!texture_strength(e->world_support,e->world_bad,95)
        ||e->world_regions[0]<100||e->world_regions[1]<100
        ||!texture_strength(e->axis_support,e->axis_bad,75)
        ||e->axis_regions[0]<100||e->axis_regions[1]<100)return 0;
    for(i=0;i<72;++i)if(!texture_lead(e->axis_support,e->axis_bad,
        e->axis_other_support[i],e->axis_other_bad[i]))return 0;
    return 1;
}
/* A single old GOLD is insufficient by itself. The complete old DIRT wall
 * footprint must independently select zero, with exact noncollinear DIRT
 * retained on all four sides of the actor. New-only terrain is never support. */
static int single_gold_dirt_translation(const NG2Scene *a,const NG2Scene *b,int tx,int ty) {
    int i,count=0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_DIRT){
        int x=px(i),y=py(i),latest=tile(b,x+tx,y+ty);
        if(hud_sample_hidden(x,y)||hud_sample_hidden(x+tx,y+ty)
            ||(latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_STONE))return 0;
        ++count;
    }
    return count>=9;
}
static int single_gold_dirt_zero_scene(const NG2Scene *a,const NG2Scene *b,int direction) {
    int i,x,y,center,dx,dy,first=-1,second=-1,dirt=0,noncollinear=0,sides=0;
    int amount,d,matches=0,zx=0,zy=0,gold_matches=0,gx=0,gy=0;
    if(!valid_scene(a)||!valid_scene(b)||direction<1||direction>4
        ||a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
        ||gold_count(a)!=1||gold_count(b)!=1)return 0;
    dx=ddx[direction];dy=ddy[direction];
    if(tile(a,0,0)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx,dy)!=NG2_TILE_FLOOR||tile(b,dx,dy)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i){
        int old=a->tiles[i],latest=b->tiles[i];x=px(i);y=py(i);
        if(a->protected_cells[i]||b->protected_cells[i]||old==NG2_TILE_STONE
            ||old==NG2_TILE_DOOR||latest==NG2_TILE_DOOR
            ||old==NG2_TILE_ITEM||latest==NG2_TILE_ITEM)return 0;
        if(old==NG2_TILE_GOLD&&(latest!=NG2_TILE_GOLD||hud_sample_hidden(x,y)))return 0;
        if(old!=NG2_TILE_DIRT||latest!=NG2_TILE_DIRT||hud_sample_hidden(x,y))continue;
        ++dirt;if(x<0)sides|=1;if(x>0)sides|=2;if(y<0)sides|=4;if(y>0)sides|=8;
        if(first<0)first=i;
        else if(second<0)second=i;
        else if((px(second)-px(first))*(y-py(first))
            !=(py(second)-py(first))*(x-px(first)))noncollinear=1;
    }
    if(dirt<9||!noncollinear||sides!=15)return 0;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x)
        if(tile(a,x+center*dx,y+center*dy)!=tile(b,x+center*dx,y+center*dy))return 0;
    for(amount=0;amount<=2;++amount)for(d=1;d<=(amount?4:1);++d){
        int tx=amount*ddx[d],ty=amount*ddy[d];
        if(single_gold_dirt_translation(a,b,tx,ty)){++matches;zx=tx;zy=ty;}
        if(translated_gold(a,b,tx,ty,1)){++gold_matches;gx=tx;gy=ty;}
    }
    return matches==1&&!zx&&!zy&&gold_matches==1&&!gx&&!gy;
}
int ng2_clear_plural_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction) {
    View *views;Candidate candidates[73];ClearSingletonZeroEvidence evidence;
    int amount,d,n=1,result;
    if(!clear_plural_zero_scene(a,b,direction))return 0;
    views=(View*)malloc(2*sizeof(*views));if(!views)return 0;
    view(a->signature,views);view(b->signature,views+1);
    candidates[0].sx=candidates[0].sy=0;candidates[0].score=intensity(views,views+1,0,0);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        candidates[n].sx=amount*ddx[d];candidates[n].sy=amount*ddy[d];
        candidates[n].score=intensity(views,views+1,candidates[n].sx,candidates[n].sy);++n;
    }
    qsort(candidates,73,sizeof(*candidates),ranked);
    result=clear_singleton_zero_raw(candidates)
        &&clear_singleton_zero_evidence(a,b,views,candidates,&evidence)
        &&clear_plural_zero_numeric(candidates,&evidence);
    free(views);return result;
}
/* One retained old STONE can coexist with the already bounded one-unit
 * illumination alias. Keep both independent qualifications intact: the
 * singleton's unique 2D material placement and the plural phase/texture
 * proof. Only an owned unsent wait consumes this zero-only helper. */
int ng2_clear_singleton_phase_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction) {
    View *views;Candidate candidates[73];ClearSingletonZeroEvidence evidence;
    int amount,d,n=1,result;
    if(!clear_singleton_zero_scene(a,b,direction))return 0;
    views=(View*)malloc(2*sizeof(*views));if(!views)return 0;
    view(a->signature,views);view(b->signature,views+1);
    candidates[0].sx=candidates[0].sy=0;candidates[0].score=intensity(views,views+1,0,0);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        candidates[n].sx=amount*ddx[d];candidates[n].sy=amount*ddy[d];
        candidates[n].score=intensity(views,views+1,candidates[n].sx,candidates[n].sy);++n;
    }
    qsort(candidates,73,sizeof(*candidates),ranked);
    result=clear_singleton_zero_raw(candidates)
        &&clear_singleton_zero_evidence(a,b,views,candidates,&evidence)
        &&clear_plural_zero_numeric(candidates,&evidence);
    free(views);return result;
}
/* A palette-classification difference away from the exact origin/next FLOOR
 * is not displacement. Keep complete old-world placement and independent
 * photometric zero proofs; this helper supplies no Motion or input credit. */
static int clear_plural_palette_zero_scene(const NG2Scene *a,const NG2Scene *b,int direction) {
    int i,x,y,center,dx,dy;
    if(!valid_scene(a)||!valid_scene(b)||direction<1||direction>4
        ||a->gold_state!=NG2_GOLD_CLEAR||b->gold_state!=NG2_GOLD_CLEAR
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN)return 0;
    dx=ddx[direction];dy=ddy[direction];
    if(tile(a,0,0)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx,dy)!=NG2_TILE_FLOOR||tile(b,dx,dy)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_GOLD||b->tiles[i]==NG2_TILE_GOLD
        ||a->tiles[i]==NG2_TILE_DOOR||b->tiles[i]==NG2_TILE_DOOR
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM)return 0;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x){
        int old=tile(a,x+center*dx,y+center*dy),now=tile(b,x+center*dx,y+center*dy);
        if(old!=now&&!((old==NG2_TILE_FLOOR&&now==NG2_TILE_DIRT)
            ||(old==NG2_TILE_DIRT&&now==NG2_TILE_FLOOR)))return 0;
    }
    return unique_visible_terrain_translation(a,b,0,0);
}
int ng2_clear_plural_palette_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction) {
    View *views;Candidate candidates[73];ClearSingletonZeroEvidence evidence;
    int amount,d,n=1,result;
    if(!clear_plural_palette_zero_scene(a,b,direction))return 0;
    views=(View*)malloc(2*sizeof(*views));if(!views)return 0;
    view(a->signature,views);view(b->signature,views+1);
    candidates[0].sx=candidates[0].sy=0;candidates[0].score=intensity(views,views+1,0,0);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        candidates[n].sx=amount*ddx[d];candidates[n].sy=amount*ddy[d];
        candidates[n].score=intensity(views,views+1,candidates[n].sx,candidates[n].sy);++n;
    }
    qsort(candidates,73,sizeof(*candidates),ranked);
    result=clear_singleton_zero_raw(candidates)
        &&clear_singleton_zero_evidence(a,b,views,candidates,&evidence)
        &&(clear_singleton_zero_numeric(&evidence)||clear_plural_zero_numeric(candidates,&evidence));
    free(views);return result;
}
/* Private zero-only evidence for an owned, definitely-unsent passage wait.
 * A positive clipped hint is retained verbatim, never relabeled as CLEAR.
 * Real GOLD, goods, protected cells and non-floor endpoints stay excluded. */
static int unlocalized_passage_zero_scene(const NG2Scene *a,const NG2Scene *b,int direction) {
    int i,x,y,center,dx,dy;
    if(!valid_scene(a)||!valid_scene(b)||direction<1||direction>4
        ||!unlocalized_passage_view(a)||!unlocalized_passage_view(b)
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN)return 0;
    dx=ddx[direction];dy=ddy[direction];
    if(tile(a,0,0)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx,dy)!=NG2_TILE_FLOOR||tile(b,dx,dy)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_GOLD||b->tiles[i]==NG2_TILE_GOLD
        ||a->tiles[i]==NG2_TILE_DOOR||b->tiles[i]==NG2_TILE_DOOR
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM)return 0;
    for(center=0;center<2;++center)for(y=-1;y<=1;++y)for(x=-1;x<=1;++x){
        int old=tile(a,x+center*dx,y+center*dy),now=tile(b,x+center*dx,y+center*dy);
        if(old!=now&&!((old==NG2_TILE_FLOOR&&now==NG2_TILE_DIRT)
            ||(old==NG2_TILE_DIRT&&now==NG2_TILE_FLOOR)))return 0;
    }
    return unique_visible_terrain_translation(a,b,0,0);
}
int ng2_unlocalized_passage_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction) {
    View *views;Candidate candidates[73];ClearSingletonZeroEvidence evidence;
    int amount,d,n=1,result;
    if(!unlocalized_passage_zero_scene(a,b,direction))return 0;
    views=(View*)malloc(2*sizeof(*views));if(!views)return 0;
    view(a->signature,views);view(b->signature,views+1);
    candidates[0].sx=candidates[0].sy=0;candidates[0].score=intensity(views,views+1,0,0);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        candidates[n].sx=amount*ddx[d];candidates[n].sy=amount*ddy[d];
        candidates[n].score=intensity(views,views+1,candidates[n].sx,candidates[n].sy);++n;
    }
    qsort(candidates,73,sizeof(*candidates),ranked);
    result=clear_singleton_zero_raw(candidates)
        &&clear_singleton_zero_evidence(a,b,views,candidates,&evidence)
        &&(clear_singleton_zero_numeric(&evidence)||clear_plural_zero_numeric(candidates,&evidence));
    free(views);return result;
}
/* A unit may reveal a side gate while only one old STONE remains observable.
 * Gold/stone/dirt identify the unique old-world placement; new cells never
 * supply anchors. This recognizes a past step, not another input or entry. */
static int revealed_singleton_near(int x,int y,int cx,int cy) {
    return abs(x-cx)<=1&&abs(y-cy)<=1;
}
static int revealed_singleton_match(const NG2Scene *a,const NG2Scene *b,int tx,int ty,int direction) {
    int i,j,gx=0,gy=0,door=-1,cx,cy,ax,ay,other_x,other_y,kind;
    int stones=0,dirt=0,noncollinear=0,dx=ddx[direction],dy=ddy[direction];
    if(gold_count(a)!=1||gold_count(b)!=2)return 0;
    for(i=0;i<CELLS;++i){
        if(a->tiles[i]==NG2_TILE_GOLD){gx=px(i);gy=py(i);}
        if(b->tiles[i]==NG2_TILE_DOOR&&gate(b,px(i),py(i))){if(door>=0)return 0;door=i;}
    }
    if(door<0)return 0;
    cx=px(door);cy=py(door);ax=gx+tx;ay=gy+ty;
    if(abs(cx)+abs(cy)!=2||cx*dx+cy*dy||gate(b,cx,cy)!=(dx?NG2_DOWN:NG2_RIGHT)
       ||tile(b,ax,ay)!=NG2_TILE_GOLD||hud_sample_hidden(gx,gy)||hud_sample_hidden(ax,ay))return 0;
    if(dx){if(ay!=cy||abs(ax-cx)!=1)return 0;}
    else if(ax!=cx||abs(ay-cy)!=1)return 0;
    other_x=2*cx-ax;other_y=2*cy-ay;
    kind=tile(a,cx-tx,cy-ty);
    if((kind!=NG2_TILE_UNKNOWN&&kind!=NG2_TILE_DIRT)
       ||tile(a,other_x-tx,other_y-ty)!=NG2_TILE_UNKNOWN
       ||hud_sample_hidden(cx,cy)||hud_sample_hidden(cx-tx,cy-ty)
       ||hud_sample_hidden(other_x,other_y)||hud_sample_hidden(other_x-tx,other_y-ty))return 0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_STONE){
        int x=px(i),y=py(i),qx=x+tx,qy=y+ty,latest=tile(b,qx,qy);
        if(latest==NG2_TILE_STONE){
            if(!hud_sample_hidden(x,y)&&!hud_sample_hidden(qx,qy))++stones;
        }else if((latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_UNKNOWN)
            ||revealed_singleton_near(x,y,0,0)||revealed_singleton_near(x,y,dx,dy)
            ||revealed_singleton_near(qx,qy,0,0))return 0;
    }
    if(stones<1)return 0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_DIRT
        &&!hud_sample_hidden(px(i),py(i))&&!hud_sample_hidden(px(i)+tx,py(i)+ty)
        &&tile(b,px(i)+tx,py(i)+ty)==NG2_TILE_DIRT){
        ++dirt;
        for(j=0;j<CELLS&&!noncollinear;++j)if(a->tiles[j]==NG2_TILE_STONE
            &&!hud_sample_hidden(px(j),py(j))&&!hud_sample_hidden(px(j)+tx,py(j)+ty)
            &&tile(b,px(j)+tx,py(j)+ty)==NG2_TILE_STONE
            &&(px(j)-gx)*(py(i)-gy)!=(py(j)-gy)*(px(i)-gx))noncollinear=1;
    }
    return dirt>=9&&noncollinear;
}
static int unique_revealed_singleton_translation(const NG2Scene *a,const NG2Scene *b,
                                                int direction,int sx,int sy) {
    int amount,d,count=0,tx=0,ty=0;
    for(amount=0;amount<=2;++amount)for(d=1;d<=(amount?4:1);++d){
        int x=amount*ddx[d],y=amount*ddy[d];
        if(revealed_singleton_match(a,b,x,y,direction)){++count;tx=x;ty=y;}
    }
    return count==1&&sx==9*tx&&sy==9*ty;
}
/* A finite runner supplies the margin; unavailable +INF phases never do.
 * B uses a separate, stronger all-finite domain. No old rank rule changes. */
static int revealed_singleton_raw_domain(const Candidate c[73],int direction) {
    int i,domain;
    if(direction<1||direction>4||!isfinite(c[0].score)||!isfinite(c[1].score)
       ||c[0].score<0.0||!(c[1].score-c[0].score>=.08)
       ||c[0].sx!=-9*ddx[direction]||c[0].sy!=-9*ddy[direction])return 0;
    domain=c[0].score<=.45?1:2;
    for(i=0;i<73;++i)if(isnan(c[i].score)||c[i].score==-INFINITY
        ||(domain==2&&!isfinite(c[i].score)))return 0;
    return domain;
}
static void revealed_singleton_motion(const NG2Scene *a,const NG2Scene *b,int direction,
                                       const View views[2],const Candidate raw[73],NG2Motion *out) {
    int i,domain,dx,dy,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4||!valid_scene(a)||!valid_scene(b))return;
    dx=ddx[direction];dy=ddy[direction];
    if(a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
       ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
       ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(a,dx,dy)!=NG2_TILE_FLOOR
       ||tile(b,0,0)!=NG2_TILE_FLOOR)return;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM)return;
    domain=revealed_singleton_raw_domain(raw,direction);
    if(!domain||!unique_revealed_singleton_translation(a,b,direction,raw[0].sx,raw[0].sy))return;
    if(domain==1){
        Candidate phase[73];StaticGradientCache *cache;int n=1,amount,d;
        phase[0].sx=phase[0].sy=0;
        phase[0].score=sparse_gate_intensity(a,b,&views[0],&views[1],0,0,NULL,NULL);
        for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
            phase[n].sx=amount*ddx[d];phase[n].sy=amount*ddy[d];
            phase[n].score=sparse_gate_intensity(a,b,&views[0],&views[1],phase[n].sx,phase[n].sy,NULL,NULL);++n;
        }
        qsort(phase,73,sizeof(*phase),ranked);
        sparse_gate_intensity(a,b,&views[0],&views[1],phase[0].sx,phase[0].sy,&support,regions);
        if(revealed_singleton_raw_domain(phase,direction)!=1
           ||!sparse_gate_phase_valid(phase,direction,support,regions))return;
        cache=(StaticGradientCache*)calloc(1,sizeof(*cache));if(!cache)return;
        static_gradient_features(a,cache->before,cache->indices,&cache->count);
        static_gradient_features(b,cache->after,NULL,NULL);
        static_gradient_texture(cache,raw[0].sx,raw[0].sy,&support,&bad,regions);
        if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100){free(cache);return;}
        for(i=1;i<73;++i){
            int count,opposite;
            static_gradient_texture(cache,phase[i].sx,phase[i].sy,&count,&opposite,NULL);
            if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
        }
        free(cache);
    }else{
        ClosedGateAxisCache *cache;
        world_blur_texture(a,b,views,raw[0].sx,raw[0].sy,&support,&bad,regions);
        if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
        for(i=1;i<73;++i){
            int count,opposite;
            world_blur_texture(a,b,views,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
            if(!texture_lead(support,bad,count,opposite))return;
        }
        cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
        closed_gate_axis_features(a,cache->before,cache->indices,&cache->count);
        closed_gate_axis_features(b,cache->after,NULL,NULL);
        closed_gate_axis_texture(cache,raw[0].sx,raw[0].sy,&support,&bad,regions);
        if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100){free(cache);return;}
        for(i=1;i<73;++i){
            int count,opposite;
            closed_gate_axis_texture(cache,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
            if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
        }
        free(cache);
    }
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A side reveal can have too little ordinary-mask texture even though its
 * finite raw phase and complete old world agree on one unit. This separate
 * plane uses the fixed wider world domain, with every median dependency off
 * UI and the two camera bands disjoint. The old masks and proofs stay intact. */
static int revealed_world_pixel(int x,int y) {
    int ox,oy;
    for(oy=-1;oy<=1;++oy)for(ox=-1;ox<=1;++ox)
        if(!world_mask(x+ox,y+oy))return 0;
    return 1;
}
static void revealed_world_mask(unsigned char included[N]) {
    int x,y;memset(included,0,N);
    for(y=20;y<85;++y)for(x=40;x<179;++x)
        included[y*W+x]=(unsigned char)revealed_world_pixel(x,y);
}
static double revealed_world_intensity(const View v[2],const unsigned char included[N],int sx,int sy) {
    uint32_t count=0,sa=0,sb=0,qa=0,qb=0,total=0;
    int x,y;double contrast,ma,mb,gain;unsigned char lut[256];
    for(y=20;y<85;++y)for(x=40;x<179;++x){
        unsigned int a,b;
        if(!included[y*W+x]||!included[(y+sy)*W+x+sx])continue;
        a=v[0].normalized[y*W+x];b=v[1].normalized[(y+sy)*W+x+sx];
        if(a<=6||b<=6)continue;
        ++count;sa+=a;sb+=b;qa+=a*a;qb+=b*b;
    }
    if(count<300)return INFINITY;
    contrast=(sqrt(((double)qa-(double)sa*sa/count)/count)
        +sqrt(((double)qb-(double)sb*sb/count)/count))/2;
    ma=(double)sa/count;mb=(double)sb/count;
    if(!isfinite(contrast)||contrast<2.5||ma<6||mb<6)return INFINITY;
    gain=ma/mb;if(gain<.65)gain=.65;else if(gain>1.55)gain=1.55;
    for(x=0;x<256;++x){volatile double product=(double)x*gain;lut[x]=even_round(product);}
    for(y=20;y<85;++y)for(x=40;x<179;++x){
        int a,b;
        if(!included[y*W+x]||!included[(y+sy)*W+x+sx])continue;
        a=v[0].normalized[y*W+x];b=v[1].normalized[(y+sy)*W+x+sx];
        if(a>6&&b>6)total+=(uint32_t)abs(a-(int)lut[b]);
    }
    return (double)total/count/contrast;
}
static int revealed_world_rank(const Candidate c[73],int direction) {
    int i;
    if(direction<1||direction>4||!isfinite(c[0].score)||c[0].score<0||c[0].score>.45
        ||c[0].sx!=-9*ddx[direction]||c[0].sy!=-9*ddy[direction])return 0;
    /* Every alternative must have its own observed 300-pixel score. Neither
     * missing raw support nor a +INF world alternative supplies a margin. */
    for(i=1;i<73;++i)
        if(!isfinite(c[i].score)||c[i].score<0||!(c[i].score-c[0].score>=.08))return 0;
    return 1;
}
static void revealed_dependency_texture(const View v[2],const unsigned char included[N],int sx,int sy,
                                         int *support,int *bad,int regions[2]) {
    int x,y;*support=*bad=0;
    if(regions)regions[0]=regions[1]=0;
    for(y=20;y<85;++y)for(x=40;x<179;++x){
        int old=y*W+x,other=(y+sy)*W+x+sx;
        if(y==51||y==52||y+sy==51||y+sy==52
            ||!included[old]||!included[other]
            ||!v[0].texture[old]||!v[1].texture[other])continue;
        ++*support;*bad+=v[0].positive[old]!=v[1].positive[other];
        if(regions)++regions[y<52?0:1];
    }
}
static void revealed_dependency_unit_motion(const NG2Scene *a,const NG2Scene *b,int direction,
                                             const View v[2],const Candidate raw[73],NG2Motion *out) {
    Candidate world[73];
    unsigned char included[N];
    int i,dx,dy,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4||!valid_scene(a)||!valid_scene(b))return;
    dx=ddx[direction];dy=ddy[direction];
    if(a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(a,dx,dy)!=NG2_TILE_FLOOR
        ||tile(b,0,0)!=NG2_TILE_FLOOR||revealed_singleton_raw_domain(raw,direction)!=1)return;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM||a->tiles[i]==NG2_TILE_DOOR)return;
    /* The reveal establishes the side gate; independently, every old STONE
     * (at least two) and noncollinear old DIRT must identify the same unit.
     * New-only terrain never supplies a displacement anchor. */
    if(!unique_revealed_singleton_translation(a,b,direction,raw[0].sx,raw[0].sy)
        ||!unique_visible_terrain_translation(a,b,raw[0].sx,raw[0].sy))return;
    revealed_world_mask(included);
    for(i=0;i<73;++i){
        world[i]=raw[i];world[i].score=revealed_world_intensity(v,included,raw[i].sx,raw[i].sy);
    }
    if(!revealed_world_rank(world,direction))return;
    revealed_dependency_texture(v,included,raw[0].sx,raw[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        revealed_dependency_texture(v,included,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
        /* Unsupported texture is neutral; the fully observed world phase
         * above, not a missing texture comparison, excludes that placement. */
        if(count>=300&&!texture_lead(support,bad,count,opposite))return;
    }
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A side reveal may have finite raw domain2 competition while the narrower
 * known blur has too few votes. Complete wider signed competition and a
 * separate known axis must both prove the same past unit. Missing wider
 * alternatives never count as a margin; no earlier proof is weakened. */
static void revealed_domain2_dependency_motion(const NG2Scene *a,const NG2Scene *b,int direction,
                                                const View views[2],const Candidate raw[73],NG2Motion *out) {
    unsigned char included[N];
    ClosedGateAxisCache *cache;
    int i,dx,dy,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4||!valid_scene(a)||!valid_scene(b))return;
    dx=ddx[direction];dy=ddy[direction];
    if(a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(a,dx,dy)!=NG2_TILE_FLOOR
        ||tile(b,0,0)!=NG2_TILE_FLOOR||revealed_singleton_raw_domain(raw,direction)!=2)return;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM||a->tiles[i]==NG2_TILE_DOOR)return;
    if(!unique_revealed_singleton_translation(a,b,direction,raw[0].sx,raw[0].sy)
        ||!unique_visible_terrain_translation(a,b,raw[0].sx,raw[0].sy))return;
    revealed_world_mask(included);
    revealed_dependency_texture(views,included,raw[0].sx,raw[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        revealed_dependency_texture(views,included,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
        if(count<300||!texture_lead(support,bad,count,opposite))return;
    }
    cache=(ClosedGateAxisCache *)calloc(1,sizeof(*cache));
    if(!cache)return;
    closed_gate_axis_features(a,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(b,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,raw[0].sx,raw[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
        /* Missing axis competitors are neutral. Every one already lost to
         * positive wider observations, independently of this axis plane. */
        if(count>=300&&!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A side reveal may lose remote blocking samples without losing its old
 * placement witnesses. Keep the complete nine-candidate singleton proof;
 * two surviving stones and old noncollinear dirt remain positive anchors.
 * Only far STONE->DIRT/UNKNOWN is unavailable, never a traversable conflict. */
static int singleton_remote_world122(const NG2Scene *a,const NG2Scene *b,int direction){
    int i,j,gx=0,gy=0,stones=0,lost=0,noncollinear=0,dx=ddx[direction],dy=ddy[direction];
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_GOLD){gx=px(i);gy=py(i);}
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_STONE){
        int x=px(i),y=py(i),qx=x-dx,qy=y-dy,latest=tile(b,qx,qy);
        if(latest!=NG2_TILE_STONE){
            if((latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_UNKNOWN)
                ||revealed_singleton_near(x,y,0,0)||revealed_singleton_near(x,y,dx,dy)
                ||revealed_singleton_near(qx,qy,0,0))return 0;
            ++lost;continue;
        }
        if(hud_sample_hidden(x,y)||hud_sample_hidden(qx,qy))continue;
        ++stones;
        for(j=i+1;j<CELLS;++j)if(a->tiles[j]==NG2_TILE_STONE
            &&!hud_sample_hidden(px(j),py(j))&&!hud_sample_hidden(px(j)-dx,py(j)-dy)
            &&tile(b,px(j)-dx,py(j)-dy)==NG2_TILE_STONE
            &&(x-gx)*(py(j)-gy)!=(y-gy)*(px(j)-gx))noncollinear=1;
    }
    return lost&&stones>=2&&noncollinear
        &&unique_revealed_singleton_translation(a,b,direction,-9*dx,-9*dy);
}
/* All wider alternatives need affirmative support and their original lead.
 * The separate known-axis plane supplies absolute 95% quality in two bands;
 * unavailable axis alternatives are neutral, not positive margins. */
static void singleton_dependency_motion122(const NG2Scene *a,const NG2Scene *b,int direction,
                                            const View views[2],const Candidate raw[73],NG2Motion *out){
    unsigned char included[N];ClosedGateAxisCache *cache;
    int i,dx,dy,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4||!valid_scene(a)||!valid_scene(b))return;
    dx=ddx[direction];dy=ddy[direction];
    if(a->state!=NG2_FLOOR||b->state!=NG2_FLOOR
        ||a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(a,dx,dy)!=NG2_TILE_FLOOR
        ||tile(b,0,0)!=NG2_TILE_FLOOR||revealed_singleton_raw_domain(raw,direction)!=2)return;
    for(i=0;i<CELLS;++i)if(a->protected_cells[i]||b->protected_cells[i]
        ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM||a->tiles[i]==NG2_TILE_DOOR)return;
    if(!singleton_remote_world122(a,b,direction))return;
    revealed_world_mask(included);
    revealed_dependency_texture(views,included,raw[0].sx,raw[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        revealed_dependency_texture(views,included,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
        if(count<300||!texture_lead(support,bad,count,opposite))return;
    }
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(a,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(b,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,raw[0].sx,raw[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,raw[i].sx,raw[i].sy,&count,&opposite,NULL);
        if(count>=300&&!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* A preserved old singleton may be approached through a sparse corridor.
 * Complete old terrain anchors and two dependency-closed image planes must
 * agree with the finite raw winner; unsupported candidates supply no margin.
 * This is a unit-only proof after every original stage remains UNKNOWN. */
static void preserved_singleton_sparse_motion(const NG2Scene *a,const NG2Scene *b,int direction,
                                               const View views[2],const Candidate raw[73],NG2Motion *out) {
    Candidate phase[73];ClosedGateAxisCache *cache;
    int dx,dy,i,n=1,amount,d,support,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4||!valid_scene(a)||!valid_scene(b))return;
    dx=ddx[direction];dy=ddy[direction];
    if(a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
       ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
       ||gold_count(a)!=1||gold_count(b)!=1||tile(a,0,0)!=NG2_TILE_FLOOR
       ||tile(a,dx,dy)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
       ||revealed_singleton_raw_domain(raw,direction)!=1)return;
    for(i=0;i<CELLS;++i){
        int old=a->tiles[i],latest=b->tiles[i];
        if(a->protected_cells[i]||b->protected_cells[i]||old==NG2_TILE_ITEM||latest==NG2_TILE_ITEM
           ||old==NG2_TILE_DOOR||latest==NG2_TILE_DOOR)return;
        if(old==NG2_TILE_GOLD&&(tile(b,px(i)-dx,py(i)-dy)!=NG2_TILE_GOLD
           ||hud_sample_hidden(px(i),py(i))||hud_sample_hidden(px(i)-dx,py(i)-dy)))return;
    }
    /* This old-terrain predicate requires every old STONE, at least two,
     * noncollinear old DIRT >=9 and a unique zero/axis +/-1,+/-2 projection.
     * Every source and projected witness has its full sampling ROI off HUD. */
    if(!unique_visible_terrain_translation(a,b,raw[0].sx,raw[0].sy))return;
    phase[0].sx=phase[0].sy=0;
    phase[0].score=sparse_gate_intensity(a,b,&views[0],&views[1],0,0,NULL,NULL);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        phase[n].sx=amount*ddx[d];phase[n].sy=amount*ddy[d];
        phase[n].score=sparse_gate_intensity(a,b,&views[0],&views[1],phase[n].sx,phase[n].sy,NULL,NULL);++n;
    }
    qsort(phase,73,sizeof(*phase),ranked);
    sparse_gate_intensity(a,b,&views[0],&views[1],phase[0].sx,phase[0].sy,&support,regions);
    if(revealed_singleton_raw_domain(phase,direction)!=1
       ||!sparse_gate_phase_valid(phase,direction,support,regions))return;
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(a,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(b,cache->after,NULL,NULL);
    if(closed_gate_axis_strong(cache,raw)){
        out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
    }
    free(cache);
}

/* The global raw runner may lack 300 samples in one narrower phase band.
 * Full finite raw competition still excludes that displacement; each band
 * supplies a finite winner, zero and finite margins of its own. Unavailable
 * phase scores never supply a positive margin, and signed unit alternatives
 * must each have affirmative support in at least one of the two bands. */
static void first_gold_supported_phase_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                             const View views[2],const Candidate candidates[73],NG2Motion *out) {
    int dx,dy,i,band,d,golds=0,gx=0,gy=0,units=0,missing_runner=0,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4)return;
    dx=ddx[direction];dy=ddy[direction];
    if(before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->goods!=NG2_GOODS_UNKNOWN||after->goods!=NG2_GOODS_UNKNOWN
        ||before->gold_state!=NG2_GOLD_CLEAR||after->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(before,dx,dy)!=NG2_TILE_FLOOR
        ||tile(after,0,0)!=NG2_TILE_FLOOR||!isfinite(candidates[0].score)
        ||candidates[0].score<=.45||!isfinite(candidates[1].score)
        ||!(candidates[1].score-candidates[0].score>=.08)
        ||candidates[0].sx!=-9*dx||candidates[0].sy!=-9*dy)return;
    for(i=0;i<CELLS;++i){
        if(before->protected_cells[i]||after->protected_cells[i]
            ||before->tiles[i]==NG2_TILE_GOLD||before->tiles[i]==NG2_TILE_ITEM
            ||after->tiles[i]==NG2_TILE_ITEM)return;
        if(after->tiles[i]==NG2_TILE_GOLD){++golds;gx=px(i);gy=py(i);}
    }
    if(golds!=1||index_of(gx+dx,gy+dy)<0||tile(before,gx+dx,gy+dy)!=NG2_TILE_UNKNOWN
        ||!unique_terrain_translation(before,after,candidates[0].sx,candidates[0].sy))return;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score)||candidates[i].score<0)return;
    for(band=0;band<2;++band){
        double best=phase_band_intensity(&views[0],&views[1],candidates[0].sx,candidates[0].sy,band);
        int zero=0;
        if(!isfinite(best)||best<0)return;
        for(i=0;i<73;++i){
            double score=i?phase_band_intensity(&views[0],&views[1],candidates[i].sx,candidates[i].sy,band):best;
            if(!isfinite(score)){
                if(score!=INFINITY)return;
                if(i==1)missing_runner=1;
                continue;
            }
            if(score<0||(i&&!(score-best>=.08)))return;
            if(!candidates[i].sx&&!candidates[i].sy)zero=1;
            for(d=1;d<=4;++d)
                if(candidates[i].sx==9*ddx[d]&&candidates[i].sy==9*ddy[d])units|=1<<(d-1);
        }
        if(!zero)return;
    }
    if(!missing_runner||units!=15)return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        world_blur_texture(before,after,views,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite))return;
    }
    out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}

/* TEST140: a clear passage may expose only one STONE anchor while the old
 * start-room text fades and the room light follows the player. The finite
 * raw winner then stays above .45 although every independent image plane
 * selects the same unit. Old visible DIRT/STONE/FLOOR labels replace the
 * missing second STONE only when the unit agrees on at least 95% of the
 * mutually visible known cells and every other 0/1/2-cell translation
 * disagrees on more than 25%. No previous stage or threshold changes. */
static void material_translation140(const NG2Scene *a,const NG2Scene *b,int tx,int ty,
                                    int *known,int *disagree,int *dirt,int *noncollinear){
    int i,first=-1,second=-1;
    *known=*disagree=*dirt=*noncollinear=0;
    for(i=0;i<CELLS;++i){
        int old=a->tiles[i],x=px(i),y=py(i),latest;
        if(old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)continue;
        if(index_of(x+tx,y+ty)<0||hud_sample_hidden(x,y)||hud_sample_hidden(x+tx,y+ty))continue;
        latest=tile(b,x+tx,y+ty);
        if(latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT)continue;
        ++*known;
        if(latest!=old){++*disagree;continue;}
        if(old!=NG2_TILE_DIRT)continue;
        ++*dirt;
        if(first<0)first=i;
        else if(second<0)second=i;
        else if((px(second)-px(first))*(y-py(first))!=(py(second)-py(first))*(x-px(first)))*noncollinear=1;
    }
}
static int unique_material_translation140(const NG2Scene *a,const NG2Scene *b,int sx,int sy){
    int amount,d,i,stones=0,known,disagree,dirt,noncollinear;
    if(sx%9||sy%9||abs(sx)+abs(sy)!=9)return 0;
    for(i=0;i<CELLS;++i)if(a->tiles[i]==NG2_TILE_STONE&&!hud_sample_hidden(px(i),py(i)))++stones;
    if(stones>=2)return 0;
    material_translation140(a,b,sx/9,sy/9,&known,&disagree,&dirt,&noncollinear);
    if(known<24||20*disagree>known||dirt<9||!noncollinear)return 0;
    for(amount=0;amount<=2;++amount)for(d=1;d<=(amount?4:1);++d){
        int x=amount*ddx[d],y=amount*ddy[d];
        if(9*x==sx&&9*y==sy)continue;
        material_translation140(a,b,x,y,&known,&disagree,&dirt,&noncollinear);
        /* A competitor is excluded only by the same minimum overlap. */
        if(known<24||!(4*disagree>known))return 0;
    }
    return 1;
}
static void clear_material_unit_motion140(const NG2Scene *before,const NG2Scene *after,int direction,
                                          const View views[2],const Candidate candidates[73],NG2Motion *out){
    ClosedGateAxisCache *cache;
    int dx,dy,i,band,support,bad,regions[2];
    if(out->kind!=NG2_MOTION_UNKNOWN||direction<1||direction>4)return;
    dx=ddx[direction];dy=ddy[direction];
    if(before->state!=NG2_FLOOR||after->state!=NG2_FLOOR
        ||before->gold_state!=NG2_GOLD_CLEAR||after->gold_state!=NG2_GOLD_CLEAR
        ||before->goods!=NG2_GOODS_UNKNOWN||after->goods!=NG2_GOODS_UNKNOWN
        ||tile(before,0,0)!=NG2_TILE_FLOOR||tile(before,dx,dy)!=NG2_TILE_FLOOR
        ||tile(after,0,0)!=NG2_TILE_FLOOR||!isfinite(candidates[0].score)
        ||!(candidates[0].score>.45)||!isfinite(candidates[1].score)
        ||!(candidates[1].score-candidates[0].score>=.08)
        ||candidates[0].sx!=-9*dx||candidates[0].sy!=-9*dy)return;
    for(i=0;i<73;++i)if(!isfinite(candidates[i].score))return;
    for(i=0;i<CELLS;++i)if(before->protected_cells[i]||after->protected_cells[i]
        ||before->tiles[i]==NG2_TILE_GOLD||after->tiles[i]==NG2_TILE_GOLD
        ||before->tiles[i]==NG2_TILE_DOOR||after->tiles[i]==NG2_TILE_DOOR
        ||before->tiles[i]==NG2_TILE_ITEM||after->tiles[i]==NG2_TILE_ITEM)return;
    if(!unique_material_translation140(before,after,candidates[0].sx,candidates[0].sy))return;
    for(band=0;band<2;++band){
        double first=phase_band_intensity(&views[0],&views[1],candidates[0].sx,candidates[0].sy,band);
        double second=phase_band_intensity(&views[0],&views[1],candidates[1].sx,candidates[1].sy,band);
        if(!isfinite(first)||!isfinite(second)||!(second-first>=.08))return;
    }
    if(!independent_phase(views,candidates))return;
    world_blur_texture(before,after,views,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,95)||regions[0]<100||regions[1]<100)return;
    for(i=1;i<73;++i){
        int count,opposite;
        world_blur_texture(before,after,views,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite))return;
    }
    cache=(ClosedGateAxisCache*)calloc(1,sizeof(*cache));if(!cache)return;
    closed_gate_axis_features(before,cache->before,cache->indices,&cache->count);
    closed_gate_axis_features(after,cache->after,NULL,NULL);
    closed_gate_axis_texture(cache,candidates[0].sx,candidates[0].sy,&support,&bad,regions);
    if(!texture_strength(support,bad,75)||regions[0]<100||regions[1]<100){free(cache);return;}
    for(i=1;i<73;++i){
        int count,opposite;
        closed_gate_axis_texture(cache,candidates[i].sx,candidates[i].sy,&count,&opposite,NULL);
        if(!texture_lead(support,bad,count,opposite)){free(cache);return;}
    }
    free(cache);out->kind=NG2_MOVED;out->dx=dx;out->dy=dy;
}
/* TEST142 general rule: a camera move shifts every part of the picture by
 * the same amount, while a light change, a dark area or a newly revealed
 * object changes only some parts.  Each tile-sized block of the play area is
 * compared with its own mean and contrast (normalized cross-correlation of
 * the detail image), so it does not depend on one gain for the whole screen
 * or on a minimum number of textured pixels.  A block votes for a shift when
 * the correlation is at least 0.6 (25*cov^2 >= 9*var_a*var_b, all integers).
 * A shift is accepted only when at least four blocks agree, it has at least
 * twice the votes of any other shift, and at least half of the blocks that
 * could be compared at that shift agree (for the zero shift, TEST150, and
 * for a move on a settled view, TEST164: half of those that matched at some
 * shift; below).  The zero shift proves the camera
 * stayed; the one-tile shift opposite to the input proves the move.  Any
 * other shift stays UNKNOWN.  The scene must also allow what the pixels
 * say: the player stands on an unprotected floor in both frames, and a move
 * enters an unprotected floor (a player never walks into a wall, a door or
 * an item; TEST165: a wall reading of that one cell gives way to the camera
 * and the tile map, entered_wall_reading).  Tile kinds themselves are not compared: lighting changes them
 * between frames far more often than the camera is wrong. */
/* The 9x9 consensus blocks: x0 40..175 and y0 20..74 in steps of 9. The
 * count follows from the ranges that block_votes walks (16 x 7 = 112). */
#define CONSENSUS_X0 40
#define CONSENSUS_X1 179
#define CONSENSUS_Y0 20
#define CONSENSUS_Y1 79
#define CONSENSUS_BLOCKS (((CONSENSUS_X1-CONSENSUS_X0+8)/9)*((CONSENSUS_Y1-CONSENSUS_Y0+8)/9))
static int block_votes(const View *a,const View *b,int sx,int sy,int *valid,
                       unsigned char *valid_at,unsigned char *matched) {
    int x0,y0,votes=0,k=-1;
    *valid=0;
    for (y0=CONSENSUS_Y0;y0<CONSENSUS_Y1;y0+=9) for (x0=CONSENSUS_X0;x0<CONSENSUS_X1;x0+=9) {
        int64_t c=0,sa=0,sb=0,qa=0,qb=0,ab=0,va,vb,cov;
        int x,y;
        ++k;
        for (y=y0;y<y0+9 && y<CONSENSUS_Y1;++y) for (x=x0;x<x0+9 && x<CONSENSUS_X1;++x) {
            int64_t av,bv;
            if (!mask(x,y,0) || !mask(x+sx,y+sy,0)) continue;
            av=a->normalized[y*W+x];bv=b->normalized[(y+sy)*W+x+sx];
            if (av<=6 || bv<=6) continue;
            ++c;sa+=av;sb+=bv;qa+=av*av;qb+=bv*bv;ab+=av*bv;
        }
        if (c<40) continue;
        va=c*qa-sa*sa;vb=c*qb-sb*sb;
        if (va<9*c*c || vb<9*c*c) continue;
        ++*valid;cov=c*ab-sa*sb;
        if (valid_at) valid_at[k]=1;
        if (cov>0 && 25*cov*cov>=9*va*vb) { ++votes; if (matched) matched[k]=1; }
    }
    return votes;
}
/* TEST154 general rule: the tile map is read from the picture independently
 * of the block comparison, so it is a second registration of the camera.
 * Walls and floors (FLOOR, STONE, DIRT) known in both frames are compared
 * at a tile shift (the cell x,y of the first frame against x+tx,y+ty of the
 * second; a one-tile move shifts the picture by -dx,-dy). Gold, doors and
 * items are not compared: a door opens, light changes the gold. The tile
 * map registers at a shift when at least 16 such cells are known there, at
 * most a tenth of them differ, and at every other shift of up to two tiles
 * more than a quarter differ (a uniform or striped map registers nowhere).
 * TEST166 (TEST165 addb62c1): the other shifts are the ones a camera that
 * follows one step can show, along one axis, as in the block comparison. A
 * thin lit room overlaps few cells at a diagonal shift (5 of 29 different)
 * and kept a plain step UNKNOWN. */
static void terrain_registration(const NG2Scene *a,const NG2Scene *b,int tx,int ty,int *known,int *disagree){
    int dirt,noncollinear;  /* The TEST140 count of the same cells. */
    material_translation140(a,b,tx,ty,known,disagree,&dirt,&noncollinear);
}
static int tile_map_registers(const NG2Scene *a,const NG2Scene *b,int tx,int ty){
    int known,disagree,x,y;
    terrain_registration(a,b,tx,ty,&known,&disagree);
    if(known<16||10*disagree>known)return 0;
    for(y=-2;y<=2;++y)for(x=-2;x<=2;++x){
        if((x&&y)||(x==tx&&y==ty))continue;
        terrain_registration(a,b,x,y,&known,&disagree);
        if(!(4*disagree>known))return 0;
    }
    return 1;
}
/* TEST156 review: the tile map refutes a shift only where it has as many
 * walls and floors as it needs to register one (16), more than a quarter of
 * them different. A thin map (a lit corridor) overlaps few cells at a
 * sideways shift; a block vote there stays a reason for UNKNOWN. */
static int tile_map_refutes(const NG2Scene *a,const NG2Scene *b,int tx,int ty){
    int known,disagree;
    terrain_registration(a,b,tx,ty,&known,&disagree);
    return known>=16 && 4*disagree>known;
}
/* TEST165 (TEST164 lap 5 ccf0d9e0: a torch flame drawn over the destination
 * read as DIRT; 17 of 22 blocks and the tile map, 2 of 53 cells different,
 * showed the step): the destination's own reading is one cell of the picture
 * before the input.  A player never walks into a wall, so when the camera
 * shows the step, that reading was wrong.  The blocks have shown the shift
 * here; the walls and floors must agree with it (16 known, at most a tenth
 * different) and refute that the camera stayed.  Gold, goods and protected
 * cells are never entered and keep their veto. */
static int entered_wall_reading(const NG2Scene *before,const NG2Scene *after,int direction) {
    int known,disagree,kind=tile(before,ddx[direction],ddy[direction]);
    if (!TEST165_RULES || kind==NG2_TILE_GOLD || kind==NG2_TILE_ITEM) return 0;
    terrain_registration(before,after,-ddx[direction],-ddy[direction],&known,&disagree);
    return known>=16 && 10*disagree<=known && tile_map_refutes(before,after,0,0);
}
static void block_consensus_motion(const NG2Scene *before,const NG2Scene *after,int direction,
                                   const View views[2],NG2Motion *out,int settled) {
    int n,amount,d,k,best_votes=0,best_valid=0,second=0,sx=0,sy=0,kept=0,part_tile=0,wholes=0,refuted=1,half_of;
    int whole_x[9],whole_y[9];  /* Whole-tile shifts with a vote: none, 1 or 2 tiles in 4 directions. */
    unsigned char zero_valid[CONSENSUS_BLOCKS]={0},matched[CONSENSUS_BLOCKS]={0};
    if (out->kind!=NG2_MOTION_UNKNOWN || out->dx || out->dy ||
        before->state!=NG2_FLOOR || after->state!=NG2_FLOOR ||
        tile(before,0,0)!=NG2_TILE_FLOOR || tile(after,0,0)!=NG2_TILE_FLOOR ||
        protected_at(before,0,0) || protected_at(after,0,0)) return;
    for (n=0;n<73;++n) {
        int tx=0,ty=0,votes,valid;
        if (n) { amount=(n-1)/4+1;d=(n-1)%4+1;tx=amount*ddx[d];ty=amount*ddy[d]; }
        votes=block_votes(&views[0],&views[1],tx,ty,&valid,n?NULL:zero_valid,matched);
        if (votes && ((tx|ty)%9)) part_tile=1;  /* A vote between two cells (TEST156). */
        else if (votes && wholes<9) { whole_x[wholes]=tx/9;whole_y[wholes]=ty/9;++wholes; }
        else if (votes) part_tile=1;  /* A shift beyond the record is not refuted (fails closed, review). */
        if (votes>best_votes) { second=best_votes;best_votes=votes;best_valid=valid;sx=tx;sy=ty; }
        else if (votes>second) second=votes;
    }
    /* TEST150: a block that matches at no shift at all shows neither a
     * still nor a moved camera: its content changed in place (the fading
     * description at the start of a floor, flickering light: TEST149 laps 3
     * and 4), or the camera moved by less than one signature pixel (the
     * first screen pixels of a tween). For no shift only the blocks matching
     * at some shift count towards the half. A moved view can give zero many
     * votes: a repeating wall matches at no shift and at the move alike
     * (received 4a082f99 183->193: 17 of 35). Twice the votes of any other
     * shift keeps that tie UNKNOWN. A move still needs half of all textured
     * blocks while the camera may be moving (TEST164: until the last look). The step check reads only frames after the ACK and target+80ms
     * (resolve_move), where no received moved step gave zero the most votes
     * (review 1 P1-1). */
    if (!sx && !sy) for (k=0;k<CONSENSUS_BLOCKS;++k) kept+=zero_valid[k]&&matched[k];
    /* TEST154 (replaces the TEST149 three-block exception into a door): in a
     * dark view few blocks have detail (TEST148 0e738230: three below a
     * closed door; TEST153 laps 1, 2 and 4: two). Fewer than four blocks show
     * the shift only when at least two are comparable there, every one of
     * them agrees, and the tile map registers at the same shift. In a moved
     * view a few blocks of a repeating texture or of screen-fixed content may
     * agree on no shift alone (TEST150 review 1, TEST149 review P2-8); the
     * walls and floors of the tile map then register at the move, not at no
     * shift.
     * TEST156 (TEST155 lap 1 c30d5c52: three blocks on the move UP, one block
     * of a repeating dirt texture on two tiles left): the tile map registers
     * only when every other shift of up to two tiles differs in more than a
     * quarter of its walls and floors, so it refutes a vote at any other
     * whole-tile shift; such votes no longer keep the view UNKNOWN (TEST154
     * asked for no vote at all). A vote at a part-tile shift (the camera
     * between two cells) is not refuted by the tile map and keeps it UNKNOWN.
     * The bound below (twice the votes of any other shift) is unchanged.
     * Review: each such vote needs the tile map to refute its own shift with
     * as many cells as a registration needs (tile_map_refutes). */
    if (best_votes<4 && !(sx%9) && !(sy%9))
        for (k=0;k<wholes;++k)
            if ((whole_x[k]!=sx/9 || whole_y[k]!=sy/9) && !tile_map_refutes(before,after,whole_x[k],whole_y[k])) refuted=0;
    if ((best_votes<4 && !(best_votes>=2 && best_votes==best_valid && !part_tile && refuted && !(sx%9) && !(sy%9)
                           && tile_map_registers(before,after,sx/9,sy/9)))
        || best_votes<2*second) return;
    half_of=!sx && !sy?kept:best_valid;
    /* TEST164 (TEST163 lap 1 82e9c2f7: 8 of 20 blocks at the real move, the
     * rest under the fading description and moving enemies): on a settled view
     * the camera is not between two pixels, so a block that matches at no
     * shift changed in place there too, and the half is counted for a move as
     * for no shift, among the blocks that match at some shift.  Only with the
     * ordinary four blocks and the tile map registering at the same shift. */
    if (settled && (sx || sy) && !(sx%9) && !(sy%9) && best_votes>=4
        && tile_map_registers(before,after,sx/9,sy/9)) {
        unsigned char at[CONSENSUS_BLOCKS]={0};
        int valid;
        block_votes(&views[0],&views[1],sx,sy,&valid,at,NULL);
        for (half_of=0,k=0;k<CONSENSUS_BLOCKS;++k) half_of+=at[k]&&matched[k];
    }
    if (2*best_votes<half_of) return;
    if (sx==0 && sy==0) out->kind=still_kind(before,after,direction);
    else if (sx==-9*ddx[direction] && sy==-9*ddy[direction] &&
             !protected_at(before,ddx[direction],ddy[direction]) &&
             (tile(before,ddx[direction],ddy[direction])==NG2_TILE_FLOOR ||
              entered_wall_reading(before,after,direction))) {
        out->kind=NG2_MOVED;out->dx=ddx[direction];out->dy=ddy[direction];
    }
}
static int motion_with_unlocalized_zero(const NG2Scene *before,const NG2Scene *after,int32_t direction,NG2Motion *out,int32_t *zero,int gold_dirt,int settled) {
    View *views;
    Candidate candidates[73];
    int n=1,amount,d;
    if(zero)*zero=0;
    if (!out) return 0;
    memset(out,0,sizeof(*out));
    if (!valid_scene(before) || !valid_scene(after) || direction<1 || direction>4) return 0;
    views=(View *)malloc(2*sizeof(*views));
    if (!views) return 0;
    view(before->signature,&views[0]);view(after->signature,&views[1]);
    candidates[0].sx=0;candidates[0].sy=0;candidates[0].score=intensity(&views[0],&views[1],0,0);
    for (amount=1;amount<=18;++amount) for (d=1;d<=4;++d) {
        candidates[n].sx=amount*ddx[d];candidates[n].sy=amount*ddy[d];
        candidates[n].score=intensity(&views[0],&views[1],candidates[n].sx,candidates[n].sy);++n;
    }
    evaluate_motion(before,after,direction,views,candidates,out);
    gate_detail_motion(before,after,direction,views,candidates,out);
    opening_detail_motion(before,after,direction,views,candidates,out);
    passage_detail_motion(before,after,direction,views,candidates,out);
    opening_gradient_motion(before,after,direction,candidates,out);
    static_floor_gradient_motion(before,after,direction,candidates,out);
    corner_blur_motion(before,after,direction,views,candidates,out);
    closed_gate_axis_motion(before,after,direction,candidates,out);
    revealed_gate_axis_motion(before,after,direction,candidates,out);
    sparse_gate_motion(before,after,direction,views,candidates,out);
    side_gate_motion(before,after,direction,views,candidates,out);
    terrain_blur_motion(before,after,direction,views,candidates,out);
    corner_gradient_blur_motion(before,after,direction,views,candidates,out);
    first_gold_terrain_blur_motion(before,after,direction,views,candidates,out);
    stationary_terrain_motion(before,after,direction,views,candidates,out);
    singleton_gold_terrain_blur_motion(before,after,direction,views,candidates,out);
    terrain_axis_unit_motion(before,after,direction,views,candidates,out);
    opening_blur_quality_motion(before,after,direction,views,candidates,out);
    stationary_gold_axis_motion(before,after,direction,views,candidates,out);
    revealed_singleton_motion(before,after,direction,views,candidates,out);
    preserved_singleton_sparse_motion(before,after,direction,views,candidates,out);
    first_gold_supported_phase_motion(before,after,direction,views,candidates,out);
    revealed_dependency_unit_motion(before,after,direction,views,candidates,out);
    revealed_domain2_dependency_motion(before,after,direction,views,candidates,out);
    singleton_dependency_motion122(before,after,direction,views,candidates,out);
    clear_material_unit_motion140(before,after,direction,views,candidates,out);
    if (TEST142_RULES) block_consensus_motion(before,after,direction,views,out,settled);
    if(zero&&out->kind==NG2_MOTION_UNKNOWN&&!out->dx&&!out->dy
        &&(gold_dirt?single_gold_dirt_zero_scene(before,after,direction):
            unlocalized_passage_zero_scene(before,after,direction))){
        ClearSingletonZeroEvidence evidence;
        *zero=clear_singleton_zero_raw(candidates)
            &&clear_singleton_zero_evidence(before,after,views,candidates,&evidence)
            &&((!gold_dirt&&clear_singleton_zero_numeric(&evidence))
                ||clear_plural_zero_numeric(candidates,&evidence));
    }
    free(views);return 1;
}
int ng2_motion(const NG2Scene *before,const NG2Scene *after,int32_t direction,NG2Motion *out){
    return motion_with_unlocalized_zero(before,after,direction,out,NULL,0,0);
}
int ng2_motion_settled(const NG2Scene *before, const NG2Scene *after, int32_t direction, NG2Motion *out) {
    return motion_with_unlocalized_zero(before,after,direction,out,NULL,0,1);
}
int ng2_unlocalized_passage_motion_zero(const NG2Scene *before,const NG2Scene *after,
    int32_t direction,NG2Motion *out,int32_t *zero){
    if(!zero)return 0;
    return motion_with_unlocalized_zero(before,after,direction,out,zero,0,0);
}
int ng2_single_gold_dirt_motion_zero(const NG2Scene *before,const NG2Scene *after,
    int32_t direction,NG2Motion *out,int32_t *zero){
    if(!zero)return 0;
    return motion_with_unlocalized_zero(before,after,direction,out,zero,1,0);
}
int ng2_single_gold_dirt_support_zero(const NG2Scene *original,const NG2Scene *support,
    const NG2Scene *current,int32_t direction){
    NG2Motion still;
    return single_gold_dirt_zero_scene(original,support,direction)
        &&single_gold_dirt_zero_scene(original,current,direction)
        &&ng2_motion(support,current,direction,&still)
        &&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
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
