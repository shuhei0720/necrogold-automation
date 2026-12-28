#include "ngg2_cycle_runtime_fixture.h"
#include "ngg2_runtime_scene_fixtures.h"
#include "ngg2/NG2Templates.h"
#include "perception_masks.h" /* marks cut out of NG2Perception.c by check_ngg2.py */
#include "drawn_shop.h"       /* the drawn shop, by generate_drawn_shop.py */
#include <math.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
int ng2_fixture_cycle_search_rgba(uint8_t *out,size_t length,int32_t world_x,int32_t variant,int32_t goods){
    size_t at;int x,y,col,row;
    if(!out||length!=896u*414u*4u||variant<0||variant>1||goods<0||goods>2)return 0;
    if(!ng2_fixture_floor_pixels_rgba(out,length,world_x,0,.5,goods?1:0))return 0;
    if(!goods)for(at=0;at<length;at+=4)
        if(out[at]>=180&&out[at+1]>=140&&out[at+2]<=90){out[at]=26;out[at+1]=16;out[at+2]=16;}
    if(variant)for(row=2;row<=3;++row)for(col=0;col<8;++col){
        if(col!=0&&col!=6&&col!=7)continue;
        for(y=70+row*48;y<118+row*48;++y)for(x=224+col*56;x<280+col*56;++x){
            int shade;at=((size_t)y*896+(size_t)x)*4;
            if(out[at]<22||out[at]>30||out[at+1]<12||out[at+1]>20||out[at+2]<12||out[at+2]>20)continue;
            shade=80+(int)out[at]-26;out[at]=out[at+1]=out[at+2]=(uint8_t)shade;
        }
    }
    if(goods==2)for(y=132;y<180;++y)for(x=250;x<286;++x){
        at=((size_t)y*896+(size_t)x)*4;out[at]=26;out[at+1]=16;out[at+2]=16;
    }
    return 1;
}
/* The lit face of a dirt wall with its crack, `column` and `row` cells from the player. */
int ng2_fixture_cracked_wall(uint8_t *out,size_t length,int column,int row){
    static const uint8_t earth[3]={120,62,20},ink[3]={12,8,5};
    int left=448+36*column-18,top=207+36*row-23,x,y;
    if(!out||length!=896u*414u*4u||left<0||left+36>896||top<0||top+36>414)return 0;
    for(y=0;y<36;++y)for(x=0;x<36;++x)
        memcpy(out+((size_t)(top+y)*896+(size_t)(left+x))*4,ng2_crack_ink[0][y]>>x&1?ink:earth,3);
    return 1;
}
static void box(int32_t out[4],int x,int y,int w,int h){out[0]=x;out[1]=y;out[2]=w;out[3]=h;}
/* What the image judgement writes for `outcome`; for NEGATIVE the numbers of
 * its proof on the picture `scene` was read from: three offers in one row,
 * each cell judged, one shop sign, three prices, and nothing beyond the row. */
