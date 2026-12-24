/* Fixed-view merchandise geometry. No target/catalog authority. The price
 * helpers only read; ng2_shop_interior_floor (TEST149) rewrites DIRT tiles
 * of the Scene it is given. */
#ifndef NG2_SHOP_PRICE_GEOMETRY_H
#define NG2_SHOP_PRICE_GEOMETRY_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int left,sy,lower_slot;
    int boxes[3][4],ink[3];
} NG2ShopPriceGeometry;

/* TEST143: the one price-row layout of the coverage121 certificate and the
 * Controller's independent witness; the coverage121 producer checks its own
 * claim with that certificate before it reports COMPLETE. Every price is one
 * line (height 1..9). Ordinary prices share one baseline band (span <=9px
 * inside sy+69..sy+89). At most one taller item (a chest) draws its price
 * lower, as one full 7..9-row line in rows sy+82..sy+90 (FR-117). Such a
 * line starts at sy+82..sy+84 and so always reaches row sy+88: its box,
 * complete or clipped by the producer's sy+89 window (which keeps the top),
 * ends at sy+89..sy+91 and below the band. Writes the lower slot (-1 when
 * all share the band). Geometry only: no item authority. */
static inline int ng2_price_row_layout(const int32_t boxes[3][4],int sy,int *lower_slot){
    int found=-2,choices=0;
    for(int s=0;s<3;++s)
        if(boxes[s][0]<0||boxes[s][1]<0||boxes[s][1]>414||boxes[s][2]<1||boxes[s][3]<1||boxes[s][3]>9)return 0;
    if(sy<0||sy>414)return 0;
    for(int lower=-1;lower<3;++lower){
        int top=414,bottom=0;
        for(int s=0;s<3;++s)if(s!=lower){
            if(boxes[s][1]<top)top=boxes[s][1];
            if(boxes[s][1]+boxes[s][3]>bottom)bottom=boxes[s][1]+boxes[s][3];
        }
        if(top<sy+69||bottom>sy+89||bottom-top>9)continue;
        if(lower<0){*lower_slot=-1;return 1;}
        if(boxes[lower][1]<sy+82||boxes[lower][1]>sy+84||boxes[lower][1]+boxes[lower][3]<sy+89
           ||boxes[lower][1]+boxes[lower][3]>sy+91||boxes[lower][1]+boxes[lower][3]<=bottom)continue;
        found=lower;++choices;
    }
    if(choices!=1)return 0;
    *lower_slot=found;return 1;
}
/* TEST164: whether the three goods at (left,sy) show their three prices, by
 * the same layout: the ordinary ones on one band, at most one (a chest's)
 * lower.  A price is read in its slot's column (cx-11..cx+11, sy+69..sy+91)
 * as NG2Ring's price_line reads it: the only run of rows with at least 18
 * white pixels, the last run of the column, at most 9 rows, ending above row
 * sy+91.  Before, the image judgement looked for three prices in one common
 * 9-row window and read a chest's price only in a shop with one sign. */
