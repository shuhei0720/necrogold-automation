/* Direct-RGBA aggregation over the canonical tools/ring_native kernel.
 * Pixel algorithms are copied byte-for-byte by apply_ngg2, not forked here. */
#include "NG2Ring.h"
#include "NG2ShopPriceGeometry.h"
#if __has_include("NG2RingKernel/ring.h")
#include "NG2RingKernel/ring.h"
#include "NG2RingKernel/features.h"
#else
#include "../../../tools/ring_native/ring.h"
#include "../../../tools/ring_native/features.h"
#endif
#include <string.h>
#include <math.h>
#include <fenv.h>
#include <stdlib.h>
#include "NG2RingCoverage.h"

const char *ng2_ring_classifier_version(void) { return "ngg2-ring-assessment-095-v1"; }
const char *ng2_ring_feature_sha256(void) { return ring_feature_sha256(); }
const char *ng2_ring_coverage_sha256(void) {
    return R94_COVERAGE_SHA256;
}
const char *ng2_ring_target_only_policy_version(void){return "exposed_cursering_image_price_v3";}
const char *ng2_ring_coverage_version(void){return R94_COVERAGE_AUTHORITY_VERSION;}
/* Python round(x,9) rounds the exact binary64 input to a decimal quantum.
 * Multiplying by 1e9 first loses the threshold's low bits. 5^9 fits in 21
 * bits, so an exact binary numerator fits in 74 bits for bounded scores. */
double ng2_ring_round9(double value) {
    int exponent;
    if (!isfinite(value)||value<0.0||value>2.0) return NAN;
    if (value==0.0) return value;
    double fraction=frexp(value,&exponent);
    uint64_t mantissa=(uint64_t)ldexp(fraction,53);
    __uint128_t numerator=(__uint128_t)mantissa*UINT64_C(1953125);
    int shift=53-exponent-9;
    if (shift>=128) return 0.0;
    __uint128_t whole=numerator>>shift;
    __uint128_t remainder=numerator-(whole<<shift);
    __uint128_t half=(__uint128_t)1<<(shift-1);
    if (remainder>half||(remainder==half&&(whole&1))) whole++;
    volatile double rounded=(double)(uint64_t)whole/1000000000.0;
    return rounded;
}
static int valid_slot(const NG2RingSlot *slot) {
    return isfinite(slot->icon_score)&&slot->icon_score>=0.0&&slot->icon_score<=1.000001;
}
static void round_slot(NG2RingSlot *slot) {
    slot->icon_score=ng2_ring_round9(slot->icon_score<1.0?slot->icon_score:1.0);
    memset((unsigned char *)slot+offsetof(NG2RingSlot,non_target_id),0,
           sizeof(*slot)-offsetof(NG2RingSlot,non_target_id));
    slot->outcome=slot->icon_score>=.80?NG2_RING_CANDIDATE:NG2_RING_UNKNOWN;
}
/* The best icon of all searched places decides: from .80 a candidate. */
static int aggregate(NG2RingResult *result) {
    double best=-1.0;
    result->outcome=NG2_RING_UNKNOWN;result->coverage=NG2_RING_COVERAGE_UNKNOWN;
    result->selected_row=result->selected_partial=-1;result->reason=NG2_RING_NO_ROW;
    result->partial_safe_no_positive=0;memset(&result->certificate,0,sizeof(result->certificate));
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)
        if(!valid_slot(&result->rows[r].slots[s]))return NG2_RING_INVALID;
    for(int s=0;s<result->partial_count;s++)if(!valid_slot(&result->partial[s]))return NG2_RING_INVALID;
    for(int r=0;r<result->row_count;r++) {
        NG2RingRow *row=&result->rows[r];double maximum=0.0;
        row->word_slot=-1;
        for(int s=0;s<3;s++) {
            round_slot(&row->slots[s]);
            if(row->slots[s].icon_score>maximum)maximum=row->slots[s].icon_score;
        }
        row->outcome=maximum>=.80?NG2_RING_CANDIDATE:NG2_RING_UNKNOWN;
        row->reason=maximum>=.80?NG2_RING_ICON_ONLY:NG2_RING_NO_TARGET_EVIDENCE;
        if(result->selected_row<0||maximum>best) {
            result->selected_row=r;best=maximum;result->outcome=row->outcome;result->reason=row->reason;
        }
    }
    for(int s=0;s<result->partial_count;s++) {
        NG2RingSlot *slot=&result->partial[s];round_slot(slot);
        if(slot->icon_score>best) {
            result->selected_partial=s;result->selected_row=-1;best=slot->icon_score;result->outcome=slot->outcome;
            result->reason=slot->outcome==NG2_RING_CANDIDATE?NG2_RING_ICON_ONLY:NG2_RING_NO_TARGET_EVIDENCE;
        }
    }
    result->status=NG2_RING_OK;return NG2_RING_OK;
}
static int checkpoint(const NG2RingOptions *options,NG2RingResult *result) {
    result->checks++;
    if(options->cancelled&&options->cancelled(options->context))return NG2_RING_CANCELLED;
    if(options->now_ns) {
        uint64_t now=options->now_ns(options->context);
        if(now<result->started_ns)return NG2_RING_INVALID;
        result->finished_ns=now;
        if(options->deadline_ns&&now>=options->deadline_ns)return NG2_RING_DEADLINE;
    }
    return NG2_RING_OK;
}
static double probe_add(double a,double b){volatile double value=a+b;return value;}
static double probe_sub(double a,double b){volatile double value=a-b;return value;}
static double probe_mul(double a,double b){volatile double value=a*b;return value;}
static double probe_div(double a,double b){volatile double value=a/b;return value;}
static double probe_sqrt(double a){volatile double value=sqrt(a);return value;}
/* Every original match/outline count is bounded by its fixed sample count.
 * Replacing both counts by those maxima bounds each original binary64 score
 * by monotonic nonnegative operations, with the identical NCC calculation.
 * The extra 1e-12 margin and decimal round9 force boundary cases to exact C.
 * Pruning is permitted only when EVERY sprite/position stays below .80. */
static int candidate_probe(const unsigned char *rgba,int cx,int sy,const NG2RingOptions *options,
                           NG2RingResult *result,int *potential,double *upper,int box[4]) {
    *potential=0;*upper=0.0;int status;
    for(size_t s=0;s<sizeof(sprites)/sizeof(sprites[0]);s++) {
        const Sprite *sp=&sprites[s];double count=sp->count,dark=sp->dark_count;
        int y0=sy+24>0?sy+24:0,y1=sy+57<RING_HH-sp->height?sy+57:RING_HH-sp->height;
        int x0=cx-sp->width/2-8>0?cx-sp->width/2-8:0;
        int x1=cx-sp->width/2+8<RING_W-sp->width?cx-sp->width/2+8:RING_W-sp->width;
        for(int y=y0;y<=y1;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=x0;x<=x1;x++) {
                int32_t total=0,square=0,cross=0,dot=0;
                uint16_t observed_sum[344];unsigned char observed_green[344];
                for(int k=0;k<sp->count;k++) {
                    const Bright *p=&sp->bright[k];size_t at=4*((size_t)(y+p->dy)*RING_W+x+p->dx);
                    int r=rgba[at],g=rgba[at+1],b=rgba[at+2],v=r+g+b;
                    observed_sum[k]=(uint16_t)v;observed_green[k]=(unsigned char)g;
                    dot+=r*p->r+g*p->g+b*p->b;
                    total+=v;square+=v*v;cross+=v*(p->r+p->g+p->b);
                }
                double product=probe_mul(probe_sub(square,probe_div((double)((int64_t)total*total),count)),sp->target_var);
                double norm=probe_sqrt(product>0.0?product:0.0);
                double shape=probe_div(probe_sub(cross,probe_div((double)((int64_t)total*sp->target_sum),count)),norm>9.0?norm:9.0);
                if(shape<0.0)shape=0.0;
                double value=probe_mul(probe_add(probe_div(probe_mul(.55,count),count),probe_mul(.45,shape)),
                                       probe_add(.80,probe_div(probe_mul(.20,dark),dark)));
                if(value>=.799999999) {
                    int outline=0,possible=0;
                    for(int k=0;k<sp->dark_count;k++) {
                        const Dark *p=&sp->dark[k];size_t at=4*((size_t)(y+p->dy)*RING_W+x+p->dx);
                        outline+=rgba[at]+rgba[at+1]+rgba[at+2]<144;
                    }
                    double gain=probe_div(dot,sp->energy);if(gain<.37)gain=.37;if(gain>1.3)gain=1.3;
                    double tolerance=probe_mul(3.0,probe_add(13.0,probe_mul(15.0,gain)));
                    /* Triangle inequality: an RGB match necessarily satisfies
                     * both total-channel and each individual-channel error.
                     * Terms stay below 1024; <16 rounded operations have total
                     * absolute error <2e-12, covered conservatively by 1e-9.
                     * Thus these tests only overcount possible exact matches. */
                    double limit=probe_add(tolerance,1e-9);
                    for(int k=0;k<sp->count;k++) {
                        const Bright *p=&sp->bright[k];
                        double total_error=fabs(probe_sub(observed_sum[k],probe_mul(gain,p->r+p->g+p->b)));
                        double green_error=fabs(probe_sub(observed_green[k],probe_mul(gain,p->g)));
                        possible+=total_error<limit&&green_error<limit;
                    }
                    value=probe_mul(probe_add(probe_div(probe_mul(.55,possible),count),probe_mul(.45,shape)),
                                    probe_add(.80,probe_div(probe_mul(.20,outline),dark)));
                }
                value=probe_add(value,1e-12);if(value>1.0)value=1.0;
                value=ng2_ring_round9(value);
                if(value>*upper) {
                    *upper=value;box[0]=x;box[1]=y;box[2]=sp->width;box[3]=sp->height;
                }
                if(value>=.80){*potential=1;*upper=1.0;return NG2_RING_OK;}
            }
        }
    }
    return checkpoint(options,result);
}
/* The target's icon in one item area: the fast bound first, the exact score
 * only where the bound allows a candidate. Item names are not shown in the
 * game as the user sets it (TEST155), so no name is searched. */
static int score_slot(const unsigned char *rgba,int cx,int sy,int index,const NG2RingOptions *options,
                      NG2RingResult *result,NG2RingSlot *slot) {
    int box[4]={cx-16,sy+24,33,28},status,potential=1;double score=0.0,upper=0.0;
    if((status=checkpoint(options,result)))return status;
    if((status=candidate_probe(rgba,cx,sy,options,result,&potential,&upper,box)))return status;
    if(potential) {
        if(ring_icon(rgba,RING_RGBA,cx,sy,0,NULL,&score,box))return NG2_RING_KERNEL;
    } else score=upper;
    slot->cx=cx;slot->sy=sy;slot->slot=index;slot->icon_score=score;
    slot->icon_score_exact=(uint32_t)potential;slot->icon_upper_bound=upper;
    for(int k=0;k<4;k++)slot->icon_box[k]=box[k];
    return checkpoint(options,result);
}
typedef struct { int count,cx,sy,x0,y0,x1,y1; } NG2RingSign;
static int partial_hud(int x0,int y0,int x1,int y1) {return ng2_overlay_hit(x0,y0,x1,y1);}
static int partial_exists(const NG2RingResult *result,int cx,int sy) {
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)
        if(result->rows[r].slots[s].cx==cx&&result->rows[r].slots[s].sy==sy)return 1;
    for(int s=0;s<result->partial_count;s++)
        if(result->partial[s].cx==cx&&result->partial[s].sy==sy)return 1;
    return 0;
}
/* A nonempty icon below an independently observed SHOP sign can
 * locate one item even when adjacent goods are clipped. This adapter grants
 * positive evidence only; its count never proves complete shop coverage. */