void ng2_fixture_cycle_result(const NG2Scene *scene,uint64_t started,uint64_t finished,
    int outcome,NG2RingResult *out){
    int index,side,x=0,y=0,left,sy;NG2RingRow *row;NG2RingCoverage *w;
    memset(out,0,sizeof(*out));out->abi=NG2_RING_ABI;out->size=sizeof(*out);
    out->started_ns=started;out->finished_ns=finished;out->outcome=(uint32_t)outcome;
    out->selected_row=out->selected_partial=-1;
    if(outcome!=NG2_RING_NEGATIVE||!scene)return;
    w=&out->certificate;
    for(index=NG2_TILE_COUNT-1;index>=0;--index){
        if(scene->tiles[index]==NG2_TILE_ITEM){x=index%23-11;y=index/23-5;}
        w->actual_gold_cells+=scene->tiles[index]==NG2_TILE_GOLD;
    }
    left=448+36*x;sy=159+36*y;
    out->coverage=NG2_RING_COVERAGE_COMPLETE;out->row_count=1;out->selected_row=0;out->partial_count=2;
    row=&out->rows[0];row->left=left;row->sy=sy;row->word_slot=-1;row->outcome=NG2_RING_NEGATIVE;
    for(index=0;index<5;++index){
        NG2RingSlot *slot=index<3?&row->slots[index]:&out->partial[index-3];
        slot->cx=left+36*(index<3?index:index==3?-1:3);slot->sy=sy;slot->slot=index<3?index:0;
        slot->icon_score=slot->icon_upper_bound=.1;
        slot->outcome=NG2_RING_NON_TARGET;slot->kind=NG2_RING_GENERIC_NON_TARGET;
        box(slot->icon_box,slot->cx-16,sy+30,32,28);box(slot->non_target_icon_box,slot->cx-18,sy+24,36,67);
    }
    w->layout_version=NG2_RING_VISIBLE_EVIDENCE_LAYOUT;w->policy_version=w->board_mode=NG2_RING_VISIBLE_EVIDENCE_POLICY;
    w->accepted_rows=1;w->scene_state=scene->state;w->scene_goods=scene->goods;
    w->observed_items=w->observed_prices=w->non_target_items=3;w->row[0]=left;w->row[1]=sy;
    box(w->strip_box,left-54,sy+24,180,67);
    box(w->board_boxes[0],left-15,sy-15,30,30);box(w->sign_boxes[0],left-11,sy-4,22,7);
    w->board_counts[0]=500;w->sign_iou[0]=w->sign_coverage[0]=1.0;
    for(side=0;side<2;++side){
        NG2RingEndcap *end=&w->endcaps[side];
        box(end->box,left+144*side-48,sy+36,25,25);end->r=25;end->g=15;end->b=14;end->spread=1;end->count=625;
    }
    for(index=0;index<3;++index){
        memcpy(w->item_boxes[index],row->slots[index].non_target_icon_box,sizeof(w->item_boxes[index]));
        box(w->price_boxes[index],row->slots[index].cx-4,sy+75,9,8);
    }
}
/* The judgement of a picture that shows only part of the goods. */
void ng2_fixture_partial_unknown110(const NG2Scene *scene,uint64_t start,uint64_t end,NG2RingResult *out){
    int i;ng2_fixture_cycle_result(scene,start,end,NG2_RING_UNKNOWN,out);
    out->coverage=NG2_RING_COVERAGE_INCOMPLETE;out->partial_safe_no_positive=1;
    out->row_count=1;out->selected_row=0;
    out->rows[0].left=300;out->rows[0].sy=90;out->rows[0].word_slot=-1;
    for(i=0;i<3;++i){NG2RingSlot *s=&out->rows[0].slots[i];
        s->cx=300+36*i;s->sy=90;s->slot=i;s->icon_score=s->icon_upper_bound=.1;
    }
}