static inline int ng2_goods_price_white(const unsigned char *rgba,size_t stride,int x,int y){
    const unsigned char *p;
    int low,high;
    if(x<0||x>=896||y<0||y>=414)return 0;
    p=rgba+(size_t)y*stride+4*(size_t)x;
    low=p[0]<p[1]?p[0]:p[1];high=p[0]>p[1]?p[0]:p[1];
    if(p[2]<low)low=p[2];
    if(p[2]>high)high=p[2];
    return low>140&&high-low<40;
}
static inline int ng2_goods_price_line(const unsigned char *rgba,size_t stride,int cx,int sy,int32_t box[4]){
    int current=-1,price=-1,strong=0,runs=0,begin[23],end[23],count[23],x0=896,x1=-1;
    for(int y=sy+69;y<sy+92;++y){
        int n=0;
        for(int x=cx-11;x<cx+12;++x)n+=ng2_goods_price_white(rgba,stride,x,y);
        if(!n){current=-1;continue;}
        if(current<0){current=runs++;begin[current]=y;count[current]=0;}
        end[current]=y;count[current]+=n;
    }
    for(int r=0;r<runs;++r)if(count[r]>=18){++strong;price=r;}
    if(strong!=1||price!=runs-1||end[price]-begin[price]+1>9||end[price]>sy+90)return 0;
    for(int y=begin[price];y<=end[price];++y)for(int x=cx-11;x<cx+12;++x)
        if(ng2_goods_price_white(rgba,stride,x,y)){if(x<x0)x0=x;if(x>x1)x1=x;}
    box[0]=x0;box[1]=begin[price];box[2]=x1-x0+1;box[3]=end[price]-begin[price]+1;
    return 1;
}
static inline int ng2_goods_price_row(const unsigned char *rgba,size_t stride,int left,int sy){
    int32_t boxes[3][4];
    int lower;
    if(sy<0||sy+92>414)return 0;
    for(int s=0;s<3;++s)if(!ng2_goods_price_line(rgba,stride,left+36*s,sy,boxes[s]))return 0;
    return ng2_price_row_layout((const int32_t (*)[4])boxes,sy,&lower);
}
/* TEST147: the fixed screen overlays (HUD) of a 896x414 capture, one
 * definition for the image judgement, the goods judgement and its kernel
 * (tools/ring_native/observe.c), the price row and the controller: the
 * buttons and counters at the top, the beat bar at the bottom, the pause
 * button, the right edge. Whether a half-open box [x0,x1)x[y0,y1) touches
 * one of them. The terrain judgement (NG2Navigation.c) keeps its own.
 * TEST155 (FR-155-NO-HEART-NO-NAMES, the user 2026-12-17): the beat heart is
 * not shown in the game as the user sets it, so it has no box; where it was
 * drawn is ordinary view, and the table of drawn extents that differed only
 * at the heart is gone. */
static inline int ng2_overlay_hit(int x0,int y0,int x1,int y1){
    static const int areas[][4]={{0,0,143,140},{663,0,896,80},{717,315,896,414},
        {0,380,896,414},{429,0,465,45},{866,45,896,290}};
    for(unsigned i=0;i<sizeof(areas)/sizeof(areas[0]);++i)
        if(x0<areas[i][2]&&areas[i][0]<x1&&y0<areas[i][3]&&areas[i][1]<y1)return 1;
    return 0;
}
/* TEST147: the pixels an overlay may hide, for evidence that has no row
 * bound of its own (the goods row, the visible-evidence proof): the fixed
 * overlays and the band the beat markers cross (y354-386 in every received
 * capture, plus 2 px). The older proofs keep their row bounds (sy<=224 and
 * the like) and the overlay table alone. */
static inline int ng2_overlay_unseen_hit(int x0,int y0,int x1,int y1){
    return ng2_overlay_hit(x0,y0,x1,y1)||(y1>352&&y0<414&&x0<896&&x1>0);
}
/* TEST147: whether the evidence of the goods row at (left,sy) is in view:
 * each item area (the bright-pixel window cx-17..cx+17, sy+24..sy+65) and
 * the ink of each price (its white pixels in cx-11..cx+11, over the rows
 * the price-row rule reads, sy+69..sy+91) are clear of the overlays. It
 * replaces the test of the row's outer box (left-18..left+89) against the
 * overlay boxes (TEST146 4a082f99). A price without ink is not in view.
 * TEST168 (FR-168-PRICE-INK-ROWS): the ink is grown by 4 px across, since
 * the digits of one price stand side by side up to 4 px apart and a digit
 * may continue under an overlay, and by one row up and down, since a price
 * is one line and nothing of it continues above or below. Grown by 4 rows
 * as well, a chest's lower price on the bottom goods row (ending at y350)
 * reached the band the beat markers cross (from y352; the markers are
 * drawn from y354) and the row was not read (TEST159 da867cbe). */