static int partial_slots(const unsigned char *rgba,const NG2RingOptions *options,NG2RingResult *result,
                         NG2RingSign observed_signs[12],int *sign_count) {
    const size_t pixels=(size_t)RING_W*RING_HH;
    unsigned char *signs=calloc(pixels,1);
    uint32_t *queue=malloc(pixels*sizeof(*queue));
    NG2RingSign top[12];int length=0,components=0,status=NG2_RING_OK;
    if(!signs||!queue){free(signs);free(queue);return NG2_RING_ALLOCATION;}
    for(int y=0;y<RING_HH;y++) {
        if((status=checkpoint(options,result)))goto done;
        for(int x=0;x<RING_W;x++) {
            size_t at=(size_t)y*RING_W+x;int r=rgba[4*at],g=rgba[4*at+1],b=rgba[4*at+2];
            int limit=(r*1050+999)/1000;if(limit>255)limit=255;
            if(r>57&&g>r*865/1000&&g<limit&&b<(g*240+999)/1000
                &&!partial_hud(x,y,x+1,y+1))signs[at]=1;
        }
    }
    for(size_t at=0;at<pixels;at++) {
        if(!(at%1024)&&(status=checkpoint(options,result)))goto done;
        if(!signs[at])continue;
        size_t head=0,tail=0;int count=0,x0=RING_W,y0=RING_HH,x1=0,y1=0;
        signs[at]=0;queue[tail++]=(uint32_t)at;
        while(head<tail) {
            if(!(head%1024)&&(status=checkpoint(options,result)))goto done;
            uint32_t position=queue[head++];int x=(int)(position%RING_W),y=(int)(position/RING_W);
            count++;if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;
            int neighbours[4]={x?(int)position-1:-1,x+1<RING_W?(int)position+1:-1,
                y?(int)position-RING_W:-1,y+1<RING_HH?(int)position+RING_W:-1};
            for(int k=0;k<4;k++)if(neighbours[k]>=0&&signs[neighbours[k]]) {
                signs[neighbours[k]]=0;queue[tail++]=(uint32_t)neighbours[k];
            }
        }
        if(count<150||x1-x0+1<18||x1-x0+1>48||y1-y0+1<16||y1-y0+1>40)continue;
        if(++components>12){status=NG2_RING_KERNEL;goto done;}
        NG2RingSign value={count,(x0+x1+1)/2,(y0+y1+1)/2,x0,y0,x1+1,y1+1};int where=0;
        while(where<length&&(top[where].count>value.count
            ||(top[where].count==value.count&&(top[where].cx>value.cx
                ||(top[where].cx==value.cx&&top[where].sy>=value.sy)))))where++;
        if(where>=12)continue;
        if(length<12)length++;
        for(int j=length-1;j>where;j--)top[j]=top[j-1];
        top[where]=value;
    }
    *sign_count=length;memcpy(observed_signs,top,(size_t)length*sizeof(*top));
    for(int i=0;i<length;i++)for(int offset=-2;offset<=2;offset++) {
        int cx=top[i].cx+36*offset,sy=top[i].sy;
        if(cx<18||cx>=878||sy<0||sy+66>=RING_HH
            ||partial_hud(cx-17,sy+24,cx+18,sy+66)||partial_exists(result,cx,sy))continue;
        int bright=0;
        for(int y=sy+24;y<sy+66;y++)for(int x=cx-17;x<cx+18;x++) {
            size_t at=4*((size_t)y*RING_W+x);
            uint32_t luma=(UINT32_C(19595)*rgba[at]+UINT32_C(38470)*rgba[at+1]
                +UINT32_C(7471)*rgba[at+2]+UINT32_C(32768))>>16;
            bright+=luma>55;
        }
        if(bright<24)continue;
        if(result->partial_count>=NG2_RING_MAX_PARTIAL) {status=NG2_RING_KERNEL;goto done;}
        NG2RingSlot *slot=&result->partial[result->partial_count++];
        if((status=score_slot(rgba,cx,sy,0,options,result,slot)))goto done;
    }
done:
    free(signs);free(queue);return status;
}
static int bank_min(int a,int b){return a<b?a:b;}
static int bank_max(int a,int b){return a>b?a:b;}
/* The merchant's own template three pixels around his place above the middle
 * offer: the shape score and the share of matching pixels. */
static int merchant_icon(const unsigned char *rgba,int cx,int sy,const R94BankIcon *sp,
                     const NG2RingOptions *options,NG2RingResult *result,
                     double *best,double *foreground,int32_t box[4]) {
    _Static_assert(INT64_C(1296)*765*765<=INT32_MAX,"bank moment bounds");
    int count=sp->count,status;
    if(count<1||count>1296||sp->width<1||sp->width>36
       ||sp->height<1||sp->height>36||sp->energy<=0||!sp->bright
       ||!isfinite(sp->target_var)||sp->target_var<=0.0)return NG2_RING_KERNEL;
    double dc=count;*best=0.0;*foreground=0.0;
    for(int y=bank_max(0,sy-39);y<=bank_min(RING_HH-sp->height,sy-33);y++) {
        if((status=checkpoint(options,result)))return status;
        for(int x=bank_max(0,cx-sp->width/2-3);x<=bank_min(RING_W-sp->width,cx-sp->width/2+3);x++) {
            unsigned char observed[1296][3];int32_t dot=0,total=0,square=0,cross=0;
            for(int k=0;k<count;k++) {
                const R94BankBright *p=&sp->bright[k];
                if(p->dx>=sp->width||p->dy>=sp->height)return NG2_RING_KERNEL;
                size_t at=4*((size_t)(y+p->dy)*RING_W+x+p->dx);
                int a=rgba[at],b=rgba[at+1],c=rgba[at+2],v=a+b+c;
                observed[k][0]=(unsigned char)a;observed[k][1]=(unsigned char)b;observed[k][2]=(unsigned char)c;
                dot+=a*p->r+b*p->g+c*p->b;total+=v;square+=v*v;cross+=v*(p->r+p->g+p->b);
            }
            double product=probe_mul(probe_sub(square,probe_div((double)((int64_t)total*total),dc)),sp->target_var);
            double norm=probe_sqrt(product>0.0?product:0.0);
            double shape=probe_div(probe_sub(cross,probe_div((double)((int64_t)total*sp->target_sum),dc)),norm>9.0?norm:9.0);
            if(shape<0.0)shape=0.0;
            double gain=probe_div(dot,sp->energy);if(gain<.37)gain=.37;if(gain>1.3)gain=1.3;
            double tolerance=probe_mul(3.0,probe_add(13.0,probe_mul(15.0,gain))),scaled[256];
            for(int k=0;k<256;k++)scaled[k]=probe_mul(gain,k);
            int matches=0;
            for(int k=0;k<count;k++) {
                const R94BankBright *p=&sp->bright[k];
                double values[3]={fabs(probe_sub(observed[k][0],scaled[p->r])),
                    fabs(probe_sub(observed[k][1],scaled[p->g])),fabs(probe_sub(observed[k][2],scaled[p->b]))};
                matches+=probe_add(probe_add(values[0],values[1]),values[2])<tolerance;
            }
            double fg=probe_div(matches,dc);
            int qualifies=fg>=.95&&shape>=.94,old_qualifies=*foreground>=.95&&*best>=.94;
            if((qualifies!=old_qualifies)?qualifies:shape>*best) {
                *best=shape;*foreground=fg;
                box[0]=x;box[1]=y;box[2]=sp->width;box[3]=sp->height;
            }
        }
    }
    *best=ng2_ring_round9(*best<1.0?*best:1.0);*foreground=ng2_ring_round9(*foreground);
    return checkpoint(options,result);
}
static int box_valid(const int32_t box[4]) {
    return box[0]>=0&&box[1]>=0&&box[2]>0&&box[3]>0
        &&box[2]<=RING_W&&box[3]<=RING_HH&&box[0]<=RING_W-box[2]&&box[1]<=RING_HH-box[3]
        &&!partial_hud(box[0],box[1],box[0]+box[2],box[1]+box[3]);
}
static int box_contains(const int32_t box[4],int x,int y) {
    return box[2]>0&&box[3]>0&&x>=box[0]&&y>=box[1]&&x<box[0]+box[2]&&y<box[1]+box[3];
}
/* A separate authentication over the original connected SIGN support. The
 * old absolute-black glyph and its four immutable masks remain unchanged. */