/* The result of a death, the restart menu and a foe with hearts, drawn over a picture. */
static void fixture110_box(uint8_t *p,int l,int t,int w,int h,int r,int g,int b){
    for(int y=t;y<t+h;++y)for(int x=l;x<l+w;++x){
        if(x<0||x>=896||y<0||y>=414)continue;
        size_t at=((size_t)y*896u+(size_t)x)*4u;p[at]=r;p[at+1]=g;p[at+2]=b;p[at+3]=255;
    }
}
static void fixture110_glyph(uint8_t *p,const NG2Template *t,int grey){
    for(int y=0;y<t->h;++y)for(int x=0;x<t->w;++x)
        if((t->mask[y*((t->w+7)/8)+x/8]>>(7-x%8))&1u)
            fixture110_box(p,t->x+x,t->y+y,1,1,grey,grey,grey);
}
int ng2_fixture_irregular110(uint8_t *p,size_t length,int mode,int direction,int hearts){
    if(!p||length!=896u*414u*4u)return 0;
    if(mode==1||mode==2){
        fixture110_box(p,312,312,270,24,mode==1?0:255,mode==1?0:200,mode==1?0:80);
        fixture110_glyph(p,&ng2_template_death,200);
        if(mode==1)for(int n=0;n<3;++n){int cx=695+29*n;
            fixture110_box(p,cx-12,6,25,25,0,0,0);
            for(int y=0;y<25;++y)for(int x=0;x<25;++x)
                if((ng2_depleted_rows[y]>>x)&1u)fixture110_box(p,cx-12+x,6+y,1,1,90,0,0);
        }
        return 1;
    }
    if(mode==3){
        memset(p,0,length);for(size_t at=3;at<length;at+=4)p[at]=255;
        fixture110_glyph(p,&ng2_template_restart,200);return 1;
    }
    if(mode==4&&direction>=1&&direction<=4&&hearts>=1&&hearts<=3){
        static const int dx[]={0,-1,1,0,0},dy[]={0,0,0,-1,1};
        int cx=448+36*dx[direction],cy=207+36*dy[direction];
        fixture110_box(p,cx-14,cy-9,29,24,40,140,40);
        for(int n=0;n<hearts;++n){int l=cx-7-9*(hearts-1)+18*n,t=cy-31;
            for(int y=0;y<13;++y)for(int x=0;x<15;++x)
                if((ng2_actor_heart_rows[y]>>x)&1u)fixture110_box(p,l+x,t+y,1,1,200,0,0);
        }
        return 1;
    }
    return 0;
}

/* A shop with an open door beside it, seen from the player's place (px,py).
 * Map, place and HUD do not depend on what the core reads.  At (3,2) the end
 * of the goods' row is out of view; one step to either side of it shows all. */
static void put_drawn(uint8_t *out,int x,int y,int r,int g,int b){
    size_t at;if(x<0||x>=896||y<0||y>=414)return;
    at=((size_t)y*896+(size_t)x)*4;out[at]=(uint8_t)r;
    out[at+1]=(uint8_t)g;out[at+2]=(uint8_t)b;out[at+3]=255;
}
static void draw_cell(uint8_t *out,int x,int y,int px,int py,int gold){
    int xx,yy,cx=448+36*(x-px),cy=207+36*(y-py);
    for(yy=cy-18;yy<cy+18;++yy)for(xx=cx-18;xx<cx+18;++xx){
        int noise=(int)(((unsigned)(xx+36*px+360)*17u+(unsigned)(yy+36*py+360)*13u)%9)-4;
        if(gold)put_drawn(out,xx,yy,199+noise,164+noise,63+noise);
        else put_drawn(out,xx,yy,26+noise,16+noise,16+noise);
    }
}
int ng2_fixture_drawn_shop_rgba(uint8_t *out,size_t length,int px,int py,double q){
    static const int8_t gold[][2]={{-7,-2},{-7,-1},{-7,0},{-7,1},{-7,2},{-1,-1},{-1,1}};
    uint8_t world[1089]={0},unknown[1089]={0},*ui;int x,y,row=0,column=0;size_t i;
    if(!out||length!=896u*414u*4u||px < -3||px>3||py < -3||py>3||!isfinite(q)||q<0||q>=1)return 0;
    for(y=-3;y<=2;++y)for(x=-8;x<=3;++x)world[(y+16)*33+x+16]=1;
    for(i=0;i<sizeof(gold)/sizeof(*gold);++i)world[(gold[i][1]+16)*33+gold[i][0]+16]=2;
    ui=(uint8_t*)malloc(length);if(!ui)return 0;
    if(!ng2_fixture_shop_rgba(ui,length,0,0,q,unknown,sizeof(unknown),16,16,1,0)
        ||!ng2_fixture_shop_rgba(out,length,px,py,q,world,sizeof(world),16,16,1,0)){
        free(ui);return 0;
    }
    for(i=0;i<sizeof(ng2_drawn_shop)/sizeof(*ng2_drawn_shop);++i)
        for(x=0;x<ng2_drawn_shop[i].count;++x){
            put_drawn(out,ng2_drawn_shop_left-36*px+column,ng2_drawn_shop_top-36*py+row,
                ng2_drawn_shop[i].r,ng2_drawn_shop[i].g,ng2_drawn_shop[i].b);
            if(++column==ng2_drawn_shop_width){column=0;++row;}
        }
    /* The walls and the open door stay as the map says, over the drawing. */
    for(i=0;i<sizeof(gold)/sizeof(*gold);++i)draw_cell(out,gold[i][0],gold[i][1],px,py,1);
    draw_cell(out,-1,0,px,py,0);draw_cell(out,0,0,px,py,0);
    /* The HUD is over everything; the beat comes from the caller's clock. */
    for(i=0;i<length;i+=4)if(ui[i]||ui[i+1]||ui[i+2]){
        out[i]=ui[i];out[i+1]=ui[i+1];out[i+2]=ui[i+2];out[i+3]=255;
    }
    free(ui);return 1;
}