static inline int ng2_goods_row_seen(const unsigned char *rgba,size_t stride,int left,int sy){
    for(int s=0;s<3;++s){
        int cx=left+36*s,x0=896,y0=414,x1=-1,y1=-1;
        if(ng2_overlay_unseen_hit(cx-17,sy+24,cx+18,sy+66))return 0;
        for(int y=sy+69;y<sy+92;++y)for(int x=cx-11;x<cx+12;++x){
            if(x<0||x>=896||y<0||y>=414)continue;
            const unsigned char *p=rgba+(size_t)y*stride+4*(size_t)x;
            int low=p[0]<p[1]?p[0]:p[1],high=p[0]>p[1]?p[0]:p[1];
            if(p[2]<low)low=p[2];
            if(p[2]>high)high=p[2];
            if(low>140&&high-low<40){
                if(x<x0)x0=x;
                if(x>x1)x1=x;
                if(y<y0)y0=y;
                if(y>y1)y1=y;
            }
        }
        if(x1<0||ng2_overlay_unseen_hit(x0-4,y0-1,x1+5,y1+2))return 0;
    }
    return 1;
}
static inline int ng2_spg_hud(int x,int y){return ng2_overlay_hit(x,y,x+1,y+1);}
static inline int ng2_spg_white(const unsigned char *rgba,int x,int y){
    const unsigned char *p=rgba+4*((size_t)y*896+x);
    int low=p[0]<p[1]?p[0]:p[1],high=p[0]>p[1]?p[0]:p[1];
    if(p[2]<low)low=p[2];
    if(p[2]>high)high=p[2];
    return low>140&&high-low<40;
}
static inline int ng2_spg_window(const unsigned char *rgba,int cx,int sy,int offset){
    int count=0;
    for(int y=sy+69+offset;y<sy+78+offset;++y)
        for(int x=cx-11;x<cx+12;++x)count+=ng2_spg_white(rgba,x,y);
    return count;
}
/* The caller already has an observed full face. Prices are independent
 * connected x-groups, not fixed numeric amounts or an item's white trim. */