static int sign_pixel121(const unsigned char *p) {
    int r=p[0],g=p[1],limit=(r*1050+999)/1000;if(limit>255)limit=255;
    return r>57&&g>r*865/1000&&g<limit&&p[2]<(g*240+999)/1000;
}
static int relative_glyph_auth121(const unsigned char *rgba,const NG2RingSign *face,int cx,int sy,
                                const NG2RingOptions *options,NG2RingResult *result,
                                double *best_iou,double *best_cov,int32_t box[4]) {
    *best_iou=*best_cov=0.0;memset(box,0,4*sizeof(*box));
    int width=face->x1-face->x0,height=face->y1-face->y0;
    int32_t bounds[4]={face->x0,face->y0,width,height};
    if(!box_valid(bounds)||width<29||width>30||height<29||height>30||face->count<150)return NG2_RING_OK;
    unsigned char mask[900]={0};uint16_t queue[900];unsigned hist[3][256]={{0}};
    int matched=0,status;
    for(int y=0;y<height;y++)for(int x=0;x<width;x++) {
        int at=y*width+x;mask[at]=(unsigned char)sign_pixel121(rgba+4*((size_t)(face->y0+y)*RING_W+face->x0+x));
    }
    for(int seed=0;seed<width*height;seed++)if(mask[seed]) {
        int head=0,tail=0,x0=width,y0=height,x1=-1,y1=-1;unsigned component[3][256]={{0}};
        queue[tail++]=(uint16_t)seed;mask[seed]=0;
        while(head<tail) {
            int at=queue[head++],x=at%width,y=at/width;
            if(x<x0)x0=x;
            if(x>x1)x1=x;
            if(y<y0)y0=y;
            if(y>y1)y1=y;
            const unsigned char *p=rgba+4*((size_t)(face->y0+y)*RING_W+face->x0+x);
            for(int c=0;c<3;c++)component[c][p[c]]++;
            int neighbours[4]={x?at-1:-1,x+1<width?at+1:-1,y?at-width:-1,y+1<height?at+width:-1};
            for(int k=0;k<4;k++)if(neighbours[k]>=0&&mask[neighbours[k]]) {
                mask[neighbours[k]]=0;queue[tail++]=(uint16_t)neighbours[k];
            }
        }
        if(tail==face->count&&x0==0&&y0==0&&x1==width-1&&y1==height-1) {
            matched++;memcpy(hist,component,sizeof(hist));
        }
    }
    if(matched!=1)return NG2_RING_OK;
    unsigned char median[3];
    for(int c=0;c<3;c++) {unsigned sum=0;int v=0;for(;v<255;v++){sum+=hist[c][v];if(sum>(unsigned)face->count/2)break;}median[c]=(unsigned char)v;}
    if(!sign_pixel121(median))return NG2_RING_OK;
    for(int phase=0;phase<R94_SHOP_GLYPH_COUNT;phase++) {
        const R94CoverageGlyph *glyph=&r94_shop_glyphs[phase];
        for(int y=sy-6;y<=sy;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=cx-15;x<=cx-9;x++) {
                int32_t candidate[4]={x,y,glyph->width,glyph->height};
                if(!box_valid(candidate)||x<face->x0||y<face->y0
                   ||x+glyph->width>face->x1||y+glyph->height>face->y1)continue;
                /* TEST149: the sign is scaled with interpolation. A stroke
                 * lying between two of the four reference phases is drawn
                 * with a half-dark edge (up to 3/4 of the face) beside its
                 * dark core, or spread by one pixel to one side (the same
                 * side for the whole word). A reference pixel is ink when it
                 * is dark, or half-dark beside a dark pixel (the edge of a
                 * dark stroke; a letterless half-dark face is no ink: review
                 * P1-2). Every dark pixel off the reference counts against
                 * the match, except on the spread side beside the reference
                 * when its next pixel further out is not dark (a one-pixel
                 * spread that never closes the gap to the next stroke).
                 * Half-dark pixels off the reference do not count (received
                 * signs at a reference phase have them on both sides of a
                 * stroke). Spread 0 is the reference alone. The old measure
                 * (dark ink only) is never larger. */
                for(int spread=-1;spread<=1;spread++) {
                    unsigned intersection=0,total_union=0;
                    for(int dy=0;dy<glyph->height;dy++)for(int dx=0;dx<glyph->width;dx++) {
                        int px=x+dx,py=y+dy;
                        const unsigned char *p=rgba+4*((size_t)py*RING_W+px);
                        int dark=2*p[0]<=median[0]&&2*p[1]<=median[1];
                        int half=4*p[0]<=3*median[0]&&4*p[1]<=3*median[1];
                        int reference=(int)((glyph->rows[dy][dx/64]>>(dx%64))&1),sx=dx-spread;
                        int inked=dark,spill=0;
                        if(reference&&half&&!dark) {
                            static const int nx[4]={-1,1,0,0},ny[4]={0,0,-1,1};
                            for(int k=0;k<4&&!inked;k++) {
                                int qx=px+nx[k],qy=py+ny[k];
                                if(qx<0||qx>=RING_W||qy<0||qy>=RING_HH)continue;
                                const unsigned char *q=rgba+4*((size_t)qy*RING_W+qx);
                                inked=2*q[0]<=median[0]&&2*q[1]<=median[1];
                            }
                        }
                        if(dark&&!reference&&spread&&sx>=0&&sx<glyph->width
                           &&(int)((glyph->rows[dy][sx/64]>>(sx%64))&1)
                           &&px+spread>=0&&px+spread<RING_W) {
                            const unsigned char *q=p+4*spread;
                            spill=!(2*q[0]<=median[0]&&2*q[1]<=median[1]);
                        }
                        intersection+=reference&&inked;total_union+=reference||(dark&&!spill);
                    }
                    double iou=ng2_ring_round9(probe_div(intersection,total_union?total_union:1));
                    double coverage=ng2_ring_round9(probe_div(intersection,glyph->ink));
                    int qualifies=iou>=.94&&coverage>=.95,old=*best_iou>=.94&&*best_cov>=.95;
                    if((qualifies!=old)?qualifies:(iou>*best_iou||(iou==*best_iou&&coverage>*best_cov))) {
                        *best_iou=iou;*best_cov=coverage;memcpy(box,candidate,sizeof(candidate));
                    }
                }
            }
        }
    }
    return NG2_RING_OK;
}
/* These material predicates deliberately retain the exact existing
 * NG2Perception.c ng2_material_sample/floor formulas and 90% visibility bound.
 * They report raw evidence only and do not relabel any Scene cell. */
static NG2RingEndcap material_sample(const unsigned char *rgba,int left,int top,int width,int height) {
    NG2RingEndcap out={0};unsigned hist[3][256]={{0}},sum[3]={0},squares[3]={0};
    int med[3],count=width*height;out.count=count;
    out.box[0]=left;out.box[1]=top;out.box[2]=width;out.box[3]=height;
    for(int y=top;y<top+height;y++)for(int x=left;x<left+width;x++) {
        const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
        out.black_count+=p[0]<6||p[1]<3;
        uint32_t luma=(UINT32_C(19595)*p[0]+UINT32_C(38470)*p[1]+UINT32_C(7471)*p[2]+32768)>>16;
        out.bright_count+=luma>55;
        for(int c=0;c<3;c++){int v=p[c];hist[c][v]++;sum[c]+=(unsigned)v;squares[c]+=(unsigned)(v*v);}
    }
    for(int c=0;c<3;c++) {
        unsigned total=0;int v;
        for(v=0;v<256;v++){total+=hist[c][v];if(total>(unsigned)count/2)break;}
        med[c]=v;
        if((uint64_t)count*squares[c]-(uint64_t)sum[c]*sum[c]>=(uint64_t)4*count*count)out.spread=1;
    }
    out.r=med[0];out.g=med[1];out.b=med[2];return out;
}
static int material_floor(NG2RingEndcap a) {
    int r=a.r,g=a.g,b=a.b;
    return r>=6&&g>=3&&a.spread&&((r<=38&&44*r<=100*b&&100*b<=90*r&&40*r<=100*g&&100*g<=90*r
        &&abs(g-b)<=fmax(2,.18*r))||(38<r&&r<=52&&55*r<=100*b+155&&100*b<=70*r
        &&45*r<=100*g&&100*g<=68*r&&abs(g-b)<=fmax(2,.12*r)));
}
static int white_count(const RingObservation *observation,int cx,int sy,int offset) {
    int count=0;
    for(int y=sy+69+offset;y<sy+78+offset;y++)for(int x=cx-11;x<cx+12;x++)
        count+=(int)((observation->white[y][x/64]>>(x%64))&1);
    return count;
}
static int price_white(const RingObservation *observation,const NG2RingCoverage *out,int x,int y) {
    for(int s=0;s<3;s++)if(box_contains(out->item_boxes[s],x,y))return 0;
    return (int)((observation->white[y][x/64]>>(x%64))&1);
}
/* A price is the last line of white text in its offer column, and one line of
 * the game's price text is 7 or 8 unbroken rows high (all 519 prices of the
 * labelled pictures). So the price is read in the last such rows of the column;
 * whatever is above them is the item, however near it comes. The first row to
 * read for each offer column. */
static void price_tops(const RingObservation *observation,const NG2RingCoverage *out,
                       int left,int sy,int top[3]) {
    for(int s=0;s<3;s++) {
        int rows=0,top_row=sy+69,cx=left+36*s;
        for(int y=sy+91<RING_HH?sy+91:RING_HH-1;y>=sy+69&&rows<8;y--) {
            int ink=0;for(int x=cx-11;x<cx+12;x++)ink|=price_white(observation,out,x,y);
            if(ink){rows++;top_row=y;}else if(rows)break;
        }
        top[s]=rows>=7?top_row:sy+69;
    }
}
static void price_witness(const RingObservation *observation,const NG2RingRow *row,NG2RingCoverage *out) {
    int left=row->left,sy=row->sy,top[3];
    int last=-1000,start=-1,x0=left-54,x1=left+126;
    price_tops(observation,out,left,sy,top);
#define PRICE_TOP(x) ((x)>=left-18&&(x)<left+90?top[((x)-left+18)/36]:sy+69)
    for(int x=x0;x<=x1;x++) {
        int ink=0;
        if(x<x1)for(int y=PRICE_TOP(x);y<sy+89;y++)ink|=price_white(observation,out,x,y);
        if(ink) {if(start<0)start=x;last=x;}
        if(start>=0&&((!ink&&x-last>3)||x==x1)) {
            int matched=-1,y0=RING_HH,y1=0,ink_count=0;
            for(int xx=start;xx<=last;xx++)for(int y=PRICE_TOP(xx);y<sy+89;y++)
                    if(price_white(observation,out,xx,y)){if(y<y0)y0=y;if(y>y1)y1=y;ink_count++;}
            /* A real price has at least eighteen white pixels (the TEST143
             * price-row rule). An icon/name fragment with less support is
             * not a price, under every policy (TEST152: the drum's stick
             * tips; policies 9/11/15/17/18 said so before). The full target
             * sweep and the exact Scene ITEM projection remain independent
             * requirements. */
            if(ink_count<18) {
                start=-1;continue;
            }
            out->observed_prices++;
            for(int s=0;s<3;s++)if(start>=left+36*s-11&&last<left+36*s+12)matched=s;
            if(matched<0||out->price_boxes[matched][2]>0)out->unmatched_prices++;
            else {
                int32_t box[4]={start,y0,last-start+1,y1-y0+1};
                memcpy(out->price_boxes[matched],box,sizeof(box));
                if(y0<sy+69)out->unmatched_prices++;
            }
            start=-1;
        }
    }
#undef PRICE_TOP
}
/* A positive-only image/price witness. The fixed target kernel stays intact;
 * a conservative upper bound is never an identified target. Prices support
 * the observed slot association without decoding or fixing their value. */