/* The three functions of the core below go through here.  Each answers what the
 * core answers; a case can stop the clock after a begin, read when a ticket is
 * due, or replace the read-only description of a stop. */
int ng2_controller_begin_actual(NG2Controller *,uint64_t,uint64_t,int32_t,int32_t,int32_t);
int ng2_controller_tick_actual(NG2Controller *,uint64_t,int32_t,int32_t,int32_t,NG2Command *);
void ng2_controller_stop_detail_actual(const NG2Controller *,NG2ControllerStopDetail *);
static pthread_mutex_t gate=PTHREAD_MUTEX_INITIALIZER;
static NG2FixtureBegin begin_callback;
static void *begin_context;
static struct {uint64_t id,not_before;} tickets[64];
static int stop_detail_replaced;
static NG2ControllerStopDetail stop_detail;

void ng2_fixture_begin_install(NG2FixtureBegin callback,void *context){begin_callback=callback;begin_context=context;}
int ng2_controller_begin(NG2Controller *controller,uint64_t id,uint64_t now,
    int32_t foreground,int32_t locked,int32_t owner){
    int result=ng2_controller_begin_actual(controller,id,now,foreground,locked,owner);
    if(begin_callback)begin_callback(begin_context,id,now,result);
    return result;
}
int ng2_controller_tick(NG2Controller *p,uint64_t now,int32_t front,int32_t locked,int32_t owner,NG2Command *out){
    int answer=ng2_controller_tick_actual(p,now,front,locked,owner,out);
    if(answer==1&&out){
        pthread_mutex_lock(&gate);
        tickets[out->id%64].id=out->id;tickets[out->id%64].not_before=out->not_before_ns;
        pthread_mutex_unlock(&gate);
    }
    return answer;
}
uint64_t ng2_fixture_not_before(uint64_t id){
    pthread_mutex_lock(&gate);
    uint64_t value=tickets[id%64].id==id?tickets[id%64].not_before:0;
    pthread_mutex_unlock(&gate);return value;
}
void ng2_fixture_stop_detail(int32_t replaced,const NG2ControllerStopDetail *value){
    pthread_mutex_lock(&gate);
    stop_detail_replaced=replaced&&value;
    if(value)stop_detail=*value;else memset(&stop_detail,0,sizeof(stop_detail));
    pthread_mutex_unlock(&gate);
}
void ng2_controller_stop_detail(const NG2Controller *controller,NG2ControllerStopDetail *out){
    ng2_controller_stop_detail_actual(controller,out);
    pthread_mutex_lock(&gate);
    if(out&&stop_detail_replaced)*out=stop_detail;
    pthread_mutex_unlock(&gate);
}