static inline int ng2_spg_price_row(const unsigned char *rgba,int left,int sy,
                                  NG2ShopPriceGeometry *out){
    if(left-54<143||left+126>663||sy+24<45||sy+91>315)return 0;
    NG2ShopPriceGeometry value={0};value.left=left;value.sy=sy;value.lower_slot=-1;
    int common[3][12]={{0}},bright[3]={0},all_baseline=0;
    for(int s=0;s<3;++s){
        int cx=left+36*s;
        for(int k=0;k<12;++k)common[s][k]=ng2_spg_window(rgba,cx,sy,k);
        for(int y=sy+24;y<sy+66;++y)for(int x=cx-17;x<cx+18;++x){
            const unsigned char *p=rgba+4*((size_t)y*896+x);
            bright[s]+=((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)>55;
        }
        if(bright[s]<24)return 0;
    }
    for(int k=0;k<12;++k)all_baseline|=common[0][k]>=18&&common[1][k]>=18&&common[2][k]>=18;
    if(all_baseline)return 0; /* The old observer owns this ordinary row. */
    int first=-1,last=-1000,groups=0;
    for(int x=left-54;x<=left+126;++x){
        int ink=0;
        if(x<left+126)for(int y=sy+69;y<sy+91;++y)ink|=ng2_spg_white(rgba,x,y);
        if(ink){if(first<0)first=x;last=x;}
        if(first>=0&&((!ink&&x-last>3)||x==left+126)){
            int count=0,top=414,bottom=-1,slot=-1,perimeter=0;
            for(int y=sy+69;y<sy+91;++y)for(int xx=first;xx<=last;++xx)
                if(ng2_spg_white(rgba,xx,y)){++count;if(y<top)top=y;if(y>bottom)bottom=y;}
            if(count>=18){
                for(int s=0;s<3;++s)
                    if(first>=left+36*s-11&&last<left+36*s+12)slot=s;
                if(slot<0||value.boxes[slot][2]||bottom-top+1<7||bottom-top+1>9)return 0;
                for(int xx=first;xx<=last;++xx)
                    perimeter|=ng2_spg_white(rgba,xx,top-1)||ng2_spg_white(rgba,xx,bottom+1);
                if(perimeter)return 0;
                int box[4]={first,top,last-first+1,bottom-top+1};
                memcpy(value.boxes[slot],box,sizeof(box));value.ink[slot]=count;++groups;
            }
            first=-1;
        }
    }
    if(groups!=3)return 0;
    int choices=0;
    for(int lower=0;lower<3;++lower){
        const int *late=value.boxes[lower];int top=414,bottom=0,baseline=0;
        if(late[1]<sy+82||late[1]+late[3]>sy+91)continue;
        for(int s=0;s<3;++s)if(s!=lower){
            const int *box=value.boxes[s];
            if(box[1]<top)top=box[1];
            if(box[1]+box[3]>bottom)bottom=box[1]+box[3];
        }
        if(top<sy+69||bottom>sy+89||bottom-top>9||late[1]+late[3]<=bottom)continue;
        for(int k=0;k<12;++k){
            int both=1;for(int s=0;s<3;++s)if(s!=lower)both&=common[s][k]>=18;
            baseline|=both;
        }
        if(baseline){value.lower_slot=lower;++choices;}
    }
    if(choices!=1)return 0;
    *out=value;return 1;
}
/* TEST167 (FR-167-RING-PRICE-ROW): the goods judgement finds its row at any
 * whole SIGN by ng2_goods_price_row, as the image judgement has since
 * TEST164. The whole-screen search below served a shop with exactly one
 * SIGN in view (FR-117); it is compiled only for the tests of that earlier
 * rule's own guards (NG2_TEST_WITHOUT_RING_PRICE_ROW, which the product
 * never defines). Work buffers live on the heap; OOM is lack of new
 * geometry, never a partial fallback into input or absence authority. All
 * original pixels remain untouched. */
#ifdef NG2_TEST_WITHOUT_RING_PRICE_ROW
static inline int ng2_shop_lower_price_geometry(const unsigned char *rgba,size_t bytes,
                                              size_t stride,NG2ShopPriceGeometry *out){
    const size_t count=(size_t)896*414;
    if(!rgba||!out||bytes!=count*4||stride!=896*4)return 0;
    unsigned char *mask=calloc(count,1);uint32_t *queue=malloc(count*sizeof(*queue));
    if(!mask||!queue){free(mask);free(queue);return 0;}
    int signs=0,cx=0,sy=0,full=0;
    for(int y=0;y<414;++y)for(int x=0;x<896;++x){
        size_t at=(size_t)y*896+x;const unsigned char *p=rgba+4*at;
        int limit=(p[0]*1050+999)/1000;if(limit>255)limit=255;
        if(p[3]!=255){free(mask);free(queue);return 0;}
        mask[at]=(unsigned char)(p[0]>57&&p[1]>p[0]*865/1000&&p[1]<limit
            &&p[2]<(p[1]*240+999)/1000&&!ng2_spg_hud(x,y));
    }
    for(size_t at=0;at<count;++at)if(mask[at]){
        size_t head=0,tail=0;int ink=0,x0=896,y0=414,x1=0,y1=0;
        mask[at]=0;queue[tail++]=(uint32_t)at;
        while(head<tail){
            uint32_t pos=queue[head++];int x=(int)(pos%896),y=(int)(pos/896);
            ++ink;if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;
            int neighbours[4]={x?(int)pos-1:-1,x+1<896?(int)pos+1:-1,
                y?(int)pos-896:-1,y+1<414?(int)pos+896:-1};
            for(int k=0;k<4;++k)if(neighbours[k]>=0&&mask[neighbours[k]]){
                mask[neighbours[k]]=0;queue[tail++]=(uint32_t)neighbours[k];
            }
        }
        int width=x1-x0+1,height=y1-y0+1;
        if(ink>=150&&width>=18&&width<=48&&height>=16&&height<=40){
            ++signs;cx=(x0+x1+1)/2;sy=(y0+y1+1)/2;full=height==29&&width<=36;
            if(signs>1){free(mask);free(queue);return 0;}
        }
    }
    free(mask);free(queue);
    if(signs!=1||!full)return 0;
    NG2ShopPriceGeometry selected={0};int matches=0;
    for(int side=0;side<2;++side){
        NG2ShopPriceGeometry value;
        if(ng2_spg_price_row(rgba,cx-72*side,sy,&value)){selected=value;++matches;}
    }
    if(matches!=1)return 0;
    *out=selected;return 1;
}
#endif
/* TEST149: the shop interior has no dirt wall (user, TEST141 and again
 * 2026-12-13). In 1-1 the GOLD walls are the shop's walls and the shop is
 * one rectangular room, 7 cells wide with its two side walls: no received
 * view shows GOLD in both end columns of the GOLD/ITEM cells more than 7
 * apart. With goods on screen (state FLOOR), when the GOLD and ITEM cells
 * span exactly that width and both end columns hold GOLD, every cell
 * strictly inside their bounding box is inside the shop, and a DIRT
 * reading there is the unlit floor. A GOLD cell strictly inside the box
 * contradicts the one room (none in the 145 received boxes): no change. Only DIRT changes (to FLOOR); STONE,
 * GOLD, DOOR, ITEM, UNKNOWN, the box border and protection stay. The
 * shopkeeper stands in the middle column two rows above the items, his
 * hearts above him, and images read both as DIRT (review P1-3): a step
 * into him is an attack, so the middle column above the lowest ITEM row
 * (all of it when no ITEM cell is read) is never made FLOOR. Applying it
 * again changes nothing. One rule for Perception (NG2Perception.c) and the
 * Python twin (necroprobe/shop_navigation.py); the controller takes the
 * tiles as Perception reads them. Tile codes, states and cell order are
 * NG2Core.h's (checked below when it is included). Returns the cells
 * changed. */
#ifdef NG2_CORE_H
typedef char ng2_shop_interior_codes[(NG2_TILE_UNKNOWN==0&&NG2_TILE_FLOOR==1&&NG2_TILE_GOLD==2
    &&NG2_TILE_DIRT==4&&NG2_TILE_ITEM==6&&NG2_FLOOR==2&&NG2_TILE_COUNT==230)?1:-1];
#endif
/* The shop's rectangle as above: box[0..3] = x0,x1,y0,y1 of the GOLD/ITEM
 * cells, box[4]/box[5] whether the top/bottom row is a wall: three or more
 * GOLD cells in it, the end columns included (so GOLD besides the two side
 * walls; GOLD strictly inside the box is refused, so only a top or bottom
 * wall row has it, and an item row has only the two side walls). 0 when there is no such shop on
 * screen. A partial goods row may also put ITEM cells in the end columns. */
static inline int ng2_shop_box(const uint8_t *tiles,int32_t state,int32_t goods,int box[6]){
    int i,x0=11,x1=-11,y0=4,y1=-5,left=0,right=0,top=0,bottom=0;
    if(!tiles||state!=2||goods==0)return 0;
    for(i=0;i<230;++i)if(tiles[i]==2||tiles[i]==6){
        int x=i%23-11,y=i/23-5;
        if(x<x0)x0=x;
        if(x>x1)x1=x;
        if(y<y0)y0=y;
        if(y>y1)y1=y;
    }
    if(x1-x0!=6)return 0;
    for(i=0;i<230;++i)if(tiles[i]==2){
        int x=i%23-11,y=i/23-5;
        if(x==x0)left=1;
        if(x==x1)right=1;
        if(x>x0&&x<x1&&y>y0&&y<y1)return 0;
        top+=y==y0;bottom+=y==y1;
    }
    if(!left||!right)return 0;
    box[0]=x0;box[1]=x1;box[2]=y0;box[3]=y1;box[4]=top>=3;box[5]=bottom>=3;
    return 1;
}
/* TEST149 (FR-149-SHOP-WALL): a cell of the shop's wall: the two side
 * columns of the box, and its top or bottom row when that row is a wall. */
static inline int ng2_shop_wall(const int box[6],int x,int y){
    return ((x==box[0]||x==box[1])&&y>=box[2]&&y<=box[3])
        ||(((box[4]&&y==box[2])||(box[5]&&y==box[3]))&&x>=box[0]&&x<=box[1]);
}
static inline int ng2_shop_interior_floor(uint8_t *tiles,int32_t state,int32_t goods){
    int i,box[6],changed=0,middle,items=0,item_y=-5;
    if(!ng2_shop_box(tiles,state,goods,box))return 0;
    middle=box[0]+3;
    for(i=0;i<230;++i)if(tiles[i]==6&&(!items++||i/23-5>item_y))item_y=i/23-5;
    for(i=0;i<230;++i){
        int x=i%23-11,y=i/23-5;
        if(x==middle&&(!items||y<item_y))continue;  /* The shopkeeper's column. */
        if(x>box[0]&&x<box[1]&&y>box[2]&&y<box[3]&&tiles[i]==4){tiles[i]=1;++changed;}
    }
    return changed;
}
#endif