static int image_price_witness(const RingObservation *observation,const NG2RingSlot *slot,int32_t box[4]) {
    int cx=slot->cx,sy=slot->sy;
    int32_t band[4]={cx-12,sy+68,25,22};
    if(!slot->icon_score_exact||ng2_ring_round9(slot->icon_score)<.94
       ||!box_valid(slot->icon_box)||!box_valid(band))return 0;
    int x0=RING_W,x1=-1,y0=RING_HH,y1=-1,count=0,last=-1;
    for(int x=cx-12;x<=cx+12;x++) {
        int column=0;
        for(int y=sy+68;y<=sy+89;y++) {
            int ink=(int)((observation->white[y][x/64]>>(x%64))&1);
            if(!ink)continue;
            /* An observed empty perimeter is required; clipped or joined
             * price ink is not complete positive support. */
            if(x==cx-12||x==cx+12||y==sy+68||y==sy+89)return 0;
            column=1;count++;
            if(x<x0)x0=x;
            if(x>x1)x1=x;
            if(y<y0)y0=y;
            if(y>y1)y1=y;
        }
        if(column) {
            /* The existing price grouping allows at most three empty
             * columns between digits, rather than joining two prices. */
            if(last>=0&&x-last>4)return 0;
            last=x;
        }
    }
    if(count<18||y1-y0+1>9)return 0;
    int32_t price[4]={x0,y0,x1-x0+1,y1-y0+1};
    if(!box_valid(price)||abs((slot->icon_box[0]*2+slot->icon_box[2])-(x0+x1+1))>16
       ||(slot->icon_box[0]<price[0]+price[2]&&price[0]<slot->icon_box[0]+slot->icon_box[2]
          &&slot->icon_box[1]<price[1]+price[3]&&price[1]<slot->icon_box[1]+slot->icon_box[3]))return 0;
    memcpy(box,price,sizeof(price));return 1;
}
static int image_price_promotion(const RingObservation *observation,const NG2RingOptions *options,NG2RingResult *result) {
    if(result->outcome!=NG2_RING_CANDIDATE)return NG2_RING_OK;
    for(int pass=0;pass<=result->row_count;pass++) {
        int r=pass<result->row_count?pass:-1;
        int count=r<0?result->partial_count:3;
        for(int s=0;s<count;s++) {
            NG2RingSlot *slot=r<0?&result->partial[s]:&result->rows[r].slots[s];int32_t price[4];
            if(!image_price_witness(observation,slot,price))continue;
            NG2RingCoverage *out=&result->certificate;memset(out,0,sizeof(*out));
            int index=r<0?0:s;
            out->layout_version=1;out->policy_version=NG2_RING_IMAGE_PRICE_POLICY;out->row_index=r;
            out->accepted_rows=r<0?0:1;out->observed_items=out->observed_prices=1;
            out->row[0]=r<0?slot->cx:result->rows[r].left;out->row[1]=slot->sy;
            memcpy(out->item_boxes[index],slot->icon_box,sizeof(slot->icon_box));
            memcpy(out->price_boxes[index],price,sizeof(price));
            slot->outcome=NG2_RING_TARGET;
            result->outcome=NG2_RING_TARGET;result->reason=NG2_RING_ICON_ONLY;
            result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
            result->selected_row=r;result->selected_partial=r<0?s:-1;
            if(r>=0) {
                result->rows[r].outcome=NG2_RING_TARGET;result->rows[r].reason=NG2_RING_ICON_ONLY;
            }
            return checkpoint(options,result);
        }
    }
    return checkpoint(options,result);
}
static void item_witness(const unsigned char *rgba,const NG2RingRow *row,NG2RingCoverage *out) {
    unsigned char mask[180*67]={0};uint16_t queue[180*67];int height=out->strip_box[3];
    int prefix[181*68]={0};
    for(int s=0;s<3;s++) {
        int cx=row->left+36*s,count=0;
        for(int y=row->sy+24;y<row->sy+66;y++)for(int x=cx-18;x<cx+18;x++) {
            const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
            count+=((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)>55;
        }
        out->observed_items+=count>=24;
    }
    for(int dy=0;dy<height;dy++)for(int dx=0;dx<180;dx++) {
        int x=out->strip_box[0]+dx,y=out->strip_box[1]+dy,known=0;
        for(int s=0;s<3;s++)known|=box_contains(out->item_boxes[s],x,y)
            ||box_contains(out->name_boxes[s],x,y)||box_contains(out->price_boxes[s],x,y);
        if(known)continue;
        const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
        if(((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)>55)mask[dy*180+dx]=1;
    }
    for(int y=0;y<height;y++) {
        int row_total=0;
        for(int x=0;x<180;x++) {
            row_total+=mask[y*180+x];
            prefix[(y+1)*181+x+1]=prefix[y*181+x+1]+row_total;
        }
    }
    int local_item=0;
    /* The existing 35x42 / 24 bright-pixel item-presence contract also catches
     * disconnected sprite fragments. Widely separated floor/AA specks do not
     * combine into an invented fourth item across the whole shop strip. */
    for(int y=0;y+42<=height&&!local_item;y++)for(int x=0;x+35<=180;x++) {
        int count=prefix[(y+42)*181+x+35]-prefix[y*181+x+35]
            -prefix[(y+42)*181+x]+prefix[y*181+x];
        if(count>=24){local_item=1;break;}
    }
    for(int at=0;at<180*height;at++)if(mask[at]) {
        int head=0,tail=0;mask[at]=0;queue[tail++]=(uint16_t)at;
        while(head<tail) {
            int position=queue[head++],x=position%180,y=position/180;
            int neighbours[4]={x?position-1:-1,x+1<180?position+1:-1,y?position-180:-1,y+1<height?position+180:-1};
            for(int k=0;k<4;k++)if(neighbours[k]>=0&&mask[neighbours[k]]) {
                mask[neighbours[k]]=0;queue[tail++]=(uint16_t)neighbours[k];
            }
        }
        out->unmatched_items+=tail>=24;
    }
    if(local_item&&!out->unmatched_items)out->unmatched_items=1;
}
/* Policy2 searches only the requested target. The supported normal 1-1 shop
 * has three 36px offer cells; one cell of observed floor on each side forms
 * B=[left-54,sy+24,180,67]. Every integer top-left of EVERY canonical primary
 * template wholly contained in B is visited. This is not arbitrary-world
 * absence, and no product name/catalog identity is needed for a negative. */
static double binary_pose_bound(const unsigned char *rgba,const Sprite *sp,int x,int y) {
    double count=sp->count,dark=sp->dark_count;
    int32_t total=0,square=0,cross=0,dot=0;
    uint16_t sums[344];unsigned char greens[344];
    for(int k=0;k<sp->count;k++) {
        const Bright *p=&sp->bright[k];const unsigned char *q=rgba+4*((size_t)(y+p->dy)*RING_W+x+p->dx);
        int v=q[0]+q[1]+q[2];sums[k]=(uint16_t)v;greens[k]=q[1];
        dot+=q[0]*p->r+q[1]*p->g+q[2]*p->b;
        total+=v;square+=v*v;cross+=v*(p->r+p->g+p->b);
    }
    double product=probe_mul(probe_sub(square,probe_div((double)((int64_t)total*total),count)),sp->target_var);
    double norm=probe_sqrt(product>0.0?product:0.0);
    double shape=probe_div(probe_sub(cross,probe_div((double)((int64_t)total*sp->target_sum),count)),norm>9.0?norm:9.0);
    if(shape<0.0)shape=0.0;
    double value=probe_mul(probe_add(probe_div(probe_mul(.55,count),count),probe_mul(.45,shape)),
                           probe_add(.80,probe_div(probe_mul(.20,dark),dark)));
    if(value>=.799999999) {
        int outline=0,possible=0;
        for(int k=0;k<sp->dark_count;k++) {
            const Dark *p=&sp->dark[k];const unsigned char *q=rgba+4*((size_t)(y+p->dy)*RING_W+x+p->dx);
            outline+=q[0]+q[1]+q[2]<144;
        }
        double gain=probe_div(dot,sp->energy);if(gain<.37)gain=.37;if(gain>1.3)gain=1.3;
        double limit=probe_add(probe_mul(3.0,probe_add(13.0,probe_mul(15.0,gain))),1e-9);
        for(int k=0;k<sp->count;k++) {
            const Bright *p=&sp->bright[k];
            possible+=fabs(probe_sub(sums[k],probe_mul(gain,p->r+p->g+p->b)))<limit
                &&fabs(probe_sub(greens[k],probe_mul(gain,p->g)))<limit;
        }
        value=probe_mul(probe_add(probe_div(probe_mul(.55,possible),count),probe_mul(.45,shape)),
                         probe_add(.80,probe_div(probe_mul(.20,outline),dark)));
    }
    value=probe_add(value,1e-12);return ng2_ring_round9(value<1.0?value:1.0);
}
typedef struct {int cx,sy,ready;double maximum;int32_t pose[4];} NG2BinaryProbe;
/* Exact bound memoization belongs only to one new-policy pixel invocation.
 * A miss evaluates the unchanged function; visits and clock checks remain. */
typedef struct {
    int x0,y0,width,height;
    size_t area;
    double *values;
    unsigned char *valid;
} NG2BoundCache121;
static double bound121(const unsigned char *rgba,const Sprite *sp,size_t sprite,int x,int y,NG2BoundCache121 *cache) {
    if(!cache||!cache->values||!cache->valid||sprite>=sizeof(sprites)/sizeof(sprites[0])
       ||x<cache->x0||y<cache->y0||x-cache->x0>=cache->width||y-cache->y0>=cache->height)
        return binary_pose_bound(rgba,sp,x,y);
    size_t at=sprite*cache->area+(size_t)(y-cache->y0)*cache->width+(size_t)(x-cache->x0);
    if(cache->valid[at])return cache->values[at];
    double value=binary_pose_bound(rgba,sp,x,y);cache->values[at]=value;cache->valid[at]=1;return value;
}
/* The target search of one row: every sprite pose in the strip against the
 * 30 exact probes. A NULL cache evaluates every bound directly. */
static int binary_primary_search(const unsigned char *rgba,const NG2RingOptions *options,
                                 NG2RingResult *result,NG2RingRow *row,
                                 NG2BoundCache121 *cache) {
    NG2BinaryProbe probes[30];NG2RingSlot cells[5];int count=0,status;
    memset(cells,0,sizeof(cells));
    for(int cell=0;cell<5;cell++) {
        int cx=row->left+36*(cell-1);NG2RingSlot *slot=&cells[cell];
        slot->cx=cx;slot->sy=row->sy;slot->slot=cell>0&&cell<4?cell-1:0;
        slot->kind=NG2_RING_GENERIC_NON_TARGET;slot->outcome=NG2_RING_NON_TARGET;
        int32_t box[4]={cx-18,row->sy+24,36,67};memcpy(slot->non_target_icon_box,box,sizeof(box));
        for(int dy=0;dy<=6;dy+=6)for(int dx=-16;dx<=16;dx+=16)
            probes[count++]=(NG2BinaryProbe){cx+dx,row->sy+dy,0,0.0,{0}};
    }
    for(size_t s=0;s<sizeof(sprites)/sizeof(sprites[0]);s++) {
        const Sprite *sp=&sprites[s];
        uint32_t xmasks[180]={0},ymasks[68]={0};
        int mask_x0=row->left-54,mask_y0=row->sy+24;
        {
            int mask_x1=row->left+126-sp->width,mask_y1=row->sy+91-sp->height;
            if(mask_x1-mask_x0>=180||mask_y1-mask_y0>=68)return NG2_RING_KERNEL;
            /* Exact separable forms of the original inclusive30probe tests.
             * Ready state is read only below, in the same ascending probe order. */
            for(int mx=mask_x0;mx<=mask_x1;mx++)for(int p=0;p<30;p++)
                if(mx>=probes[p].cx-sp->width/2-8&&mx<=probes[p].cx-sp->width/2+8)
                    xmasks[mx-mask_x0]|=UINT32_C(1)<<p;
            for(int my=mask_y0;my<=mask_y1;my++)for(int p=0;p<30;p++)
                if(my>=probes[p].sy+24&&my<=probes[p].sy+57)
                    ymasks[my-mask_y0]|=UINT32_C(1)<<p;
        }
        for(int y=row->sy+24;y<=row->sy+91-sp->height;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=row->left-54;x<=row->left+126-sp->width;x++) {
                int cell=(x+sp->width/2-(row->left-54))/36;
                if(cell<0||cell>=5)return NG2_RING_KERNEL;
                double bound=bound121(rgba,sp,s,x,y,cache);int cached=-1;
                {
                    uint32_t members=xmasks[x-mask_x0]&ymasks[y-mask_y0];
                    while(members) {
                        int p=__builtin_ctz(members);members&=members-1;
                        if(cached<0||probes[p].ready)cached=p;
                        if(probes[p].ready)break;
                    }
                }
                if(cached<0)return NG2_RING_KERNEL;
                NG2BinaryProbe *probe=&probes[cached];
                if(bound>=.80&&!probe->ready) {
                    if((status=checkpoint(options,result)))return status;
                    if(ring_icon(rgba,RING_RGBA,probe->cx,probe->sy,0,NULL,&probe->maximum,probe->pose))return NG2_RING_KERNEL;
                    probe->maximum=ng2_ring_round9(probe->maximum<1.0?probe->maximum:1.0);probe->ready=1;
                    if((status=checkpoint(options,result)))return status;
                }
                if(probe->ready&&probe->maximum<bound)bound=probe->maximum;
                if(bound>=.80) {
                    int at=result->partial_count<NG2_RING_MAX_PARTIAL?result->partial_count++:0;
                    NG2RingSlot *evidence=&result->partial[at];memset(evidence,0,sizeof(*evidence));
                    evidence->cx=probe->cx;evidence->sy=probe->sy;evidence->icon_score=probe->maximum;
                    evidence->icon_upper_bound=probe->maximum;evidence->icon_score_exact=1;
                    evidence->outcome=NG2_RING_CANDIDATE;memcpy(evidence->icon_box,probe->pose,sizeof(probe->pose));
                    result->selected_partial=at;result->selected_row=-1;
                    result->outcome=NG2_RING_CANDIDATE;result->reason=NG2_RING_ICON_ONLY;
                    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;return NG2_RING_OK;
                }
                NG2RingSlot *slot=&cells[cell];
                if(bound>slot->icon_upper_bound||!slot->icon_box[2]) {
                    slot->icon_score=slot->icon_upper_bound=bound;
                    int32_t pose[4]={x,y,sp->width,sp->height};memcpy(slot->icon_box,pose,sizeof(pose));
                }
            }
        }
    }
    for(int s=0;s<3;s++)row->slots[s]=cells[s+1];
    result->partial_count=2;result->partial[0]=cells[0];result->partial[1]=cells[4];
    return checkpoint(options,result);
}
/* Policy3 is a separate finite normal-shop layout proof. Pixel identities of
 * SHOP or the singer are not authority here. All target pixels remain intact;
 * the exact policy2 dense sweep and word veto are used without a text mask. */
static int structural_cell(int pixel,int origin,int *cell) {
    int delta=pixel-origin,whole=delta/36,remainder=delta%36;
    if(remainder==18||remainder==-18)return 0;
    if(remainder>18)whole++;else if(remainder<-18)whole--;
    *cell=whole;return 1;
}
static int structural_face(const NG2RingSign *face,int cx,int sy) {
    int32_t roi[4]={cx-18,sy-20,36,40};
    int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
    return box_valid(roi)&&box_valid(box)&&box[2]>=18&&box[2]<=36&&box[3]>=16&&box[3]<=40
        &&face->count>=150&&face->count<=box[2]*box[3]
        &&box[0]>=roi[0]&&box[1]>=roi[1]&&box[0]+box[2]<=roi[0]+36&&box[1]+box[3]<=roi[1]+40
        &&abs(face->cx-cx)<=2&&abs(face->sy-sy)<=2
        &&abs(box[0]+box[2]/2-cx)<=2&&abs(box[1]+box[3]/2-sy)<=2;
}
/* TEST167 (FR-167-RING-PRICE-ROW): the row search asks the image judgement's
 * question with the image judgement's rule (TEST164). At the place of a
 * whole SHOP sign, on either side of it, three lit goods whose evidence is
 * in view (ng2_goods_row_seen) and whose prices make the one price row
 * (ng2_goods_price_row: the ordinary prices on one band, at most one, a
 * chest's, lower) are a row, for any number of signs. The lit test is the
 * kernel's and the image judgement's (24 pixels above luma 55 in each item
 * area). Before, a chest's lower price was read only with exactly one sign
 * in view, by a whole-screen search of its own (FR-117), so a chest seen
 * with both signs made no row and the shop stayed undecided (TEST166
 * e8279711). The places come in the order of the signs (the larger first),
 * each once (two measurements of one position are one place, TEST170).
 * Geometry only: a row is where the goods are searched, never a statement
 * that the target is absent.
 * TEST168 (FR-168-PRICE-INK-ROWS): a whole sign's box is 29 or 30 rows high,
 * as the one-sign proof reads it; the received signs are 30 rows more often
 * than 29, and with 29 alone the bottom-row shop of TEST159 da867cbe (signs
 * of 30 rows) offered no place. */
static int price_rule_rows(const unsigned char *rgba,const NG2RingSign signs[12],int sign_count,
                           int place[NG2_RING_MAX_ROWS][2]) {
    int count=0;
    for(int i=0;i<sign_count;i++) {
        int high=signs[i].y1-signs[i].y0;
        if(high<29||high>30||signs[i].x1-signs[i].x0>36)continue;
        for(int side=0;side<2;side++) {
            int left=signs[i].cx-72*side,sy=signs[i].sy,known=0,lit=1;
            if(left<18||left+72>=878||sy+24<0||sy+92>RING_HH
               ||!structural_face(&signs[i],left+72*side,sy))continue;
            /* TEST170 (FR-166-ROW-ONCE): a sign's face measures a pixel
             * narrower in some frames (e8279711 capture 112: 29 columns for
             * 30), so the same row comes from its two signs a pixel apart.
             * Two measurements within the sign-position bound used above and
             * by the sign-pair tests (2 pixels) are one place; the first
             * (the larger sign's) is kept. */
            for(int r=0;r<count;r++)known|=abs(place[r][0]-left)<=2&&abs(place[r][1]-sy)<=2;
            if(known)continue;
            for(int s=0;s<3&&lit;s++) {
                int bright=0;
                for(int y=sy+24;y<sy+66;y++)for(int x=left+36*s-17;x<left+36*s+18;x++) {
                    const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
                    bright+=((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)>55;
                }
                lit=bright>=24;
            }
            if(!lit||!ng2_goods_row_seen(rgba,(size_t)RING_W*4,left,sy)
               ||!ng2_goods_price_row(rgba,(size_t)RING_W*4,left,sy))continue;
            if(count<NG2_RING_MAX_ROWS){place[count][0]=left;place[count][1]=sy;count++;}
        }
    }
    return count;
}
/* A discovered row takes a previously scored identical positive domain where
 * present; a temporary closed-body identity must not overwrite it. */
static int adopt_row(const unsigned char *rgba,const NG2RingOptions *options,NG2RingResult *result,int index,int left,int sy) {
    NG2RingRow row={0};row.left=left;row.sy=sy;
    for(int s=0;s<3;s++) {
        int reused=0;
        for(int p=0;p<result->partial_count;p++)if(result->partial[p].cx==left+36*s
            &&result->partial[p].sy==sy){row.slots[s]=result->partial[p];reused=1;break;}
        if(!reused){int status=score_slot(rgba,left+36*s,sy,s,options,result,&row.slots[s]);if(status)return status;}
        row.slots[s].slot=s;
    }
    result->rows[index]=row;
    return NG2_RING_OK;
}
/* Rows the kernel's common price window did not find: by the one price-row
 * rule at every whole SIGN (TEST167). Only positive searches are added: no
 * row or partial search is replaced and sy is never shifted. */
static int price_rows(const unsigned char *rgba,const NG2RingSign signs[12],int sign_count,
                      const NG2RingOptions *options,NG2RingResult *result) {
    int status,place[NG2_RING_MAX_ROWS][2];
    if(result->row_count)return NG2_RING_OK;
    int found=price_rule_rows(rgba,signs,sign_count,place);
    for(int r=0;r<found;r++)
        if((status=adopt_row(rgba,options,result,r,place[r][0],place[r][1])))return status;
    result->row_count=found;
    return checkpoint(options,result);
}
/* The target search of every row of the goods (a row may be read twice, up to
 * 6 px apart), its five cells each. The pose bounds are kept for this search. */
static int sweep_rows(const unsigned char *rgba,const NG2RingOptions *options,NG2RingResult *result,
                      int count,NG2RingSlot beyond[2][2]) {
    int x0=RING_W,y0=RING_HH,x1=0,y1=0,status=NG2_RING_OK;
    for(int r=0;r<count;r++) {
        const NG2RingRow *row=&result->rows[r];
        if(row->left-54<x0)x0=row->left-54;
        if(row->sy+24<y0)y0=row->sy+24;
        if(row->left+126>x1)x1=row->left+126;
        if(row->sy+91>y1)y1=row->sy+91;
    }
    NG2BoundCache121 cache={.x0=x0,.y0=y0,.width=x1-x0,.height=y1-y0};
    if(count<1||count>2||cache.width<1||cache.width>184||cache.height<1||cache.height>87)return NG2_RING_KERNEL;
    cache.area=(size_t)cache.width*(size_t)cache.height;
    size_t total=cache.area*(sizeof(sprites)/sizeof(sprites[0]));
    cache.values=malloc(total*sizeof(*cache.values));cache.valid=calloc(total,1);
    if(!cache.values||!cache.valid){free(cache.values);free(cache.valid);cache.values=NULL;cache.valid=NULL;}
    for(int r=0;r<count&&!status&&result->outcome==NG2_RING_UNKNOWN;r++) {
        status=binary_primary_search(rgba,options,result,&result->rows[r],&cache);
        beyond[r][0]=result->partial[0];beyond[r][1]=result->partial[1];
    }
    free(cache.values);free(cache.valid);return status;
}
static int proof_score(double value,double lower){return isfinite(value)&&value>=lower&&value<=1.000001;}
static int binary_no_candidate(const NG2RingSlot *slot) {
    return slot->outcome!=NG2_RING_TARGET&&slot->outcome!=NG2_RING_CANDIDATE&&slot->outcome<=NG2_RING_NON_TARGET
        &&!slot->word_present&&proof_score(slot->icon_score,0.0)&&proof_score(slot->icon_upper_bound,0.0)
        &&slot->icon_upper_bound<.80&&slot->icon_score<=slot->icon_upper_bound;
}
/* TEST147 (policy 24): absence of the target from visible evidence only.
 * It runs once every scene-specific proof has left the result UNKNOWN. The
 * physical row is the kernel's row (and its aliases within 2 px across and
 * 6 px down); one full SHOP face with its glyph, at the row's left or right
 * sign place, ties it to the normal 1-1 shop, and every listed sign
 * component lies in one of the row's two sign places or wholly in one offer
 * cell. The scene holds
 * exactly the row's three ITEM cells with their exact protected halo; what
 * the cells under and beside them read is no evidence (TEST155).
 *
 * Pixels an overlay may hide (ng2_overlay_unseen_hit: the fixed overlays
 * and the beat marker band) are never evidence: the item area of
 * every searched cell (the three goods and the two cells beyond them) must
 * be clear of them, so a target drawn in any of those cells is fully seen.
 * The 180x67 strip is only the search area of the exact policy2 sweep; a
 * pose in it that reaches hidden pixels cannot hold a target of this row.
 *
 * Item names are not shown (the user's game setting since TEST148 lap 4):
 * white over an icon is that item's own pixels or something drawn over it,
 * and the fill rule (visible_cover152) keeps the proof open where such
 * pixels could hide the target. A shop always holds three items (user,
 * 2026-12-13), and the
 * row's three items are proven by their three prices (the shared price-row
 * rule): every shop item is sold with its price. So the cells beyond the row
 * cannot hold a fourth item, lit or not (TEST148: an unlit right end beside
 * the door, 3b91ed43 captures 289/290); they must only show no item pixels
 * and, where the price place below is visible, no price. */
static int visible_frame147(const int32_t b[4]) {
    return b[2]>0&&b[3]>0&&b[0]>=0&&b[1]>=0&&b[0]<=RING_W-b[2]&&b[1]<=RING_HH-b[3];
}
static int visible_seen147(const int32_t b[4]) {
    return visible_frame147(b)&&!ng2_overlay_unseen_hit(b[0],b[1],b[0]+b[2],b[1]+b[3]);
}
static int visible_scene147(const NG2Scene *s,int left,int sy,int *ax,int *ay) {
    int gold=0;
    if(!s||s->abi_version!=NG2_ABI_VERSION||s->struct_size!=sizeof(*s)||s->state!=NG2_FLOOR
       ||s->goods!=NG2_GOODS_VISIBLE||(s->gold_state!=NG2_GOLD_CANDIDATE&&s->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!structural_cell(left,448,ax)||!structural_cell(sy+48,207,ay)
       ||*ax-1< -11||*ax+3>11||*ay-1< -5||*ay+1>4)return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++) {
        int x=i%23-11,y=i/23-5;
        int item=y==*ay&&x>=*ax&&x<=*ax+2;
        int halo=(y==*ay&&x>=*ax-1&&x<=*ax+3)||((y==*ay-1||y==*ay+1)&&x>=*ax&&x<=*ax+2);
        if((s->tiles[i]==NG2_TILE_ITEM)!=item||s->protected_cells[i]!=halo)return 0;
        gold+=s->tiles[i]==NG2_TILE_GOLD;
    }
    /* TEST155 (FR-155-HALO-READING, the user 2026-12-17): the cells under
     * the offers and at the ends of the row may read as anything but an
     * item (dark, covered, or settling: TEST154 8e515475 350, 9c97445d 248,
     * 22ca7858 122). The proof stands on the pixels of the row. */
    return gold>0;
}
/* The item areas of the five searched cells (two beyond the row). An offer
 * bobs about 6 px, so its area reaches the price rows (sy+68); a cell beyond
 * the row holds no offer (the three priced offers are the shop's stock,
 * TEST148) and shows no item pixels in its end box, so sy+65 suffices there. */
static int visible_cells_seen147(int left,int sy) {
    for(int cell=-1;cell<=3;cell++) {
        int32_t area[4]={left+36*cell-17,sy+24,35,cell>=0&&cell<=2?45:42};
        if(!visible_seen147(area))return 0;
    }
    int32_t strip[4]={left-54,sy+24,180,67};
    return visible_frame147(strip);
}
/* A dim target loses its bound once its gain falls below the .37 clamp. The
 * target ring's brightest pixel is 215 in the user's screenshot (below .47 of
 * it at gain .37); every lit offer in the received images reaches 118. Rows
 * sy+35.. hold every offer's lower part at every bob height. */
static int visible_lit147(const unsigned char *rgba,int cx,int sy) {
    for(int y=sy+35;y<sy+66;y++)for(int x=cx-17;x<cx+18;x++) {
        const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
        if(((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)>=100)return 1;
    }
    return 0;
}
static int visible_endcap147(const unsigned char *rgba,const RingObservation *o,int cx,int sy,NG2RingEndcap *out) {
    int32_t box[4]={cx-12,sy+36,25,25},price[4]={cx-11,sy+69,23,20};
    if(!visible_seen147(box)||!visible_frame147(price))return 0;
    *out=material_sample(rgba,box[0],box[1],25,25);
    out->floor_full=material_floor(*out);
    out->floor_upper=material_floor(material_sample(rgba,box[0],box[1],25,12));
    out->floor_lower=material_floor(material_sample(rgba,box[0],box[1]+12,25,13));
    for(int k=0;k<12;k++){int count=white_count(o,cx,sy,k);if(count>out->price_ink_count)out->price_ink_count=count;}
    return out->bright_count<24&&(!visible_seen147(price)||out->price_ink_count<18);
}
/* One full SHOP face with its glyph at the row's left or right sign place;
 * every listed sign component lies in one of the two sign places or wholly
 * in one offer cell (TEST152: a yellow offer such as the scroll is sign
 * coloured; the sweep, the fill rule and the item witness search its cell). */
static int visible_anchor147(const unsigned char *rgba,const NG2RingSign signs[12],int count,
                             int left,int sy,const NG2RingOptions *options,NG2RingResult *result,
                             NG2RingCoverage *w,int *anchored) {
    *anchored=0;
    for(int i=0;i<count;i++) {
        int placed=0;
        for(int k=0;k<3;k++){int ox=left+36*k;
            if(signs[i].x0>=ox-18&&signs[i].x1<=ox+18&&signs[i].y0>=sy+24&&signs[i].y1<=sy+91)placed=1;}
        for(int side=0;side<2;side++) {
            int cx=left+72*side;
            if(signs[i].x0>=cx-18&&signs[i].x1<=cx+18&&signs[i].y0>=sy-20&&signs[i].y1<=sy+20)placed=1;
            if(*anchored||abs(signs[i].cx-cx)>2||abs(signs[i].sy-sy)>2)continue;
            double iou=0.0,coverage=0.0;int32_t glyph[4];
            int status=relative_glyph_auth121(rgba,&signs[i],cx,sy,options,result,&iou,&coverage,glyph);
            if(status)return status;
            if(iou>=.94&&coverage>=.95) {
                int32_t face[4]={signs[i].x0,signs[i].y0,signs[i].x1-signs[i].x0,signs[i].y1-signs[i].y0};
                memcpy(w->board_boxes[side],face,sizeof(face));w->board_counts[side]=signs[i].count;
                memcpy(w->sign_boxes[side],glyph,sizeof(glyph));w->sign_iou[side]=iou;w->sign_coverage[side]=coverage;
                *anchored=1;
            }
        }
        if(!placed)w->unmatched_boards++;
    }
    return NG2_RING_OK;
}
static int visible_cell147(const NG2RingSlot *slot,int cx,int sy,int index) {
    if(slot->cx!=cx||slot->sy!=sy||slot->slot!=index||slot->kind!=NG2_RING_GENERIC_NON_TARGET
       ||slot->outcome!=NG2_RING_NON_TARGET||slot->icon_score_exact||!binary_no_candidate(slot)
       ||slot->icon_score!=slot->icon_upper_bound||slot->non_target_id||slot->ignored_container_id
       ||slot->non_target_conflict||slot->non_target_icon_score||slot->non_target_name_iou
       ||slot->non_target_name_coverage||slot->ignored_icon_score||slot->ignored_gold_iou
       ||slot->ignored_gold_coverage||slot->ignored_dark_iou||slot->ignored_dark_coverage)return 0;
    const int32_t *pose=slot->icon_box,*cell=slot->non_target_icon_box;
    if(!visible_frame147(pose)||!((pose[2]==32&&pose[3]==28)||(pose[2]==33&&pose[3]==28)
       ||(pose[2]==34&&pose[3]==29))||pose[0]+pose[2]/2<cx-18||pose[0]+pose[2]/2>=cx+18
       ||pose[1]<sy+24||pose[1]+pose[3]>sy+91
       ||cell[0]!=cx-18||cell[1]!=sy+24||cell[2]!=36||cell[3]!=67)return 0;
    for(int k=0;k<4;k++)if(slot->non_target_name_box[k]||slot->ignored_icon_box[k])return 0;
    return 1;
}
/* TEST152 review (P1-1), the fill rule: white or sign-yellow over an offer
 * may be that item's own pixels (the shovel's outline, the scroll of TEST151
 * lap 3) or something drawn over the target (an enemy such as a white
 * skeleton, the beat-skip text). The absence claim must hold with such
 * pixels at their worst (the TEST147 rule for pixels that may be hidden):
 * each is filled with the target's own value at the gain of the pose's other
 * pixels, and no target pose where an offer stands may then reach the
 * candidate bound .80. White is the observation's white (as price ink),
 * yellow the observation's sign colour, and a dark pixel within 2 px of
 * white is that white's outline. The item's own detail that the target does
 * not have (the scroll's writing) keeps its bound low. */
static int visible_cover_pixel152(const unsigned char *rgba,const RingObservation *o,int x,int y) {
    if((o->white[y][x/64]>>(x%64))&1)return 1;
    const unsigned char *p=rgba+4*((size_t)y*RING_W+x);int r=p[0],g=p[1],b=p[2];
    int green_limit=(r*1050+999)/1000;if(green_limit>255)green_limit=255;
    return r>57&&g>r*865/1000&&g<green_limit&&b<(g*240+999)/1000;
}
static double visible_filled_bound152(const unsigned char *rgba,const unsigned char *cover,int x0,int y0,
                                      int width,const Sprite *sp,int x,int y) {
    double count=sp->count,dark=sp->dark_count;
    int64_t dot=0,energy=0,total=0,square=0,cross=0,held_sum=0,held_square=0;int held=0;
    for(int k=0;k<sp->count;k++) {
        const Bright *p=&sp->bright[k];int px=x+p->dx,py=y+p->dy,t=p->r+p->g+p->b;
        if(cover[(py-y0)*width+px-x0]){held++;held_sum+=t;held_square+=(int64_t)t*t;continue;}
        const unsigned char *q=rgba+4*((size_t)py*RING_W+px);int v=q[0]+q[1]+q[2];
        dot+=q[0]*p->r+q[1]*p->g+q[2]*p->b;energy+=p->r*p->r+p->g*p->g+p->b*p->b;
        total+=v;square+=(int64_t)v*v;cross+=(int64_t)v*t;
    }
    for(int k=0;k<sp->dark_count;k++)held+=cover[(y+sp->dark[k].dy-y0)*width+x+sp->dark[k].dx-x0]!=0;
    if(!held)return 0.0;
    /* The held pixels take the target's own value at the other pixels' gain. */
    double gain=energy>0?probe_div((double)dot,(double)energy):1.0;if(gain<.37)gain=.37;if(gain>1.3)gain=1.3;
    double sum=probe_add((double)total,probe_mul(gain,(double)held_sum));
    double squares=probe_add((double)square,probe_mul(probe_mul(gain,gain),(double)held_square));
    double products=probe_add((double)cross,probe_mul(gain,(double)held_square));
    double product=probe_mul(probe_sub(squares,probe_div(probe_mul(sum,sum),count)),sp->target_var);
    double norm=probe_sqrt(product>0.0?product:0.0);
    double shape=probe_div(probe_sub(products,probe_div(probe_mul(sum,(double)sp->target_sum),count)),norm>9.0?norm:9.0);
    if(shape<0.0)shape=0.0;
    /* As binary_pose_bound: every pixel possible and outlined bounds the value. */
    if(probe_add(.55,probe_mul(.45,shape))<.799999999)return 0.0;
    double limit=probe_add(probe_mul(3.0,probe_add(13.0,probe_mul(15.0,gain))),1e-9);
    int possible=0,outline=0;
    for(int k=0;k<sp->count;k++) {
        const Bright *p=&sp->bright[k];int px=x+p->dx,py=y+p->dy;
        if(cover[(py-y0)*width+px-x0]){possible++;continue;}
        const unsigned char *q=rgba+4*((size_t)py*RING_W+px);
        possible+=fabs(probe_sub(q[0]+q[1]+q[2],probe_mul(gain,p->r+p->g+p->b)))<limit
            &&fabs(probe_sub(q[1],probe_mul(gain,p->g)))<limit;
    }
    for(int k=0;k<sp->dark_count;k++) {
        int px=x+sp->dark[k].dx,py=y+sp->dark[k].dy;
        if(cover[(py-y0)*width+px-x0]){outline++;continue;}
        const unsigned char *q=rgba+4*((size_t)py*RING_W+px);outline+=q[0]+q[1]+q[2]<144;
    }
    double value=probe_mul(probe_add(probe_div(probe_mul(.55,possible),count),probe_mul(.45,shape)),
                           probe_add(.80,probe_div(probe_mul(.20,outline),dark)));
    value=probe_add(value,1e-12);return ng2_ring_round9(value<1.0?value:1.0);
}
static int visible_cover152(const unsigned char *rgba,const RingObservation *observation,
                            const NG2RingOptions *options,NG2RingResult *result,
                            const NG2RingRow *rows,int count,int *open) {
    *open=1;
    int x0=RING_W,y0=RING_HH,x1=0,y1=0,items=0,status;
    for(int i=0;i<count;i++) {
        if(rows[i].sy+68>items)items=rows[i].sy+68;
        if(rows[i].left-54<x0)x0=rows[i].left-54;
        if(rows[i].sy+24<y0)y0=rows[i].sy+24;
        if(rows[i].left+126>x1)x1=rows[i].left+126;
        if(rows[i].sy+91>y1)y1=rows[i].sy+91;
    }
    int width=x1-x0,height=y1-y0;
    if(x0<0||y0<0||x1>RING_W||y1>RING_HH||width<1||width>184||height<1||height>87)return NG2_RING_KERNEL;
    unsigned char cover[184*87];
    /* Only the item area can hide the target (an offer bobs down to sy+68,
     * visible_cells_seen147); the prices below are the price witness's. */
    for(int dy=0;dy<height;dy++)for(int dx=0;dx<width;dx++)
        cover[dy*width+dx]=y0+dy<items&&visible_cover_pixel152(rgba,observation,x0+dx,y0+dy);
    /* A white overlay's dark outline (2 px, as the game draws white text such
     * as the beat-skip text) hides the pixels under it too. */
    for(int dy=0;dy<height;dy++)for(int dx=0;dx<width;dx++) {
        const unsigned char *p=rgba+4*((size_t)(y0+dy)*RING_W+x0+dx);
        if(cover[dy*width+dx]||y0+dy>=items||p[0]+p[1]+p[2]>=144)continue;
        for(int ny=dy-2;ny<=dy+2&&!cover[dy*width+dx];ny++)for(int nx=dx-2;nx<=dx+2;nx++) {
            int gx=x0+nx,gy=y0+ny;
            if(gx<0||gy<0||gx>=RING_W||gy>=RING_HH)continue;
            if((observation->white[gy][gx/64]>>(gx%64))&1){cover[dy*width+dx]=2;break;}
        }
    }
    /* Poses without such a pixel keep the sweep's result. */
    uint16_t prefix[185*88];uint64_t seen[sizeof(sprites)/sizeof(sprites[0])][87][3];
    memset(prefix,0,sizeof(prefix));memset(seen,0,sizeof(seen));
    for(int dy=0;dy<height;dy++) {
        int run=0;
        for(int dx=0;dx<width;dx++) {
            run+=cover[dy*width+dx]!=0;
            prefix[(dy+1)*(width+1)+dx+1]=(uint16_t)(prefix[dy*(width+1)+dx+1]+run);
        }
    }
    /* The target stands where an offer stands: centred on one of the three
     * offer cells of the anchored row (the cells beyond hold no offer,
     * TEST148; the row is anchored to 2 px), its top within the bob (sy+26
     * to sy+35 in the received images, TEST147) and 2 px either way. */
    for(int i=0;i<count;i++)for(int k=0;k<3;k++)for(size_t s=0;s<sizeof(sprites)/sizeof(sprites[0]);s++) {
        const Sprite *sp=&sprites[s];int cx=rows[i].left+36*k;
        if((status=checkpoint(options,result)))return status;
        for(int y=rows[i].sy+24;y<=rows[i].sy+37;y++)for(int x=cx-sp->width/2-2;x<=cx-sp->width/2+2;x++) {
            if(x<x0||y<y0||x+sp->width>x1||y+sp->height>y1)return NG2_RING_KERNEL;
            int ax=x-x0,ay=y-y0,bx=ax+sp->width,by=ay+sp->height;
            if((seen[s][ay][ax/64]>>(ax%64))&1)continue;
            seen[s][ay][ax/64]|=UINT64_C(1)<<(ax%64);
            if(!(prefix[by*(width+1)+bx]-prefix[ay*(width+1)+bx]-prefix[by*(width+1)+ax]+prefix[ay*(width+1)+ax]))continue;
            if(visible_filled_bound152(rgba,cover,x0,y0,width,sp,x,y)>=.80)return NG2_RING_OK;
        }
    }
    *open=0;return checkpoint(options,result);
}
static int visible_negative147(const NG2RingResult *result);
static int visible_coverage147(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingSign signs[12],int sign_count,const NG2RingOptions *options,
                               NG2RingResult *result) {
    if(!options||!options->scene||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage==NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>2)return NG2_RING_OK;
    NG2RingResult work=*result;NG2RingCoverage *w=&work.certificate;
    int selected=-1,anchored=0,ax=0,ay=0,status;
    for(int r=0;r<result->row_count&&selected<0;r++) {
        memset(w,0,sizeof(*w));
        status=visible_anchor147(rgba,signs,sign_count,result->rows[r].left,result->rows[r].sy,options,&work,w,&anchored);
        if(status){result->checks=work.checks;result->finished_ns=work.finished_ns;return status;}
        if(anchored&&!w->unmatched_boards)selected=r;
    }
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    /* The merchant above the middle offer is the other anchor (.94/.95). */
    for(int r=0;r<result->row_count&&selected<0;r++) {
        memset(w,0,sizeof(*w));
        status=visible_anchor147(rgba,signs,sign_count,result->rows[r].left,result->rows[r].sy,options,&work,w,&anchored);
        if(status||w->unmatched_boards){result->checks=work.checks;result->finished_ns=work.finished_ns;if(status)return status;continue;}
        memset(w,0,sizeof(*w));
        for(int p=0;p<R94_MERCHANT_COUNT;p++) {
            double score,coverage;int32_t pose[4];
            status=merchant_icon(rgba,result->rows[r].left+36,result->rows[r].sy,&r94_merchants[p],options,&work,&score,&coverage,pose);
            if(status){result->checks=work.checks;result->finished_ns=work.finished_ns;return status;}
            if(score>=.94&&coverage>=.95&&score>w->merchant_score) {
                w->merchant_score=score;w->merchant_coverage=coverage;memcpy(w->merchant_box,pose,sizeof(pose));
            }
        }
        const int32_t *m=w->merchant_box;
        if(w->merchant_score&&visible_seen147(m)&&m[2]==36&&m[3]==36&&m[0]>=result->rows[r].left+15
           &&m[0]<=result->rows[r].left+21&&m[1]>=result->rows[r].sy-39&&m[1]<=result->rows[r].sy-33)selected=r;
    }
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    if(selected<0)return NG2_RING_OK;
    const NG2RingRow base=result->rows[selected];
    if(!visible_scene147(options->scene,base.left,base.sy,&ax,&ay))return NG2_RING_OK;
    int n=result->row_count;NG2RingSlot beyond[2][2];memset(beyond,0,sizeof(beyond));
    for(int r=0;r<n;r++) {
        const NG2RingRow *row=&result->rows[r];int x,y;
        if(abs(row->left-base.left)>2||abs(row->sy-base.sy)>6||!visible_scene147(options->scene,row->left,row->sy,&x,&y)
           ||x!=ax||y!=ay||!visible_cells_seen147(row->left,row->sy))return NG2_RING_OK;
        work.rows[r]=*row;work.rows[r].word_slot=-1;
    }
    /* TEST152: item names are not shown (the user's game setting since
     * TEST148 lap 4, 2026-12-13). White over an icon is that item's own
     * pixels, judged by the sweep and the witnesses with the rest of the
     * icon, or something drawn over it, which the fill rule
     * (visible_cover152) judges; no name line is searched and the name
     * boxes stay empty. This replaces the TEST147 name proof with its
     * TEST149 glint and TEST152 empty-band exceptions. */
    work.row_count=n;work.partial_count=0;work.checks=result->checks;work.finished_ns=result->finished_ns;
    w->layout_version=NG2_RING_VISIBLE_EVIDENCE_LAYOUT;w->policy_version=w->board_mode=NG2_RING_VISIBLE_EVIDENCE_POLICY;
    w->accepted_rows=1;w->row_index=selected;w->row[0]=base.left;w->row[1]=base.sy;
    w->scene_state=options->scene->state;w->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)w->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    int32_t strip[4]={base.left-54,base.sy+24,180,67};memcpy(w->strip_box,strip,sizeof(strip));
    memset(w->name_boxes,0,sizeof(w->name_boxes));
    status=sweep_rows(rgba,options,&work,n,beyond);
    if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
    work.partial_count=0;
    for(int r=0;r<n;r++)for(int h=0;h<2;h++)work.partial[work.partial_count++]=beyond[r][h];
    /* The anchored row's cells beyond the offers; an alias is the same
     * physical row placed up to 6 px off, whose end boxes would reach above
     * the item area (policy22 also proves its ends on the first row only). */
    for(int side=0;side<2;side++)
        if(!visible_endcap147(rgba,observation,base.left+(side?108:-36),base.sy,&w->endcaps[side])) {
            result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
        }
    for(int k=0;k<3;k++)if(!visible_lit147(rgba,base.left+36*k,base.sy)) {
        result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
    }
    int open=1;
    status=visible_cover152(rgba,observation,options,&work,work.rows,n,&open);
    if(status||open){result->checks=work.checks;result->finished_ns=work.finished_ns;return status;}
    /* The three prices follow the shared price-row rule (TEST143), as for
     * policies 19/20: an unexplained or misplaced price keeps the row open. */
    price_witness(observation,&work.rows[selected],w);
    for(int s=0;s<3;s++)memcpy(w->item_boxes[s],work.rows[selected].slots[s].non_target_icon_box,sizeof(w->item_boxes[s]));
    item_witness(rgba,&work.rows[selected],w);w->non_target_items=3;
    work.coverage=NG2_RING_COVERAGE_COMPLETE;work.selected_row=selected;work.selected_partial=-1;
    if(w->observed_items!=3||w->observed_prices!=3||w->unmatched_prices||!visible_negative147(&work)) {
        result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
    }
    status=checkpoint(options,&work);*result=work;return status;
}
static int visible_negative147(const NG2RingResult *result) {
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>2
       ||result->selected_row<0||result->selected_row>=result->row_count||result->selected_partial!=-1
       ||result->partial_safe_no_positive||result->partial_count!=2*result->row_count)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *base=&result->rows[result->selected_row];
    if(w->policy_version!=NG2_RING_VISIBLE_EVIDENCE_POLICY||w->board_mode!=NG2_RING_VISIBLE_EVIDENCE_POLICY
       ||w->layout_version!=NG2_RING_VISIBLE_EVIDENCE_LAYOUT||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->row[0]!=base->left||w->row[1]!=base->sy
       ||w->observed_items!=3||w->non_target_items!=3||w->ignored_containers||w->observed_prices!=3
       ||w->unmatched_prices||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<1
       ||w->actual_gold_cells>NG2_TILE_COUNT)return 0;
    const int32_t *m=w->merchant_box;
    int merchant=m[0]||m[1]||m[2]||m[3]||w->merchant_score!=0.0||w->merchant_coverage!=0.0;
    if(merchant&&(!visible_seen147(m)||m[2]!=36||m[3]!=36||m[0]<base->left+15||m[0]>base->left+21
       ||m[1]<base->sy-39||m[1]>base->sy-33||!proof_score(w->merchant_score,.94)
       ||!proof_score(w->merchant_coverage,.95)))return 0;
    int32_t strip[4]={base->left-54,base->sy+24,180,67},ax,ay;
    if(memcmp(w->strip_box,strip,sizeof(strip))||!visible_frame147(strip)
       ||!structural_cell(base->left,448,&ax)||!structural_cell(base->sy+48,207,&ay)
       ||ax-1< -11||ax+3>11||ay-1< -5||ay+1>4)return 0;
    int anchors=0;
    for(int side=0;side<2;side++) {
        const int32_t *face=w->board_boxes[side],*glyph=w->sign_boxes[side];int cx=base->left+72*side;
        int empty=!face[0]&&!face[1]&&!face[2]&&!face[3];
        if(empty) {
            if(w->board_counts[side]||w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0)return 0;
            for(int k=0;k<4;k++)if(glyph[k])return 0;
            continue;
        }
        if(!box_valid(face)||face[2]<29||face[2]>30||face[3]<29||face[3]>30
           ||w->board_counts[side]<150||w->board_counts[side]>face[2]*face[3]
           ||abs(face[0]+face[2]/2-cx)>2||abs(face[1]+face[3]/2-base->sy)>2
           ||!box_valid(glyph)||glyph[0]<face[0]||glyph[1]<face[1]
           ||glyph[0]+glyph[2]>face[0]+face[2]||glyph[1]+glyph[3]>face[1]+face[3]
           ||!proof_score(w->sign_iou[side],.94)||!proof_score(w->sign_coverage[side],.95))return 0;
        anchors++;
    }
    if(anchors+merchant!=1)return 0;
    for(int k=0;k<3;k++)for(int j=0;j<4;j++)if(w->name_boxes[k][j])return 0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *alias=&result->rows[r];
        if(alias->word_slot!=-1||abs(alias->left-base->left)>2||abs(alias->sy-base->sy)>6
           ||!visible_cells_seen147(alias->left,alias->sy))return 0;
        for(int j=0;j<r;j++)if(result->rows[j].left==alias->left&&result->rows[j].sy==alias->sy)return 0;
        for(int s=0;s<3;s++)if(!visible_cell147(&alias->slots[s],alias->left+36*s,alias->sy,s))return 0;
        for(int h=0;h<2;h++)if(!visible_cell147(&result->partial[2*r+h],alias->left+(h?108:-36),alias->sy,0))return 0;
    }
    for(int side=0;side<2;side++) {
        const NG2RingEndcap *cap=&w->endcaps[side];int cx=base->left+(side?108:-36);
        int32_t box[4]={cx-12,base->sy+36,25,25},price[4]={cx-11,base->sy+69,23,20};
        /* TEST148: no item pixels and, where visible, no price; lit or not. */
        if(memcmp(cap->box,box,sizeof(box))||!visible_seen147(box)||!visible_frame147(price)
           ||cap->count!=625||cap->black_count<0||cap->black_count>625||cap->bright_count<0||cap->bright_count>=24
           ||cap->price_ink_count<0||cap->price_ink_count>23*20||(visible_seen147(price)&&cap->price_ink_count>=18)
           ||cap->r<0||cap->r>255||cap->g<0||cap->g>255||cap->b<0||cap->b>255)return 0;
    }
    int lower=-2;
    for(int s=0;s<3;s++) {
        const int32_t *price=w->price_boxes[s];int cx=base->left+36*s;
        if(!visible_seen147(price)||price[0]<cx-11||price[0]+price[2]>cx+12||price[1]<base->sy+69
           ||price[1]+price[3]>base->sy+89)return 0;
        if(memcmp(w->item_boxes[s],base->slots[s].non_target_icon_box,sizeof(w->item_boxes[s])))return 0;
    }
    return ng2_price_row_layout((const int32_t (*)[4])w->price_boxes,base->sy,&lower);
}
int ng2_ring_negative_certificate(const NG2RingResult *result){return visible_negative147(result);}
/* A clipped top shop can have no usable SIGN seed while its ITEM icon is
 * already clear below pause HUD. This finite fallback adds positives only;
 * its shifted kernel probe never supplies a board, price or negative row. */
static int partial_positive124(const unsigned char *rgba,
                             const NG2RingOptions *options,NG2RingResult *result,int signs) {
    if(!options||!options->scene
       ||options->scene->abi_version!=NG2_ABI_VERSION||options->scene->struct_size!=sizeof(NG2Scene)
       ||options->scene->state!=NG2_FLOOR||options->scene->goods!=NG2_GOODS_PARTIAL
       ||(options->scene->gold_state!=NG2_GOLD_CANDIDATE&&options->scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||result->status!=NG2_RING_OK||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE||result->row_count||result->partial_count
       ||result->selected_row!=-1||result->selected_partial!=-1||signs)return NG2_RING_OK;
    const NG2Scene *scene=options->scene;
    int found=0,gold=0,cx=0,base_sy=0,probe_sy=45-24;
    for(int i=0;i<NG2_TILE_COUNT;i++) {
        gold+=scene->tiles[i]==NG2_TILE_GOLD;
        if(scene->tiles[i]!=NG2_TILE_ITEM||scene->protected_cells[i]!=1)continue;
        int x=448+36*(i%23-11),sy=207+36*(i/23-5)-48;
        /* The ORIGINAL window must cross the top HUD edge. Already clear
         * lower rows and offscreen rows gain no new ITEM discovery here. */
        if(probe_sy-sy<=0||probe_sy-sy>6)continue;
        int eligible=1;
        for(size_t s=0;s<sizeof(sprites)/sizeof(sprites[0]);s++) {
            const Sprite *sp=&sprites[s];
            int x0=x-sp->width/2-8,last=x-sp->width/2+8;
            /* Every original horizontal pose intersects [429,465).
             * Its non-HUD poses are therefore exactly those at y>=45. */
            if(x0+sp->width<=429||last>=465||sy+24>=45||sy+57+sp->height<=45
               ||x0<0||last+sp->width>RING_W||probe_sy+24<0
               ||probe_sy+57+sp->height>RING_HH
               ||partial_hud(x0,probe_sy+24,last+sp->width,probe_sy+57+sp->height)) {
                eligible=0;break;
            }
        }
        if(eligible){if(++found>1)return NG2_RING_OK;cx=x;base_sy=sy;}
    }
    if(!gold||found!=1)return NG2_RING_OK;
    int potential=1,status,box[4]={0};double upper=0.0,score=0.0;
    if((status=checkpoint(options,result)))return status;
    status=candidate_probe(rgba,cx,probe_sy,options,result,&potential,&upper,box);
    if(status)return status;
    if(!potential)return NG2_RING_OK;
    if((status=checkpoint(options,result)))return status;
    if(ring_icon(rgba,RING_RGBA,cx,probe_sy,0,NULL,&score,box))return NG2_RING_KERNEL;
    score=ng2_ring_round9(score<1.0?score:1.0);
    if(score>=.80) {
        /* Publish a known positive before subsequent checkpoints, so the
         * existing late-result hint can retain it without adopting absence. */
        NG2RingSlot slot={0};slot.cx=cx;slot.sy=base_sy;slot.icon_score=score;
        slot.icon_score_exact=1;slot.icon_upper_bound=score;slot.outcome=NG2_RING_CANDIDATE;
        memcpy(slot.icon_box,box,sizeof(box));result->partial[0]=slot;result->partial_count=1;
        result->selected_partial=0;result->selected_row=-1;result->outcome=NG2_RING_CANDIDATE;
        result->reason=NG2_RING_ICON_ONLY;result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
        result->partial_safe_no_positive=0;
    }
    /* No name is searched (TEST155): the candidate stays a candidate. */
    return checkpoint(options,result);
}
int ng2_ring_assess_rgba(const unsigned char *rgba,size_t bytes,size_t stride,
                         const NG2RingOptions *options,NG2RingResult *result) {
    if (!result) return NG2_RING_INVALID;
    memset(result,0,sizeof(*result));
    result->abi=NG2_RING_ABI;result->size=sizeof(*result);
    result->status=NG2_RING_INVALID;result->selected_row=-1;result->selected_partial=-1;
    if(!rgba||bytes!=RING_RGBA||stride!=RING_W*4||fegetround()!=FE_TONEAREST
       ||!options||options->abi!=NG2_RING_ABI||options->size!=sizeof(*options)
       ||options->reserved||options->mode!=NG2_RING_MODE_TARGET_ONLY||options->fast!=1
       ||(options->deadline_ns&&!options->now_ns))return result->status;
    if(options->now_ns)result->started_ns=options->now_ns(options->context);
    result->finished_ns=result->started_ns;
    int status=checkpoint(options,result);
    if(status)goto done;
    for(int y=0;y<RING_HH;y++) {
        if((status=checkpoint(options,result)))goto done;
        for(int x=0;x<RING_W;x++)if(rgba[4*((size_t)y*RING_W+x)+3]!=255) {
            status=NG2_RING_INVALID;goto done;
        }
    }
    RingObservation observation;
    status=ring_observe(rgba,&observation);
    if(status) {status=status==-2?NG2_RING_ALLOCATION:NG2_RING_KERNEL;goto done;}
    if((status=checkpoint(options,result)))goto done;
    result->row_count=observation.count;
    for(int r=0;r<observation.count;r++) {
        NG2RingRow *row=&result->rows[r];
        row->left=observation.rows[r].left;row->sy=observation.rows[r].sy;
        for(int s=0;s<3;s++) {
            status=score_slot(rgba,row->left+36*s,row->sy,s,options,result,&row->slots[s]);
            if(status)goto done;
        }
    }
    NG2RingSign observed_signs[12];int sign_count=0;
    status=partial_slots(rgba,options,result,observed_signs,&sign_count);
    if(status)goto done;
    status=price_rows(rgba,observed_signs,sign_count,options,result);
    if(status)goto done;
    status=aggregate(result);
    if(!status)status=image_price_promotion(&observation,options,result);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)
        status=visible_coverage147(rgba,&observation,observed_signs,sign_count,options,result);
    if(!status)status=checkpoint(options,result);
    if(!status&&options->scene&&options->scene->abi_version==NG2_ABI_VERSION
       &&options->scene->struct_size==sizeof(NG2Scene)&&options->scene->state==NG2_FLOOR
       &&options->scene->goods==NG2_GOODS_PARTIAL) {
        result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
        result->partial_safe_no_positive=result->outcome==NG2_RING_UNKNOWN
            &&(result->partial_count>0||result->row_count>0);
    }
    if(!status)status=partial_positive124(rgba,options,result,sign_count);
    if(!status&&result->coverage==NG2_RING_COVERAGE_COMPLETE&&!ng2_ring_negative_certificate(result)) {
        /* TEST143: a producer claim that its own policy certificate rejects
         * is an unproved coverage, never a failed job and never absence.
         * The result stays UNKNOWN so the controller's safe continuations
         * (newer image, one observation step) remain available. */
        result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
        result->certificate.failure_flags|=NG2_RING_COV_CERTIFICATE;
    }
    if(!status&&result->coverage==NG2_RING_COVERAGE_COMPLETE) {
        result->outcome=NG2_RING_NEGATIVE;result->reason=NG2_RING_EXPOSED_TARGET_ABSENT;
        result->rows[result->selected_row].outcome=NG2_RING_NEGATIVE;
        result->rows[result->selected_row].reason=NG2_RING_EXPOSED_TARGET_ABSENT;
        status=checkpoint(options,result);
    }
done:
    result->status=(uint32_t)status;
    if(status) {
        result->outcome=NG2_RING_UNKNOWN;result->coverage=NG2_RING_COVERAGE_UNKNOWN;
        result->selected_row=-1;result->selected_partial=-1;
        result->partial_safe_no_positive=0;
    }
    return status;
}
