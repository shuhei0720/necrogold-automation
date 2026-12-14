/* Direct-RGBA aggregation over the canonical tools/ring_native kernel.
 * Pixel algorithms are copied byte-for-byte by apply_ngg2, not forked here. */
#include "NG2Ring.h"
#include "NG2ShopPriceGeometry.h"
#if __has_include("NG2RingKernel/ring.h")
#include "NG2RingKernel/ring.h"
#include "NG2RingKernel/features.h"
#include "NG2RingKernel/word_features.h"
#else
#include "../../../tools/ring_native/ring.h"
#include "../../../tools/ring_native/features.h"
#include "../../../tools/ring_native/word_features.h"
#endif
#include <string.h>
#include <math.h>
#include <fenv.h>
#include <stdlib.h>
#if __has_include("NG2RingBank.h")
#include "NG2RingBank.h"
#include "NG2RingCoverage.h"
#define NG2_HAS_RING_BANK 1
#else
#define NG2_HAS_RING_BANK 0
#endif

#if NG2_HAS_RING_BANK
/* BEGIN native-only closed red container105 generated numeric features */
#define R105_CLOSED_RED_SHA256 "d3d50c3668af86a057f37a0f32cadf92f0356b7a9d5a555bcb1460fe72915d68"
static const R94BankBright r105_red_closed_0_bright[] = {{6,3,89,41,24},{7,4,230,105,20},{19,4,112,40,19},{22,4,237,201,74},{5,5,203,107,35},{8,5,201,78,3},{14,5,210,95,28},{17,5,207,94,27},{20,5,232,94,7},{23,5,230,171,48},{26,5,202,83,17},{3,6,119,53,36},{6,6,240,93,7},{9,6,201,109,6},{12,6,244,179,77},{15,6,236,97,0},{18,6,242,94,0},{21,6,216,85,7},{24,6,243,224,108},{27,6,228,90,23},{4,7,241,96,3},{7,7,244,92,3},{10,7,209,138,17},{16,7,233,96,1},{19,7,245,88,6},{22,7,226,78,6},{28,7,207,91,20},{5,8,237,99,3},{8,8,226,94,13},{11,8,242,166,23},{14,8,219,86,0},{17,8,237,93,3},{20,8,236,92,1},{23,8,196,77,0},{29,8,203,96,25},{3,9,156,33,8},{6,9,239,90,3},{9,9,221,82,12},{12,9,242,222,101},{15,9,239,99,10},{18,9,238,93,2},{21,9,238,92,2},{24,9,216,98,4},{27,9,243,175,87},{4,10,169,33,6},{7,10,236,96,0},{10,10,211,84,12},{16,10,241,90,0},{19,10,241,92,0},{22,10,241,94,3},{25,10,204,143,27},{28,10,243,172,82},{5,11,158,23,3},{8,11,240,92,2},{11,11,184,86,0},{17,11,238,91,4},{20,11,238,90,4},{23,11,238,90,6},{26,11,245,241,52},{29,11,236,87,0},{3,12,124,18,14},{6,12,210,76,0},{9,12,251,107,4},{12,12,237,219,33},{15,12,247,118,14},{18,12,246,107,2},{21,12,246,107,2},{24,12,191,75,0},{30,12,242,115,20},{4,13,134,16,27},{7,13,220,84,6},{10,13,234,83,15},{13,13,248,227,113},{16,13,245,110,0},{19,13,245,112,2},{22,13,246,112,2},{25,13,203,135,21},{28,13,245,174,83},{5,14,132,19,12},{8,14,204,64,3},{11,14,147,30,0},{14,14,252,217,65},{17,14,203,60,2},{20,14,203,60,2},{23,14,194,59,6},{26,14,233,171,12},{29,14,195,55,0},{3,15,137,22,12},{6,15,136,13,16},{9,15,197,60,11},{12,15,229,141,0},{15,15,209,67,12},{18,15,204,53,2},{21,15,204,54,3},{24,15,138,18,11},{27,15,252,225,37},{30,15,200,60,19},{1,16,99,36,13},{4,16,135,23,14},{7,16,164,35,8},{10,16,165,42,21},{13,16,246,188,12},{16,16,200,53,2},{19,16,201,54,2},{22,16,210,52,7},{25,16,189,77,9},{28,16,226,149,44},{31,16,100,40,25},{2,17,196,84,16},{5,17,133,8,7},{8,17,207,60,2},{11,17,141,23,7},{14,17,250,221,40},{17,17,209,55,8},{20,17,201,48,0},{23,17,194,56,15},{26,17,252,159,10},{29,17,201,49,0},{3,18,204,66,4},{6,18,138,19,14},{9,18,169,31,6},{12,18,241,132,0},{15,18,213,66,10},{18,18,222,136,35},{21,18,226,154,42},{24,18,136,18,4},{27,18,255,217,49},{30,18,198,62,10},{4,19,198,68,6},{7,19,151,32,17},{10,19,138,41,37},{13,19,247,193,15},{16,19,171,53,20},{19,19,255,230,60},{22,19,228,156,55},{25,19,188,97,22},{28,19,230,153,47},{31,19,115,57,47},{5,20,214,80,8},{8,20,252,212,90},{14,20,251,233,36},{17,20,251,218,58},{20,20,255,234,20},{23,20,248,216,71},{26,20,254,242,112},{29,20,253,217,44},{6,21,218,101,0},{9,21,233,196,77},{12,21,253,214,30},{15,21,244,188,18},{18,21,249,210,21},{21,21,247,213,13},{24,21,242,189,89},{27,21,252,216,16},{30,21,246,189,16},{7,22,203,97,0},{10,22,220,154,7},{13,22,232,154,0},{16,22,224,136,2},{19,22,253,191,9},{22,22,237,168,13},{25,22,217,152,17},{28,22,231,155,13},{31,22,227,132,7},{5,23,98,30,28},{20,23,255,204,20},{18,24,110,78,26},{21,24,121,84,34},{7,25,131,23,16},{16,25,129,23,14},{8,26,145,18,11},{14,26,252,194,61},{17,26,136,22,21},{20,26,106,30,24},{23,26,117,28,33},{26,26,251,177,27},{29,26,136,12,14},{12,27,104,57,12},{27,27,124,79,25}};
static const R94BankDark r105_red_closed_0_dark[] = {{0,0},{7,0},{14,0},{21,0},{28,0},{35,0},{5,1},{12,1},{19,1},{33,1},{3,2},{10,2},{17,2},{24,2},{31,2},{1,3},{15,3},{13,4},{27,4},{34,4},{2,6},{30,6},{0,7},{35,7},{33,8},{1,10},{34,11},{32,12},{2,13},{0,14},{35,14},{33,15},{34,18},{32,19},{2,20},{33,22},{10,23},{24,23},{31,23},{1,24},{20,25},{34,25},{4,26},{11,26},{32,26},{2,27},{0,28},{7,28},{14,28},{21,28},{28,28},{35,28},{5,29},{12,29},{19,29},{26,29},{33,29},{3,30},{10,30},{17,30},{24,30},{31,30},{1,31},{8,31},{15,31},{22,31},{29,31},{13,32},{20,32},{27,32},{34,32}};
static const R94BankIcon r105_red_closed_icons[] = {{36,33,179,71,r105_red_closed_0_bright,r105_red_closed_0_dark,INT32_C(10915665),INT32_C(59587),0x1.1a32de1f76b40p+21}};
static const uint64_t r105_red_closed_gold[][2] = {{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000180),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000600100),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000c01220),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000017803e00),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000001000c00),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000003002800),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001e007800),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000016001000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000006003000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000006001000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000056003000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001c007000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001c007000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001c007000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001c007000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001c7c7000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000001e7c7000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000007cfff1c0),UINT64_C(0x0000000000000000)},{UINT64_C(0x00000000ffffff80),UINT64_C(0x0000000000000000)},{UINT64_C(0x00000001ffffff00),UINT64_C(0x0000000000000000)},{UINT64_C(0x00000000007c0000),UINT64_C(0x0000000000000000)},{UINT64_C(0x00000000003c0000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000000e007000),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000000c007000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000000000000),UINT64_C(0x0000000000000000)}};
static const uint64_t r105_red_closed_dark[][2] = {{UINT64_C(0x0000000ffc3fffff),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000ff0bfffff),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000effffffff),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000edf07f83f),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000ffe07f817),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000c2000000e),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000fc0000006),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000fc0000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x00000007c0000006),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000006),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000001),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000001),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000001),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000001),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f00000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x000000060000000f),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000600000006),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000600000007),UINT64_C(0x0000000000000000)},{UINT64_C(0x00000007ff81ffc7),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f81000c07),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f013c080f),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f0100081f),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000f81000c3f),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000fffffffff),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000ffffffffd),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000ffffffffd),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000fffffffff),UINT64_C(0x0000000000000000)},{UINT64_C(0x0000000e3fffff0f),UINT64_C(0x0000000000000000)}};
static const R94ContainerShape r105_red_closed_shape = {36,33,189,505,r105_red_closed_gold,r105_red_closed_dark};
static const R94BankEntry r105_red_closed_entry = {11,"閉じた赤色宝箱",r105_red_closed_icons,1,0,0,0,0,R94_BANK_IGNORED_CONTAINER,&r105_red_closed_shape};
/* END native-only closed red container105 generated numeric features */

#endif

const char *ng2_ring_classifier_version(void) { return "ngg2-ring-assessment-095-v1"; }
const char *ng2_ring_feature_sha256(void) { return ring_feature_sha256(); }
const char *ng2_ring_bank_sha256(void) {
#if NG2_HAS_RING_BANK
    return R94_BANK_SHA256;
#else
    return "";
#endif
}
const char *ng2_ring_coverage_sha256(void) {
#if NG2_HAS_RING_BANK
    return R94_COVERAGE_SHA256;
#else
    return "";
#endif
}
const char *ng2_ring_policy_version(void){return "exposed_cursering_v1";}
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
    return isfinite(slot->icon_score)&&slot->icon_score>=0.0&&slot->icon_score<=1.000001
        &&(slot->word_present==0||slot->word_present==1)
        &&(!slot->word_present||(isfinite(slot->word_iou)&&slot->word_iou>=0.0&&slot->word_iou<=1.0
             &&isfinite(slot->word_coverage)&&slot->word_coverage>=0.0&&slot->word_coverage<=1.0));
}
static int target_slot(const NG2RingSlot *slot) {
    return slot->icon_score>=.88&&slot->word_present&&slot->word_iou>=.82&&slot->word_coverage>=.90;
}
static void round_slot(NG2RingSlot *slot) {
    slot->icon_score=ng2_ring_round9(slot->icon_score<1.0?slot->icon_score:1.0);
    if(slot->word_present) {
        slot->word_iou=ng2_ring_round9(slot->word_iou);
        slot->word_coverage=ng2_ring_round9(slot->word_coverage);
    }
    memset((unsigned char *)slot+offsetof(NG2RingSlot,non_target_id),0,
           sizeof(*slot)-offsetof(NG2RingSlot,non_target_id));
    slot->outcome=target_slot(slot)?NG2_RING_TARGET:
        slot->icon_score>=.80?NG2_RING_CANDIDATE:NG2_RING_UNKNOWN;
}
static int better_word(const NG2RingSlot *a,const NG2RingSlot *b) {
    if(target_slot(a)!=target_slot(b))return target_slot(a)>target_slot(b);
    if(a->word_iou!=b->word_iou)return a->word_iou>b->word_iou;
    if(a->word_coverage!=b->word_coverage)return a->word_coverage>b->word_coverage;
    return a->icon_score>b->icon_score;
}
int ng2_ring_aggregate(NG2RingResult *result) {
    if (!result) return NG2_RING_INVALID;
    result->status=NG2_RING_INVALID;
    result->outcome=NG2_RING_UNKNOWN;
    result->coverage=NG2_RING_COVERAGE_UNKNOWN;
    result->selected_row=-1;
    result->selected_partial=-1;
    result->reason=NG2_RING_NO_ROW;
    result->partial_safe_no_positive=0;
    memset(&result->certificate,0,sizeof(result->certificate));
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||fegetround()!=FE_TONEAREST
        ||result->row_count<0||result->row_count>NG2_RING_MAX_ROWS
        ||result->partial_count<0||result->partial_count>NG2_RING_MAX_PARTIAL)return NG2_RING_INVALID;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)
        if(!valid_slot(&result->rows[r].slots[s]))return NG2_RING_INVALID;
    for(int s=0;s<result->partial_count;s++)if(!valid_slot(&result->partial[s]))return NG2_RING_INVALID;
    double best_max=-1.0;
    for(int r=0;r<result->row_count;r++) {
        NG2RingRow *row=&result->rows[r];double maximum=0.0;
        row->word_slot=-1;
        for(int s=0;s<3;s++) {
            NG2RingSlot *slot=&row->slots[s];round_slot(slot);
            if(slot->icon_score>maximum)maximum=slot->icon_score;
            if(slot->icon_score>=.80&&slot->word_present&&(row->word_slot<0
                ||better_word(slot,&row->slots[row->word_slot])))row->word_slot=s;
        }
        row->outcome=row->word_slot>=0&&target_slot(&row->slots[row->word_slot])?
            NG2_RING_TARGET:maximum>=.80?NG2_RING_CANDIDATE:NG2_RING_UNKNOWN;
        row->reason=row->outcome==NG2_RING_TARGET?NG2_RING_ICON_AND_NAME:
            row->outcome==NG2_RING_CANDIDATE?NG2_RING_ICON_ONLY:NG2_RING_NO_TARGET_EVIDENCE;
        if(result->selected_row<0||row->outcome==NG2_RING_TARGET||maximum>best_max) {
            result->selected_row=r;best_max=maximum;
            result->outcome=row->outcome;result->reason=row->reason;
        }
        if(row->outcome==NG2_RING_TARGET)break;
    }
    for(int s=0;s<result->partial_count;s++) {
        NG2RingSlot *slot=&result->partial[s];round_slot(slot);
        if(result->outcome==NG2_RING_TARGET)continue;
        if(slot->outcome==NG2_RING_TARGET||slot->icon_score>best_max) {
            result->selected_partial=s;result->selected_row=-1;best_max=slot->icon_score;
            result->outcome=slot->outcome;
            result->reason=slot->outcome==NG2_RING_TARGET?NG2_RING_ICON_AND_NAME:
                slot->outcome==NG2_RING_CANDIDATE?NG2_RING_ICON_ONLY:NG2_RING_NO_TARGET_EVIDENCE;
        }
    }
    result->status=NG2_RING_OK;
    return NG2_RING_OK;
}
static int checkpoint(const NG2RingOptions *options,NG2RingResult *result) {
    result->checks++;
    if(options&&options->cancelled&&options->cancelled(options->context))return NG2_RING_CANCELLED;
    if(options&&options->now_ns) {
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
#if NG2_HAS_RING_BANK
static int image_price_witness(const RingObservation *observation,const NG2RingSlot *slot,int32_t box[4]);
static int binary_slot_word(const RingObservation *observation,int cx,int sy,
                            const NG2RingOptions *options,NG2RingResult *result,NG2RingSlot *slot);
#endif
static int score_slot(const unsigned char *rgba,const RingObservation *observation,
                      int cx,int sy,int index,const NG2RingOptions *options,
                      NG2RingResult *result,NG2RingSlot *slot) {
    RingWord word;int box[4]={cx-16,sy+24,33,28};double score=0.0,upper=0.0;int status,potential=1;
    if((status=checkpoint(options,result)))return status;
    if(options&&options->fast) {
        status=candidate_probe(rgba,cx,sy,options,result,&potential,&upper,box);
        if(status)return status;
    }
    if(potential) {
        status=ring_icon(rgba,RING_RGBA,cx,sy,options&&options->mode==1?1:0,NULL,&score,box);
        if(status)return NG2_RING_KERNEL;
        if(!(options&&options->fast))upper=score;
    } else score=upper;
    if((status=checkpoint(options,result)))return status;
    slot->cx=cx;slot->sy=sy;slot->slot=index;slot->icon_score=score;
    slot->icon_score_exact=(uint32_t)potential;slot->icon_upper_bound=upper;
    for(int k=0;k<4;k++)slot->icon_box[k]=box[k];
#if NG2_HAS_RING_BANK
    if(options&&options->mode==NG2_RING_MODE_TARGET_ONLY) {
        int32_t price[4];
        if(image_price_witness(observation,slot,price))return checkpoint(options,result);
        return binary_slot_word(observation,cx,sy,options,result,slot);
    }
#endif
    /* Raw word work is intentionally unconditional, even below .80 icon.
     * A geometrically empty name window remains an explicit null. */
    status=ring_word(observation,cx,sy,index,&word);
    if(status<0)return NG2_RING_KERNEL;
    if(!status) {
        slot->word_present=1;slot->word_iou=word.iou;slot->word_coverage=word.coverage;
        for(int k=0;k<4;k++)slot->word_box[k]=word.box[k];
    }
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
static int partial_slots(const unsigned char *rgba,const RingObservation *observation,
                         const NG2RingOptions *options,NG2RingResult *result,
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
        if((status=score_slot(rgba,observation,cx,sy,0,options,result,slot)))goto done;
    }
done:
    free(signs);free(queue);return status;
}
#if NG2_HAS_RING_BANK
static double bank_add(double a,double b){volatile double value=a+b;return value;}
static double bank_sub(double a,double b){volatile double value=a-b;return value;}
static double bank_mul(double a,double b){volatile double value=a*b;return value;}
static double bank_div(double a,double b){volatile double value=a/b;return value;}
static double bank_sqrt(double a){volatile double value=sqrt(a);return value;}
static int bank_min(int a,int b){return a<b?a:b;}
static int bank_max(int a,int b){return a>b?a:b;}
static unsigned bank_pop(uint64_t bits){return (unsigned)__builtin_popcountll(bits);}
typedef struct {uint64_t gold[RING_HH][RING_WORDS],dark[RING_HH][RING_WORDS];} NG2ContainerMasks;
static void bank_window(const uint64_t row[RING_WORDS],int x,int width,uint64_t bits[2]) {
    int word=x/64,shift=x%64;
    bits[0]=row[word]>>shift;bits[1]=word+1<RING_WORDS?row[word+1]>>shift:0;
    if(shift) {
        if(word+1<RING_WORDS)bits[0]|=row[word+1]<<(64-shift);
        if(word+2<RING_WORDS)bits[1]|=row[word+2]<<(64-shift);
    }
    if(width<=64) {if(width<64)bits[0]&=(UINT64_C(1)<<width)-1;bits[1]=0;}
    else bits[1]&=(UINT64_C(1)<<(width-64))-1;
}
static int bank_word(const RingObservation *observation,int cx,int sy,int width,int height,int ink,
                     const uint64_t (*reference)[2],int full_name,const NG2RingOptions *options,NG2RingResult *result,
                     double *best_iou,double *best_coverage,int32_t box[4]) {
    if(width<1||width>96||height<1||height>12||ink<1||!reference)return NG2_RING_KERNEL;
    int x0=bank_max(0,cx-width/2-18),x1=bank_min(RING_W-width,cx-width/2+18);
    int y0=bank_max(0,sy-20),y1=bank_min(RING_HH-height,sy+35),found=0,status;
    *best_iou=0.0;*best_coverage=0.0;
    for(int y=y0;y<=y1;y++) {
        if((status=checkpoint(options,result)))return status;
        for(int x=x0;x<=x1;x++) {
            if(full_name) {
                int clean=x>=8&&x+width+8<=RING_W;
                if(clean&&partial_hud(x-8,y,x+width+8,y+height))clean=0;
                for(int dy=0;clean&&dy<height;dy++)for(int margin=1;margin<=8;margin++) {
                    int left=x-margin,right=x+width-1+margin;
                    if(((observation->white[y+dy][left/64]>>(left%64))&1)
                       ||((observation->white[y+dy][right/64]>>(right%64))&1)){clean=0;break;}
                }
                if(!clean)continue;
            }
            unsigned intersection=0,total_union=0;
            for(int dy=0;dy<height;dy++) {
                uint64_t observed[2];bank_window(observation->white[y+dy],x,width,observed);
                for(int k=0;k<2;k++) {
                    intersection+=bank_pop(reference[dy][k]&observed[k]);
                    total_union+=bank_pop(reference[dy][k]|observed[k]);
                }
            }
            double iou=bank_div(intersection,total_union?total_union:1),coverage=bank_div(intersection,ink);
            if(!found||iou>*best_iou||(iou==*best_iou&&coverage>*best_coverage)) {
                found=1;*best_iou=iou;*best_coverage=coverage;
                box[0]=x;box[1]=y;box[2]=width;box[3]=height;
            }
        }
    }
    *best_iou=ng2_ring_round9(*best_iou);*best_coverage=ng2_ring_round9(*best_coverage);
    return NG2_RING_OK;
}
/* Same bounded RGB/shape/outline arithmetic as the original numeric scorer,
 * with a separate finite bank and larger proven int32 moment bounds. */
static int bank_icon(const unsigned char *rgba,int cx,int sy,const R94BankIcon *sp,
                     const NG2RingOptions *options,NG2RingResult *result,
                     double *best,double *foreground,int32_t box[4],int merchant) {
    _Static_assert(INT64_C(1296)*765*765<=INT32_MAX,"bank moment bounds");
    int count=sp->count,dark_count=sp->dark_count,status;
    if(count<1||count>1296||dark_count<1||dark_count>1296||sp->width<1||sp->width>36
       ||sp->height<1||sp->height>36||sp->energy<=0||!sp->bright||!sp->dark
       ||!isfinite(sp->target_var)||sp->target_var<=0.0)return NG2_RING_KERNEL;
    double dc=count,dd=dark_count;*best=0.0;*foreground=0.0;
    int y0=merchant==1?sy-39:merchant==2?sy:sy+24;
    int y1=merchant==1?sy-33:merchant==2?sy:sy+57,radius=merchant==1?3:merchant==2?0:8;
    for(int y=bank_max(0,y0);y<=bank_min(RING_HH-sp->height,y1);y++) {
        if((status=checkpoint(options,result)))return status;
        for(int x=bank_max(0,cx-sp->width/2-radius);x<=bank_min(RING_W-sp->width,cx-sp->width/2+radius);x++) {
            unsigned char observed[1296][3];int32_t dot=0,total=0,square=0,cross=0;
            for(int k=0;k<count;k++) {
                const R94BankBright *p=&sp->bright[k];
                if(p->dx>=sp->width||p->dy>=sp->height)return NG2_RING_KERNEL;
                size_t at=4*((size_t)(y+p->dy)*RING_W+x+p->dx);
                int a=rgba[at],b=rgba[at+1],c=rgba[at+2],v=a+b+c;
                observed[k][0]=(unsigned char)a;observed[k][1]=(unsigned char)b;observed[k][2]=(unsigned char)c;
                dot+=a*p->r+b*p->g+c*p->b;total+=v;square+=v*v;cross+=v*(p->r+p->g+p->b);
            }
            double product=bank_mul(bank_sub(square,bank_div((double)((int64_t)total*total),dc)),sp->target_var);
            double norm=bank_sqrt(product>0.0?product:0.0);
            double shape=bank_div(bank_sub(cross,bank_div((double)((int64_t)total*sp->target_sum),dc)),norm>9.0?norm:9.0);
            if(shape<0.0)shape=0.0;
            double upper=bank_mul(bank_add(bank_div(bank_mul(.55,dc),dc),bank_mul(.45,shape)),
                                  bank_add(.80,bank_div(bank_mul(.20,dd),dd)));
            if(merchant!=1&&upper<=*best)continue;
            double gain=bank_div(dot,sp->energy);if(gain<.37)gain=.37;if(gain>1.3)gain=1.3;
            double tolerance=bank_mul(3.0,bank_add(13.0,bank_mul(15.0,gain))),scaled[256];
            for(int k=0;k<256;k++)scaled[k]=bank_mul(gain,k);
            int matches=0,outline=0;
            for(int k=0;k<count;k++) {
                const R94BankBright *p=&sp->bright[k];
                double values[3]={fabs(bank_sub(observed[k][0],scaled[p->r])),
                    fabs(bank_sub(observed[k][1],scaled[p->g])),fabs(bank_sub(observed[k][2],scaled[p->b]))};
                double error=0.0,correction=0.0;
                for(int channel=0;channel<3;channel++) {
                    double v=values[channel],next=bank_add(error,v);
                    if(options&&options->mode==1)correction=bank_add(correction,fabs(error)>=fabs(v)?
                        bank_add(bank_sub(error,next),v):bank_add(bank_sub(v,next),error));
                    error=next;
                }
                if(options&&options->mode==1&&correction!=0.0)error=bank_add(error,correction);
                matches+=error<tolerance;
            }
            for(int k=0;k<dark_count;k++) {
                const R94BankDark *p=&sp->dark[k];
                if(p->dx>=sp->width||p->dy>=sp->height)return NG2_RING_KERNEL;
                size_t at=4*((size_t)(y+p->dy)*RING_W+x+p->dx);
                outline+=rgba[at]+rgba[at+1]+rgba[at+2]<144;
            }
            double score=bank_mul(bank_add(bank_div(bank_mul(.55,matches),dc),bank_mul(.45,shape)),
                                  bank_add(.80,bank_div(bank_mul(.20,outline),dd)));
            double fg=bank_div(matches,dc),value=merchant==1?shape:score;
            int qualifies=fg>=.95&&value>=.94,old_qualifies=*foreground>=.95&&*best>=.94;
            if((merchant==1&&qualifies!=old_qualifies)?qualifies:value>*best) {
                *best=value;*foreground=fg;
                box[0]=x;box[1]=y;box[2]=sp->width;box[3]=sp->height;
            }
        }
    }
    *best=ng2_ring_round9(*best<1.0?*best:1.0);*foreground=ng2_ring_round9(*foreground);
    return checkpoint(options,result);
}
static int container_masks(const unsigned char *rgba,const NG2RingOptions *options,
                           NG2RingResult *result,NG2ContainerMasks *out) {
    memset(out,0,sizeof(*out));int status;
    for(int y=0;y<RING_HH;y++) {
        if((status=checkpoint(options,result)))return status;
        for(int x=0;x<RING_W;x++) {
            const unsigned char *p=rgba+4*((size_t)y*RING_W+x);int r=p[0],g=p[1],b=p[2];
            if(r>85&&g>45&&2*b<g&&100*g>=50*r&&100*g<=110*r)out->gold[y][x/64]|=UINT64_C(1)<<(x%64);
            if(r<40&&g<40&&b<40)out->dark[y][x/64]|=UINT64_C(1)<<(x%64);
        }
    }
    return NG2_RING_OK;
}
static int container_structure(const NG2ContainerMasks *observed,const R94ContainerShape *shape,
                               int x,int y,double scores[4]) {
    if(!shape||shape->width<1||shape->width>36||shape->height<1||shape->height>36
       ||!shape->gold_ink||!shape->dark_ink||!shape->gold_rows||!shape->dark_rows)return 0;
    unsigned intersection[2]={0},total_union[2]={0};
    for(int dy=0;dy<shape->height;dy++) {
        uint64_t gold[2],dark[2];
        bank_window(observed->gold[y+dy],x,shape->width,gold);
        bank_window(observed->dark[y+dy],x,shape->width,dark);
        for(int k=0;k<2;k++) {
            intersection[0]+=bank_pop(gold[k]&shape->gold_rows[dy][k]);
            total_union[0]+=bank_pop(gold[k]|shape->gold_rows[dy][k]);
            intersection[1]+=bank_pop(dark[k]&shape->dark_rows[dy][k]);
            total_union[1]+=bank_pop(dark[k]|shape->dark_rows[dy][k]);
        }
    }
    scores[0]=ng2_ring_round9(bank_div(intersection[0],total_union[0]?total_union[0]:1));
    scores[1]=ng2_ring_round9(bank_div(intersection[0],shape->gold_ink));
    scores[2]=ng2_ring_round9(bank_div(intersection[1],total_union[1]?total_union[1]:1));
    scores[3]=ng2_ring_round9(bank_div(intersection[1],shape->dark_ink));
    return scores[0]>=.94&&scores[1]>=.95&&scores[2]>=.94&&scores[3]>=.95;
}
static int container_slot(const unsigned char *rgba,const NG2ContainerMasks *observed,
                          const R94BankEntry *item,const NG2RingOptions *options,
                          NG2RingResult *result,NG2RingSlot *slot) {
    const R94ContainerShape *shape=item->container_shape;int status;
    if(!shape)return NG2_RING_KERNEL;
    for(unsigned icon=0;icon<item->icon_count;icon++) {
        const R94BankIcon *sp=&item->icons[icon];
        if(sp->width!=shape->width||sp->height!=shape->height)return NG2_RING_KERNEL;
        for(int y=bank_max(0,slot->sy+24);y<=bank_min(RING_HH-sp->height,slot->sy+57);y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=bank_max(0,slot->cx-sp->width/2-8);x<=bank_min(RING_W-sp->width,slot->cx-sp->width/2+8);x++) {
                double metrics[4],score,foreground;int32_t box[4]={0};
                if(!container_structure(observed,shape,x,y,metrics))continue;
                status=bank_icon(rgba,x+sp->width/2,y,sp,options,result,&score,&foreground,box,2);
                if(status)return status;
                if(score<.94)continue;
                if(slot->non_target_id||(slot->ignored_container_id&&slot->ignored_container_id!=item->id)) {
                    slot->non_target_conflict=1;slot->non_target_id=0;slot->ignored_container_id=0;
                    slot->outcome=NG2_RING_UNKNOWN;slot->kind=0;return NG2_RING_OK;
                }
                if(slot->ignored_container_id&&score<=slot->ignored_icon_score)continue;
                slot->ignored_container_id=item->id;slot->ignored_icon_score=score;slot->kind=R94_BANK_IGNORED_CONTAINER;
                slot->ignored_gold_iou=metrics[0];slot->ignored_gold_coverage=metrics[1];
                slot->ignored_dark_iou=metrics[2];slot->ignored_dark_coverage=metrics[3];
                memcpy(slot->ignored_icon_box,box,sizeof(box));slot->outcome=NG2_RING_IGNORED_CONTAINER;
            }
        }
    }
    return NG2_RING_OK;
}
/* Version2 uses the same closed-body data, with a near-exact RGB/outline
 * score. Whole-ROI colour unions include background and threshold flicker;
 * reference coverage remains positive support, never target absence. */
static int strong_mask_coverage(double value,int ink) {
    if(!isfinite(value)||value<0.0||value>1.0||ink<1||ink>1188)return 0;
    double count=round(value*ink);
    return count>=(95*ink)/100&&fabs(value-count/ink)<=1e-9;
}
static const R94BankEntry *registered_closed(unsigned id) {
    if(id==11)return &r105_red_closed_entry;
    if(id!=9&&id!=10)return NULL;
    for(size_t i=0;i<R94_BANK_COUNT;i++)if(r94_bank_entries[i].id==id)return &r94_bank_entries[i];
    return NULL;
}
static int closed_color_slot(const unsigned char *rgba,const NG2ContainerMasks *observed,
                          const R94BankEntry *entry,const NG2RingOptions *options,
                          NG2RingResult *result,NG2RingSlot *slot) {
    const R94ContainerShape *shape=entry->container_shape;
    const R94BankIcon *sp=&entry->icons[0];int status;
    for(int y=bank_max(0,slot->sy+24);y<=bank_min(RING_HH-sp->height,slot->sy+57);y++) {
        if((status=checkpoint(options,result)))return status;
        for(int x=bank_max(0,slot->cx-sp->width/2-8);x<=bank_min(RING_W-sp->width,slot->cx-sp->width/2+8);x++) {
            double metrics[4]={0},score,foreground;int32_t box[4]={0};
            (void)container_structure(observed,shape,x,y,metrics);
            if(!strong_mask_coverage(metrics[1],shape->gold_ink)
                ||!strong_mask_coverage(metrics[3],shape->dark_ink))continue;
            status=bank_icon(rgba,x+sp->width/2,y,sp,options,result,&score,&foreground,box,2);
            if(status)return status;
            if(score<.995||score<=slot->ignored_icon_score)continue;
            if(slot->non_target_id||(slot->ignored_container_id&&slot->ignored_container_id!=entry->id)) {
                slot->non_target_conflict=1;return NG2_RING_OK;
            }
            slot->ignored_container_id=entry->id;slot->ignored_icon_score=score;
            slot->ignored_gold_iou=metrics[0];slot->ignored_gold_coverage=metrics[1];
            slot->ignored_dark_iou=metrics[2];slot->ignored_dark_coverage=metrics[3];
            memcpy(slot->ignored_icon_box,box,sizeof(box));slot->kind=R94_BANK_IGNORED_CONTAINER;
            slot->outcome=NG2_RING_IGNORED_CONTAINER;
        }
    }
    return NG2_RING_OK;
}
static int closed_color_identity(const unsigned char *rgba,const NG2ContainerMasks *observed,
                                const NG2RingOptions *options,NG2RingResult *result,NG2RingSlot *slot) {
    NG2RingSlot found={0};int matches=0,status;
    for(unsigned id=9;id<=11;id++) {
        const R94BankEntry *entry=registered_closed(id);NG2RingSlot candidate=*slot;
        if(!entry)return NG2_RING_KERNEL;
        status=container_slot(rgba,observed,entry,options,result,&candidate);if(status)return status;
        if(!candidate.ignored_container_id){status=closed_color_slot(rgba,observed,entry,options,result,&candidate);if(status)return status;}
        if(candidate.ignored_container_id==id&&!candidate.non_target_conflict){found=candidate;matches++;}
    }
    if(matches==1)*slot=found;
    return NG2_RING_OK;
}
static int bank_slot(const unsigned char *rgba,const RingObservation *observation,
                     const NG2ContainerMasks *containers,const NG2RingOptions *options,
                     NG2RingResult *result,NG2RingSlot *slot) {
    _Static_assert(R94_BANK_COUNT>0&&R94_BANK_COUNT<=16,"finite exposed-item bank");
    if(slot->outcome==NG2_RING_TARGET||slot->outcome==NG2_RING_CANDIDATE)return NG2_RING_OK;
    for(size_t entry=0;entry<R94_BANK_COUNT;entry++) {
        const R94BankEntry *item=&r94_bank_entries[entry];
        if(item->kind==R94_BANK_IGNORED_CONTAINER) {
            int status=container_slot(rgba,containers,item,options,result,slot);
            if(status)return status;
            if(slot->non_target_conflict)return NG2_RING_OK;
            continue;
        }
        if(item->kind!=R94_BANK_NONTARGET)return NG2_RING_KERNEL;
        double iou=0.0,coverage=0.0;int32_t name_box[4]={0};
        int status=bank_word(observation,slot->cx,slot->sy,item->word_width,item->word_height,
            item->word_ink,item->word_rows,1,options,result,&iou,&coverage,name_box);
        if(status)return status;
        if(iou<.94||coverage<.95)continue;
        double best=0.0;int32_t best_box[4]={0};
        for(unsigned icon=0;icon<item->icon_count;icon++) {
            double score,foreground;int32_t box[4]={0};
            status=bank_icon(rgba,slot->cx,slot->sy,&item->icons[icon],options,result,&score,&foreground,box,0);
            if(status)return status;
            if(score>best){best=score;memcpy(best_box,box,sizeof(box));}
        }
        if(best<.94)continue;
        if((slot->non_target_id&&slot->non_target_id!=item->id)||slot->ignored_container_id) {
            slot->non_target_conflict=1;slot->non_target_id=0;slot->ignored_container_id=0;
            slot->outcome=NG2_RING_UNKNOWN;slot->kind=0;
            return NG2_RING_OK;
        }
        slot->non_target_id=item->id;slot->non_target_icon_score=best;
        slot->non_target_name_iou=iou;slot->non_target_name_coverage=coverage;
        memcpy(slot->non_target_icon_box,best_box,sizeof(best_box));
        memcpy(slot->non_target_name_box,name_box,sizeof(name_box));
        slot->outcome=NG2_RING_NON_TARGET;slot->kind=R94_BANK_NONTARGET;
    }
    return NG2_RING_OK;
}
static int box_valid(const int32_t box[4]) {
    return box[0]>=0&&box[1]>=0&&box[2]>0&&box[3]>0
        &&box[2]<=RING_W&&box[3]<=RING_HH&&box[0]<=RING_W-box[2]&&box[1]<=RING_HH-box[3]
        &&!partial_hud(box[0],box[1],box[0]+box[2],box[1]+box[3]);
}
static int box_contains(const int32_t box[4],int x,int y) {
    return box[2]>0&&box[3]>0&&x>=box[0]&&y>=box[1]&&x<box[0]+box[2]&&y<box[1]+box[3];
}
static int glyph_auth(const unsigned char *rgba,int cx,int sy,const NG2RingOptions *options,
                      NG2RingResult *result,double *best_iou,double *best_cov,int32_t box[4]) {
    *best_iou=0.0;*best_cov=0.0;int status;
    for(int phase=0;phase<R94_SHOP_GLYPH_COUNT;phase++) {
        const R94CoverageGlyph *glyph=&r94_shop_glyphs[phase];
        for(int y=sy-6;y<=sy;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=cx-15;x<=cx-9;x++) {
                int32_t candidate[4]={x,y,glyph->width,glyph->height};
                if(!box_valid(candidate))continue;
                unsigned intersection=0,total_union=0;
                for(int dy=0;dy<glyph->height;dy++)for(int dx=0;dx<glyph->width;dx++) {
                    size_t at=4*((size_t)(y+dy)*RING_W+x+dx);
                    int observed=rgba[at]<60&&rgba[at+1]<60&&rgba[at+2]<60;
                    int reference=(int)((glyph->rows[dy][dx/64]>>(dx%64))&1);
                    intersection+=observed&&reference;total_union+=observed||reference;
                }
                double iou=ng2_ring_round9(bank_div(intersection,total_union?total_union:1));
                double coverage=ng2_ring_round9(bank_div(intersection,glyph->ink));
                int qualifies=iou>=.94&&coverage>=.95,old=*best_iou>=.94&&*best_cov>=.95;
                if((qualifies!=old)?qualifies:(iou>*best_iou||(iou==*best_iou&&coverage>*best_cov))) {
                    *best_iou=iou;*best_cov=coverage;memcpy(box,candidate,sizeof(candidate));
                }
            }
        }
    }
    return NG2_RING_OK;
}
static int board_pixel(const unsigned char *p) {
    int r=p[0],g=p[1],b=p[2],high=(r*1050+999)/1000;if(high>255)high=255;
    int sign=r>57&&g>r*865/1000&&g<high&&b<(g*240+999)/1000;
    int gold=r>52&&1000*g>685*r&&100*g<92*r&&100*b>7*g&&100*b<58*g;
    return sign||gold;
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
                    double iou=ng2_ring_round9(bank_div(intersection,total_union?total_union:1));
                    double coverage=ng2_ring_round9(bank_div(intersection,glyph->ink));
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
/* Fixed before the 326 frame evaluation: the common price-row anchor locates
 * a fully observed 36x40 search ROI, not the truncated yellow seed's center.
 * Only existing GOLD|SIGN predicates reveal the physical exterior. */
static int board_frame(const unsigned char *rgba,const NG2RingSign *seed,int cx,int sy,
                       NG2RingSign *physical,int32_t edges[4],int32_t corners[4]) {
    int32_t roi[4]={cx-18,sy-20,36,40};
    if(!box_valid(roi)||seed->count<150||seed->x1-seed->x0<18||seed->x1-seed->x0>48
       ||seed->y1-seed->y0<16||seed->y1-seed->y0>40||abs(seed->cx-cx)>2||abs(seed->sy-sy)>10
       ||seed->x0<roi[0]||seed->x1>roi[0]+36||seed->y0<roi[1]||seed->y1>roi[1]+40)return 0;
    unsigned char mask[40][36];int x0=36,y0=40,x1=-1,y1=-1;
    for(int y=0;y<40;y++)for(int x=0;x<36;x++) {
        mask[y][x]=(unsigned char)board_pixel(rgba+4*((size_t)(roi[1]+y)*RING_W+roi[0]+x));
        if(mask[y][x]){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;}
    }
    int width=x1-x0+1,height=y1-y0+1;
    if(width<18||width>48||height<16||height>40)return 0;
    int pcx=(roi[0]+x0+roi[0]+x1+1)/2,pcy=(roi[1]+y0+roi[1]+y1+1)/2;
    if(abs(pcx-cx)>2||abs(pcy-sy)>2)return 0;
    memset(edges,0,4*sizeof(*edges));memset(corners,0,4*sizeof(*corners));
    for(int x=x0;x<=x1;x++){edges[0]+=mask[y0][x];edges[1]+=mask[y1][x];}
    for(int y=y0;y<=y1;y++){edges[2]+=mask[y][x0];edges[3]+=mask[y][x1];}
    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++) {
        corners[0]+=mask[y0+dy][x0+dx];corners[1]+=mask[y0+dy][x1-1+dx];
        corners[2]+=mask[y1-1+dy][x0+dx];corners[3]+=mask[y1-1+dy][x1-1+dx];
    }
    if(4*edges[0]<3*width||4*edges[1]<3*width||4*edges[2]<3*height||4*edges[3]<3*height)return 0;
    for(int corner=0;corner<4;corner++)if(!corners[corner])return 0;
    physical->count=seed->count;physical->cx=pcx;physical->sy=pcy;
    physical->x0=roi[0]+x0;physical->x1=roi[0]+x1+1;physical->y0=roi[1]+y0;physical->y1=roi[1]+y1+1;
    return 1;
}
static int board_exterior(const unsigned char *rgba,const NG2RingSign *board,const int32_t merchant[4]) {
    int32_t exterior[4]={board->x0-1,board->y0-1,board->x1-board->x0+2,board->y1-board->y0+2};
    if(!box_valid(exterior))return -1;
    int count=0;
    for(int y=board->y0-1;y<=board->y1;y++)for(int x=board->x0-1;x<=board->x1;x++) {
        if(x!=board->x0-1&&x!=board->x1&&y!=board->y0-1&&y!=board->y1)continue;
        if(box_contains(merchant,x,y))continue;
        count+=board_pixel(rgba+4*((size_t)y*RING_W+x));
    }
    return count;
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
static int endcap_witness(const unsigned char *rgba,const RingObservation *observation,
                          int cx,int sy,NG2RingEndcap *out) {
    int32_t box[4]={cx-12,sy+36,25,25},price[4]={cx-11,sy+69,23,20};
    if(!box_valid(box)||!box_valid(price))return 0;
    *out=material_sample(rgba,box[0],box[1],25,25);
    out->floor_full=material_floor(*out);
    out->floor_upper=material_floor(material_sample(rgba,box[0],box[1],25,12));
    out->floor_lower=material_floor(material_sample(rgba,box[0],box[1]+12,25,13));
    for(int k=0;k<12;k++){int count=white_count(observation,cx,sy,k);if(count>out->price_ink_count)out->price_ink_count=count;}
    return out->floor_full&&out->floor_upper&&out->floor_lower
        &&100*(out->count-out->black_count)>=90*out->count&&out->bright_count<24&&out->price_ink_count<18;
}
static int price_white(const RingObservation *observation,const NG2RingCoverage *out,int x,int y) {
    for(int s=0;s<3;s++)if(box_contains(out->item_boxes[s],x,y))return 0;
    return (int)((observation->white[y][x/64]>>(x%64))&1);
}
/* TEST143: a price is one white text line drawn under its item. Split one
 * column group into blank-separated rows from sy+69 to sy+91. When exactly
 * one row has >=18 white pixels inside the unchanged measuring window, is
 * the last row, is at most 9 rows high and ends by sy+90 with the blank row
 * sy+91 after it (the last line FR-117 allows a lower price), that row is
 * the price; weaker rows above it are the item's own highlight. The box
 * stays clipped to the window as before. Any other shape keeps the old
 * union box. */
static int price_line(const RingObservation *observation,const NG2RingCoverage *out,
                      int start,int last,int sy,int y_end,int *y0,int *y1,int *ink){
    int runs=0,current=-1,price=-1,strong=0,begin[23],end[23],count[23];
    if(sy<0||y_end<=sy+69||y_end>sy+91||sy+92>RING_HH)return 0;
    for(int y=sy+69;y<sy+92;y++) {
        int n=0;for(int x=start;x<=last;x++)n+=price_white(observation,out,x,y);
        if(!n){current=-1;continue;}
        if(current<0){current=runs++;begin[current]=y;count[current]=0;}
        end[current]=y;if(y<y_end)count[current]+=n;
    }
    for(int r=0;r<runs;r++)if(count[r]>=18){strong++;price=r;}
    if(strong!=1||price!=runs-1||end[price]-begin[price]+1>9||end[price]>sy+90)return 0;
    *y0=begin[price];*y1=end[price]<y_end?end[price]:y_end-1;*ink=count[price];return 1;
}
static void price_witness(const RingObservation *observation,const NG2RingRow *row,NG2RingCoverage *out) {
    int left=row->left,sy=row->sy;
    int last=-1000,start=-1,x0=left-54,x1=left+126,baseline=0;
    int y_end=sy+(out->ignored_containers?91:89);
    for(int k=0;k<12;k++) {
        int all=1;for(int s=0;s<3;s++)if(row->slots[s].kind!=R94_BANK_IGNORED_CONTAINER)
            all&=white_count(observation,left+36*s,sy,k)>=18;
        if(all){baseline=1;break;}
    }
    for(int x=x0;x<=x1;x++) {
        int ink=0;
        if(x<x1)for(int y=sy+69;y<y_end;y++)ink|=price_white(observation,out,x,y);
        if(ink) {if(start<0)start=x;last=x;}
        if(start>=0&&((!ink&&x-last>3)||x==x1)) {
            int matched=-1,y0=RING_HH,y1=0,ink_count=0;
            if(!price_line(observation,out,start,last,sy,y_end,&y0,&y1,&ink_count))
                for(int y=sy+69;y<y_end;y++)for(int xx=start;xx<=last;xx++)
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
                if(out->policy_version==NG2_RING_UPPER_VISIBLE_OFFERS_POLICY) {
                    /* A positively identified body's bottom bounds its price.
                     * Require the entire price and both blank row margins; the
                     * chest price may sit lower than its two neighbours. */
                    int bottom=out->item_boxes[matched][1]+out->item_boxes[matched][3];
                    int cx=left+36*matched,perimeter=0;
                    for(int xx=cx-12;xx<=cx+12;xx++)
                        perimeter|=price_white(observation,out,xx,y0-1)|price_white(observation,out,xx,y1+1);
                    if(y0<bottom||y0<sy+69||y1>=sy+90||y1-y0>=9||perimeter)
                        out->unmatched_prices++;
                } else if(row->slots[matched].kind==R94_BANK_IGNORED_CONTAINER) {
                    int count=0,perimeter=0,cx=left+36*matched;
                    for(int y=sy+82;y<=sy+90;y++)for(int xx=cx-11;xx<cx+12;xx++) {
                        int value=price_white(observation,out,xx,y);
                        count+=value;if(y==sy+82||y==sy+90)perimeter+=value;
                    }
                    if(y0<sy+83||y1>=sy+90||count<18||perimeter)out->unmatched_prices++;
                } else if(y0<sy+69||y1>=sy+89)out->unmatched_prices++;
            }
            start=-1;
        }
    }
    if(!baseline)out->unmatched_prices++;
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
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||result->outcome!=NG2_RING_CANDIDATE)
        return NG2_RING_OK;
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
static int binary_primary(const unsigned char *rgba,const NG2RingOptions *options,
                          NG2RingResult *result,NG2RingRow *row) {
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
        for(int y=row->sy+24;y<=row->sy+91-sp->height;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=row->left-54;x<=row->left+126-sp->width;x++) {
                int cell=(x+sp->width/2-(row->left-54))/36;
                if(cell<0||cell>=5)return NG2_RING_KERNEL;
                double bound=binary_pose_bound(rgba,sp,x,y);int cached=-1;
                for(int p=0;p<30;p++)if(x>=probes[p].cx-sp->width/2-8
                    &&x<=probes[p].cx-sp->width/2+8&&y>=probes[p].sy+24&&y<=probes[p].sy+57) {
                    if(cached<0||probes[p].ready)cached=p;
                    if(probes[p].ready)break;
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
static int binary_primary121(const unsigned char *rgba,const NG2RingOptions *options,
                          NG2RingResult *result,NG2RingRow *row,NG2BoundCache121 *cache) {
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
        for(int y=row->sy+24;y<=row->sy+91-sp->height;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=row->left-54;x<=row->left+126-sp->width;x++) {
                int cell=(x+sp->width/2-(row->left-54))/36;
                if(cell<0||cell>=5)return NG2_RING_KERNEL;
                double bound=bound121(rgba,sp,s,x,y,cache);int cached=-1;
                for(int p=0;p<30;p++)if(x>=probes[p].cx-sp->width/2-8
                    &&x<=probes[p].cx-sp->width/2+8&&y>=probes[p].sy+24&&y<=probes[p].sy+57) {
                    if(cached<0||probes[p].ready)cached=p;
                    if(probes[p].ready)break;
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
static int binary_word_window(const RingObservation *observation,int x0,int x1,int y0,int y1,
                              const NG2RingOptions *options,NG2RingResult *result,NG2RingSlot *slot) {
    unsigned best_intersection=0,best_union=1;int32_t best_box[4]={0};int status,found=0,best_qualifies=0;
    /* IoU denominators are at most 84*11=924. Distinct fractions therefore
     * differ by at least 1/(924*924), exceeding the round9 quantum. Coverage
     * increments by 1/239. Exact integer ranking/thresholds select the same
     * placement; only the selected scores need binary64 round9 conversion. */
    for(int y=y0;y<=y1;y++) {
        if((status=checkpoint(options,result)))return status;
        for(int x=x0;x<=x1;x++) {
            int32_t box[4]={x,y,84,11};if(!box_valid(box))continue;
            unsigned intersection=0,total_union=0;
            for(int dy=0;dy<11;dy++) {
                uint64_t observed[2];bank_window(observation->white[y+dy],x,84,observed);
                for(int k=0;k<2;k++) {
                    intersection+=bank_pop(word_reference[dy][k]&observed[k]);
                    total_union+=bank_pop(word_reference[dy][k]|observed[k]);
                }
            }
            int qualifies=100*intersection>=82*total_union&&10*intersection>=9*239;
            unsigned cross=intersection*best_union,old_cross=best_intersection*total_union;
            if(!found||((qualifies!=best_qualifies)?qualifies:
                (cross>old_cross||(cross==old_cross&&intersection>best_intersection)))) {
                found=1;best_intersection=intersection;best_union=total_union;
                best_qualifies=qualifies;memcpy(best_box,box,sizeof(box));
            }
        }
    }
    if(found) {
        slot->word_present=1;
        slot->word_iou=ng2_ring_round9(bank_div(best_intersection,best_union));
        slot->word_coverage=ng2_ring_round9(bank_div(best_intersection,239));
        memcpy(slot->word_box,best_box,sizeof(best_box));
    }
    return checkpoint(options,result);
}
static int binary_slot_word(const RingObservation *observation,int cx,int sy,
                            const NG2RingOptions *options,NG2RingResult *result,NG2RingSlot *slot) {
    return binary_word_window(observation,cx-60,cx-24,sy-20,sy+35,options,result,slot);
}
static int binary_word_veto(const RingObservation *observation,const NG2RingOptions *options,
                            NG2RingResult *result,NG2RingRow *row) {
    NG2RingSlot word={0};
    int status=binary_word_window(observation,row->left-112,row->left+100,row->sy-20,row->sy+41,
                                  options,result,&word);
    if(status)return status;
    if(word.word_present&&word.word_iou>=.82&&word.word_coverage>=.90) {
        NG2RingSlot *slot=&row->slots[0];slot->word_present=1;slot->word_iou=word.word_iou;slot->word_coverage=word.word_coverage;
        memcpy(slot->word_box,word.word_box,sizeof(word.word_box));slot->outcome=NG2_RING_CANDIDATE;
        result->outcome=NG2_RING_CANDIDATE;result->reason=NG2_RING_ICON_ONLY;
    }
    return checkpoint(options,result);
}
static void binary_preserve_observed_words(NG2RingResult *result) {
    if(result->outcome!=NG2_RING_UNKNOWN)return;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++) {
        NG2RingSlot *slot=&result->rows[r].slots[s];
        if(slot->word_present&&slot->word_iou>=.82&&slot->word_coverage>=.90&&box_valid(slot->word_box)) {
            slot->outcome=NG2_RING_CANDIDATE;result->outcome=NG2_RING_CANDIDATE;
            result->reason=NG2_RING_ICON_ONLY;result->selected_row=r;result->selected_partial=-1;return;
        }
    }
    for(int s=0;s<result->partial_count;s++) {
        NG2RingSlot *slot=&result->partial[s];
        if(slot->word_present&&slot->word_iou>=.82&&slot->word_coverage>=.90&&box_valid(slot->word_box)) {
            slot->outcome=NG2_RING_CANDIDATE;result->outcome=NG2_RING_CANDIDATE;
            result->reason=NG2_RING_ICON_ONLY;result->selected_row=-1;result->selected_partial=s;return;
        }
    }
}
static int binary_coverage(const unsigned char *rgba,const RingObservation *observation,
                           const NG2RingOptions *options,NG2RingResult *result,int selected) {
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    out->policy_version=2;
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    /* Raw prices are read before the primary coverage cell boxes are stored:
     * a detector union is never used as a price/extraneous-object mask. */
    price_witness(observation,row,out);
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++) {
        memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
        memset(out->name_boxes[s],0,sizeof(out->name_boxes[s]));
    }
    item_witness(rgba,row,out);
    if(out->observed_items!=3||out->unmatched_items){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    if(out->unmatched_boards){complete=0;out->failure_flags|=NG2_RING_COV_EXTRA_BOARD;}
    out->non_target_items=3;out->ignored_containers=0;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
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
static int structural_row_cells(int left,int sy,int *ax,int *ay) {
    return left>=54&&left<=RING_W-126&&sy>=0&&sy<=RING_HH-91
        &&structural_cell(left,448,ax)&&structural_cell(sy+48,207,ay)
        &&*ax-2>=-11&&*ax+4<=11&&*ay-1>=-5&&*ay+3<=4;
}
static int structural_tile(const NG2Scene *scene,int x,int y) {
    return x>=-11&&x<=11&&y>=-5&&y<=4?scene->tiles[(y+5)*23+x+11]:NG2_TILE_UNKNOWN;
}
static int structural_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!structural_row_cells(left,sy,&ax,&ay))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(gold<12)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int wall=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(int y=ay-1;y<=ay+3;y++)valid&=structural_tile(scene,wall,y)==NG2_TILE_GOLD;
        for(int x=ax-2+mirror;x<=ax+3+mirror;x++)valid&=structural_tile(scene,x,ay+3)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay+2)==NG2_TILE_GOLD;
        int opening=structural_tile(scene,gate,ay+1);
        valid&=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        if(valid)return 1;
    }
    return 0;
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
static int closed_price_recover(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingOptions *options,NG2RingResult *result,NG2RingRow *row,
                               NG2RingCoverage *out,int side);
static int structural_coverage(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingSign signs[12],int sign_count,
                               const NG2RingOptions *options,NG2RingResult *result,int *handled) {
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY)return NG2_RING_OK;
    int selected=-1,selected_pair[2]={-1,-1},accepted=0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1},hits[2]={0,0};
        if(!structural_scene_row(options->scene,row->left,row->sy))continue;
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(structural_face(&signs[i],row->left+72*side,row->sy)){pair[side]=i;hits[side]++;}
        if(hits[0]!=1||hits[1]!=1||pair[0]==pair[1]
           ||abs(signs[pair[1]].cx-signs[pair[0]].cx-72)>2||abs(signs[pair[1]].sy-signs[pair[0]].sy)>2)continue;
        accepted++;
        if(selected<0){selected=r;selected_pair[0]=pair[0];selected_pair[1]=pair[1];}
    }
    if(!accepted)return NG2_RING_OK; /* Exact old policy2 fallback remains below. */
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=3;out->board_mode=3;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=&signs[selected_pair[side]];
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    /* The canonical observation stage already admits 18..48px SIGN faces.
     * Only the selected pair uses the narrower complete 36px pose ROI. */
    for(int i=0;i<sign_count;i++)if(i!=selected_pair[0]&&i!=selected_pair[1])out->unmatched_boards++;
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    if(out->unmatched_boards){out->failure_flags|=NG2_RING_COV_EXTRA_BOARD;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    price_witness(observation,row,out);
    status=closed_price_recover(rgba,observation,options,result,row,out,0);if(status)return status;
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    /* This raw diagnostic is not an object/word classifier. The finite three
     * offer premise plus the unmasked all-position target sweep is authority. */
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}
/* Policy4 observes offers below a side entry. It does not fill in the unseen
 * lower wall or weaken policy3's different, twelve-GOLD layout. */
static int side_row_cells(int left,int sy,int *ax,int *ay) {
    return left>=54&&left<=RING_W-126&&sy>=0&&sy<=RING_HH-91
        &&structural_cell(left,448,ax)&&structural_cell(sy+48,207,ay)
        &&*ax-2>=-11&&*ax+4<=11&&*ay-3>=-5&&*ay+1<=4;
}
static int side_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!side_row_cells(left,sy,&ax,&ay))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(gold<7)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int solid=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(int y=ay-3;y<=ay+1;y++)valid&=structural_tile(scene,solid,y)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay-2)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay)==NG2_TILE_GOLD;
        int opening=structural_tile(scene,gate,ay-1);
        valid&=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        if(valid)return 1;
    }
    return 0;
}
/* A price has the existing eighteen-white-pixel positive support. Inspect the
 * whole twenty-pixel band so a fourth price above the common baseline cannot
 * disappear. Smaller sprite-edge fragments remain in the unmodified image;
 * they neither certify a price nor remove any target pixels from the sweep. */
static void side_price_witness(const RingObservation *observation,const NG2RingRow *row,NG2RingCoverage *out) {
    int left=row->left,sy=row->sy,baseline=0,start=-1,last=-1000;
    for(int k=0;k<12;k++) {
        int all=1;
        for(int s=0;s<3;s++)all&=white_count(observation,left+36*s,sy,k)>=18;
        baseline|=all;
    }
    for(int x=left-54;x<=left+126;x++) {
        int ink=0;
        if(x<left+126)for(int y=sy+69;y<sy+89;y++)ink|=price_white(observation,out,x,y);
        if(ink){if(start<0)start=x;last=x;}
        if(start>=0&&((!ink&&x-last>3)||x==left+126)) {
            int count=0,matched=-1,y0=RING_HH,y1=0;
            for(int y=sy+69;y<sy+89;y++)for(int xx=start;xx<=last;xx++)
                if(price_white(observation,out,xx,y)){count++;if(y<y0)y0=y;if(y>y1)y1=y;}
            if(count>=18) {
                out->observed_prices++;
                for(int s=0;s<3;s++)if(start>=left+36*s-11&&last<left+36*s+12)matched=s;
                if(matched<0||out->price_boxes[matched][2]>0||y1-y0+1>9)out->unmatched_prices++;
                else {
                    int32_t box[4]={start,y0,last-start+1,y1-y0+1};
                    memcpy(out->price_boxes[matched],box,sizeof(box));
                }
            }
            start=-1;
        }
    }
    int top=RING_HH,bottom=0;
    for(int s=0;s<3;s++) {
        const int32_t *box=out->price_boxes[s];
        if(box[2]<=0){out->unmatched_prices++;continue;}
        if(box[1]<top)top=box[1];
        if(box[1]+box[3]>bottom)bottom=box[1]+box[3];
    }
    if(!baseline||bottom-top>9)out->unmatched_prices++;
}
/* Layout3 observes one independently lower price without identifying its
 * product. A vertically distant sub-eighteen-ink sprite edge cannot join a
 * complete price through their x projection. Every supported run, including
 * malformed/extra runs, remains a veto; ignored ink is bounded in total. */
static int side_separate_price_witness(const RingObservation *observation,
                                      const NG2RingRow *row,NG2RingCoverage *out) {
    int left=row->left,sy=row->sy,start=-1,last=-1000,ignored=0;
    if(left-54<143||left+126>663||sy+24<45||sy+91>315)return 0;
    NG2RingCoverage prices=*out;prices.observed_prices=prices.unmatched_prices=0;
    memset(prices.price_boxes,0,sizeof(prices.price_boxes));
    for(int x=left-54;x<=left+126;++x) {
        int ink=0;
        if(x<left+126)for(int y=sy+69;y<sy+91;++y)ink|=price_white(observation,out,x,y);
        if(ink){if(start<0)start=x;last=x;}
        if(start>=0&&((!ink&&x-last>3)||x==left+126)) {
            int first_y=-1,count=0,x0=RING_W,x1=0;
            for(int y=sy+69;y<=sy+91;++y) {
                int row_count=0;
                if(y<sy+91)for(int xx=start;xx<=last;++xx)
                    if(price_white(observation,out,xx,y)) {
                        ++row_count;if(xx<x0)x0=xx;if(xx>x1)x1=xx;
                    }
                if(row_count){if(first_y<0)first_y=y;count+=row_count;}
                if(first_y>=0&&!row_count) {
                    if(count<18)ignored+=count;
                    else {
                        int slot=-1;
                        for(int s=0;s<3;++s)if(x0>=left+36*s-11&&x1<left+36*s+12)slot=s;
                        if(slot<0||prices.price_boxes[slot][2]||y-first_y<7||y-first_y>9)return 0;
                        int perimeter=0;
                        for(int xx=x0;xx<=x1;++xx)
                            perimeter|=price_white(observation,out,xx,first_y-1)
                                ||price_white(observation,out,xx,y);
                        if(perimeter)return 0;
                        int32_t box[4]={x0,first_y,x1-x0+1,y-first_y};
                        memcpy(prices.price_boxes[slot],box,sizeof(box));++prices.observed_prices;
                    }
                    first_y=-1;count=0;x0=RING_W;x1=0;
                }
            }
            start=-1;
        }
    }
    if(ignored>=18||prices.observed_prices!=3)return 0;
    int lower_tops=0;
    for(int s=0;s<3;++s)lower_tops+=prices.price_boxes[s][1]>=sy+82;
    if(lower_tops!=1)return 0;
    int choices=0;
    for(int lower=0;lower<3;++lower) {
        const int32_t *late=prices.price_boxes[lower];int top=RING_HH,bottom=0,baseline=0;
        if(late[1]<sy+82||late[1]+late[3]>sy+91)continue;
        for(int s=0;s<3;++s)if(s!=lower) {
            const int32_t *box=prices.price_boxes[s];
            if(box[1]<top)top=box[1];
            if(box[1]+box[3]>bottom)bottom=box[1]+box[3];
        }
        if(top<sy+69||bottom>sy+89||bottom-top>9||late[1]+late[3]<=bottom)continue;
        for(int k=0;k<12;++k) {
            int both=1;
            for(int s=0;s<3;++s)if(s!=lower)both&=white_count(observation,left+36*s,sy,k)>=18;
            baseline|=both;
        }
        if(baseline)++choices;
    }
    if(choices!=1)return 0;
    out->layout_version=3;out->observed_prices=3;out->unmatched_prices=0;
    memcpy(out->price_boxes,prices.price_boxes,sizeof(out->price_boxes));return 1;
}
/* Preserve raw price groups. Only registered neutral trim inside a positively
 * matched gray/purple body is explained; no target-domain mask is used. */
static int closed_price_white(const RingObservation *observation,
                              const int32_t pose[4],const uint64_t explained[33],int x,int y) {
    if(x>=pose[0]&&x<pose[0]+36&&y>=pose[1]&&y<pose[1]+33
        &&((explained[y-pose[1]]>>(x-pose[0]))&1))return 0;
    return (int)((observation->white[y][x/64]>>(x%64))&1);
}
static int closed_price_observe(const RingObservation *observation,
                                const NG2RingOptions *options,NG2RingResult *result,NG2RingRow *row,
                                NG2RingCoverage *out,int side,int closed,const NG2RingSlot *found) {
    uint64_t explained[33]={0};const int32_t *pose=found->ignored_icon_box;
    if(found->ignored_container_id==9||found->ignored_container_id==10) {
        const R94BankEntry *entry=registered_closed(found->ignored_container_id);
        const R94BankIcon *icon=&entry->icons[0];
        for(int k=0;k<icon->count;k++) {
            const R94BankBright *p=&icon->bright[k];int lo=bank_min(p->r,bank_min(p->g,p->b));
            int hi=bank_max(p->r,bank_max(p->g,p->b));
            if(lo>140&&hi-lo<40)explained[p->dy]|=UINT64_C(1)<<p->dx;
        }
    }
    NG2RingCoverage prices=*out;prices.observed_prices=prices.unmatched_prices=0;
    memset(prices.price_boxes,0,sizeof(prices.price_boxes));
    int start=-1,last=-1000,left=row->left,sy=row->sy;
    for(int x=left-54;x<=left+126;x++) {
        int ink=0;
        if(x<left+126)for(int y=sy+69;y<sy+91;y++)ink|=closed_price_white(observation,pose,explained,x,y);
        if(ink){if(start<0)start=x;last=x;}
        if(start>=0&&((!ink&&x-last>3)||x==left+126)) {
            int count=0,matched=-1,y0=RING_HH,y1=0;
            for(int y=sy+69;y<sy+91;y++)for(int xx=start;xx<=last;xx++)
                if(closed_price_white(observation,pose,explained,xx,y)){count++;if(y<y0)y0=y;if(y>y1)y1=y;}
            if(!side||count>=18) {
                int perimeter=0;
                if(y0>0&&y1+1<RING_HH)for(int xx=start;xx<=last;xx++)
                    perimeter|=closed_price_white(observation,pose,explained,xx,y0-1)
                        ||closed_price_white(observation,pose,explained,xx,y1+1);
                prices.observed_prices++;
                for(int s=0;s<3;s++)if(start>=left+36*s-11&&last<left+36*s+12)matched=s;
                if(count<18||matched<0||prices.price_boxes[matched][2]>0||y1-y0+1>9||perimeter
                    ||(matched!=closed&&y1+1>sy+89)
                    ||(matched==closed&&y0<found->ignored_icon_box[1]+found->ignored_icon_box[3]))prices.unmatched_prices++;
                else {int32_t box[4]={start,y0,last-start+1,y1-y0+1};memcpy(prices.price_boxes[matched],box,sizeof(box));}
            }
            start=-1;
        }
    }
    int top=RING_HH,bottom=0,baseline=0;
    for(int s=0;s<3;s++) {
        const int32_t *box=prices.price_boxes[s];if(box[2]<=0){prices.unmatched_prices++;continue;}
        if(s!=closed){if(box[1]<top)top=box[1];if(box[1]+box[3]>bottom)bottom=box[1]+box[3];}
    }
    for(int k=0;k<12;k++) {
        int all=1;for(int s=0;s<3;s++)if(s!=closed)all&=white_count(observation,left+36*s,sy,k)>=18;
        baseline|=all;
    }
    if(!baseline||bottom-top>9)prices.unmatched_prices++;
    /* Record the new observation even on failure: legacy 3/extra0 may have
     * merged the authenticated body trim with a price. It cannot remain a
     * complete v2 certificate when the real price is incomplete. */
    out->observed_prices=prices.observed_prices;out->unmatched_prices=prices.unmatched_prices;
    memcpy(out->price_boxes,prices.price_boxes,sizeof(out->price_boxes));
    if(prices.observed_prices!=3||prices.unmatched_prices)return checkpoint(options,result);
    row->slots[closed]=*found;
    out->layout_version=2;out->ignored_containers=1;out->non_target_items=2;
    return checkpoint(options,result);
}
static int closed_price_recover(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingOptions *options,NG2RingResult *result,NG2RingRow *row,
                               NG2RingCoverage *out,int side) {
    if(out->observed_prices==3&&!out->unmatched_prices)return NG2_RING_OK;
    NG2ContainerMasks masks;NG2RingSlot found={0};int closed=-1,status;
    status=container_masks(rgba,options,result,&masks);if(status)return status;
    for(int s=0;s<3;s++) {
        NG2RingSlot slot=row->slots[s];status=closed_color_identity(rgba,&masks,options,result,&slot);
        if(status)return status;
        if(slot.ignored_container_id&&!slot.non_target_conflict) {
            if(closed>=0)return NG2_RING_OK;
            closed=s;found=slot;
        }
    }
    if(closed<0)return NG2_RING_OK;
    return closed_price_observe(observation,options,result,row,out,side,closed,&found);
}
/* Discover one row at the original full SIGN: separate complete price glyphs
 * or the existing closed-body price witness add only positive searches.
 * No row or partial search is replaced and sy is never shifted. */
static int closed_price_row(const unsigned char *rgba,const RingObservation *observation,
                            const NG2RingSign signs[12],int sign_count,
                            const NG2RingOptions *options,NG2RingResult *result,
                            NG2ShopPriceGeometry *separate_price) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||result->row_count||sign_count!=1
       ||signs[0].y1-signs[0].y0!=29)return NG2_RING_OK;
    NG2ContainerMasks masks;NG2RingRow selected={0};int accepted=0,have_masks=0,status;
    int generic=ng2_shop_lower_price_geometry(rgba,RING_RGBA,RING_W*4,separate_price);
    if(generic){
        selected.left=separate_price->left;selected.sy=separate_price->sy;accepted=1;
    }
    for(int side=0;!generic&&side<2;side++) {
        int left=signs[0].cx-72*side,sy=signs[0].sy,missing_bits=0;
        int32_t box[4]={left-54,sy+24,180,67};
        if(!box_valid(box)||partial_hud(left-18,sy+24,left+90,sy+91)
           ||!structural_face(&signs[0],left+72*side,sy))continue;
        for(int k=0;k<12;k++) {
            int absent=-1,n=0;
            for(int s=0;s<3;s++)if(white_count(observation,left+36*s,sy,k)<18){absent=s;n++;}
            if(n==1)missing_bits|=1<<absent;
        }
        if(!missing_bits)continue;
        int bright[3]={0};
        for(int s=0;s<3;s++)for(int y=sy+24;y<sy+66;y++)for(int x=left+36*s-17;x<left+36*s+18;x++) {
            const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
            bright[s]+=((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)>55;
        }
        if(bright[0]<24||bright[1]<24||bright[2]<24)continue;
        if(!have_masks){status=container_masks(rgba,options,result,&masks);if(status)return status;have_masks=1;}
        for(int missing=0;missing<3;missing++)if(missing_bits&(1<<missing)) {
            NG2RingSlot found={0};found.cx=left+36*missing;found.sy=sy;found.slot=missing;
            status=closed_color_identity(rgba,&masks,options,result,&found);if(status)return status;
            if(!found.ignored_container_id||found.non_target_conflict)continue;
            NG2RingRow proposal={0};NG2RingCoverage prices={0};proposal.left=left;proposal.sy=sy;
            status=closed_price_observe(observation,options,result,&proposal,&prices,0,missing,&found);
            if(status)return status;
            if(prices.observed_prices!=3||prices.unmatched_prices)continue;
            selected=proposal;accepted++;
        }
    }
    if(accepted!=1)return checkpoint(options,result);
    /* Reuse a previously scored identical positive domain where present;
     * the temporary closed-body identity above must not overwrite it. */
    memset(selected.slots,0,sizeof(selected.slots));
    for(int s=0;s<3;s++) {
        int reused=0;
        for(int p=0;p<result->partial_count;p++)if(result->partial[p].cx==selected.left+36*s
            &&result->partial[p].sy==selected.sy){selected.slots[s]=result->partial[p];reused=1;break;}
        if(!reused){status=score_slot(rgba,observation,selected.left+36*s,selected.sy,s,options,result,&selected.slots[s]);if(status)return status;}
        selected.slots[s].slot=s;
    }
    result->rows[0]=selected;result->row_count=1;
    return checkpoint(options,result);
}
static int side_coverage(const unsigned char *rgba,const RingObservation *observation,
                         const NG2RingSign signs[12],int sign_count,
                         const NG2RingOptions *options,NG2RingResult *result,int *handled) {
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY)return NG2_RING_OK;
    int selected=-1,selected_pair[2]={-1,-1},accepted=0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1},hits[2]={0,0};
        if(!side_scene_row(options->scene,row->left,row->sy))continue;
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(structural_face(&signs[i],row->left+72*side,row->sy)){pair[side]=i;hits[side]++;}
        if(hits[0]!=1||hits[1]!=1||pair[0]==pair[1]
           ||abs(signs[pair[1]].cx-signs[pair[0]].cx-72)>2||abs(signs[pair[1]].sy-signs[pair[0]].sy)>2)continue;
        accepted++;
        if(selected<0){selected=r;selected_pair[0]=pair[0];selected_pair[1]=pair[1];}
    }
    if(!accepted)return NG2_RING_OK;
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=4;out->board_mode=4;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=&signs[selected_pair[side]];
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    for(int i=0;i<sign_count;i++)if(i!=selected_pair[0]&&i!=selected_pair[1])out->unmatched_boards++;
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    if(out->unmatched_boards){out->failure_flags|=NG2_RING_COV_EXTRA_BOARD;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    side_price_witness(observation,row,out);
    if(out->observed_prices!=3||out->unmatched_prices) {
        NG2RingCoverage original=*out;
        if(side_separate_price_witness(observation,row,out)) {
            /* Keep the already authenticated closed-object layout2 path.
             * Only the unique lower price needs this compatibility probe;
             * unrecognized products retain the generic layout3 evidence. */
            int lower=-1;
            for(int s=0;s<3;++s)if(out->price_boxes[s][1]>=row->sy+82)lower=s;
            if(lower<0)return NG2_RING_KERNEL;
            NG2ContainerMasks masks;NG2RingSlot found=row->slots[lower];
            status=container_masks(rgba,options,result,&masks);if(status)return status;
            status=closed_color_identity(rgba,&masks,options,result,&found);if(status)return status;
            if(found.ignored_container_id&&!found.non_target_conflict)*out=original;
        }
    }
    if(out->layout_version!=3){status=closed_price_recover(rgba,observation,options,result,row,out,1);if(status)return status;}
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}
/* Policy5 observes a lower side opening two cells below the offer row.
 * Its twelve positive cells do not assert an unseen top/right offer-row wall.
 * Both Scene FLOOR caps and the independent complete raw endcaps are still
 * required; an actually shadowed cap can never certify target absence. */
static int lower_side_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!structural_row_cells(left,sy,&ax,&ay))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(gold<12)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int solid=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(int y=ay-1;y<=ay+3;y++)valid&=structural_tile(scene,solid,y)==NG2_TILE_GOLD;
        for(int x=ax-2;x<=ax+4;x++)valid&=structural_tile(scene,x,ay+3)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay+1)==NG2_TILE_GOLD;
        int opening=structural_tile(scene,gate,ay+2);
        valid&=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        if(valid)return 1;
    }
    return 0;
}
static int lower_side_coverage(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingSign signs[12],int sign_count,
                               const NG2RingOptions *options,NG2RingResult *result,int *handled) {
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY)return NG2_RING_OK;
    int selected=-1,selected_pair[2]={-1,-1},accepted=0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1},hits[2]={0,0};
        if(!lower_side_scene_row(options->scene,row->left,row->sy))continue;
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(structural_face(&signs[i],row->left+72*side,row->sy)){pair[side]=i;hits[side]++;}
        if(hits[0]!=1||hits[1]!=1||pair[0]==pair[1]
           ||abs(signs[pair[1]].cx-signs[pair[0]].cx-72)>2||abs(signs[pair[1]].sy-signs[pair[0]].sy)>2)continue;
        accepted++;
        if(selected<0){selected=r;selected_pair[0]=pair[0];selected_pair[1]=pair[1];}
    }
    if(!accepted)return NG2_RING_OK;
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=5;out->board_mode=5;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=&signs[selected_pair[side]];
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    for(int i=0;i<sign_count;i++)if(i!=selected_pair[0]&&i!=selected_pair[1])out->unmatched_boards++;
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    if(out->unmatched_boards){out->failure_flags|=NG2_RING_COV_EXTRA_BOARD;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    price_witness(observation,row,out);
    status=closed_price_recover(rgba,observation,options,result,row,out,0);if(status)return status;
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}
/* Policy6 keeps policy3's positive side entry and lower rail. A second
 * interior DOOR is observed as a DOOR, with an extra fixed solid-side GOLD
 * restoring twelve distinct positive GOLD positions. */
static int bottom_door_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!structural_row_cells(left,sy,&ax,&ay))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(gold<12)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int solid=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4;
        int first=ax-2+mirror,last=ax+3+mirror,doors=0,valid=1;
        for(int y=ay-1;y<=ay+3;y++)valid&=structural_tile(scene,solid,y)==NG2_TILE_GOLD;
        for(int x=first;x<=last;x++) {
            int kind=structural_tile(scene,x,ay+3);
            if(kind==NG2_TILE_GOLD)continue;
            if(kind==NG2_TILE_DOOR&&x>first&&x<last)doors++;else valid=0;
        }
        if(doors>1||(doors&&structural_tile(scene,solid,ay-2)!=NG2_TILE_GOLD))valid=0;
        valid&=structural_tile(scene,gate,ay)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay+2)==NG2_TILE_GOLD;
        int opening=structural_tile(scene,gate,ay+1);
        valid&=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        if(valid)return 1;
    }
    return 0;
}
/* Positive SIGN components retain the old ROI, size, count and horizontal
 * proof. Their common bottom locates this separate finite drawing form;
 * neither missing top pixels nor a wider center-y tolerance are invented. */
static int bottom_aligned_face(const NG2RingSign *face,int cx,int sy) {
    int32_t roi[4]={cx-18,sy-20,36,40};
    int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
    return box_valid(roi)&&box_valid(box)&&box[2]>=18&&box[2]<=36&&box[3]>=16&&box[3]<=40
        &&face->count>=150&&face->count<=box[2]*box[3]
        &&box[0]>=roi[0]&&box[1]>=roi[1]&&box[0]+box[2]<=roi[0]+36&&box[1]+box[3]<=roi[1]+40
        &&abs(face->cx-cx)<=2&&abs(box[0]+box[2]/2-cx)<=2&&abs(face->y1-sy-15)<=2;
}
static int bottom_aligned_pair(const NG2RingSign *a,const NG2RingSign *b,int left,int sy) {
    if(!bottom_aligned_face(a,left,sy)||!bottom_aligned_face(b,left+72,sy)
       ||abs(b->cx-a->cx-72)>2||abs(a->y1-b->y1)>2)return 0;
    const NG2RingSign *pair[2]={a,b};
    for(int anchor=0;anchor<2;anchor++) {
        const NG2RingSign *full=pair[anchor],*other=pair[1-anchor];
        if(structural_face(full,left+72*anchor,sy)
           &&other->x1-other->x0==full->x1-full->x0
           &&other->y1-other->y0<=full->y1-full->y0&&other->y0>=full->y0)return 1;
    }
    return 0;
}
static int bottom_door_coverage(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingSign signs[12],int sign_count,
                               const NG2RingOptions *options,NG2RingResult *result,int *handled) {
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY)return NG2_RING_OK;
    int selected=-1,selected_pair[2]={-1,-1},accepted=0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1},hits[2]={0,0};
        if(!bottom_door_scene_row(options->scene,row->left,row->sy))continue;
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(bottom_aligned_face(&signs[i],row->left+72*side,row->sy)){pair[side]=i;hits[side]++;}
        if(hits[0]!=1||hits[1]!=1||pair[0]==pair[1]
           ||!bottom_aligned_pair(&signs[pair[0]],&signs[pair[1]],row->left,row->sy))continue;
        accepted++;
        if(selected<0){selected=r;selected_pair[0]=pair[0];selected_pair[1]=pair[1];}
    }
    if(!accepted)return NG2_RING_OK;
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=6;out->board_mode=6;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=&signs[selected_pair[side]];
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    for(int i=0;i<sign_count;i++)if(i!=selected_pair[0]&&i!=selected_pair[1])out->unmatched_boards++;
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    if(out->unmatched_boards){out->failure_flags|=NG2_RING_COV_EXTRA_BOARD;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    price_witness(observation,row,out);
    status=closed_price_recover(rgba,observation,options,result,row,out,0);if(status)return status;
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}
/* Policy7 observes a left solid side and an entrance level with the offers.
 * Its single real full SIGN is independently joined to the existing strong
 * merchant witness; no absent second face or unseen lower rail is filled. */
static int single_sign_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||left<54||left>RING_W-126||sy<0||sy>RING_HH-91
       ||!structural_cell(left,448,&ax)||!structural_cell(sy+48,207,&ay)
       ||ax-2 < -11||ax+4>11||ay-2 < -5||ay+2>4)return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(gold<7)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int y=ay-2;y<=ay+2;y++)if(structural_tile(scene,ax-2,y)!=NG2_TILE_GOLD)return 0;
    if(structural_tile(scene,ax+4,ay-1)!=NG2_TILE_GOLD||structural_tile(scene,ax+4,ay+1)!=NG2_TILE_GOLD)return 0;
    int opening=structural_tile(scene,ax+4,ay);
    return opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
}
static int offer_footprint_scene_row(const NG2Scene *scene,int left,int sy);
static int single_sign_coverage(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingSign signs[12],int sign_count,
                               const NG2RingOptions *options,NG2RingResult *result,int *handled,
                               const NG2ShopPriceGeometry *separate_price) {
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||sign_count!=1)return NG2_RING_OK;
    int selected=-1,accepted=0;double selected_score=0.0,selected_cov=0.0;int32_t selected_box[4]={0};
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];
        if(!single_sign_scene_row(options->scene,row->left,row->sy)
           ||!structural_face(&signs[0],row->left,row->sy))continue;
        if(separate_price&&(row->left!=separate_price->left||row->sy!=separate_price->sy
            ||!offer_footprint_scene_row(options->scene,row->left,row->sy)))continue;
        double merchant=0.0,foreground=0.0;int32_t merchant_box[4]={0};
        for(int phase=0;phase<R94_MERCHANT_COUNT;phase++) {
            double score=0.0,fg=0.0;int32_t box[4]={0};
            int status=bank_icon(rgba,row->left+36,row->sy,&r94_merchants[phase],options,result,&score,&fg,box,1);
            if(status)return status;
            int qualifies=score>=.94&&fg>=.95,old=merchant>=.94&&foreground>=.95;
            if((qualifies!=old)?qualifies:score>merchant){merchant=score;foreground=fg;memcpy(merchant_box,box,sizeof(box));}
        }
        if(merchant<.94||foreground<.95||!box_valid(merchant_box)
           ||merchant_box[2]!=36||merchant_box[3]!=36||abs(merchant_box[0]-row->left-18)>3
           ||merchant_box[1]<row->sy-39||merchant_box[1]>row->sy-33)continue;
        accepted++;
        if(selected<0){selected=r;selected_score=merchant;selected_cov=foreground;memcpy(selected_box,merchant_box,sizeof(selected_box));}
    }
    if(!accepted)return NG2_RING_OK;
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=out->board_mode=7;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    out->merchant_score=selected_score;out->merchant_coverage=selected_cov;memcpy(out->merchant_box,selected_box,sizeof(selected_box));
    const NG2RingSign *face=&signs[0];int32_t board[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
    memcpy(out->board_boxes[0],board,sizeof(board));out->board_counts[0]=face->count;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    side_price_witness(observation,row,out);
    if(separate_price&&separate_price->left==row->left&&separate_price->sy==row->sy){
        /* Only a newly discovered ordinary-count0 row can use this raw
         * glyph geometry. No unrelated product is assigned an identity. */
        out->layout_version=3;out->observed_prices=3;out->unmatched_prices=0;
        memcpy(out->price_boxes,separate_price->boxes,sizeof(out->price_boxes));
    }else{status=closed_price_recover(rgba,observation,options,result,row,out,1);if(status)return status;}
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}
/* Policy8 observes both four-cell sides and the two lower entrance posts.
 * The center FLOOR connection is positive; unseen lower corners stay unknown. */
static int bottom_entry_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!structural_row_cells(left,sy,&ax,&ay)||ay-2 < -5)return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(gold<10)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int y=ay-2;y<=ay+1;y++)
        if(structural_tile(scene,ax-2,y)!=NG2_TILE_GOLD||structural_tile(scene,ax+4,y)!=NG2_TILE_GOLD)return 0;
    if(structural_tile(scene,ax,ay+3)!=NG2_TILE_GOLD||structural_tile(scene,ax+2,ay+3)!=NG2_TILE_GOLD
       ||structural_tile(scene,ax+1,ay+1)!=NG2_TILE_FLOOR||structural_tile(scene,ax+1,ay+2)!=NG2_TILE_FLOOR)return 0;
    int opening=structural_tile(scene,ax+1,ay+3);
    return opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
}
static int bottom_entry_coverage(const unsigned char *rgba,const RingObservation *observation,
                                const NG2RingSign signs[12],int sign_count,
                                const NG2RingOptions *options,NG2RingResult *result,int *handled) {
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||sign_count!=2)return NG2_RING_OK;
    int selected=-1,selected_pair[2]={-1,-1},accepted=0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1},hits[2]={0,0};
        if(!bottom_entry_scene_row(options->scene,row->left,row->sy))continue;
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(structural_face(&signs[i],row->left+72*side,row->sy)){pair[side]=i;hits[side]++;}
        if(hits[0]!=1||hits[1]!=1||pair[0]==pair[1]
           ||abs(signs[pair[1]].cx-signs[pair[0]].cx-72)>2||abs(signs[pair[1]].sy-signs[pair[0]].sy)>2)continue;
        accepted++;
        if(selected<0){selected=r;selected_pair[0]=pair[0];selected_pair[1]=pair[1];}
    }
    if(!accepted)return NG2_RING_OK;
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=out->board_mode=8;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=&signs[selected_pair[side]];
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    price_witness(observation,row,out);
    status=closed_price_recover(rgba,observation,options,result,row,out,0);if(status)return status;
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}
/* Policy9 authenticates the observed offer footprint independently of the
 * outside room walls. Three positive floors below the ITEM row cover the
 * lower product/price region; the whole strip stays in the non-HUD center. */
static int offer_footprint_row_cells(int left,int sy,int *ax,int *ay) {
    return left>=197&&left<=537&&sy>=21&&sy<=224
        &&structural_cell(left,448,ax)&&structural_cell(sy+48,207,ay)
        &&*ax-2>=-11&&*ax+4<=11&&*ay>=-5&&*ay+1<=4;
}
static int offer_footprint_scene_base(const NG2Scene *scene,int left,int sy,int *closed_slot) {
    int ax,ay,gold=0,unknown=-1;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!offer_footprint_row_cells(left,sy,&ax,&ay))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=scene->tiles[i]==NG2_TILE_GOLD;
    if(!gold)return 0;
    for(int x=ax;x<=ax+2;x++) {
        int below=structural_tile(scene,x,ay+1);
        if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
        if(below!=NG2_TILE_FLOOR) {
            if(!closed_slot||below!=NG2_TILE_UNKNOWN||unknown>=0)return 0;
            unknown=x-ax;
        }
    }
    for(int i=0;i<NG2_TILE_COUNT;i++) {
        int x=i%23-11,y=i/23-5;
        int item=y==ay&&x>=ax&&x<=ax+2;
        int protected=(y==ay&&x>=ax-1&&x<=ax+3)
            ||((y==ay-1||y==ay+1)&&x>=ax&&x<=ax+2);
        if((scene->tiles[i]==NG2_TILE_ITEM&&!item)||scene->protected_cells[i]!=protected)return 0;
    }
    if(closed_slot)*closed_slot=unknown;
    return structural_tile(scene,ax-1,ay)==NG2_TILE_FLOOR&&structural_tile(scene,ax+3,ay)==NG2_TILE_FLOOR;
}
static int offer_footprint_scene_row(const NG2Scene *scene,int left,int sy) {
    return offer_footprint_scene_base(scene,left,sy,NULL);
}
/* This distinct fourteen-GOLD enclosure observes an entrance two cells above
 * the offers. Its complete raw strip has the ordinary box/HUD checks; it
 * does not widen policy9's central footprint or infer an unseen lower wall. */
static int upper_side_row_cells(int left,int sy,int *ax,int *ay) {
    return left>=197&&left<=537&&sy>=21&&sy<=RING_HH-91
        &&structural_cell(left,448,ax)&&structural_cell(sy+48,207,ay)
        &&*ax-2>=-11&&*ax+4<=11&&*ay-5>=-5&&*ay+2<=4;
}
static int upper_side_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay,gold=0;
    if(!scene||scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
       ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||!upper_side_row_cells(left,sy,&ax,&ay))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++) {
        int x=i%23-11,y=i/23-5;
        int item=y==ay&&x>=ax&&x<=ax+2;
        int protected=(y==ay&&x>=ax-1&&x<=ax+3)
            ||((y==ay-1||y==ay+1)&&x>=ax&&x<=ax+2);
        if((scene->tiles[i]==NG2_TILE_ITEM&&!item)||scene->protected_cells[i]!=protected)return 0;
        gold+=scene->tiles[i]==NG2_TILE_GOLD;
    }
    if(gold<14)return 0;
    for(int x=ax;x<=ax+2;x++)if(structural_tile(scene,x,ay)!=NG2_TILE_ITEM
        ||structural_tile(scene,x,ay+1)!=NG2_TILE_FLOOR)return 0;
    if(structural_tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||structural_tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int solid=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(int y=ay-5;y<=ay+2;y++)valid&=structural_tile(scene,solid,y)==NG2_TILE_GOLD;
        for(int k=0;k<5;k++)valid&=structural_tile(scene,solid+(mirror?-k:k),ay-5)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay-3)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay-1)==NG2_TILE_GOLD;
        int opening=structural_tile(scene,gate,ay-2);
        valid&=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        if(valid)return 1;
    }
    return 0;
}
/* One real face is sufficient only with an independently observed enclosure:
 * the solid side, lower rail and opposite post contain fourteen distinct GOLD
 * cells, and the opening is two rows below the offers. Both orientations use
 * the same relative evidence; no unseen wall or supporting floor is filled. */
static int single_offer_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay;
    if(!offer_footprint_scene_row(scene,left,sy)
       ||!offer_footprint_row_cells(left,sy,&ax,&ay)||ay-3 < -5||ay+3>4)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int wall=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(int y=ay-3;y<=ay+3;y++)valid&=structural_tile(scene,wall,y)==NG2_TILE_GOLD;
        for(int x=ax-2;x<=ax+4;x++)valid&=structural_tile(scene,x,ay+3)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay+1)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay+2)==NG2_TILE_FLOOR;
        if(valid)return 1;
    }
    return 0;
}
/* One full face plus an observed lower entry and five-cell solid side.
 * These seven distinct GOLD positions replace no unseen wall or offer. */
static int single_lower_entry_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay;
    if(!offer_footprint_scene_row(scene,left,sy)
       ||!offer_footprint_row_cells(left,sy,&ax,&ay)||ay-2 < -5||ay+3>4)return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int wall=mirror?ax-2:ax+4,rail=1;
        for(int y=ay-2;y<=ay+2;y++)rail&=structural_tile(scene,wall,y)==NG2_TILE_GOLD;
        if(!rail)continue;
        for(int gate=ax;gate<=ax+2;gate++)
            if(structural_tile(scene,gate-1,ay+3)==NG2_TILE_GOLD
               &&structural_tile(scene,gate+1,ay+3)==NG2_TILE_GOLD
               &&structural_tile(scene,gate,ay+1)==NG2_TILE_FLOOR
               &&structural_tile(scene,gate,ay+2)==NG2_TILE_FLOOR
               &&structural_tile(scene,gate,ay+3)==NG2_TILE_FLOOR)return 1;
    }
    return 0;
}
/* A distinct high entrance is observed four cells above the offers. At row1
 * all three lower floors fit; seven roof cells, seven solid-side cells and
 * the opposite lower post supply fourteen distinct GOLD supports. This
 * one-face proof fills neither an unseen lower wall nor a missing offer. */
static int single_high_upper_row_cells(int left,int sy,int *ax,int *ay) {
    return offer_footprint_row_cells(left,sy,ax,ay)&&*ay==1;
}
static int single_high_upper_scene_row(const NG2Scene *scene,int left,int sy) {
    int ax,ay;
    if(!offer_footprint_scene_row(scene,left,sy)
       ||!single_high_upper_row_cells(left,sy,&ax,&ay))return 0;
    for(int mirror=0;mirror<2;mirror++) {
        int solid=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(int y=ay-5;y<=ay+1;y++)valid&=structural_tile(scene,solid,y)==NG2_TILE_GOLD;
        for(int x=ax-2;x<=ax+4;x++)valid&=structural_tile(scene,x,ay-5)==NG2_TILE_GOLD;
        valid&=structural_tile(scene,gate,ay-3)==NG2_TILE_GOLD;
        int opening=structural_tile(scene,gate,ay-4);
        valid&=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        if(valid)return 1;
    }
    return 0;
}
/* A name can split the other real face below its observed top. The full
 * adjacent component anchors the row; a fragment's centroid cannot move it.
 * This is positive paired geometry, not a wider center-y tolerance. */
static int offer_footprint_pair(const NG2RingSign *a,const NG2RingSign *b,int left,int sy) {
    const NG2RingSign *pair[2]={a,b};
    if(abs(b->cx-a->cx-72)>2)return 0;
    if(structural_face(a,left,sy)&&structural_face(b,left+72,sy)
       &&abs(b->sy-a->sy)<=2)return 1;
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=pair[side];int cx=left+72*side;
        int32_t roi[4]={cx-18,sy-20,36,40};
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        if(!box_valid(roi)||!box_valid(box)||box[2]<18||box[2]>36||box[3]<16||box[3]>40
           ||face->count<150||face->count>box[2]*box[3]
           ||box[0]<roi[0]||box[1]<roi[1]||box[0]+box[2]>roi[0]+36||box[1]+box[3]>roi[1]+40
           ||abs(face->cx-cx)>2||abs(box[0]+box[2]/2-cx)>2)return 0;
    }
    for(int anchor=0;anchor<2;anchor++) {
        const NG2RingSign *full=pair[anchor],*fragment=pair[1-anchor];
        if(structural_face(full,left+72*anchor,sy)&&fragment->y0==full->y0
           &&fragment->y1<full->y1
           &&abs((fragment->x1-fragment->x0)-(full->x1-full->x0))<=2)return 1;
    }
    return 0;
}
/* The observer may seed both measured centers of one physical pair. Keep
 * both hypotheses and their positive searches; only their physical count is
 * shared. Equal indices identify the exact original components, including
 * their pixel count and bounds, not merely two nearby yellow rectangles. */
static int offer_pair_components(const NG2RingSign signs[12],int sign_count,
                                 const NG2RingRow *a,const NG2RingRow *b) {
    int pair[2][2]={{-1,-1},{-1,-1}},hits[2][2]={{0}};
    const NG2RingRow *rows[2]={a,b};
    if(sign_count!=2||a->left!=b->left||abs(a->sy-b->sy)>2)return 0;
    for(int r=0;r<2;r++) {
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(abs(signs[i].cx-rows[r]->left-72*side)<=2){pair[r][side]=i;hits[r][side]++;}
        if(hits[r][0]!=1||hits[r][1]!=1||pair[r][0]==pair[r][1]
           ||(rows[r]->sy!=signs[pair[r][0]].sy&&rows[r]->sy!=signs[pair[r][1]].sy)
           ||!offer_footprint_pair(&signs[pair[r][0]],&signs[pair[r][1]],rows[r]->left,rows[r]->sy))return 0;
    }
    return pair[0][0]==pair[1][0]&&pair[0][1]==pair[1][1];
}
static int offer_pair_alias(const NG2RingSign signs[12],int sign_count,
                            const NG2RingRow *a,const NG2RingRow *b) {
    int ax,ay,bx,by;
    int32_t strips[2][4]={{a->left-54,a->sy+24,180,67},{b->left-54,b->sy+24,180,67}};
    return box_valid(strips[0])&&box_valid(strips[1])
        &&structural_cell(a->left,448,&ax)&&structural_cell(a->sy+48,207,&ay)
        &&structural_cell(b->left,448,&bx)&&structural_cell(b->sy+48,207,&by)
        &&ax==bx&&ay==by&&offer_pair_components(signs,sign_count,a,b);
}
/* A local lighting witness for an already observed FLOOR endcap. It does not
 * change the material predicate: the independent full 25x25 sample must pass
 * it. A textured, visible half may instead prove the same chromaticity with
 * at most 3% red-normalized channel difference and 4/5..5/4 red gain. This is
 * only used by target-only offer policies9/11, after exact Scene projection;
 * old coverage policies and NG2Perception keep their original predicates. */
static int offer_half_floor_base(NG2RingEndcap full,NG2RingEndcap half) {
    if(!material_floor(full)||full.count!=625||half.count<=0||half.spread!=1
       ||half.r<6||half.r>52||half.g<3||half.b<1
       ||100*(half.count-half.black_count)<90*half.count
       ||625*half.bright_count>=24*half.count
       ||5*half.r<4*full.r||4*half.r>5*full.r)return 0;
    return 1;
}
static int offer_half_floor(NG2RingEndcap full,NG2RingEndcap half) {
    if(!offer_half_floor_base(full,half))return 0;
    int reference[2]={full.g*half.r,full.b*half.r};
    int observed[2]={half.g*full.r,half.b*full.r};
    for(int c=0;c<2;c++) {
        int bound=reference[c]>observed[c]?reference[c]:observed[c];
        if(100*abs(reference[c]-observed[c])>3*bound)return 0;
    }
    return 1;
}
static int offer_endcap_witness(const unsigned char *rgba,const RingObservation *observation,
                               const NG2Scene *scene,int cx,int sy,NG2RingEndcap *out) {
    if(endcap_witness(rgba,observation,cx,sy,out))return 1;
    int x,y;
    if(!out->floor_full||!structural_cell(cx,448,&x)||!structural_cell(sy+48,207,&y)
       ||structural_tile(scene,x,y)!=NG2_TILE_FLOOR
       ||100*(out->count-out->black_count)<90*out->count
       ||out->bright_count>=24||out->price_ink_count>=18)return 0;
    if(!out->floor_upper)out->floor_upper=offer_half_floor(*out,
        material_sample(rgba,out->box[0],out->box[1],25,12));
    if(!out->floor_lower)out->floor_lower=offer_half_floor(*out,
        material_sample(rgba,out->box[0],out->box[1]+12,25,13));
    return out->floor_upper&&out->floor_lower;
}
typedef struct { uint16_t numerator,denominator; } OfferHue;
typedef struct {
    uint64_t sum[3];int count,visible;
    OfferHue hue[2];
} OfferMoments;
static int offer_hue_order(const void *aa,const void *bb) {
    const OfferHue *a=aa,*b=bb;
    unsigned left=(unsigned)a->numerator*b->denominator;
    unsigned right=(unsigned)b->numerator*a->denominator;
    return (left>right)-(left<right);
}
static OfferMoments offer_material_moments(const unsigned char *rgba,int left,int top,int width,int height) {
    OfferMoments out={0};OfferHue ratios[2][625];
    if(width<=0||height<=0||width>25||height>25||left<0||top<0
       ||left>RING_W-width||top>RING_HH-height)return out;
    out.count=width*height;
    for(int y=top;y<top+height;y++)for(int x=left;x<left+width;x++) {
        const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
        for(int c=0;c<3;c++)out.sum[c]+=p[c];
        /* Exactly the existing material_sample nonblack domain. */
        if(p[0]<6||p[1]<3)continue;
        ratios[0][out.visible]=(OfferHue){p[1],p[0]};
        ratios[1][out.visible]=(OfferHue){p[2],p[0]};
        ++out.visible;
    }
    if(out.visible)for(int c=0;c<2;c++) {
        qsort(ratios[c],(size_t)out.visible,sizeof(ratios[c][0]),offer_hue_order);
        out.hue[c]=ratios[c][out.visible/2];
    }
    return out;
}
static int offer_chroma_close(uint64_t a,uint64_t b) {
    uint64_t bound=a>b?a:b,difference=a>b?a-b:b-a;
    return bound&&UINT64_C(100)*difference<=UINT64_C(3)*bound;
}
/* Independent raw moments keep the old3% bound. A channel sum alone could
 * hide opposite-colored pixels, so the visible per-pixel hue medians must
 * also agree. Median ties select n/2, as material_sample does. At most625
 * 8-bit pixels give sums<=159375 and cross-products*100 below2^42. */
static int offer_half_moments(NG2RingEndcap full,NG2RingEndcap half,
                              OfferMoments fm,OfferMoments hm) {
    if(!offer_half_floor_base(full,half)||fm.count!=625||hm.count!=half.count
       ||fm.visible!=full.count-full.black_count
       ||hm.visible!=half.count-half.black_count||!fm.visible||!hm.visible
       ||!fm.sum[0]||!hm.sum[0]
       ||UINT64_C(5)*hm.sum[0]*(unsigned)fm.count<UINT64_C(4)*fm.sum[0]*(unsigned)hm.count
       ||UINT64_C(4)*hm.sum[0]*(unsigned)fm.count>UINT64_C(5)*fm.sum[0]*(unsigned)hm.count)return 0;
    for(int c=0;c<2;c++) {
        if(!offer_chroma_close(fm.sum[c+1]*hm.sum[0],hm.sum[c+1]*fm.sum[0])
           ||!fm.hue[c].numerator||!hm.hue[c].numerator
           ||!offer_chroma_close((uint64_t)fm.hue[c].numerator*hm.hue[c].denominator,
                                (uint64_t)hm.hue[c].numerator*fm.hue[c].denominator))return 0;
    }
    return 1;
}
/* Policy17 alone may use this second floor proof. Existing complete caps
 * short-circuit unchanged. On the new path both halves retain every base
 * guard, including a half whose original material predicate already passed.
 * No Scene cell, positive search region, price rule or ABI is changed. */
static int offer_moment_endcap_witness(const unsigned char *rgba,const RingObservation *observation,
                                      const NG2Scene *scene,int cx,int sy,NG2RingEndcap *out) {
    if(offer_endcap_witness(rgba,observation,scene,cx,sy,out))return 1;
    int x,y;
    if(!out->floor_full||!material_floor(*out)||out->count!=625
       ||!structural_cell(cx,448,&x)||!structural_cell(sy+48,207,&y)
       ||structural_tile(scene,x,y)!=NG2_TILE_FLOOR
       ||100*(out->count-out->black_count)<90*out->count
       ||out->bright_count>=24||out->price_ink_count>=18)return 0;
    NG2RingEndcap upper=material_sample(rgba,out->box[0],out->box[1],25,12);
    NG2RingEndcap lower=material_sample(rgba,out->box[0],out->box[1]+12,25,13);
    if(!offer_half_floor_base(*out,upper)||!offer_half_floor_base(*out,lower))return 0;
    OfferMoments full=offer_material_moments(rgba,out->box[0],out->box[1],25,25);
    if(!out->floor_upper)out->floor_upper=offer_half_moments(*out,upper,full,
        offer_material_moments(rgba,out->box[0],out->box[1],25,12));
    if(!out->floor_lower)out->floor_lower=offer_half_moments(*out,lower,full,
        offer_material_moments(rgba,out->box[0],out->box[1]+12,25,13));
    return out->floor_upper&&out->floor_lower;
}
static int binary_cell_certificate(const NG2RingSlot *slot,int cx,int sy,int index,const int32_t strip[4]);
/* A preceding independent layout may already have swept this exact five-cell
 * strip and its complete name union. Reuse only its complete numeric pixel
 * proof on the same physical row, never a score from an unqualified probe. */
static int coverage_primary_proven(const NG2RingResult *result,const NG2RingRow *row) {
    const NG2RingCoverage *w=&result->certificate;
    int32_t strip[4]={row->left-54,row->sy+24,180,67};
    if(result->outcome!=NG2_RING_UNKNOWN||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE
       ||result->partial_count!=2||w->layout_version!=1||w->accepted_rows!=1
       ||w->row_index<0||w->row_index>=result->row_count||row!=&result->rows[w->row_index]||w->observed_items!=3
       ||w->row[0]!=row->left||w->row[1]!=row->sy
       ||memcmp(w->strip_box,strip,sizeof(strip)))return 0;
    for(int s=0;s<3;s++)if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,strip))return 0;
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,strip)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,strip);
}
/* Every numerical alias owns its full five-cell and wider name union. An
 * otherwise complete selected row cannot erase a positive at another alias's
 * exclusive edge. Reuse retains the old exact numeric-row/strip predicate. */
typedef struct {
    int valid,row_index;
    int32_t strip[4];
    NG2RingRow row;
    NG2RingSlot partial[2];
} OfferSweepProof;
static int offer_alias_sweep(const unsigned char *rgba,const RingObservation *observation,
                             const NG2RingOptions *options,NG2RingResult *result,
                             const NG2RingResult *prior,const int aliases[4],int count,int selected,
                             OfferSweepProof proofs[4]) {
    NG2RingSlot selected_partial[2];int saved=0;
    for(int i=0;i<count;i++) {
        int r=aliases[i],status=NG2_RING_OK;NG2RingResult work=*result;
        OfferSweepProof *proof=&proofs[r];
        int32_t strip[4]={work.rows[r].left-54,work.rows[r].sy+24,180,67};
        if(proof->valid&&proof->row_index==r&&proof->row.left==work.rows[r].left
            &&proof->row.sy==work.rows[r].sy&&!memcmp(proof->strip,strip,sizeof(strip))) {
            work.rows[r]=proof->row;work.partial_count=2;
            work.partial[0]=proof->partial[0];work.partial[1]=proof->partial[1];
            status=checkpoint(options,&work);
        } else if(coverage_primary_proven(prior,&prior->rows[r])) {
            work.rows[r]=prior->rows[r];work.partial_count=2;
            work.partial[0]=prior->partial[0];work.partial[1]=prior->partial[1];
            status=checkpoint(options,&work);
        } else {
            status=binary_primary(rgba,options,&work,&work.rows[r]);
            if(!status&&work.outcome==NG2_RING_UNKNOWN)
                status=binary_word_veto(observation,options,&work,&work.rows[r]);
        }
        if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
        /* This cache belongs to this one immutable coverage invocation.
         * It records completed pixel searches, never a numeric certificate. */
        proof->valid=1;proof->row_index=r;memcpy(proof->strip,strip,sizeof(strip));
        proof->row=work.rows[r];proof->partial[0]=work.partial[0];proof->partial[1]=work.partial[1];
        result->checks=work.checks;result->finished_ns=work.finished_ns;
        result->rows[r]=work.rows[r];
        if(r==selected) {
            selected_partial[0]=work.partial[0];selected_partial[1]=work.partial[1];saved=1;
        }
    }
    if(!saved)return NG2_RING_KERNEL;
    result->partial_count=2;result->partial[0]=selected_partial[0];result->partial[1]=selected_partial[1];
    return NG2_RING_OK;
}
static int alias_sweep_cached121(const unsigned char *rgba,const RingObservation *observation,
                             const NG2RingOptions *options,NG2RingResult *result,
                             const NG2RingResult *prior,const int aliases[4],int count,int selected,
                             OfferSweepProof proofs[4],NG2BoundCache121 *cache) {
    NG2RingSlot selected_partial[2];int saved=0;
    for(int i=0;i<count;i++) {
        int r=aliases[i],status=NG2_RING_OK;NG2RingResult work=*result;
        OfferSweepProof *proof=&proofs[r];
        int32_t strip[4]={work.rows[r].left-54,work.rows[r].sy+24,180,67};
        if(proof->valid&&proof->row_index==r&&proof->row.left==work.rows[r].left
            &&proof->row.sy==work.rows[r].sy&&!memcmp(proof->strip,strip,sizeof(strip))) {
            work.rows[r]=proof->row;work.partial_count=2;
            work.partial[0]=proof->partial[0];work.partial[1]=proof->partial[1];
            status=checkpoint(options,&work);
        } else if(coverage_primary_proven(prior,&prior->rows[r])) {
            work.rows[r]=prior->rows[r];work.partial_count=2;
            work.partial[0]=prior->partial[0];work.partial[1]=prior->partial[1];
            status=checkpoint(options,&work);
        } else {
            status=binary_primary121(rgba,options,&work,&work.rows[r],cache);
            if(!status&&work.outcome==NG2_RING_UNKNOWN)
                status=binary_word_veto(observation,options,&work,&work.rows[r]);
        }
        if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
        /* This cache belongs to this one immutable coverage invocation.
         * It records completed pixel searches, never a numeric certificate. */
        proof->valid=1;proof->row_index=r;memcpy(proof->strip,strip,sizeof(strip));
        proof->row=work.rows[r];proof->partial[0]=work.partial[0];proof->partial[1]=work.partial[1];
        result->checks=work.checks;result->finished_ns=work.finished_ns;
        result->rows[r]=work.rows[r];
        if(r==selected) {
            selected_partial[0]=work.partial[0];selected_partial[1]=work.partial[1];saved=1;
        }
    }
    if(!saved)return NG2_RING_KERNEL;
    result->partial_count=2;result->partial[0]=selected_partial[0];result->partial[1]=selected_partial[1];
    return NG2_RING_OK;
}
static int alias_sweep121(const unsigned char *rgba,const RingObservation *observation,
                          const NG2RingOptions *options,NG2RingResult *result,
                          const NG2RingResult *prior,const int aliases[4],int count,int selected,
                          OfferSweepProof proofs[4]) {
    if(count<1||count>4)return NG2_RING_KERNEL;
    int x0=RING_W,y0=RING_HH,x1=0,y1=0;
    for(int i=0;i<count;i++) {
        if(aliases[i]<0||aliases[i]>=result->row_count)return NG2_RING_KERNEL;
        const NG2RingRow *row=&result->rows[aliases[i]];
        int32_t strip[4]={row->left-54,row->sy+24,180,67};if(!box_valid(strip))return NG2_RING_KERNEL;
        if(strip[0]<x0)x0=strip[0];
        if(strip[1]<y0)y0=strip[1];
        if(strip[0]+180>x1)x1=strip[0]+180;
        if(strip[1]+67>y1)y1=strip[1]+67;
    }
    NG2BoundCache121 cache={.x0=x0,.y0=y0,.width=x1-x0,.height=y1-y0};
    size_t sprite_count=sizeof(sprites)/sizeof(sprites[0]);
    if(cache.width<1||cache.width>184||cache.height<1||cache.height>87)return NG2_RING_KERNEL;
    cache.area=(size_t)cache.width*(size_t)cache.height;
    if(cache.area>SIZE_MAX/sprite_count||cache.area*sprite_count>SIZE_MAX/sizeof(double))return NG2_RING_ALLOCATION;
    size_t total=cache.area*sprite_count;
    cache.values=malloc(total*sizeof(*cache.values));cache.valid=calloc(total,1);
    if(!cache.values||!cache.valid){free(cache.values);free(cache.valid);cache.values=NULL;cache.valid=NULL;}
    int status=alias_sweep_cached121(rgba,observation,options,result,prior,aliases,count,selected,proofs,&cache);
    free(cache.values);free(cache.valid);return status;
}
static int binary_primary123(const unsigned char *rgba,const NG2RingOptions *options,
                          NG2RingResult *result,NG2RingRow *row,NG2BoundCache121 *cache) {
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
        for(int y=row->sy+24;y<=row->sy+91-sp->height;y++) {
            if((status=checkpoint(options,result)))return status;
            for(int x=row->left-54;x<=row->left+126-sp->width;x++) {
                int cell=(x+sp->width/2-(row->left-54))/36;
                if(cell<0||cell>=5)return NG2_RING_KERNEL;
                double bound=bound121(rgba,sp,s,x,y,cache);int cached=-1;
                uint32_t members=xmasks[x-mask_x0]&ymasks[y-mask_y0];
                while(members) {
                    int p=__builtin_ctz(members);members&=members-1;
                    if(cached<0||probes[p].ready)cached=p;
                    if(probes[p].ready)break;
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
static int alias_sweep_cached123(const unsigned char *rgba,const RingObservation *observation,
                             const NG2RingOptions *options,NG2RingResult *result,
                             const NG2RingResult *prior,const int aliases[4],int count,int selected,
                             OfferSweepProof proofs[4],NG2BoundCache121 *cache) {
    NG2RingSlot selected_partial[2];int saved=0;
    for(int i=0;i<count;i++) {
        int r=aliases[i],status=NG2_RING_OK;NG2RingResult work=*result;
        OfferSweepProof *proof=&proofs[r];
        int32_t strip[4]={work.rows[r].left-54,work.rows[r].sy+24,180,67};
        if(proof->valid&&proof->row_index==r&&proof->row.left==work.rows[r].left
            &&proof->row.sy==work.rows[r].sy&&!memcmp(proof->strip,strip,sizeof(strip))) {
            work.rows[r]=proof->row;work.partial_count=2;
            work.partial[0]=proof->partial[0];work.partial[1]=proof->partial[1];
            status=checkpoint(options,&work);
        } else if(coverage_primary_proven(prior,&prior->rows[r])) {
            work.rows[r]=prior->rows[r];work.partial_count=2;
            work.partial[0]=prior->partial[0];work.partial[1]=prior->partial[1];
            status=checkpoint(options,&work);
        } else {
            status=binary_primary123(rgba,options,&work,&work.rows[r],cache);
            if(!status&&work.outcome==NG2_RING_UNKNOWN)
                status=binary_word_veto(observation,options,&work,&work.rows[r]);
        }
        if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
        /* This cache belongs to this one immutable coverage invocation.
         * It records completed pixel searches, never a numeric certificate. */
        proof->valid=1;proof->row_index=r;memcpy(proof->strip,strip,sizeof(strip));
        proof->row=work.rows[r];proof->partial[0]=work.partial[0];proof->partial[1]=work.partial[1];
        result->checks=work.checks;result->finished_ns=work.finished_ns;
        result->rows[r]=work.rows[r];
        if(r==selected) {
            selected_partial[0]=work.partial[0];selected_partial[1]=work.partial[1];saved=1;
        }
    }
    if(!saved)return NG2_RING_KERNEL;
    result->partial_count=2;result->partial[0]=selected_partial[0];result->partial[1]=selected_partial[1];
    return NG2_RING_OK;
}
static int alias_sweep123(const unsigned char *rgba,const RingObservation *observation,
                          const NG2RingOptions *options,NG2RingResult *result,
                          const NG2RingResult *prior,const int aliases[4],int count,int selected,
                          OfferSweepProof proofs[4]) {
    if(count<1||count>4)return NG2_RING_KERNEL;
    int x0=RING_W,y0=RING_HH,x1=0,y1=0;
    for(int i=0;i<count;i++) {
        if(aliases[i]<0||aliases[i]>=result->row_count)return NG2_RING_KERNEL;
        const NG2RingRow *row=&result->rows[aliases[i]];
        int32_t strip[4]={row->left-54,row->sy+24,180,67};if(!box_valid(strip))return NG2_RING_KERNEL;
        if(strip[0]<x0)x0=strip[0];
        if(strip[1]<y0)y0=strip[1];
        if(strip[0]+180>x1)x1=strip[0]+180;
        if(strip[1]+67>y1)y1=strip[1]+67;
    }
    NG2BoundCache121 cache={.x0=x0,.y0=y0,.width=x1-x0,.height=y1-y0};
    size_t sprite_count=sizeof(sprites)/sizeof(sprites[0]);
    if(cache.width<1||cache.width>184||cache.height<1||cache.height>87)return NG2_RING_KERNEL;
    cache.area=(size_t)cache.width*(size_t)cache.height;
    if(cache.area>SIZE_MAX/sprite_count||cache.area*sprite_count>SIZE_MAX/sizeof(double))return NG2_RING_ALLOCATION;
    size_t total=cache.area*sprite_count;
    cache.values=malloc(total*sizeof(*cache.values));cache.valid=calloc(total,1);
    if(!cache.values||!cache.valid){free(cache.values);free(cache.valid);cache.values=NULL;cache.valid=NULL;}
    int status=alias_sweep_cached123(rgba,observation,options,result,prior,aliases,count,selected,proofs,&cache);
    free(cache.values);free(cache.valid);return status;
}
static int offer_footprint_coverage_mode(const unsigned char *rgba,const RingObservation *observation,
                                const NG2RingSign signs[12],int sign_count,
                                const NG2RingOptions *options,NG2RingResult *result,int *handled,int kind,
                                OfferSweepProof proofs[4]) {
    int closed=kind==1,lower_entry=kind==4,high_upper=kind==5;
    int single=kind==2||lower_entry||high_upper,upper=kind==3;
    *handled=0;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||sign_count!=(single?1:2))return NG2_RING_OK;
    int selected=-1,selected_pair[2]={-1,-1},selected_closed=-1,accepted=0,aliases[4],alias_count=0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1},hits[2]={0,0};
        int missing=-1;
        if(high_upper?!single_high_upper_scene_row(options->scene,row->left,row->sy)
                 :lower_entry?!single_lower_entry_scene_row(options->scene,row->left,row->sy)
                 :upper?!upper_side_scene_row(options->scene,row->left,row->sy)
                 :closed?(!offer_footprint_scene_base(options->scene,row->left,row->sy,&missing)||missing<0)
                 :single?!single_offer_scene_row(options->scene,row->left,row->sy)
                        :!offer_footprint_scene_row(options->scene,row->left,row->sy))continue;
        for(int side=0;side<2;side++)for(int i=0;i<sign_count;i++)
            if(abs(signs[i].cx-row->left-72*side)<=2){pair[side]=i;hits[side]++;}
        if(single) {
            int side=hits[0]==1?0:1;
            /* A single face cannot borrow the paired-fragment proof. Its
             * canonical 29-row extent must be physically present. */
            if(hits[0]+hits[1]!=1||pair[side]<0
               ||!structural_face(&signs[pair[side]],row->left+72*side,row->sy)
               ||signs[pair[side]].y1-signs[pair[side]].y0!=29)continue;
        } else if(hits[0]!=1||hits[1]!=1||pair[0]==pair[1]
                  ||!offer_footprint_pair(&signs[pair[0]],&signs[pair[1]],row->left,row->sy))continue;
        if(!closed&&!single&&selected>=0
           &&offer_pair_alias(signs,sign_count,&result->rows[selected],row)) {
            aliases[alias_count++]=r;continue;
        }
        accepted++;
        if(selected<0){selected=r;selected_pair[0]=pair[0];selected_pair[1]=pair[1];selected_closed=missing;
            aliases[alias_count++]=r;}
    }
    if(!accepted)return NG2_RING_OK;
    *handled=1;
    NG2RingCoverage *out=&result->certificate;NG2RingRow *row=&result->rows[selected];
    int reuse=coverage_primary_proven(result,row);NG2RingResult prior=*result;
    memset(out,0,sizeof(*out));out->layout_version=1;out->policy_version=out->board_mode=high_upper?18:lower_entry?17:upper?15:single?11:closed?10:9;
    out->accepted_rows=accepted;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    for(int side=0;side<2;side++) {
        if(selected_pair[side]<0)continue;
        const NG2RingSign *face=&signs[selected_pair[side]];
        int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    if(accepted!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    /* A sibling filtered by this policy's material/row domain still owns
     * positive pixels. Account for the whole original physical pair before
     * its selected numeric row may certify absence. */
    if(!closed&&!single)for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *sibling=&result->rows[r];int found=0;
        if(!offer_pair_components(signs,sign_count,row,sibling))continue;
        int32_t sibling_strip[4]={sibling->left-54,sibling->sy+24,180,67};
        if(!box_valid(sibling_strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
        if(!offer_pair_alias(signs,sign_count,row,sibling)){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
        for(int i=0;i<alias_count;i++)found|=aliases[i]==r;
        if(!found)aliases[alias_count++]=r;
    }
    int status=NG2_RING_OK;
    if(!closed&&!single&&alias_count>1) {
        status=offer_alias_sweep(rgba,observation,options,result,&prior,aliases,alias_count,selected,proofs);
        if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    } else if(!reuse) {
        status=binary_primary(rgba,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
        status=binary_word_veto(observation,options,result,row);if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
    }
    int complete=(closed||upper)?endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0])
        :((lower_entry||high_upper)?offer_moment_endcap_witness:offer_endcap_witness)(rgba,observation,
            options->scene,row->left-36,row->sy,&out->endcaps[0]);
    complete&=(closed||upper)?endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1])
        :((lower_entry||high_upper)?offer_moment_endcap_witness:offer_endcap_witness)(rgba,observation,
            options->scene,row->left+108,row->sy,&out->endcaps[1]);
    if(!complete)out->failure_flags|=NG2_RING_COV_ENDCAP;
    price_witness(observation,row,out);
    if(!upper&&!lower_entry&&!high_upper){status=closed_price_recover(rgba,observation,options,result,row,out,0);if(status)return status;}
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);
    if(out->observed_items!=3){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    out->non_target_items=3-out->ignored_containers;
    if(closed) {
        /* The complete exposed-target sweep and word veto above precede
         * closed identity. The price observer keeps its ordinary bounds. */
        NG2ContainerMasks containers;
        status=container_masks(rgba,options,result,&containers);if(status)return status;
        status=container_slot(rgba,&containers,&r105_red_closed_entry,options,result,&row->slots[selected_closed]);
        if(status)return status;
        if(!row->slots[selected_closed].ignored_container_id) {
            status=closed_color_identity(rgba,&containers,options,result,&row->slots[selected_closed]);
            if(status)return status;
            if(row->slots[selected_closed].ignored_container_id)out->layout_version=2;
        }
        if(out->layout_version==2&&row->slots[selected_closed].ignored_container_id
            &&!row->slots[selected_closed].non_target_conflict) {
            NG2RingSlot identity=row->slots[selected_closed];
            status=closed_price_observe(observation,options,result,row,out,0,selected_closed,&identity);
            if(status)return status;
            if(out->observed_prices!=3||out->unmatched_prices) {
                complete=0;out->failure_flags|=NG2_RING_COV_PRICE;
            }
        }
        if(!row->slots[selected_closed].ignored_container_id||row->slots[selected_closed].non_target_conflict) {
            complete=0;out->failure_flags|=NG2_RING_COV_ITEM;
        } else {out->non_target_items=2;out->ignored_containers=1;}
    }
    if(complete){result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;}
    return checkpoint(options,result);
}

/* Exactly three original components must own exactly two closed faces. No
 * original component, numerical row or positive search is discarded. */
static int grouped_sign_pair121(const NG2RingSign signs[12],int count,int left,int sy,NG2RingSign pair[2]) {
    if(count!=3)return 0;
    int partitions=0;
    for(int anchor=0;anchor<3;anchor++)for(int side=0;side<2;side++) {
        const NG2RingSign *full=&signs[anchor];int w=full->x1-full->x0,h=full->y1-full->y0;
        if(w<29||w>30||h<29||h>30||!structural_face(full,left+72*side,sy))continue;
        int a=(anchor+1)%3,b=(anchor+2)%3;
        if(signs[a].y0>signs[b].y0){int tmp=a;a=b;b=tmp;}
        const NG2RingSign *top=&signs[a],*bottom=&signs[b];
        if(top->count<150||bottom->count<150||top->x0!=bottom->x0||top->x1!=bottom->x1||top->cx!=bottom->cx
           ||top->x1-top->x0!=w||top->y1-top->y0<16||bottom->y1-bottom->y0<16
           ||top->y0>=bottom->y0||top->y1>=bottom->y1||top->y1<=bottom->y0
           ||bottom->y1-top->y0!=h||top->y0!=full->y0||bottom->y1!=full->y1
           ||top->count>(top->x1-top->x0)*(top->y1-top->y0)
           ||bottom->count>(bottom->x1-bottom->x0)*(bottom->y1-bottom->y0)
           ||top->count+bottom->count>w*h)continue;
        NG2RingSign united={top->count+bottom->count,top->cx,(top->y0+bottom->y1)/2,
            top->x0,top->y0,top->x1,bottom->y1};
        NG2RingSign candidate[2];candidate[side]=*full;candidate[1-side]=united;
        if(!bottom_aligned_pair(&candidate[0],&candidate[1],left,sy))continue;
        if(++partitions==1)memcpy(pair,candidate,sizeof(candidate));
    }
    return partitions==1;
}
static int upper_floor_gap121(NG2RingEndcap a) {
    int gap=55*a.r-100*a.b-155;
    return a.spread&&a.r>38&&a.r<=52&&100*a.b<=70*a.r
        &&45*a.r<=100*a.g&&100*a.g<=68*a.r&&abs(a.g-a.b)<=fmax(2,.12*a.r)
        &&gap>=1&&gap<=77;
}
static int visible_floor_patch121(NG2RingEndcap a) {
    return 100*(a.count-a.black_count)>=90*a.count&&625*a.bright_count<24*a.count;
}
static int diagonal_endcap_witness121(const unsigned char *rgba,const RingObservation *observation,
                                    const NG2Scene *scene,int cx,int sy,NG2RingEndcap *out) {
    int32_t box[4]={cx-12,sy+36,25,25},price[4]={cx-11,sy+69,23,20};int ax,ay;
    if(!box_valid(box)||!box_valid(price)||!scene||scene->abi_version!=NG2_ABI_VERSION
       ||scene->struct_size!=sizeof(*scene)||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
       ||!structural_cell(cx,448,&ax)||!structural_cell(sy+48,207,&ay)
       ||ax< -11||ax>11||ay< -5||ay>4||structural_tile(scene,ax,ay)!=NG2_TILE_FLOOR
       ||scene->protected_cells[(ay+5)*23+ax+11]!=1)return 0;
    NG2RingEndcap full=material_sample(rgba,box[0],box[1],25,25);
    NG2RingEndcap upper=material_sample(rgba,box[0],box[1],25,12);
    NG2RingEndcap lower=material_sample(rgba,box[0],box[1]+12,25,13);
    NG2RingEndcap ul=material_sample(rgba,box[0],box[1],12,12);
    NG2RingEndcap ur=material_sample(rgba,box[0]+12,box[1],13,12);
    NG2RingEndcap lr=material_sample(rgba,box[0]+12,box[1]+12,13,13);
    if(!material_floor(full)||!material_floor(lower)||!material_floor(ul)||!material_floor(lr)
       ||material_floor(upper)||!upper_floor_gap121(upper)||!(material_floor(ur)||upper_floor_gap121(ur))
       ||!visible_floor_patch121(full)||!visible_floor_patch121(upper)||!visible_floor_patch121(ur)
       ||!visible_floor_patch121(ul)||!visible_floor_patch121(lr))return 0;
    full.floor_full=full.floor_lower=1;full.floor_upper=NG2_RING_FLOOR_DIAGONAL_PROOF;
    for(int k=0;k<12;k++){int ink=white_count(observation,cx,sy,k);if(ink>full.price_ink_count)full.price_ink_count=ink;}
    if(full.price_ink_count>=18)return 0;
    *out=full;return 1;
}
/* The old complete proof runs first. Only an incomplete UNKNOWN can ask for
 * these additional positive witnesses, sharing the same immutable sweeps. */
static int coverage121_negative_certificate(const NG2RingResult *result);
static int coverage121(const unsigned char *rgba,const RingObservation *observation,
                       const NG2RingSign signs[12],int count,const NG2RingOptions *options,
                       NG2RingResult *result,const NG2RingResult *original,OfferSweepProof proofs[4]) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage==NG2_RING_COVERAGE_COMPLETE||(count!=1&&count!=3))return NG2_RING_OK;
    int selected=-1,group=count==3;NG2RingSign physical[2];double iou=0,cov=0;int32_t glyph_box[4]={0};
    for(int r=0;r<original->row_count;r++) {
        const NG2RingRow *row=&original->rows[r];NG2RingSign pair[2];
        if(!offer_footprint_scene_row(options->scene,row->left,row->sy))continue;
        if(group) {
            if(!bottom_door_scene_row(options->scene,row->left,row->sy)
               ||!grouped_sign_pair121(signs,count,row->left,row->sy,pair))continue;
        } else {
            if(!single_sign_scene_row(options->scene,row->left,row->sy)
               ||!structural_face(&signs[0],row->left,row->sy))continue;
            int status=relative_glyph_auth121(rgba,&signs[0],row->left,row->sy,options,result,&iou,&cov,glyph_box);
            if(status)return status;
            if(iou<.94||cov<.95)continue;
            pair[0]=signs[0];memset(&pair[1],0,sizeof(pair[1]));
        }
        if(selected>=0)return NG2_RING_OK;
        selected=r;memcpy(physical,pair,sizeof(physical));
    }
    if(selected<0)return NG2_RING_OK;
    const NG2RingRow *source=&original->rows[selected];int ax,ay,aliases[4];
    if(!structural_cell(source->left,448,&ax)||!structural_cell(source->sy+48,207,&ay))return NG2_RING_OK;
    for(int r=0;r<original->row_count;r++) {
        int x,y;const NG2RingRow *alias=&original->rows[r];
        if(abs(alias->left-source->left)>2||abs(alias->sy-source->sy)>(group?10:2)
           ||!structural_cell(alias->left,448,&x)||!structural_cell(alias->sy+48,207,&y)||x!=ax||y!=ay)return NG2_RING_OK;
        aliases[r]=r;
    }
    /* A partial outside every original five-cell union is never erased. */
    NG2RingSlot tail[NG2_RING_MAX_PARTIAL];int tail_count=0;
    for(int s=0;s<original->partial_count;s++) {
        int owned=0;const NG2RingSlot *slot=&original->partial[s];
        for(int r=0;r<original->row_count;r++)for(int k=-1;k<=3;k++)
            owned|=slot->cx==original->rows[r].left+36*k&&slot->sy==original->rows[r].sy;
        if(!owned) {
            if(tail_count>=NG2_RING_MAX_PARTIAL-2)return NG2_RING_OK;
            tail[tail_count++]=*slot;
        }
    }
    NG2RingResult prior=*result,work=*original;
    work.checks=result->checks;work.finished_ns=result->finished_ns;
    NG2RingCoverage *out=&work.certificate;memset(out,0,sizeof(*out));
    NG2RingRow *row=&work.rows[selected];out->layout_version=1;
    out->policy_version=out->board_mode=group?NG2_RING_GROUPED_SIGN_POLICY:NG2_RING_RELATIVE_SIGN_POLICY;
    out->accepted_rows=1;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip))return NG2_RING_OK;
    for(int side=0;side<(group?2:1);side++) {
        const NG2RingSign *face=&physical[side];int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(out->board_boxes[side],box,sizeof(box));out->board_counts[side]=face->count;
    }
    if(!group){out->sign_iou[0]=iou;out->sign_coverage[0]=cov;memcpy(out->sign_boxes[0],glyph_box,sizeof(glyph_box));}
    int status=alias_sweep121(rgba,observation,options,&work,&prior,aliases,original->row_count,selected,proofs);
    if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
    for(int s=0;s<tail_count;s++)work.partial[work.partial_count++]=tail[s];
    int alternates=0,complete=1;
    for(int side=0;side<2;side++) {
        int cx=row->left+(side?108:-36);
        if(endcap_witness(rgba,observation,cx,row->sy,&out->endcaps[side]))continue;
        if(!group||!diagonal_endcap_witness121(rgba,observation,options->scene,cx,row->sy,&out->endcaps[side]))complete=0;
        else alternates++;
    }
    if(!complete||(group&&alternates!=1)) {
        result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
    }
    price_witness(observation,row,out);
    status=closed_price_recover(rgba,observation,options,&work,row,out,!group);if(status){*result=work;return status;}
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);out->non_target_items=3;
    if(out->observed_items!=3||out->observed_prices!=3||out->unmatched_prices) {
        result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
    }
    work.coverage=NG2_RING_COVERAGE_COMPLETE;work.selected_row=selected;work.selected_partial=-1;
    /* TEST143: like policy 137, the producer checks its own claim against its
     * certificate (the shared price-row rule included). A rejected claim keeps
     * the earlier result, so the later producers still run. */
    if(!coverage121_negative_certificate(&work)) {
        result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
    }
    status=checkpoint(options,&work);*result=work;return status;
}

/* Price-independent complete goods need the existing merchant/one-face
 * enclosure AND exact observed offers. Prices neither discover nor certify
 * this row. Completed alias pixel proofs belong to this same invocation. */
static int price_independent_coverage122(const unsigned char *rgba,const RingObservation *observation,
                       const NG2RingSign signs[12],int count,const NG2RingOptions *options,
                       NG2RingResult *result,const NG2RingResult *original,OfferSweepProof proofs[4]) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage==NG2_RING_COVERAGE_COMPLETE||count!=1)return NG2_RING_OK;
    NG2RingResult prior=*result,work=*original;
    work.checks=result->checks;work.finished_ns=result->finished_ns;
    if(!work.row_count) {
        /* The only observed full face gives a relative candidate; positive
         * Scene/auth/body/cap checks below must independently close it. */
        work.row_count=1;work.rows[0].left=signs[0].cx;work.rows[0].sy=signs[0].sy;
    }
    int selected=0,ax,ay,aliases[4];NG2RingRow *row=&work.rows[selected];
    if(!single_sign_scene_row(options->scene,row->left,row->sy)
       ||!offer_footprint_scene_row(options->scene,row->left,row->sy)
       ||!structural_face(&signs[0],row->left,row->sy)
       ||signs[0].x1-signs[0].x0<29||signs[0].x1-signs[0].x0>30
       ||signs[0].y1-signs[0].y0<29||signs[0].y1-signs[0].y0>30
       ||!structural_cell(row->left,448,&ax)||!structural_cell(row->sy+48,207,&ay))return NG2_RING_OK;
    for(int r=0;r<work.row_count;r++) {
        const NG2RingRow *alias=&work.rows[r];int x,y;
        if(alias->left<197||alias->left>537||alias->sy<21||alias->sy>224
           ||abs(alias->left-row->left)>2||abs(alias->sy-row->sy)>2
           ||!structural_cell(alias->left,448,&x)||!structural_cell(alias->sy+48,207,&y)
           ||x!=ax||y!=ay||!offer_footprint_scene_row(options->scene,alias->left,alias->sy))return NG2_RING_OK;
        aliases[r]=r;
    }
    double merchant=0.0,coverage=0.0;int32_t merchant_box[4]={0};
    for(int phase=0;phase<R94_MERCHANT_COUNT;phase++) {
        double score=0.0,cov=0.0;int32_t box[4]={0};
        int status=bank_icon(rgba,row->left+36,row->sy,&r94_merchants[phase],options,&work,&score,&cov,box,1);
        if(status){*result=work;return status;}
        int qualifies=score>=.94&&cov>=.95,old=merchant>=.94&&coverage>=.95;
        if((qualifies!=old)?qualifies:score>merchant){merchant=score;coverage=cov;memcpy(merchant_box,box,sizeof(box));}
    }
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    if(merchant<.94||coverage<.95||!box_valid(merchant_box)||merchant_box[2]!=36||merchant_box[3]!=36
       ||abs(merchant_box[0]-row->left-18)>3||merchant_box[1]<row->sy-39||merchant_box[1]>row->sy-33)return NG2_RING_OK;
    NG2RingSlot tail[NG2_RING_MAX_PARTIAL];int tail_count=0;
    for(int s=0;s<original->partial_count;s++) {
        int owned=0;const NG2RingSlot *slot=&original->partial[s];
        for(int r=0;r<work.row_count;r++)for(int k=-1;k<=3;k++)
            owned|=slot->cx==work.rows[r].left+36*k&&slot->sy==work.rows[r].sy;
        if(!owned){if(tail_count>=NG2_RING_MAX_PARTIAL-2)return NG2_RING_OK;tail[tail_count++]=*slot;}
    }
    NG2RingCoverage *out=&work.certificate;memset(out,0,sizeof(*out));
    out->layout_version=NG2_RING_PRICE_INDEPENDENT_LAYOUT;
    out->policy_version=out->board_mode=NG2_RING_PRICE_INDEPENDENT_POLICY;
    out->accepted_rows=1;out->row_index=selected;out->row[0]=row->left;out->row[1]=row->sy;
    out->scene_state=options->scene->state;out->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)out->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    int32_t strip[4]={row->left-54,row->sy+24,180,67};memcpy(out->strip_box,strip,sizeof(strip));
    out->merchant_score=merchant;out->merchant_coverage=coverage;memcpy(out->merchant_box,merchant_box,sizeof(merchant_box));
    const NG2RingSign *face=&signs[0];int32_t board[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
    memcpy(out->board_boxes[0],board,sizeof(board));out->board_counts[0]=face->count;
    int status=alias_sweep121(rgba,observation,options,&work,&prior,aliases,work.row_count,selected,proofs);
    if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
    for(int s=0;s<tail_count;s++)work.partial[work.partial_count++]=tail[s];
    int complete=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    complete&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    for(int s=0;s<3;s++)memcpy(out->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(out->item_boxes[s]));
    item_witness(rgba,row,out);out->non_target_items=3;
    if(!complete||out->observed_items!=3){result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;}
    work.coverage=NG2_RING_COVERAGE_COMPLETE;work.selected_row=selected;work.selected_partial=-1;
    status=checkpoint(options,&work);*result=work;return status;
}

/* Version22 derives every physical SIGN seed from observed boxes. These
 * centers are integer bbox centers, never price-filtered rows or centroids. */
static int two_sign_geometry123(const NG2RingCoverage *w,NG2RingRow rows[2]) {
    int seed[2][2],full[2];
    for(int side=0;side<2;side++) {
        const int32_t *b=w->board_boxes[side];
        if(!box_valid(b)||b[2]<18||b[2]>36||b[3]<16||b[3]>30
           ||w->board_counts[side]<150||w->board_counts[side]>b[2]*b[3])return 0;
        seed[side][0]=b[0]+b[2]/2-72*side;seed[side][1]=b[1]+b[3]/2;
        full[side]=b[2]>=29&&b[2]<=30&&b[3]>=29&&b[3]<=30;
    }
    int master=full[0]?0:full[1]?1:-1;if(master<0)return 0;
    const int32_t *a=w->board_boxes[master],*b=w->board_boxes[1-master];
    if(abs(seed[0][0]-seed[1][0])>2)return 0;
    if(full[1-master]) {if(abs(seed[0][1]-seed[1][1])>2)return 0;}
    else if(b[1]!=a[1]||b[3]>=a[3]||abs(b[2]-a[2])>2)return 0;
    for(int side=0;side<2;side++) {
        const int32_t *box=w->board_boxes[side];
        int cx=seed[master][0]+72*side,sy=seed[master][1];
        /* This ROI bounds the real face, but no pixel outside its actual
         * observed box is read or claimed to be non-HUD. */
        if(box[0]<cx-18||box[0]+box[2]>cx+18
           ||box[1]<sy-20||box[1]+box[3]>sy+20)return 0;
    }
    memset(rows,0,2*sizeof(*rows));rows[0].word_slot=rows[1].word_slot=-1;
    rows[0].left=seed[master][0];rows[0].sy=seed[master][1];
    if(seed[0][0]==seed[1][0]&&seed[0][1]==seed[1][1])return 1;
    rows[1].left=seed[1-master][0];rows[1].sy=seed[1-master][1];return 2;
}
static NG2RingEndcap two_sign_vertical_stat123(const NG2RingCoverage *w,int side,int half) {
    const int32_t *v=half?w->board_edge_counts[side]:w->sign_boxes[side];
    NG2RingEndcap a={0};a.r=v[0];a.g=v[1];a.b=v[2];a.black_count=v[3];
    a.count=half?325:300;a.bright_count=w->board_corner_counts[side][half];
    a.spread=w->board_corner_counts[side][half+2];return a;
}
static int two_sign_vertical_numbers123(const NG2RingCoverage *w,int side) {
    NG2RingEndcap a=two_sign_vertical_stat123(w,side,0),b=two_sign_vertical_stat123(w,side,1);
    const NG2RingEndcap *cap=&w->endcaps[side];
    NG2RingEndcap halves[2]={a,b};
    for(int h=0;h<2;h++) {
        NG2RingEndcap q=halves[h];
        if(q.r<0||q.r>255||q.g<0||q.g>255||q.b<0||q.b>255||q.spread!=1
           ||q.black_count<0||q.black_count>q.count||q.bright_count<0||q.bright_count>q.count
           ||!material_floor(q)||!visible_floor_patch121(q))return 0;
    }
    return a.count+b.count==cap->count&&a.black_count+b.black_count==cap->black_count
        &&a.bright_count+b.bright_count==cap->bright_count;
}
static int two_sign_endcap123(const unsigned char *rgba,const RingObservation *observation,
                              const NG2Scene *scene,int cx,int sy,NG2RingCoverage *w,int side) {
    NG2RingEndcap *cap=&w->endcaps[side];
    if(endcap_witness(rgba,observation,cx,sy,cap))return 1;
    int ax,ay;
    if(cap->floor_full!=1||cap->floor_upper!=0||cap->floor_lower!=1||!material_floor(*cap)
       ||cap->count!=625||!visible_floor_patch121(*cap)||cap->price_ink_count>=18
       ||!structural_cell(cx,448,&ax)||!structural_cell(sy+48,207,&ay)
       ||structural_tile(scene,ax,ay)!=NG2_TILE_FLOOR)return 0;
    NG2RingEndcap halves[2]={material_sample(rgba,cap->box[0],cap->box[1],12,25),
        material_sample(rgba,cap->box[0]+12,cap->box[1],13,25)};
    for(int h=0;h<2;h++) {
        NG2RingEndcap q=halves[h];int32_t *v=h?w->board_edge_counts[side]:w->sign_boxes[side];
        v[0]=q.r;v[1]=q.g;v[2]=q.b;v[3]=q.black_count;
        w->board_corner_counts[side][h]=q.bright_count;w->board_corner_counts[side][h+2]=q.spread;
    }
    if(!two_sign_vertical_numbers123(w,side))return 0;
    cap->floor_upper=NG2_RING_FLOOR_VERTICAL_PROOF;return 1;
}
static int two_sign_coverage123(const unsigned char *rgba,const RingObservation *observation,
                              const NG2RingSign signs[12],int count,const NG2RingOptions *options,
                              NG2RingResult *result,const NG2RingResult *original,OfferSweepProof proofs[4]) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage==NG2_RING_COVERAGE_COMPLETE||count!=2)return NG2_RING_OK;
    NG2RingResult work=*original,prior=*result;NG2RingCoverage *w=&work.certificate;memset(w,0,sizeof(*w));
    const NG2RingSign *ordered[2]={&signs[0],&signs[1]};
    if(ordered[0]->cx>ordered[1]->cx){const NG2RingSign *a=ordered[0];ordered[0]=ordered[1];ordered[1]=a;}
    for(int side=0;side<2;side++) {
        const NG2RingSign *face=ordered[side];int32_t box[4]={face->x0,face->y0,face->x1-face->x0,face->y1-face->y0};
        memcpy(w->board_boxes[side],box,sizeof(box));w->board_counts[side]=face->count;
    }
    NG2RingRow expected[2];int n=two_sign_geometry123(w,expected),ax,ay;
    if(!n||!structural_cell(expected[0].left,448,&ax)||!structural_cell(expected[0].sy+48,207,&ay))return NG2_RING_OK;
    for(int r=0;r<original->row_count;r++) {
        int found=0;for(int k=0;k<n;k++)found|=original->rows[r].left==expected[k].left&&original->rows[r].sy==expected[k].sy;
        if(!found)return NG2_RING_OK;
    }
    for(int r=0;r<n;r++) {
        int x,y;
        if(!structural_cell(expected[r].left,448,&x)||!structural_cell(expected[r].sy+48,207,&y)||x!=ax||y!=ay
           ||!offer_footprint_scene_row(options->scene,expected[r].left,expected[r].sy))return NG2_RING_OK;
        int32_t strip[4]={expected[r].left-54,expected[r].sy+24,180,67};if(!box_valid(strip))return NG2_RING_OK;
        if(r>=prior.row_count||prior.rows[r].left!=expected[r].left||prior.rows[r].sy!=expected[r].sy)prior.coverage=NG2_RING_COVERAGE_UNKNOWN;
        work.rows[r]=expected[r];
    }
    NG2RingSlot tail[NG2_RING_MAX_PARTIAL];int tail_count=0;
    for(int s=0;s<original->partial_count;s++) {
        const NG2RingSlot *slot=&original->partial[s];int owned=0;
        for(int r=0;r<n;r++)for(int k=-1;k<=3;k++)owned|=slot->cx==expected[r].left+36*k&&slot->sy==expected[r].sy;
        if(!owned){if(2*n+tail_count>=NG2_RING_MAX_PARTIAL)return NG2_RING_OK;tail[tail_count++]=*slot;}
    }
    work.row_count=n;work.checks=result->checks;work.finished_ns=result->finished_ns;
    w->layout_version=NG2_RING_TWO_SIGN_LAYOUT;w->policy_version=w->board_mode=NG2_RING_TWO_SIGN_POLICY;
    w->accepted_rows=1;w->row_index=0;w->row[0]=expected[0].left;w->row[1]=expected[0].sy;
    w->scene_state=options->scene->state;w->scene_goods=options->scene->goods;
    for(int i=0;i<NG2_TILE_COUNT;i++)w->actual_gold_cells+=options->scene->tiles[i]==NG2_TILE_GOLD;
    int32_t strip[4]={expected[0].left-54,expected[0].sy+24,180,67};memcpy(w->strip_box,strip,sizeof(strip));
    int aliases[4]={0,1,2,3};int status=alias_sweep123(rgba,observation,options,&work,&prior,aliases,n,0,proofs);
    if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
    work.partial_count=0;
    for(int r=0;r<n;r++)for(int h=0;h<2;h++)work.partial[work.partial_count++]=proofs[r].partial[h];
    for(int s=0;s<tail_count;s++)work.partial[work.partial_count++]=tail[s];
    int alternates=0;
    for(int side=0;side<2;side++) {
        if(!two_sign_endcap123(rgba,observation,options->scene,expected[0].left+(side?108:-36),expected[0].sy,w,side)) {
            result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;
        }
        alternates+=w->endcaps[side].floor_upper==NG2_RING_FLOOR_VERTICAL_PROOF;
    }
    if(alternates>1){result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;}
    for(int s=0;s<3;s++)memcpy(w->item_boxes[s],work.rows[0].slots[s].non_target_icon_box,sizeof(w->item_boxes[s]));
    item_witness(rgba,&work.rows[0],w);w->non_target_items=3;
    if(w->observed_items!=3){result->checks=work.checks;result->finished_ns=work.finished_ns;return NG2_RING_OK;}
    work.coverage=NG2_RING_COVERAGE_COMPLETE;work.selected_row=0;work.selected_partial=-1;
    status=checkpoint(options,&work);*result=work;return status;
}

/* A layout's incomplete proof is diagnostic, not a veto over a different
 * complete witness for the same immutable physical row. Keep the first
 * failure if neither independent footprint succeeds; failed jobs and any
 * positive target evidence always return immediately. */
static int independent_coverage(const unsigned char *rgba,const RingObservation *observation,
                               const NG2RingSign signs[12],int sign_count,
                               const NG2RingOptions *options,NG2RingResult *result,
                               OfferSweepProof proofs[4]) {
    const NG2RingCoverage *w=&result->certificate;
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE||w->accepted_rows!=1
       ||w->row_index<0||w->row_index>=result->row_count)return NG2_RING_OK;
    NG2RingResult first=*result;uint64_t checks=result->checks,finished=result->finished_ns;
    for(int attempt=0;attempt<3;attempt++) {
        *result=first;result->checks=checks;result->finished_ns=finished;
        int handled=0,status=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,
            options,result,&handled,attempt==2?5:attempt?3:0,proofs);
        if(status||result->outcome!=NG2_RING_UNKNOWN)return status;
        if(handled&&result->coverage==NG2_RING_COVERAGE_COMPLETE) {
            if(result->certificate.row[0]==first.certificate.row[0]
               &&result->certificate.row[1]==first.certificate.row[1])return NG2_RING_OK;
            if(first.certificate.policy_version==9&&result->certificate.policy_version==15
               &&result->selected_row>=0&&result->selected_row<result->row_count
               &&offer_pair_alias(signs,sign_count,&first.rows[first.certificate.row_index],
                    &result->rows[result->selected_row]))return NG2_RING_OK;
        }
        checks=result->checks;finished=result->finished_ns;
    }
    *result=first;result->checks=checks;result->finished_ns=finished;
    return NG2_RING_OK;
}

/* Coverage and item identity are separate witnesses. Neither a low target
 * score nor the legacy three-price row alone can authorize NEGATIVE. */
static int coverage_witness(const unsigned char *rgba,const RingObservation *observation,
                            const NG2RingSign signs[12],int sign_count,
                            const NG2RingOptions *options,NG2RingResult *result,
                            const NG2ShopPriceGeometry *separate_price,OfferSweepProof proofs[4]) {
    if(!options||!options->scene)return NG2_RING_OK;
    int handled=0,structural=structural_coverage(rgba,observation,signs,sign_count,options,result,&handled);
    if(structural||handled)return structural?structural:independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
    int side=side_coverage(rgba,observation,signs,sign_count,options,result,&handled);
    if(side||handled)return side?side:independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
    int lower=lower_side_coverage(rgba,observation,signs,sign_count,options,result,&handled);
    if(lower||handled)return lower?lower:independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
    int bottom=bottom_door_coverage(rgba,observation,signs,sign_count,options,result,&handled);
    if(bottom||handled)return bottom?bottom:independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
    int single=single_sign_coverage(rgba,observation,signs,sign_count,options,result,&handled,separate_price);
    if(single||handled)return single?single:independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
    int bottom_entry=bottom_entry_coverage(rgba,observation,signs,sign_count,options,result,&handled);
    if(bottom_entry||handled)return bottom_entry?bottom_entry:independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
    int footprint=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,options,result,&handled,0,proofs);
    if(footprint||handled) {
        if(!footprint&&result->certificate.policy_version==9
           &&result->certificate.row_index>=0&&result->certificate.row_index<result->row_count)
            for(int r=0;r<result->row_count;r++)if(r!=result->certificate.row_index
                &&offer_pair_alias(signs,sign_count,&result->rows[result->certificate.row_index],&result->rows[r]))
                return independent_coverage(rgba,observation,signs,sign_count,options,result,proofs);
        return footprint;
    }
    int closed_offer=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,options,result,&handled,1,proofs);
    if(closed_offer||handled)return closed_offer;
    int single_offer=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,options,result,&handled,2,proofs);
    if(single_offer||handled)return single_offer;
    int upper_side=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,options,result,&handled,3,proofs);
    if(upper_side||handled)return upper_side;
    int lower_entry=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,options,result,&handled,4,proofs);
    if(lower_entry||handled)return lower_entry;
    int high_upper=offer_footprint_coverage_mode(rgba,observation,signs,sign_count,options,result,&handled,5,proofs);
    if(high_upper||handled)return high_upper;
    const NG2Scene *scene=options->scene;NG2RingCoverage *out=&result->certificate;
    if(scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene))return NG2_RING_INVALID;
    out->scene_state=scene->state;out->scene_goods=scene->goods;out->layout_version=1;
    out->policy_version=options->mode==NG2_RING_MODE_TARGET_ONLY?2:1;out->row_index=-1;
    for(int k=0;k<NG2_TILE_COUNT;k++)out->actual_gold_cells+=scene->tiles[k]==NG2_TILE_GOLD;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE||!out->actual_gold_cells) {
        out->failure_flags=NG2_RING_COV_SCENE;return NG2_RING_OK;
    }
    result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
    int selected=-1,status;
    for(int r=0;r<result->row_count;r++) {
        NG2RingRow *row=&result->rows[r];int pair[2]={-1,-1};NG2RingSign physical[2];
        int32_t edge_counts[2][4]={{0}},corner_counts[2][4]={{0}};
        int mode=1;
        /* The original connected SIGN component witnesses its own visible
         * yellow face. It does not claim completion of a black/gold exterior.
         * The independently observed SHOP glyph and merchant authenticate
         * this finite layout; item coverage is proved separately below. */
        for(int i=0;i<sign_count;i++)for(int side=0;side<2;side++) {
            int32_t box[4]={signs[i].x0,signs[i].y0,signs[i].x1-signs[i].x0,signs[i].y1-signs[i].y0};
            if(pair[side]<0&&abs(signs[i].cx-row->left-72*side)<=2&&abs(signs[i].sy-row->sy)<=2&&box_valid(box)) {
                pair[side]=i;physical[side]=signs[i];
            }
        }
        if(pair[0]<0||pair[1]<0||pair[0]==pair[1]
           ||abs(physical[1].cx-physical[0].cx-72)>2||abs(physical[1].sy-physical[0].sy)>2) {
            mode=2;pair[0]=pair[1]=-1;
            for(int i=0;i<sign_count;i++)for(int side=0;side<2;side++)
                if(pair[side]<0&&board_frame(rgba,&signs[i],row->left+72*side,row->sy,&physical[side],edge_counts[side],corner_counts[side]))pair[side]=i;
        }
        if(selected<0) {
            out->board_mode=(uint32_t)mode;
            out->row_index=r;out->row[0]=row->left;out->row[1]=row->sy;
            for(int side=0;side<2;side++)if(pair[side]>=0) {
                const NG2RingSign *sign=&physical[side];
                out->board_boxes[side][0]=sign->x0;out->board_boxes[side][1]=sign->y0;
                out->board_boxes[side][2]=sign->x1-sign->x0;out->board_boxes[side][3]=sign->y1-sign->y0;
                out->board_counts[side]=sign->count;
            }
        }
        if(pair[0]<0||pair[1]<0||pair[0]==pair[1]){out->failure_flags|=NG2_RING_COV_BOARD;continue;}
        const NG2RingSign *a=&physical[0],*b=&physical[1];
        if(abs(b->cx-a->cx-72)>2||abs(b->sy-a->sy)>2){out->failure_flags|=NG2_RING_COV_BOARD;continue;}
        int valid=1;double iou[2],cov[2];int32_t glyph_boxes[2][4]={{0}};
        for(int side=0;side<2;side++) {
            const NG2RingSign *sign=&physical[side];
            int32_t board[4]={sign->x0,sign->y0,sign->x1-sign->x0,sign->y1-sign->y0};
            valid&=box_valid(board);
            status=glyph_auth(rgba,row->left+72*side,row->sy,options,result,&iou[side],&cov[side],glyph_boxes[side]);
            if(status)return status;
        }
        if(selected<0) {
            memcpy(out->sign_boxes,glyph_boxes,sizeof(glyph_boxes));
            memcpy(out->sign_iou,iou,sizeof(iou));memcpy(out->sign_coverage,cov,sizeof(cov));
            memcpy(out->board_edge_counts,edge_counts,sizeof(edge_counts));
            memcpy(out->board_corner_counts,corner_counts,sizeof(corner_counts));
        }
        if(!valid){out->failure_flags|=NG2_RING_COV_BOUNDS;continue;}
        if(!((iou[0]>=.94&&cov[0]>=.95)||(iou[1]>=.94&&cov[1]>=.95))) {
            out->failure_flags|=NG2_RING_COV_GLYPH;continue;
        }
        double merchant=0.0,foreground=0.0;int32_t merchant_box[4]={0};
        for(int phase=0;phase<R94_MERCHANT_COUNT;phase++) {
            double score,fg;int32_t box[4]={0};
            status=bank_icon(rgba,row->left+36,row->sy,&r94_merchants[phase],options,result,&score,&fg,box,1);
            if(status)return status;
            int qualifies=score>=.94&&fg>=.95,old=merchant>=.94&&foreground>=.95;
            if((qualifies!=old)?qualifies:score>merchant) {
                merchant=score;foreground=fg;memcpy(merchant_box,box,sizeof(box));
            }
        }
        if(selected<0) {
            out->merchant_score=merchant;out->merchant_coverage=foreground;
            memcpy(out->merchant_box,merchant_box,sizeof(merchant_box));
        }
        if(merchant<.94||foreground<.95||!box_valid(merchant_box)) {
            out->failure_flags|=NG2_RING_COV_MERCHANT;continue;
        }
        int32_t exterior[2]={0,0};
        if(mode==2) {
            exterior[0]=board_exterior(rgba,&physical[0],merchant_box);
            exterior[1]=board_exterior(rgba,&physical[1],merchant_box);
        }
        if(selected<0)memcpy(out->board_exterior_count,exterior,sizeof(exterior));
        if(exterior[0]||exterior[1]){out->failure_flags|=NG2_RING_COV_BOARD;continue;}
        out->accepted_rows++;
        if(selected<0) {
            selected=r;out->row_index=r;out->row[0]=row->left;out->row[1]=row->sy;
            out->failure_flags=0;
            out->merchant_score=merchant;out->merchant_coverage=foreground;
            memcpy(out->merchant_box,merchant_box,sizeof(merchant_box));
            memcpy(out->sign_boxes,glyph_boxes,sizeof(glyph_boxes));
            memcpy(out->sign_iou,iou,sizeof(iou));memcpy(out->sign_coverage,cov,sizeof(cov));
            for(int i=0;i<sign_count;i++)if(i!=pair[0]&&i!=pair[1]) {
                double extra_iou,extra_cov;int32_t extra_box[4]={0};
                status=glyph_auth(rgba,signs[i].cx,signs[i].sy,options,result,&extra_iou,&extra_cov,extra_box);
                if(status)return status;
                if(extra_iou>=.94&&extra_cov>=.95)out->unmatched_boards++;
            }
        }
    }
    if(out->accepted_rows!=1){out->failure_flags|=NG2_RING_COV_ROWS;return NG2_RING_OK;}
    out->failure_flags=0;
    NG2RingRow *row=&result->rows[selected];
    if(options->mode==NG2_RING_MODE_TARGET_ONLY)return binary_coverage(rgba,observation,options,result,selected);
    int has_container=0;for(int s=0;s<3;s++)has_container|=row->slots[s].kind==R94_BANK_IGNORED_CONTAINER;
    int32_t strip[4]={row->left-54,row->sy+24,180,has_container?67:65};memcpy(out->strip_box,strip,sizeof(strip));
    if(!box_valid(strip)){out->failure_flags|=NG2_RING_COV_BOUNDS;return NG2_RING_OK;}
    int complete=1;
    int endcaps=endcap_witness(rgba,observation,row->left-36,row->sy,&out->endcaps[0]);
    endcaps&=endcap_witness(rgba,observation,row->left+108,row->sy,&out->endcaps[1]);
    if(!endcaps){complete=0;out->failure_flags|=NG2_RING_COV_ENDCAP;}
    for(int s=0;s<3;s++) {
        NG2RingSlot *slot=&row->slots[s];
        int known=slot->non_target_id>0&&!slot->non_target_conflict&&slot->outcome==NG2_RING_NON_TARGET
            &&slot->kind==R94_BANK_NONTARGET;
        int ignored=slot->ignored_container_id>0&&!slot->non_target_conflict&&slot->outcome==NG2_RING_IGNORED_CONTAINER
            &&slot->kind==R94_BANK_IGNORED_CONTAINER;
        if(ignored) {
            out->ignored_containers++;
            memcpy(out->item_boxes[s],slot->ignored_icon_box,sizeof(slot->ignored_icon_box));
        } else if(known) {
            out->non_target_items++;
            memcpy(out->item_boxes[s],slot->non_target_icon_box,sizeof(slot->non_target_icon_box));
            memcpy(out->name_boxes[s],slot->non_target_name_box,sizeof(slot->non_target_name_box));
        } else {complete=0;out->failure_flags|=NG2_RING_COV_IDENTITY;}
        if(!box_valid(out->item_boxes[s])||(!ignored&&!box_valid(out->name_boxes[s]))) {
            complete=0;out->failure_flags|=NG2_RING_COV_BOUNDS;
        }
        const int32_t *pose=out->item_boxes[s];int bottom=row->sy+(ignored?90:89);
        if(pose[2]>36||pose[3]>36||pose[0]<slot->cx-pose[2]/2-8||pose[0]>slot->cx-pose[2]/2+8
           ||pose[1]<slot->sy+24||pose[1]>slot->sy+57||pose[1]+pose[3]>bottom
           ||pose[0]<strip[0]||pose[0]+pose[2]>strip[0]+strip[2]) {
            complete=0;out->failure_flags|=NG2_RING_COV_BOUNDS;
        }
        for(int previous=0;previous<s;previous++) {
            const int32_t *a=out->item_boxes[s],*b=out->item_boxes[previous];
            if(a[0]<b[0]+b[2]&&b[0]<a[0]+a[2]&&a[1]<b[1]+b[3]&&b[1]<a[1]+a[3]) {
                complete=0;out->failure_flags|=NG2_RING_COV_IDENTITY;
            }
            if(!ignored&&!memcmp(out->name_boxes[s],out->name_boxes[previous],sizeof(out->name_boxes[s]))) {
                complete=0;out->failure_flags|=NG2_RING_COV_IDENTITY;
            }
        }
    }
    price_witness(observation,row,out);
    item_witness(rgba,row,out);
    if(out->observed_prices!=3||out->unmatched_prices){complete=0;out->failure_flags|=NG2_RING_COV_PRICE;}
    if(out->observed_items!=3||out->unmatched_items){complete=0;out->failure_flags|=NG2_RING_COV_ITEM;}
    if(out->unmatched_boards){complete=0;out->failure_flags|=NG2_RING_COV_EXTRA_BOARD;}
    if(complete) {
        result->coverage=NG2_RING_COVERAGE_COMPLETE;result->selected_row=selected;result->selected_partial=-1;
    }
    return checkpoint(options,result);
}
static int proof_score(double value,double lower){return isfinite(value)&&value>=lower&&value<=1.000001;}
static int proof_no_candidate(const NG2RingSlot *slot) {
    if(slot->outcome==NG2_RING_TARGET||slot->outcome==NG2_RING_CANDIDATE||slot->outcome>NG2_RING_IGNORED_CONTAINER
       ||slot->icon_score_exact>1||!proof_score(slot->icon_score,0.0)||!proof_score(slot->icon_upper_bound,0.0)
       ||slot->word_present<0||slot->word_present>1
       ||(slot->word_present&&(!proof_score(slot->word_iou,0.0)||!proof_score(slot->word_coverage,0.0))))return 0;
    if(slot->icon_score_exact)return slot->icon_score<.80;
    return slot->icon_upper_bound<.80&&slot->icon_score<=slot->icon_upper_bound;
}
static int binary_no_candidate(const NG2RingSlot *slot) {
    return proof_no_candidate(slot)&&!(slot->word_present&&slot->word_iou>=.82&&slot->word_coverage>=.90);
}
static int binary_cell_certificate(const NG2RingSlot *slot,int cx,int sy,int index,const int32_t strip[4]) {
    if(slot->cx!=cx||slot->sy!=sy||slot->slot!=index||slot->kind!=NG2_RING_GENERIC_NON_TARGET
       ||slot->outcome!=NG2_RING_NON_TARGET||slot->icon_score_exact||!binary_no_candidate(slot)
       ||slot->icon_score!=slot->icon_upper_bound||slot->non_target_id||slot->ignored_container_id
       ||slot->non_target_conflict||slot->non_target_icon_score||slot->non_target_name_iou
       ||slot->non_target_name_coverage||slot->ignored_icon_score||slot->ignored_gold_iou
       ||slot->ignored_gold_coverage||slot->ignored_dark_iou||slot->ignored_dark_coverage)return 0;
    const int32_t *pose=slot->icon_box,*cell=slot->non_target_icon_box;
    if(!box_valid(pose)||!((pose[2]==32&&pose[3]==28)||(pose[2]==33&&pose[3]==28)
       ||(pose[2]==34&&pose[3]==29))||pose[0]<strip[0]||pose[1]<strip[1]
       ||pose[0]+pose[2]>strip[0]+strip[2]||pose[1]+pose[3]>strip[1]+strip[3]
       ||pose[0]+pose[2]/2<cx-18||pose[0]+pose[2]/2>=cx+18
       ||cell[0]!=cx-18||cell[1]!=sy+24||cell[2]!=36||cell[3]!=67)return 0;
    for(int k=0;k<4;k++)if(slot->non_target_name_box[k]||slot->ignored_icon_box[k])return 0;
    return 1;
}
static int structural_negative_certificate(const NG2RingResult *result,int closed_price) {
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->partial_count!=2||result->selected_row<0||result->selected_row>=result->row_count
       ||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];int ax,ay;
    int side=w->policy_version==4,lower=w->policy_version==5,bottom=w->policy_version==6;
    if(!(side?side_row_cells(row->left,row->sy,&ax,&ay):structural_row_cells(row->left,row->sy,&ax,&ay))
       ||w->layout_version!=1||(w->policy_version!=3&&!side&&!lower&&!bottom)
       ||w->board_mode!=(bottom?6u:(lower?5u:(side?4u:3u)))||w->failure_flags||w->accepted_rows!=1||w->row_index!=result->selected_row
       ||w->row[0]!=row->left||w->row[1]!=row->sy||w->scene_state!=NG2_FLOOR
       ||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<(side?7:12)||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->observed_items!=3||w->observed_prices!=3||w->unmatched_prices||w->unmatched_boards
       ||w->unmatched_items<0||w->unmatched_items>(180*67)/24||w->non_target_items!=3||w->ignored_containers
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67||w->merchant_score||w->merchant_coverage)return 0;
    for(int k=0;k<4;k++)if(w->merchant_box[k])return 0;
    for(int side=0;side<2;side++) {
        int cx=row->left+72*side;const int32_t *board=w->board_boxes[side];const NG2RingEndcap *end=&w->endcaps[side];
        int32_t roi[4]={cx-18,row->sy-20,36,40};
        if(!box_valid(roi)||!box_valid(board)||board[2]<18||board[2]>36||board[3]<16||board[3]>40
           ||w->board_counts[side]<150||w->board_counts[side]>board[2]*board[3]
           ||board[0]<roi[0]||board[1]<roi[1]||board[0]+board[2]>roi[0]+36||board[1]+board[3]>roi[1]+40
           ||abs(board[0]+board[2]/2-cx)>2||(!bottom&&abs(board[1]+board[3]/2-row->sy)>2)
           ||w->sign_iou[side]||w->sign_coverage[side]||w->board_exterior_count[side]
           ||!box_valid(end->box)||end->box[0]!=row->left+(side?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!material_floor(*end))return 0;
        for(int k=0;k<4;k++)if(w->sign_boxes[side][k]||w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
    }
    if(bottom) {
        NG2RingSign faces[2];
        for(int i=0;i<2;i++) {
            const int32_t *box=w->board_boxes[i];
            faces[i]=(NG2RingSign){w->board_counts[i],box[0]+box[2]/2,box[1]+box[3]/2,
                box[0],box[1],box[0]+box[2],box[1]+box[3]};
        }
        if(!bottom_aligned_pair(&faces[0],&faces[1],row->left,row->sy))return 0;
    } else if(abs(w->board_boxes[1][0]+w->board_boxes[1][2]/2-w->board_boxes[0][0]-w->board_boxes[0][2]/2-72)>2
              ||abs(w->board_boxes[1][1]+w->board_boxes[1][3]/2-w->board_boxes[0][1]-w->board_boxes[0][3]/2)>2)return 0;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)if(!binary_no_candidate(&result->rows[r].slots[s]))return 0;
    for(int s=0;s<3;s++) {
        if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
           ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
           ||!box_valid(w->price_boxes[s])||w->price_boxes[s][0]<row->left+36*s-11
           ||w->price_boxes[s][0]+w->price_boxes[s][2]>row->left+36*s+12
           ||w->price_boxes[s][1]<row->sy+69||w->price_boxes[s][1]+w->price_boxes[s][3]>row->sy+(s==closed_price?91:89))return 0;
        for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
    }
    if(side) {
        int top=RING_HH,bottom=0;
        for(int s=0;s<3;s++) {
            if(s==closed_price)continue;
            const int32_t *price=w->price_boxes[s];
            if(price[1]<top)top=price[1];
            if(price[1]+price[3]>bottom)bottom=price[1]+price[3];
        }
        if(bottom-top>9)return 0;
    }
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int single_sign_negative_certificate(const NG2RingResult *result,int closed_price) {
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->partial_count!=2||result->selected_row<0||result->selected_row>=result->row_count
       ||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];int ax,ay;
    if(w->layout_version!=1||w->policy_version!=7||w->board_mode!=7||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->row[0]!=row->left||w->row[1]!=row->sy
       ||row->left<54||row->left>RING_W-126||row->sy<0||row->sy>RING_HH-91
       ||!structural_cell(row->left,448,&ax)||!structural_cell(row->sy+48,207,&ay)
       ||ax-2 < -11||ax+4>11||ay-2 < -5||ay+2>4
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
       ||w->actual_gold_cells<7||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->observed_items!=3||w->observed_prices!=3||w->non_target_items!=3||w->ignored_containers
       ||w->unmatched_prices||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67||!box_valid(w->merchant_box)
       ||!proof_score(w->merchant_score,.94)||!proof_score(w->merchant_coverage,.95)
       ||w->merchant_box[2]!=36||w->merchant_box[3]!=36||abs(w->merchant_box[0]-row->left-18)>3
       ||w->merchant_box[1]<row->sy-39||w->merchant_box[1]>row->sy-33)return 0;
    const int32_t *box=w->board_boxes[0];
    if(!box_valid(box))return 0;
    NG2RingSign face={w->board_counts[0],box[0]+box[2]/2,box[1]+box[3]/2,box[0],box[1],box[0]+box[2],box[1]+box[3]};
    if(!structural_face(&face,row->left,row->sy)||w->board_counts[1])return 0;
    for(int i=0;i<2;i++) {
        const NG2RingEndcap *end=&w->endcaps[i];
        if(w->sign_iou[i]!=0.0||w->sign_coverage[i]!=0.0||w->board_exterior_count[i]
           ||!box_valid(end->box)||end->box[0]!=row->left+(i?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!material_floor(*end))return 0;
        for(int k=0;k<4;k++)if(w->sign_boxes[i][k]||w->board_edge_counts[i][k]||w->board_corner_counts[i][k]
           ||w->board_boxes[1][k])return 0;
    }
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)if(!binary_no_candidate(&result->rows[r].slots[s]))return 0;
    int top=RING_HH,bottom=0;
    for(int s=0;s<3;s++) {
        const int32_t *price=w->price_boxes[s];
        if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
           ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
           ||!box_valid(price)||price[0]<row->left+36*s-11||price[0]+price[2]>row->left+36*s+12
           ||price[1]<row->sy+69||price[1]+price[3]>row->sy+(s==closed_price?91:89))return 0;
        for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
        for(int k=0;k<s;k++)if(!memcmp(price,w->price_boxes[k],sizeof(w->price_boxes[s])))return 0;
        if(s!=closed_price){if(price[1]<top)top=price[1];
            if(price[1]+price[3]>bottom)bottom=price[1]+price[3];}
    }
    if(bottom-top>9)return 0;
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int bottom_entry_negative_certificate(const NG2RingResult *result,int closed_price) {
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->partial_count!=2||result->selected_row<0||result->selected_row>=result->row_count
       ||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];int ax,ay;
    if(!structural_row_cells(row->left,row->sy,&ax,&ay)||ay-2 < -5
       ||w->layout_version!=1||w->policy_version!=8||w->board_mode!=8||w->failure_flags
       ||w->accepted_rows!=1||w->row_index!=result->selected_row||w->row[0]!=row->left||w->row[1]!=row->sy
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
       ||w->actual_gold_cells<10||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->observed_items!=3||w->observed_prices!=3||w->unmatched_prices||w->unmatched_boards
       ||w->unmatched_items<0||w->unmatched_items>(180*67)/24||w->non_target_items!=3||w->ignored_containers
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67||w->merchant_score||w->merchant_coverage)return 0;
    for(int k=0;k<4;k++)if(w->merchant_box[k])return 0;
    for(int side=0;side<2;side++) {
        int cx=row->left+72*side;const int32_t *board=w->board_boxes[side];const NG2RingEndcap *end=&w->endcaps[side];
        int32_t roi[4]={cx-18,row->sy-20,36,40};
        if(!box_valid(roi)||!box_valid(board)||board[2]<18||board[2]>36||board[3]<16||board[3]>40
           ||w->board_counts[side]<150||w->board_counts[side]>board[2]*board[3]
           ||board[0]<roi[0]||board[1]<roi[1]||board[0]+board[2]>roi[0]+36||board[1]+board[3]>roi[1]+40
           ||abs(board[0]+board[2]/2-cx)>2||abs(board[1]+board[3]/2-row->sy)>2
           ||w->sign_iou[side]||w->sign_coverage[side]||w->board_exterior_count[side]
           ||!box_valid(end->box)||end->box[0]!=row->left+(side?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!material_floor(*end))return 0;
        for(int k=0;k<4;k++)if(w->sign_boxes[side][k]||w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
    }
    if(abs(w->board_boxes[1][0]+w->board_boxes[1][2]/2-w->board_boxes[0][0]-w->board_boxes[0][2]/2-72)>2
       ||abs(w->board_boxes[1][1]+w->board_boxes[1][3]/2-w->board_boxes[0][1]-w->board_boxes[0][3]/2)>2)return 0;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)if(!binary_no_candidate(&result->rows[r].slots[s]))return 0;
    for(int s=0;s<3;s++) {
        if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
           ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
           ||!box_valid(w->price_boxes[s])||w->price_boxes[s][0]<row->left+36*s-11
           ||w->price_boxes[s][0]+w->price_boxes[s][2]>row->left+36*s+12
           ||w->price_boxes[s][1]<row->sy+69||w->price_boxes[s][1]+w->price_boxes[s][3]>row->sy+(s==closed_price?91:89))return 0;
        for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
        for(int k=0;k<s;k++)if(!memcmp(w->price_boxes[s],w->price_boxes[k],sizeof(w->price_boxes[s])))return 0;
    }
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int offer_footprint_negative_certificate(const NG2RingResult *result,int closed_price) {
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->partial_count!=2||result->selected_row<0||result->selected_row>=result->row_count
       ||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];int ax,ay;
    int lower_entry=w->policy_version==17,high_upper=w->policy_version==18;
    int single=w->policy_version==11||lower_entry||high_upper,upper=w->policy_version==15,face_count=0;
    if(!(high_upper?single_high_upper_row_cells(row->left,row->sy,&ax,&ay)
                   :upper?upper_side_row_cells(row->left,row->sy,&ax,&ay):offer_footprint_row_cells(row->left,row->sy,&ax,&ay))
       ||w->layout_version!=1||(w->policy_version!=9&&!single&&!upper)||w->board_mode!=w->policy_version||w->failure_flags
       ||w->accepted_rows!=1||w->row_index!=result->selected_row||w->row[0]!=row->left||w->row[1]!=row->sy
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
       ||w->actual_gold_cells<(lower_entry?7:(single||upper)?14:1)||w->actual_gold_cells>NG2_TILE_COUNT
       ||(single&&!high_upper&&((lower_entry?ay-2:ay-3) < -5||ay+3>4))
       ||w->observed_items!=3||w->observed_prices!=3||w->unmatched_prices||w->unmatched_boards
       ||w->unmatched_items<0||w->unmatched_items>(180*67)/24||w->non_target_items!=3||w->ignored_containers
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67||w->merchant_score||w->merchant_coverage)return 0;
    for(int k=0;k<4;k++)if(w->merchant_box[k])return 0;
    for(int side=0;side<2;side++) {
        int cx=row->left+72*side;const int32_t *board=w->board_boxes[side];const NG2RingEndcap *end=&w->endcaps[side];
        int32_t roi[4]={cx-18,row->sy-20,36,40};
        int absent=single&&!w->board_counts[side];
        if(((!lower_entry||!absent)&&!box_valid(roi))||(!absent&&(!box_valid(board)||board[2]<18||board[2]>36||board[3]<16||board[3]>40
           ||w->board_counts[side]<150||w->board_counts[side]>board[2]*board[3]
           ||board[0]<roi[0]||board[1]<roi[1]||board[0]+board[2]>roi[0]+36||board[1]+board[3]>roi[1]+40
           ||abs(board[0]+board[2]/2-cx)>2||(single&&(board[3]!=29||abs(board[1]+board[3]/2-row->sy)>2))))
           ||(absent&&(board[0]||board[1]||board[2]||board[3]))
           ||w->sign_iou[side]||w->sign_coverage[side]||w->board_exterior_count[side]
           ||!box_valid(end->box)||end->box[0]!=row->left+(side?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!material_floor(*end))return 0;
        for(int k=0;k<4;k++)if(w->sign_boxes[side][k]||w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
        face_count+=!absent;
    }
    NG2RingSign faces[2];
    for(int side=0;side<2;side++) {
        const int32_t *board=w->board_boxes[side];
        faces[side]=(NG2RingSign){w->board_counts[side],board[0]+board[2]/2,board[1]+board[3]/2,
            board[0],board[1],board[0]+board[2],board[1]+board[3]};
    }
    if(single?face_count!=1:!offer_footprint_pair(&faces[0],&faces[1],row->left,row->sy))return 0;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)if(!binary_no_candidate(&result->rows[r].slots[s]))return 0;
    for(int s=0;s<3;s++) {
        if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
           ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
           ||!box_valid(w->price_boxes[s])||w->price_boxes[s][0]<row->left+36*s-11
           ||w->price_boxes[s][0]+w->price_boxes[s][2]>row->left+36*s+12
           ||w->price_boxes[s][1]<row->sy+69||w->price_boxes[s][1]+w->price_boxes[s][3]>row->sy+(s==closed_price?91:89))return 0;
        for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
        for(int k=0;k<s;k++)if(!memcmp(w->price_boxes[s],w->price_boxes[k],sizeof(w->price_boxes[s])))return 0;
    }
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int red_closed_slot_proof(const NG2RingSlot *slot,const int32_t strip[4]) {
    const int32_t *pose=slot->ignored_icon_box;
    return slot->kind==R94_BANK_IGNORED_CONTAINER&&slot->outcome==NG2_RING_IGNORED_CONTAINER
        &&slot->ignored_container_id==11&&!slot->non_target_id&&!slot->non_target_conflict
        &&slot->cx>=0&&slot->cx<RING_W&&slot->sy>=0&&slot->sy<RING_HH
        &&proof_score(slot->ignored_icon_score,.94)&&proof_score(slot->ignored_gold_iou,.94)
        &&proof_score(slot->ignored_gold_coverage,.95)&&proof_score(slot->ignored_dark_iou,.94)
        &&proof_score(slot->ignored_dark_coverage,.95)
        &&box_valid(pose)&&pose[2]==36&&pose[3]==33
        &&pose[0]>=slot->cx-26&&pose[0]<=slot->cx-10
        &&pose[1]>=slot->sy+24&&pose[1]<=slot->sy+57
        &&pose[0]>=strip[0]&&pose[0]+36<=strip[0]+strip[2]
        &&pose[1]>=strip[1]&&pose[1]+33<=strip[1]+strip[3];
}
static int closed_color_slot_proof(const NG2RingSlot *slot,const int32_t strip[4]) {
    const int32_t *pose=slot->ignored_icon_box;const R94BankEntry *entry=registered_closed(slot->ignored_container_id);
    if(!entry||!entry->container_shape)return 0;
    const R94ContainerShape *shape=entry->container_shape;
    int strict=proof_score(slot->ignored_icon_score,.94)&&proof_score(slot->ignored_gold_iou,.94)
        &&proof_score(slot->ignored_gold_coverage,.95)&&proof_score(slot->ignored_dark_iou,.94)
        &&proof_score(slot->ignored_dark_coverage,.95);
    int strong=proof_score(slot->ignored_icon_score,.995)
        &&strong_mask_coverage(slot->ignored_gold_coverage,shape->gold_ink)
        &&strong_mask_coverage(slot->ignored_dark_coverage,shape->dark_ink);
    return slot->kind==R94_BANK_IGNORED_CONTAINER&&slot->outcome==NG2_RING_IGNORED_CONTAINER
        &&!slot->non_target_id&&!slot->non_target_conflict
        &&slot->cx>=0&&slot->cx<RING_W&&slot->sy>=0&&slot->sy<RING_HH
        &&(strict||strong)
        &&slot->ignored_gold_coverage<=1.0&&slot->ignored_dark_coverage<=1.0
        &&proof_score(slot->ignored_gold_iou,0.0)&&proof_score(slot->ignored_dark_iou,0.0)
        &&slot->ignored_gold_iou<=1.0&&slot->ignored_dark_iou<=1.0
        &&slot->ignored_gold_iou<=slot->ignored_gold_coverage+1e-9
        &&slot->ignored_dark_iou<=slot->ignored_dark_coverage+1e-9
        &&slot->ignored_gold_iou+1e-9>=slot->ignored_gold_coverage*shape->gold_ink/1188.0
        &&slot->ignored_dark_iou+1e-9>=slot->ignored_dark_coverage*shape->dark_ink/1188.0
        &&box_valid(strip)&&box_valid(pose)&&pose[2]==36&&pose[3]==33
        &&pose[0]>=slot->cx-26&&pose[0]<=slot->cx-10
        &&pose[1]>=slot->sy+24&&pose[1]<=slot->sy+57
        &&pose[0]>=strip[0]&&pose[0]+36<=strip[0]+strip[2]
        &&pose[1]>=strip[1]&&pose[1]+33<=strip[1]+strip[3];
}
static void red_closed_normalize(NG2RingSlot *slot) {
    slot->kind=NG2_RING_GENERIC_NON_TARGET;slot->outcome=NG2_RING_NON_TARGET;
    slot->ignored_container_id=0;slot->ignored_icon_score=slot->ignored_gold_iou=slot->ignored_gold_coverage=0.0;
    slot->ignored_dark_iou=slot->ignored_dark_coverage=0.0;
    memset(slot->ignored_icon_box,0,sizeof(slot->ignored_icon_box));
}
static int closed_offer_negative_certificate(const NG2RingResult *result) {
    const NG2RingCoverage *w=&result->certificate;
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||w->policy_version!=10||w->board_mode!=10||w->non_target_items!=2||w->ignored_containers!=1
       ||result->selected_row<0||result->selected_row>=result->row_count||!box_valid(w->strip_box))return 0;
    int ignored=-1;
    for(int s=0;s<3;s++) {
        const NG2RingSlot *slot=&result->rows[result->selected_row].slots[s];
        if(slot->ignored_container_id) {
            if(ignored>=0||!red_closed_slot_proof(slot,w->strip_box))return 0;
            ignored=s;
        }
    }
    if(ignored<0)return 0;
    NG2RingResult normalized=*result;
    red_closed_normalize(&normalized.rows[normalized.selected_row].slots[ignored]);
    normalized.certificate.policy_version=normalized.certificate.board_mode=9;
    normalized.certificate.non_target_items=3;normalized.certificate.ignored_containers=0;
    return offer_footprint_negative_certificate(&normalized,-1);
}
/* The original shape policies remain unchanged for ordinary offers. Version2
 * joins one separately authenticated closed body to its actual lower price. */
static int closed_color_negative_certificate(const NG2RingResult *result) {
    const NG2RingCoverage *w=&result->certificate;
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->selected_row<0||result->selected_row>=result->row_count
       ||result->partial_count<0||result->partial_count>12||w->layout_version!=2
       ||w->policy_version<3||w->policy_version>11||w->board_mode!=w->policy_version
       ||w->non_target_items!=2||w->ignored_containers!=1||!box_valid(w->strip_box))return 0;
    int ignored=-1;
    const NG2RingRow *row=&result->rows[result->selected_row];
    if(row->left<54||row->left>770||row->sy<0||row->sy>325)return 0;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++) {
        const NG2RingSlot *slot=&result->rows[r].slots[s];
        if(slot->ignored_container_id) {
            const int32_t *price=w->price_boxes[s];
            if(r!=result->selected_row||ignored>=0||!closed_color_slot_proof(slot,w->strip_box)
                ||!box_valid(price)||price[3]>9||price[1]<slot->ignored_icon_box[1]+33)return 0;
            ignored=s;
        }
    }
    for(int s=0;s<result->partial_count;s++)if(result->partial[s].ignored_container_id)return 0;
    if(ignored<0)return 0;
    int top=RING_HH,bottom=0;
    for(int s=0;s<3;s++) {
        const int32_t *price=w->price_boxes[s];
        if(!box_valid(price)||price[3]>9)return 0;
        if(s!=ignored){if(price[1]<top)top=price[1];if(price[1]+price[3]>bottom)bottom=price[1]+price[3];}
    }
    if(bottom-top>9)return 0;
    NG2RingResult normalized=*result;red_closed_normalize(&normalized.rows[normalized.selected_row].slots[ignored]);
    normalized.certificate.layout_version=1;normalized.certificate.non_target_items=3;
    normalized.certificate.ignored_containers=0;
    if(w->policy_version==10)normalized.certificate.policy_version=normalized.certificate.board_mode=9;
    if(w->policy_version>=9)return offer_footprint_negative_certificate(&normalized,ignored);
    if(w->policy_version==8)return bottom_entry_negative_certificate(&normalized,ignored);
    if(w->policy_version==7)return single_sign_negative_certificate(&normalized,ignored);
    return structural_negative_certificate(&normalized,ignored);
}
/* Layout3 has three generic target-free cells and independently bounded
 * price boxes, not a closed-object exemption. Raw ink/perimeter belongs to
 * the native producer; this consumer checks the representable geometry. */
static int separate_price_negative_certificate(const NG2RingResult *result){
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
        ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
        ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
        ||result->selected_row<0||result->selected_row>=result->row_count
        ||result->partial_count!=2||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;
    int side=w->policy_version==4;
    if(w->layout_version!=3||(!side&&w->policy_version!=7)||w->board_mode!=w->policy_version
        ||w->non_target_items!=3||w->ignored_containers||result->selected_row<0
        ||result->selected_row>=result->row_count)return 0;
    const NG2RingRow *row=&result->rows[result->selected_row];int choices=0,selected=-1;
    if(row->left<197||row->left>537||row->sy<21||row->sy>224)return 0;
    for(int s=0;s<3;++s){
        const int32_t *box=w->price_boxes[s];
        if(!box_valid(box)||box[3]<7||box[3]>9||box[0]<row->left+36*s-11
            ||box[0]+box[2]>row->left+36*s+12)return 0;
    }
    if(side) {
        int lower_tops=0;
        for(int s=0;s<3;++s)lower_tops+=w->price_boxes[s][1]>=row->sy+82;
        if(lower_tops!=1)return 0;
    }
    for(int lower=0;lower<3;++lower){
        const int32_t *late=w->price_boxes[lower];int top=414,bottom=0;
        if(late[1]<row->sy+82||late[1]+late[3]>row->sy+91)continue;
        for(int s=0;s<3;++s)if(s!=lower){const int32_t *box=w->price_boxes[s];
            if(box[1]<top)top=box[1];
            if(box[1]+box[3]>bottom)bottom=box[1]+box[3];}
        if(top>=row->sy+69&&bottom<=row->sy+89&&bottom-top<=9&&late[1]+late[3]>bottom){selected=lower;++choices;}
    }
    if(choices!=1)return 0;
    NG2RingResult normalized=*result;normalized.certificate.layout_version=1;
    return side?structural_negative_certificate(&normalized,selected)
        :single_sign_negative_certificate(&normalized,selected);
}
static int partial_tail121(const NG2RingSlot *slot,const NG2RingRow *row,int group) {
    /* Check untrusted int32 coordinates before any addition or abs. */
    if(slot->cx<18||slot->cx>=878||slot->sy<0||slot->sy>347)return 0;
    int outside=abs(slot->cx-row->left+72)<=2||(group&&abs(slot->cx-row->left-144)<=2);
    if(!outside||abs(slot->sy-row->sy)>(group?10:2)||slot->slot||slot->kind||slot->outcome!=NG2_RING_UNKNOWN
       ||!binary_no_candidate(slot)||!proof_score(slot->word_iou,0.0)||!proof_score(slot->word_coverage,0.0)
       ||slot->non_target_id||slot->ignored_container_id||slot->non_target_conflict
       ||slot->non_target_icon_score!=0.0||slot->non_target_name_iou!=0.0||slot->non_target_name_coverage!=0.0
       ||slot->ignored_icon_score!=0.0||slot->ignored_gold_iou!=0.0||slot->ignored_gold_coverage!=0.0
       ||slot->ignored_dark_iou!=0.0||slot->ignored_dark_coverage!=0.0||!box_valid(slot->icon_box))return 0;
    for(int k=0;k<4;k++)if(slot->non_target_icon_box[k]||slot->non_target_name_box[k]||slot->ignored_icon_box[k])return 0;
    if(slot->word_present)return box_valid(slot->word_box);
    if(slot->word_iou!=0.0||slot->word_coverage!=0.0)return 0;
    for(int k=0;k<4;k++)if(slot->word_box[k])return 0;
    return 1;
}
static int word_metadata121(const NG2RingSlot *slot) {
    if(!proof_score(slot->word_iou,0.0)||!proof_score(slot->word_coverage,0.0)
       ||slot->word_present<0||slot->word_present>1)return 0;
    if(slot->word_present)return box_valid(slot->word_box);
    if(slot->word_iou!=0.0||slot->word_coverage!=0.0)return 0;
    for(int k=0;k<4;k++)if(slot->word_box[k])return 0;
    return 1;
}
static int coverage121_negative_certificate(const NG2RingResult *result) {
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->partial_count<2||result->partial_count>NG2_RING_MAX_PARTIAL||result->selected_row<0||result->selected_row>=result->row_count
       ||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];int ax,ay;
    int group=w->policy_version==NG2_RING_GROUPED_SIGN_POLICY;
    if((!group&&w->policy_version!=NG2_RING_RELATIVE_SIGN_POLICY)||w->layout_version!=1
       ||w->board_mode!=w->policy_version||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->row[0]!=row->left||w->row[1]!=row->sy
       ||!structural_row_cells(row->left,row->sy,&ax,&ay)||(!group&&ay-2 < -5)
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
       ||w->actual_gold_cells<(group?12:7)||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->observed_items!=3||w->observed_prices!=3||w->non_target_items!=3||w->ignored_containers
       ||w->unmatched_prices||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67||w->merchant_score!=0.0||w->merchant_coverage!=0.0)return 0;
    for(int k=0;k<4;k++)if(w->merchant_box[k])return 0;
    NG2RingSign faces[2];int alternate=0;
    for(int side=0;side<2;side++) {
        const int32_t *board=w->board_boxes[side];const NG2RingEndcap *end=&w->endcaps[side];
        if(group||side==0) {
            if(!box_valid(board)||board[2]<29||board[2]>30||board[3]<29||board[3]>30)return 0;
            faces[side]=(NG2RingSign){w->board_counts[side],board[0]+board[2]/2,board[1]+board[3]/2,
                board[0],board[1],board[0]+board[2],board[1]+board[3]};
            if(!structural_face(&faces[side],row->left+72*side,row->sy))return 0;
        } else {
            if(w->board_counts[side])return 0;
            for(int k=0;k<4;k++)if(board[k])return 0;
        }
        if(w->board_exterior_count[side])return 0;
        for(int k=0;k<4;k++)if(w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
        if(!group&&side==0) {
            const int32_t *glyph=w->sign_boxes[0];int dimensions=0;
            for(int p=0;p<R94_SHOP_GLYPH_COUNT;p++)dimensions|=glyph[2]==r94_shop_glyphs[p].width&&glyph[3]==r94_shop_glyphs[p].height;
            if(!dimensions||!box_valid(glyph)||glyph[0]<row->left-15||glyph[0]>row->left-9
               ||glyph[1]<row->sy-6||glyph[1]>row->sy||glyph[0]<board[0]||glyph[1]<board[1]
               ||glyph[0]+glyph[2]>board[0]+board[2]||glyph[1]+glyph[3]>board[1]+board[3]
               ||!proof_score(w->sign_iou[0],.94)||!proof_score(w->sign_coverage[0],.95)
               ||w->sign_iou[0]>1.0||w->sign_coverage[0]>1.0)return 0;
        } else {
            if(w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0)return 0;
            for(int k=0;k<4;k++)if(w->sign_boxes[side][k])return 0;
        }
        if(!box_valid(end->box)||end->box[0]!=row->left+(side?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_lower!=1||!material_floor(*end))return 0;
        if(group&&end->floor_upper==NG2_RING_FLOOR_DIAGONAL_PROOF)alternate++;
        else if(end->floor_upper!=1)return 0;
    }
    if(group&&(!bottom_aligned_pair(&faces[0],&faces[1],row->left,row->sy)||alternate!=1
       ||w->board_boxes[0][2]!=w->board_boxes[1][2]||w->board_boxes[0][3]!=w->board_boxes[1][3]
       ||w->board_boxes[0][1]!=w->board_boxes[1][1]||(w->board_counts[0]<300&&w->board_counts[1]<300)))return 0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *alias=&result->rows[r];int x,y;
        if(alias->left<54||alias->left>770||alias->sy<0||alias->sy>323
           ||abs(alias->left-row->left)>2||abs(alias->sy-row->sy)>(group?10:2)
           ||!structural_row_cells(alias->left,alias->sy,&x,&y)||x!=ax||y!=ay)return 0;
        int32_t strip[4]={alias->left-54,alias->sy+24,180,67};if(!box_valid(strip))return 0;
        for(int s=0;s<3;s++) {
            const NG2RingSlot *slot=&alias->slots[s];
            if(!binary_cell_certificate(slot,alias->left+36*s,alias->sy,s,strip)||!word_metadata121(slot))return 0;
        }
    }
    for(int s=0;s<result->partial_count;s++)
        if(!binary_no_candidate(&result->partial[s])||!word_metadata121(&result->partial[s]))return 0;
    for(int s=2;s<result->partial_count;s++) {
        if(!partial_tail121(&result->partial[s],row,group))return 0;
        for(int j=0;j<s;j++)if(result->partial[s].cx==result->partial[j].cx&&result->partial[s].sy==result->partial[j].sy)return 0;
    }
    int lower=-1;
    for(int s=0;s<3;s++) {
        const int32_t *price=w->price_boxes[s];
        if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
           ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
           ||!box_valid(price)||price[0]<row->left+36*s-11||price[0]+price[2]>row->left+36*s+12
           ||price[1]<row->sy+69||price[1]+price[3]>row->sy+89)return 0;
        for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
        for(int k=0;k<s;k++)if(!memcmp(price,w->price_boxes[k],sizeof(w->price_boxes[s])))return 0;
    }
    /* TEST143: the producer's shared row rule (one baseline, at most one
     * lower price). The grouped policy keeps its per-price range only. */
    if(!group&&!ng2_price_row_layout((const int32_t (*)[4])w->price_boxes,row->sy,&lower))return 0;
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int price_independent_negative_certificate122(const NG2RingResult *result) {
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->selected_row<0||result->selected_row>=result->row_count||result->selected_partial!=-1
       ||result->partial_safe_no_positive||result->partial_count<2||result->partial_count>NG2_RING_MAX_PARTIAL)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];int ax,ay;
    if(w->policy_version!=NG2_RING_PRICE_INDEPENDENT_POLICY||w->board_mode!=NG2_RING_PRICE_INDEPENDENT_POLICY
       ||w->layout_version!=NG2_RING_PRICE_INDEPENDENT_LAYOUT||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->observed_items!=3||w->non_target_items!=3||w->ignored_containers
       ||w->observed_prices||w->unmatched_prices||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<7||w->actual_gold_cells>NG2_TILE_COUNT
       ||row->left<197||row->left>537||row->sy<21||row->sy>224||w->row[0]!=row->left||w->row[1]!=row->sy
       ||!structural_row_cells(row->left,row->sy,&ax,&ay)||ay-2 < -5||ay+2>4
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67||!box_valid(w->merchant_box)
       ||w->merchant_box[2]!=36||w->merchant_box[3]!=36||abs(w->merchant_box[0]-row->left-18)>3
       ||w->merchant_box[1]<row->sy-39||w->merchant_box[1]>row->sy-33
       ||!proof_score(w->merchant_score,.94)||!proof_score(w->merchant_coverage,.95)
       ||w->merchant_score>1.0||w->merchant_coverage>1.0)return 0;
    const int32_t *board=w->board_boxes[0];if(!box_valid(board))return 0;
    NG2RingSign face={w->board_counts[0],board[0]+board[2]/2,board[1]+board[3]/2,
        board[0],board[1],board[0]+board[2],board[1]+board[3]};
    if(!structural_face(&face,row->left,row->sy)||board[2]<29||board[2]>30||board[3]<29||board[3]>30
       ||w->board_counts[1])return 0;
    for(int side=0;side<2;side++) {
        const NG2RingEndcap *cap=&w->endcaps[side];
        if(w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0||w->board_exterior_count[side]
           ||!box_valid(cap->box)||cap->box[0]!=row->left+(side?96:-48)||cap->box[1]!=row->sy+36
           ||cap->box[2]!=25||cap->box[3]!=25||cap->count!=625||cap->black_count<0||cap->black_count>62
           ||cap->bright_count<0||cap->bright_count>=24||cap->price_ink_count<0||cap->price_ink_count>=18
           ||cap->r<0||cap->r>255||cap->g<0||cap->g>255||cap->b<0||cap->b>255||cap->spread!=1
           ||cap->floor_full!=1||cap->floor_upper!=1||cap->floor_lower!=1||!material_floor(*cap))return 0;
        for(int k=0;k<4;k++)if(w->sign_boxes[side][k]||w->board_edge_counts[side][k]
            ||w->board_corner_counts[side][k]||w->board_boxes[1][k])return 0;
    }
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *alias=&result->rows[r];int x,y;
        if(alias->left<197||alias->left>537||alias->sy<21||alias->sy>224
           ||abs(alias->left-row->left)>2||abs(alias->sy-row->sy)>2
           ||!structural_row_cells(alias->left,alias->sy,&x,&y)||x!=ax||y!=ay)return 0;
        int32_t strip[4]={alias->left-54,alias->sy+24,180,67};if(!box_valid(strip))return 0;
        for(int s=0;s<3;s++)if(!binary_cell_certificate(&alias->slots[s],alias->left+36*s,alias->sy,s,strip)
            ||!word_metadata121(&alias->slots[s]))return 0;
    }
    for(int s=0;s<3;s++)for(int k=0;k<4;k++)if(w->price_boxes[s][k]||w->name_boxes[s][k])return 0;
    for(int s=0;s<3;s++)if(memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s])))return 0;
    for(int s=0;s<result->partial_count;s++) {
        if(!binary_no_candidate(&result->partial[s])||!word_metadata121(&result->partial[s]))return 0;
        if(s>=2) {
            if(!partial_tail121(&result->partial[s],row,0))return 0;
            for(int j=0;j<s;j++)if(result->partial[s].cx==result->partial[j].cx&&result->partial[s].sy==result->partial[j].sy)return 0;
        }
    }
    return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int two_sign_negative_certificate123(const NG2RingResult *result) {
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->selected_row!=0||result->selected_partial!=-1
       ||result->partial_safe_no_positive||result->row_count<1||result->row_count>2
       ||result->partial_count<2*result->row_count||result->partial_count>NG2_RING_MAX_PARTIAL)return 0;
    const NG2RingCoverage *w=&result->certificate;NG2RingRow expected[2];int n=two_sign_geometry123(w,expected),ax=0,ay=0;
    if(n!=result->row_count||w->policy_version!=NG2_RING_TWO_SIGN_POLICY||w->board_mode!=NG2_RING_TWO_SIGN_POLICY
       ||w->layout_version!=NG2_RING_TWO_SIGN_LAYOUT||w->failure_flags||w->accepted_rows!=1||w->row_index!=0
       ||w->observed_items!=3||w->non_target_items!=3||w->ignored_containers||w->observed_prices||w->unmatched_prices
       ||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<1||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->merchant_score!=0.0||w->merchant_coverage!=0.0)return 0;
    for(int k=0;k<4;k++)if(w->merchant_box[k])return 0;
    const NG2RingRow *row=&result->rows[0];
    if(row->left!=expected[0].left||row->sy!=expected[0].sy||row->left<197||row->left>537||row->sy<21||row->sy>224
       ||w->row[0]!=row->left||w->row[1]!=row->sy||!structural_cell(row->left,448,&ax)||!structural_cell(row->sy+48,207,&ay)
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67)return 0;
    int alternates=0;
    for(int side=0;side<2;side++) {
        const NG2RingEndcap *cap=&w->endcaps[side];
        if(w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0||w->board_exterior_count[side]
           ||!box_valid(cap->box)||cap->box[0]!=row->left+(side?96:-48)||cap->box[1]!=row->sy+36
           ||cap->box[2]!=25||cap->box[3]!=25||cap->count!=625||cap->black_count<0||cap->black_count>62
           ||cap->bright_count<0||cap->bright_count>=24||cap->price_ink_count<0||cap->price_ink_count>=18
           ||cap->r<0||cap->r>255||cap->g<0||cap->g>255||cap->b<0||cap->b>255||cap->spread!=1
           ||cap->floor_full!=1||cap->floor_lower!=1||!material_floor(*cap))return 0;
        if(cap->floor_upper==NG2_RING_FLOOR_VERTICAL_PROOF) {
            if(!two_sign_vertical_numbers123(w,side))return 0;
            alternates++;
        } else {
            if(cap->floor_upper!=1)return 0;
            for(int k=0;k<4;k++)if(w->sign_boxes[side][k]||w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
        }
    }
    if(alternates>1)return 0;
    for(int r=0;r<n;r++) {
        const NG2RingRow *alias=&result->rows[r];int x,y;
        if(alias->word_slot!=-1||alias->left!=expected[r].left||alias->sy!=expected[r].sy||alias->left<197||alias->left>537||alias->sy<21||alias->sy>224
           ||!structural_cell(alias->left,448,&x)||!structural_cell(alias->sy+48,207,&y)||x!=ax||y!=ay)return 0;
        int32_t strip[4]={alias->left-54,alias->sy+24,180,67};if(!box_valid(strip))return 0;
        for(int s=0;s<3;s++)if(!binary_cell_certificate(&alias->slots[s],alias->left+36*s,alias->sy,s,strip)
            ||!word_metadata121(&alias->slots[s]))return 0;
        for(int h=0;h<2;h++)if(!binary_cell_certificate(&result->partial[2*r+h],alias->left+(h?108:-36),alias->sy,0,strip))return 0;
    }
    for(int s=0;s<result->partial_count;s++) {
        const NG2RingSlot *slot=&result->partial[s];
        if(!binary_no_candidate(slot)||!word_metadata121(slot))return 0;
        for(int j=0;j<s;j++)if(slot->cx==result->partial[j].cx&&slot->sy==result->partial[j].sy)return 0;
        if(s>=2*n) {
            int tail=0;
            for(int r=0;r<n;r++)tail|=slot->sy==expected[r].sy
                &&(slot->cx==expected[r].left-72||slot->cx==expected[r].left+144)&&partial_tail121(slot,&expected[r],1);
            if(!tail)return 0;
        }
    }
    for(int s=0;s<3;s++) {
        for(int k=0;k<4;k++)if(w->price_boxes[s][k]||w->name_boxes[s][k])return 0;
        if(memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s])))return 0;
    }
    return 1;
}

/* A normal upper entrance can expose all three real goods while the remote
 * flank and its support below are still dark. Those cells remain UNKNOWN.
 * Bind the offers to the physical enclosure and to independently observed
 * features of the same row: two full SHOP faces, merchant, bodies and prices. */
static int upper_visible_scene137(const NG2Scene *s,int left,int sy,int *near_side,int *gold) {
    int ax,ay;
    if(!s||s->abi_version!=NG2_ABI_VERSION||s->struct_size!=sizeof(*s)||s->state!=NG2_FLOOR
       ||s->goods!=NG2_GOODS_VISIBLE||(s->gold_state!=NG2_GOLD_CANDIDATE&&s->gold_state!=NG2_GOLD_EDGE_DOWN)
       ||left<197||left>537||sy<21||sy>RING_HH-91||!structural_cell(left,448,&ax)
       ||!structural_cell(sy+48,207,&ay)||ax-2< -11||ax+4>11||ay-5< -5||ay+1>4)return 0;
    *gold=0;
    for(int i=0;i<NG2_TILE_COUNT;i++) {
        int x=i%23-11,y=i/23-5;
        int item=y==ay&&x>=ax&&x<=ax+2;
        int halo=(y==ay&&x>=ax-1&&x<=ax+3)||((y==ay-1||y==ay+1)&&x>=ax&&x<=ax+2);
        if((s->tiles[i]==NG2_TILE_ITEM)!=item||s->protected_cells[i]!=halo)return 0;
        *gold+=s->tiles[i]==NG2_TILE_GOLD;
    }
    if(*gold<14)return 0;
    for(int near=0;near<2;near++) {
        int dir=near?-1:1,wall=near?ax+4:ax-2,gate=wall+6*dir;
        int opening=structural_tile(s,gate,ay-3);
        int ok=opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
        for(int y=ay-5;y<=ay+1;y++)ok&=structural_tile(s,wall,y)==NG2_TILE_GOLD;
        for(int k=1;k<=5;k++)ok&=structural_tile(s,wall+dir*k,ay-5)==NG2_TILE_GOLD;
        ok&=structural_tile(s,gate,ay-4)==NG2_TILE_GOLD&&structural_tile(s,gate,ay-2)==NG2_TILE_GOLD;
        ok&=structural_tile(s,wall+dir,ay)==NG2_TILE_FLOOR&&structural_tile(s,gate-dir,ay)==NG2_TILE_UNKNOWN;
        for(int k=2;k<=4;k++)ok&=structural_tile(s,wall+dir*k,ay+1)==(k==4?NG2_TILE_UNKNOWN:NG2_TILE_FLOOR);
        if(ok){*near_side=near;return 1;}
    }
    return 0;
}
/* The four immutable SHOP rasters encode different antialias phases.
 * Every one of their 95 invariant ink pixels AND every one of their 103
 * invariant background pixels must match at one fixed alignment. No pixel
 * from the incident is part of a template and both physical signs must pass. */
static int upper_visible_font137(const unsigned char *rgba,int cx,int sy) {
    int32_t box[4]={cx-12,sy-6,24,11};
    if(!box_valid(box)||R94_SHOP_GLYPH_COUNT!=4)return 0;
    int ink=0,paper=0;
    for(int y=0;y<11;y++)for(int x=0;x<24;x++) {
        int dark=0;
        for(int k=0;k<R94_SHOP_GLYPH_COUNT;k++) {
            const R94CoverageGlyph *g=&r94_shop_glyphs[k];
            if(g->width!=24||g->height!=11)return 0;
            dark+=(int)((g->rows[y][0]>>x)&1);
        }
        const unsigned char *p=rgba+4*((size_t)(box[1]+y)*RING_W+box[0]+x);
        int observed=p[0]<60&&p[1]<60&&p[2]<60;
        if(dark==R94_SHOP_GLYPH_COUNT){if(!observed)return 0;ink++;}
        if(!dark){if(observed)return 0;paper++;}
    }
    return ink==95&&paper==103;
}
/* A separate item body window excludes the floating labels and the prices.
 * The offer boxes describe actual bright pixel support, not a filled slot. */
static int upper_visible_body137(const unsigned char *rgba,int cx,int sy,int32_t box[4]) {
    int x0=cx+18,y0=sy+69,x1=-1,y1=-1,count=0;
    for(int y=sy+35;y<sy+69;y++)for(int x=cx-18;x<cx+18;x++) {
        const unsigned char *p=rgba+4*((size_t)y*RING_W+x);
        if(((19595u*p[0]+38470u*p[1]+7471u*p[2]+32768u)>>16)<=55)continue;
        if(x<x0)x0=x;
        if(x>x1)x1=x;
        if(y<y0)y0=y;
        if(y>y1)y1=y;
        count++;
    }
    if(count){box[0]=x0;box[1]=y0;box[2]=x1-x0+1;box[3]=y1-y0+1;}
    return count;
}
static int upper_visible_body_box137(const int32_t body[4],int cx,int sy) {
    return box_valid(body)&&body[2]>=8&&body[3]>=8
        &&body[0]>=cx-18&&body[0]+body[2]<=cx+18&&body[1]>=sy+35&&body[1]+body[3]<=sy+69
        &&body[0]<=cx+8&&body[0]+body[2]>cx-8;
}
static int upper_visible_cap137(const NG2RingEndcap *e,int cx,int sy,int full) {
    int height=full?25:12;
    return box_valid(e->box)&&e->box[0]==cx-12&&e->box[1]==sy+36&&e->box[2]==25&&e->box[3]==height
        &&e->count==25*height&&e->black_count>=0&&e->black_count<=e->count/10
        &&e->bright_count>=0&&e->bright_count<=(24*e->count-1)/625&&e->price_ink_count>=0&&e->price_ink_count<(full?18:1)
        &&e->r>=0&&e->r<=255&&e->g>=0&&e->g<=255&&e->b>=0&&e->b<=255
        &&e->spread==1&&material_floor(*e)&&e->floor_full==full&&e->floor_upper==1&&e->floor_lower==full;
}
/* Titanium shovel and Bag, calibrated from TEST126 capture 188 (RGBA SHA256
 * 84229ee182424b9589b8c3ecde9ad066c99d58ec3e330998458920113d0a641b).
 * Names at (297,283,83,11) and (359,271,32,12) use the bank white-ink mask.
 * Icons at (321,295,36,36) and (357,295,36,36) use 6x6 patch counts of
 * neutral light, cool metal, gold, warm body and adjacent dark outline.
 * The matcher registers each template against observed stock coordinates. */
static const uint8_t upper_shovel_colors137[36][5]={
    {9,9,0,0,9},{7,16,0,0,6},{6,3,0,0,9},{0,0,0,0,1},{0,0,0,0,0},{0,0,0,0,0},
    {11,17,0,0,8},{6,30,0,0,0},{5,26,0,0,4},{0,0,0,0,4},{0,0,0,0,0},{0,0,0,0,0},
    {7,5,0,0,9},{6,26,0,0,4},{20,7,0,0,5},{2,0,0,0,6},{0,0,0,0,0},{0,0,0,0,0},
    {0,0,0,0,2},{3,0,0,0,5},{6,0,0,0,5},{26,0,0,0,5},{2,0,0,0,6},{0,0,0,0,0},
    {0,0,0,0,0},{0,0,0,0,0},{0,0,0,0,0},{6,0,0,0,5},{26,0,0,0,5},{2,0,0,0,6},
    {0,0,0,0,0},{0,0,0,0,0},{0,0,0,0,0},{0,0,0,0,0},{6,0,0,0,5},{19,0,0,0,11},
};
static const uint8_t upper_bag_colors137[36][5]={
    {0,0,0,0,0},{0,0,0,0,0},{0,0,0,1,3},{0,0,0,5,7},{0,0,0,2,6},{0,0,0,4,8},
    {0,0,8,2,7},{0,0,25,3,2},{0,0,18,6,5},{0,0,7,3,9},{0,0,1,5,7},{0,0,0,0,4},
    {0,0,3,20,3},{0,0,11,25,0},{0,0,23,10,1},{0,0,2,5,14},{0,0,1,10,8},{0,0,0,1,1},
    {0,0,0,9,4},{0,0,14,22,0},{0,0,5,26,1},{0,0,0,23,3},{0,0,1,25,2},{0,0,0,0,2},
    {0,0,0,0,4},{0,0,9,17,3},{0,0,16,20,0},{0,0,0,21,0},{0,0,0,36,0},{0,0,0,10,5},
    {0,0,0,0,0},{0,0,7,3,4},{0,0,2,6,4},{0,0,0,0,0},{0,0,0,16,3},{0,0,0,0,3},
};
static const uint64_t upper_shovel_name137[11][2]={
    {UINT64_C(0x10f1001fc07c),UINT64_C(0x2024)},
    {UINT64_C(0x10f1001fc07c),UINT64_C(0x2024)},
    {UINT64_C(0x800010011f104020),UINT64_C(0x2401)},
    {UINT64_C(0x400810f10010b1ff),UINT64_C(0x2402)},
    {UINT64_C(0x401810f1001191ff),UINT64_C(0x2402)},
    {UINT64_C(0x31fc100100120020),UINT64_C(0x240c)},
    {UINT64_C(0x1980400c00c0020),UINT64_C(0x22410)},
    {UINT64_C(0x118040040040020),UINT64_C(0x62410)},
    {UINT64_C(0xd8020020020018),UINT64_C(0x62460)},
    {UINT64_C(0x1800f00f00c004),UINT64_C(0x1e300)},
    {UINT64_C(0x800f00f00c004),UINT64_C(0x1e100)},
};
static const uint64_t upper_bag_name137[12][2]={
    {UINT64_C(0x10),UINT64_C(0x0)},
    {UINT64_C(0x80000010),UINT64_C(0x0)},
    {UINT64_C(0x830001bf),UINT64_C(0x0)},
    {UINT64_C(0x80002310),UINT64_C(0x0)},
    {UINT64_C(0x80002010),UINT64_C(0x0)},
    {UINT64_C(0x80000210),UINT64_C(0x0)},
    {UINT64_C(0x201200),UINT64_C(0x0)},
    {UINT64_C(0x40201200),UINT64_C(0x0)},
    {UINT64_C(0x30200206),UINT64_C(0x0)},
    {UINT64_C(0xf0000c1),UINT64_C(0x0)},
    {UINT64_C(0xf0000c1),UINT64_C(0x0)},
    {UINT64_C(0x48),UINT64_C(0x0)},
};
/* Each bin records the number of pixels of an independently observable
 * material in a six-by-six patch. Only dark outlines adjacent to actual
 * foreground count. The background, floating text and price do not identify
 * the object. Dissimilarity in a single patch vetoes a local occlusion. */
static unsigned upper_stock_color137(const unsigned char *p) {
    int r=p[0],g=p[1],b=p[2],hi=bank_max(r,bank_max(g,b)),lo=bank_min(r,bank_min(g,b));
    if(hi>85&&hi-lo<35)return 0;
    if(hi>85&&100*b>=110*r&&100*b>=101*g)return 1;
    if(r>85&&g>45&&2*b<g&&100*g>=50*r&&100*g<=110*r)return 2;
    if(r>65&&100*g<65*r&&100*b<40*r)return 3;
    return 5;
}
static void upper_stock_bins137(const unsigned char *rgba,int x,int y,int height,uint8_t bins[36][5]) {
    unsigned char cells[38][38]={{0}};
    for(int dy=0;dy<height;dy++)for(int dx=0;dx<36;dx++) {
        const unsigned char *pixel=rgba+4*((size_t)(y+dy)*RING_W+x+dx);
        unsigned color=upper_stock_color137(pixel);
        cells[dy+1][dx+1]=(unsigned char)(color<4);
        if(color<4)bins[dy/6*6+dx/6][color]++;
    }
    for(int dy=0;dy<height;dy++)for(int dx=0;dx<36;dx++) {
        const unsigned char *p=rgba+4*((size_t)(y+dy)*RING_W+x+dx);
        if(p[0]>=40||p[1]>=40||p[2]>=40)continue;
        int near=0;
        for(int yy=0;yy<=2;yy++)for(int xx=0;xx<=2;xx++)near|=cells[dy+yy][dx+xx];
        if(near)bins[dy/6*6+dx/6][4]++;
    }
}
static int upper_stock_scores137(const uint8_t observed[36][5],const uint8_t reference[36][5],double score[5]) {
    unsigned joint[5]={0},unions[5]={0},ref[5]={0};
    for(int i=0;i<36;i++) {
        unsigned mismatch=0;
        for(int h=0;h<5;h++) {
            int o=observed[i][h],r=reference[i][h];
            joint[h]+=(unsigned)bank_min(o,r);unions[h]+=(unsigned)bank_max(o,r);ref[h]+=(unsigned)r;
            mismatch+=(unsigned)abs(o-r);
        }
        if(mismatch>6)return 0; /* at most one row of pixel support per bin */
    }
    unsigned all=0,combined=0;
    for(int h=0;h<5;h++){all+=joint[h];combined+=unions[h];}
    if(!combined||100*all<94*combined)return 0;
    score[0]=ng2_ring_round9(bank_div(all,combined));
    for(int i=0;i<2;i++) {
        int h=i?4:2;
        score[1+2*i]=unions[h]?ng2_ring_round9(bank_div(joint[h],unions[h])):0.0;
        score[2+2*i]=ref[h]?ng2_ring_round9(bank_div(joint[h],ref[h])):0.0;
    }
    return 1;
}
/* A solid missing patch through the ordinary body/upper background invalidates
 * its physical visibility even if enough of a known object still matches. */
static int upper_stock_visible137(const unsigned char *rgba,int cx,int sy) {
    for(int dy=0;dy<42;dy+=6)for(int dx=0;dx<36;dx+=6) {
        int visible=0;
        for(int y=0;y<6;y++)for(int x=0;x<6;x++) {
            const unsigned char *p=rgba+4*((size_t)(sy+32+dy+y)*RING_W+cx-18+dx+x);
            visible+=(p[0]>=6&&p[1]>=3);
        }
        if(!visible)return 0;
    }
    return 1;
}
/* Require the older independently calibrated black chest in all four quadrants.
 * Allow one pixel of raster phase at each original gold/dark support; both
 * directions are required. Original quantized RGB support is a separate check. */
static int upper_registered_chest137(const unsigned char *rgba,int cx,int sy,const NG2RingOptions *opts,
                                    NG2RingResult *result,NG2RingSlot *found) {
    const R94BankEntry *e=registered_closed(9);const R94BankIcon *sp=&e->icons[0];
    const R94ContainerShape *shape=e->container_shape;int status;
    double old,fg;int32_t pose[4]={0};
    status=bank_icon(rgba,cx,sy,sp,opts,result,&old,&fg,pose,0);
    if(status||old<.90||fg<.90||!box_valid(pose)||pose[2]!=36||pose[3]!=33)return status;
    uint64_t observed[2][35]={{0}},ref[2][35]={{0}};int x0=pose[0],y0=pose[1];
    for(int y=0;y<33;y++) {
        ref[0][y+1]=shape->gold_rows[y][0];ref[1][y+1]=shape->dark_rows[y][0];
        for(int x=0;x<36;x++) {
            const unsigned char *p=rgba+4*((size_t)(y0+y)*RING_W+x0+x);int r=p[0],g=p[1],b=p[2];
            if(r>85&&g>45&&2*b<g&&100*g>=50*r&&100*g<=110*r)observed[0][y+1]|=UINT64_C(1)<<x;
            if(r<40&&g<40&&b<40)observed[1][y+1]|=UINT64_C(1)<<x;
        }
    }
    double shape_score[4];
    for(int k=0;k<2;k++)for(int reverse=0;reverse<2;reverse++) {
        const uint64_t *base=reverse?observed[k]:ref[k],*other=reverse?ref[k]:observed[k];
        int hit[4]={0},all[4]={0},total=0,matches=0;
        for(int y=1;y<=33;y++) {
            uint64_t neighbors=other[y-1]|other[y]|other[y+1];
            neighbors|=neighbors<<1|neighbors>>1;
            for(int side=0;side<2;side++) {
                int q=side+2*(y>16);uint64_t half=base[y]&(UINT64_C(0x3ffff)<<(18*side));
                all[q]+=(int)bank_pop(half);hit[q]+=(int)bank_pop(half&neighbors);
            }
        }
        for(int q=0;q<4;q++) {
            if(!all[q]||100*hit[q]<98*all[q])return NG2_RING_OK;
            total+=all[q];matches+=hit[q];
        }
        if(100*matches<99*total)return NG2_RING_OK;
        shape_score[2*k+reverse]=ng2_ring_round9(bank_div(matches,total));
    }
    int64_t dot=0;
    for(int k=0;k<sp->count;k++) {
        const R94BankBright *bl=&sp->bright[k];const unsigned char *p=rgba+4*((size_t)(y0+bl->dy)*RING_W+x0+bl->dx);
        dot+=bl->r*p[0]+bl->g*p[1]+bl->b*p[2];
    }
    double gain=bank_div((double)dot,sp->energy);if(gain<.37)gain=.37;if(gain>1.3)gain=1.3;
    int qs[4]={0},qh[4]={0},total_hit=0;
    for(int k=0;k<sp->count;k++) {
        const R94BankBright *bl=&sp->bright[k];int hit=0,q=2*(bl->dy>=16)+(bl->dx>=18);
        for(int dy=-1;dy<=1&&!hit;dy++)for(int dx=-1;dx<=1&&!hit;dx++) {
            int x=bl->dx+dx,y=bl->dy+dy;
            if(x<0||x>=36||y<0||y>=33)continue;
            const unsigned char *p=rgba+4*((size_t)(y0+y)*RING_W+x0+x);
            hit=fabs(p[0]-gain*bl->r)+fabs(p[1]-gain*bl->g)+fabs(p[2]-gain*bl->b)<3.0*(13.0+15.0*gain);
        }
        qs[q]++;qh[q]+=hit;total_hit+=hit;
    }
    for(int q=0;q<4;q++)if(!qs[q]||10*qh[q]<9*qs[q])return NG2_RING_OK;
    if(100*total_hit<95*sp->count)return NG2_RING_OK;
    found->kind=R94_BANK_IGNORED_CONTAINER;found->ignored_container_id=9;
    found->ignored_icon_score=ng2_ring_round9(bank_div(total_hit,sp->count));
    found->ignored_gold_coverage=shape_score[0];found->ignored_gold_iou=shape_score[1];
    found->ignored_dark_coverage=shape_score[2];found->ignored_dark_iou=shape_score[3];
    memcpy(found->ignored_icon_box,pose,sizeof(pose));return NG2_RING_OK;
}

static int upper_stock_identity137(const unsigned char *rgba,const RingObservation *obs,
                    const NG2RingOptions *options,NG2RingResult *result,NG2RingSlot *slot) {
    int cx=slot->cx,sy=slot->sy;
    if(!upper_stock_visible137(rgba,cx,sy))return NG2_RING_OK;
    static const struct {
        uint32_t id;
        int width, height, ink;
        const uint64_t (*name)[2];
        const uint8_t (*colors)[5];
    } stock[] = {
        {12,83,11,200,upper_shovel_name137,upper_shovel_colors137},
        {13,32,12,54,upper_bag_name137,upper_bag_colors137}
    };
    NG2RingSlot found={0};int status=upper_registered_chest137(rgba,cx,sy,options,result,&found);
    if(status)return status;
    int matches=found.kind!=0;
    for(size_t id=0;id<sizeof(stock)/sizeof(stock[0]);id++) {
        int height=36;
        int32_t name[4]={0},pose[4]={0};double iou=0.0,coverage=0.0,best[5]={0};
        status=bank_word(obs,cx,sy,stock[id].width,stock[id].height,stock[id].ink,
            stock[id].name,1,options,result,&iou,&coverage,name);
        if(status)return status;
        if(iou<.94||coverage<.95||abs(name[0]*2+name[2]-2*cx)>8)continue;
        /* Restrict the complete icon to the independently observed tile;
         * the paired price and the full label stay outside the ROI. */
        for(int y=sy+24;y<=sy+57;y++) {
            if((status=checkpoint(options,result)))return status;
            int x=cx-18;int32_t box[4]={x,y,36,height};
            if(!box_valid(box))continue;
            if(name[1]+name[3]>y)continue;
            uint8_t observed[36][5]={{0}};double scores[5]={0};
            upper_stock_bins137(rgba,x,y,height,observed);
            if(!upper_stock_scores137(observed,stock[id].colors,scores)||scores[0]<=best[0])continue;
            memcpy(best,scores,sizeof(best));memcpy(pose,box,sizeof(pose));
        }
        if(!best[0])continue;
        matches++;
        {
            found.non_target_id=stock[id].id;found.kind=R94_BANK_NONTARGET;
            found.non_target_icon_score=best[0];found.non_target_name_iou=iou;found.non_target_name_coverage=coverage;
            memcpy(found.non_target_icon_box,pose,sizeof(pose));memcpy(found.non_target_name_box,name,sizeof(name));
        }
    }
    if(matches>1)return NG2_RING_OK;
    if(!matches) {
        /* Reuse already authenticated ordinary named stock without changing
         * mode1 or accepting a low-score icon by itself. Container recognition
         * on this path uses the separately typed complete closed-body phase. */
        found.cx=cx;found.sy=sy;
        for(size_t n=0;n<R94_BANK_COUNT;n++) {
            const R94BankEntry *entry=&r94_bank_entries[n];
            if(entry->kind!=R94_BANK_NONTARGET)continue;
            int32_t name[4]={0};double iou,coverage;
            status=bank_word(obs,cx,sy,entry->word_width,entry->word_height,entry->word_ink,
                entry->word_rows,1,options,result,&iou,&coverage,name);
            if(status)return status;
            if(iou<.94||coverage<.95)continue;
            for(unsigned i=0;i<entry->icon_count;i++) {
                int32_t pose[4]={0};double score,fg;
                status=bank_icon(rgba,cx,sy,&entry->icons[i],options,result,&score,&fg,pose,0);
                if(status)return status;
                if(score<.94||fg<.95||!box_valid(pose)||name[1]+name[3]>pose[1])continue;
                if(found.non_target_id&&entry->id!=found.non_target_id)return NG2_RING_OK;
                if(score<=found.non_target_icon_score)continue;
                found.kind=R94_BANK_NONTARGET;found.non_target_id=entry->id;found.non_target_icon_score=score;
                found.non_target_name_iou=iou;found.non_target_name_coverage=coverage;
                memcpy(found.non_target_icon_box,pose,sizeof(pose));memcpy(found.non_target_name_box,name,sizeof(name));
            }
        }
    }
    if(!found.kind)return NG2_RING_OK;
    found.cx=slot->cx;found.sy=slot->sy;found.slot=slot->slot;
    found.outcome=found.kind==R94_BANK_IGNORED_CONTAINER?NG2_RING_IGNORED_CONTAINER:NG2_RING_NON_TARGET;
    found.icon_score=slot->icon_score;found.icon_upper_bound=slot->icon_upper_bound;found.icon_score_exact=slot->icon_score_exact;
    found.word_present=slot->word_present;found.word_iou=slot->word_iou;found.word_coverage=slot->word_coverage;
    memcpy(found.word_box,slot->word_box,sizeof(found.word_box));
    memcpy(found.icon_box,slot->icon_box,sizeof(found.icon_box));*slot=found;
    return NG2_RING_OK;
}

static int upper_stock_numbers137(const NG2RingSlot *slot,const NG2RingCoverage *w,
                                  int k,int cx,int sy,const int32_t sweep[4]) {
    int closed=slot->kind==R94_BANK_IGNORED_CONTAINER;
    if((!closed&&slot->kind!=R94_BANK_NONTARGET)||slot->non_target_conflict)return 0;
    const int32_t *body=closed?slot->ignored_icon_box:slot->non_target_icon_box;
    const int32_t *price=w->price_boxes[k];
    if(!box_valid(body)||memcmp(w->item_boxes[k],body,sizeof(w->item_boxes[k]))
       ||body[2]>36||body[3]>36||body[0]<cx-body[2]/2-8||body[0]>cx-body[2]/2+8
       ||body[1]<sy+24||body[1]>sy+57||!box_valid(price)||price[0]<cx-11
       ||price[0]+price[2]>cx+12||price[1]<sy+69||price[3]>9||price[1]+price[3]>sy+(closed?90:89)
       ||price[2]*price[3]<18||body[1]+body[3]>price[1])return 0;
    /* Validate the unmodified exhaustive-search scores and placement against
     * its five-cell scan. The identity evidence is independently checked here. */
    NG2RingSlot sweep_slot=*slot;sweep_slot.kind=NG2_RING_GENERIC_NON_TARGET;sweep_slot.outcome=NG2_RING_NON_TARGET;
    if(closed) {
        if(slot->outcome!=NG2_RING_IGNORED_CONTAINER||slot->ignored_container_id!=9||slot->non_target_id
           ||body[2]!=36||body[3]!=33||!proof_score(slot->ignored_icon_score,.95)||slot->ignored_icon_score>1
           ||!proof_score(slot->ignored_gold_iou,.99)||!proof_score(slot->ignored_gold_coverage,.99)
           ||!proof_score(slot->ignored_dark_iou,.99)||!proof_score(slot->ignored_dark_coverage,.99)
           ||slot->ignored_gold_iou>1||slot->ignored_gold_coverage>1||slot->ignored_dark_iou>1||slot->ignored_dark_coverage>1
           ||slot->non_target_icon_score||slot->non_target_name_iou||slot->non_target_name_coverage)return 0;
        for(int j=0;j<4;j++)if(w->name_boxes[k][j]||slot->non_target_name_box[j]||slot->non_target_icon_box[j])return 0;
        sweep_slot.ignored_container_id=0;sweep_slot.ignored_icon_score=0;
        sweep_slot.ignored_gold_iou=sweep_slot.ignored_gold_coverage=sweep_slot.ignored_dark_iou=sweep_slot.ignored_dark_coverage=0;
        memset(sweep_slot.ignored_icon_box,0,sizeof(sweep_slot.ignored_icon_box));
    } else {
        unsigned id=slot->non_target_id;
        if(!((id>=1&&id<=8)||id==12||id==13)||slot->ignored_container_id||slot->outcome!=NG2_RING_NON_TARGET
           ||!proof_score(slot->non_target_icon_score,.94)||!proof_score(slot->non_target_name_iou,.94)
           ||!proof_score(slot->non_target_name_coverage,.95)||slot->non_target_icon_score>1
           ||slot->non_target_name_iou>1||slot->non_target_name_coverage>1)return 0;
        const int32_t *name=slot->non_target_name_box;
        if(!box_valid(name)||memcmp(w->name_boxes[k],name,sizeof(w->name_boxes[k]))
           ||name[0]<cx-name[2]/2-18||name[0]>cx-name[2]/2+18||name[1]<sy-20||name[1]>sy+35
           ||name[1]+name[3]>body[1])return 0;
        if(id>=12) {
            if(body[0]!=cx-18||body[2]!=36||body[3]!=36||abs(2*name[0]+name[2]-2*cx)>8
               ||name[2]!=(id==12?83:32)||name[3]!=(id==12?11:12))return 0;
        } else {
            const R94BankEntry *entry=&r94_bank_entries[id-1];int known=0;
            if(entry->id!=id||name[2]!=entry->word_width||name[3]!=entry->word_height)return 0;
            for(unsigned i=0;i<entry->icon_count;i++)known|=body[2]==entry->icons[i].width&&body[3]==entry->icons[i].height;
            if(!known)return 0;
        }
        sweep_slot.non_target_id=0;sweep_slot.non_target_icon_score=0;
        sweep_slot.non_target_name_iou=sweep_slot.non_target_name_coverage=0;
        memset(sweep_slot.non_target_name_box,0,sizeof(sweep_slot.non_target_name_box));
    }
    int32_t cell[4]={cx-18,sy+24,36,67};memcpy(sweep_slot.non_target_icon_box,cell,sizeof(cell));
    return binary_cell_certificate(&sweep_slot,cx,sy,k,sweep)&&word_metadata121(slot);
}

static int upper_visible_negative137(const NG2RingResult *result) {
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count!=1||result->selected_row!=0
       ||result->selected_partial!=-1||result->partial_safe_no_positive
       ||result->partial_count<2||result->partial_count>3)return 0;
    const NG2RingRow *row=&result->rows[0];const NG2RingCoverage *w=&result->certificate;
    int left=row->left,sy=row->sy,ax,ay;
    if(left<197||left>537||sy<21||sy>RING_HH-91||!structural_cell(left,448,&ax)||!structural_cell(sy+48,207,&ay)
       ||ax-2< -11||ax+4>11||ay-5< -5||ay+1>4||w->layout_version!=NG2_RING_UPPER_VISIBLE_OFFERS_LAYOUT
       ||w->policy_version!=NG2_RING_UPPER_VISIBLE_OFFERS_POLICY||w->board_mode!=w->policy_version||w->row_index
       ||w->failure_flags||w->accepted_rows!=1||w->observed_items!=3||w->observed_prices!=3
       ||w->non_target_items<2||w->non_target_items>3||w->ignored_containers!=3-w->non_target_items||w->unmatched_items||w->unmatched_prices||w->unmatched_boards||w->scene_state!=NG2_FLOOR
       ||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<14||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->row[0]!=left||w->row[1]!=sy||row->word_slot!=-1)return 0;
    int32_t strip[4]={left-18,sy+24,108,67},sweep[4]={left-54,sy+24,180,67};
    if(!box_valid(strip)||memcmp(strip,w->strip_box,sizeof(strip))
       ||!box_valid(w->merchant_box)||w->merchant_box[2]!=36||w->merchant_box[3]!=36
       ||abs(w->merchant_box[0]-left-18)>3||w->merchant_box[1]<sy-39||w->merchant_box[1]>sy-33
       ||!proof_score(w->merchant_score,.94)||!proof_score(w->merchant_coverage,.95)
       ||w->merchant_score>1.0||w->merchant_coverage>1.0)return 0;
    int near=w->endcaps[0].floor_full==1?0:1;
    for(int side=0;side<2;side++) {
        int cx=left+72*side;
        int32_t board[4]={cx-15,sy-15,30,30},font[4]={cx-12,sy-6,24,11};
        if(!box_valid(board)||memcmp(w->board_boxes[side],board,sizeof(board))||memcmp(w->sign_boxes[side],font,sizeof(font))
           ||w->board_counts[side]<150||w->board_counts[side]>900||w->board_exterior_count[side]
           ||w->sign_iou[side]!=1.0||w->sign_coverage[side]!=1.0
           ||!upper_visible_cap137(&w->endcaps[side],left+(side?108:-36),sy,side==near))return 0;
        for(int j=0;j<4;j++)if(w->board_corner_counts[side][j]||w->board_edge_counts[side][j])return 0;
        const NG2RingSlot *outer=&result->partial[side];
        if(!binary_cell_certificate(outer,left+(side?108:-36),sy,0,sweep)||!word_metadata121(outer))return 0;
    }
    int named=0;
    for(int k=0;k<3;k++) {
        if(!upper_stock_numbers137(&row->slots[k],w,k,left+36*k,sy,sweep))return 0;
        named+=row->slots[k].kind==R94_BANK_NONTARGET;
    }
    if(named!=w->non_target_items)return 0;
    if(result->partial_count==3) {
        const NG2RingSlot *tail=&result->partial[2];
        if(tail->cx!=left+(near?144:-72)||tail->sy!=sy||!partial_tail121(tail,row,1))return 0;
    }
    return 1;
}

static int upper_visible_coverage137(const unsigned char *rgba,const RingObservation *obs,
                       const NG2RingSign signs[12],int count,const NG2RingOptions *options,
                       NG2RingResult *result,const NG2RingResult *original) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||count!=2||original->row_count!=1
       ||original->outcome!=NG2_RING_UNKNOWN||original->partial_count>1)return NG2_RING_OK;
    int near,gold;
    NG2RingResult work=*original;NG2RingCoverage *w=&work.certificate;NG2RingRow *row=&work.rows[0];
    int left=row->left,sy=row->sy;
    if(!upper_visible_scene137(options->scene,left,sy,&near,&gold))return NG2_RING_OK;
    int32_t strip[4]={left-18,sy+24,108,67};
    if(!box_valid(strip)||row->word_slot!=-1)return NG2_RING_OK;
    if(original->partial_count) {
        const NG2RingSlot *t=&original->partial[0];
        if(t->cx!=left+(near?144:-72)||t->sy!=sy||!partial_tail121(t,row,1))return NG2_RING_OK;
    }
    memset(w,0,sizeof(*w));
    for(int side=0;side<2;side++) {
        int cx=left+72*side;const NG2RingSign *f=&signs[signs[0].cx<signs[1].cx?side:1-side];
        int32_t board[4]={cx-15,sy-15,30,30},font[4]={cx-12,sy-6,24,11};
        if(f->count<150||f->count>900||f->cx!=cx||f->sy!=sy||f->x0!=board[0]||f->y0!=board[1]
           ||f->x1!=board[0]+30||f->y1!=board[1]+30||!box_valid(board)||!upper_visible_font137(rgba,cx,sy))return NG2_RING_OK;
        memcpy(w->board_boxes[side],board,sizeof(board));memcpy(w->sign_boxes[side],font,sizeof(font));
        w->board_counts[side]=f->count;w->sign_iou[side]=w->sign_coverage[side]=1.0;
    }
    work.checks=result->checks;work.finished_ns=result->finished_ns;
    int status;
    for(int p=0;p<R94_MERCHANT_COUNT;p++) {
        double score,cov;int32_t pose[4];
        status=bank_icon(rgba,left+36,sy,&r94_merchants[p],options,&work,&score,&cov,pose,1);
        if(status){*result=work;return status;}
        if(score>=.94&&cov>=.95&&score>w->merchant_score) {
            w->merchant_score=score;w->merchant_coverage=cov;memcpy(w->merchant_box,pose,sizeof(pose));
        }
    }
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    if(!w->merchant_score)return NG2_RING_OK;
    /* The original five-bin exhaustive primary and word searches are retained
     * even outside the three priced cells. Pixels in a dark flank or HUD can
     * veto this path, and never provide a floor or stock-visibility witness. */
    status=binary_primary(rgba,options,&work,row);
    if(!status&&work.outcome==NG2_RING_UNKNOWN)status=binary_word_veto(obs,options,&work,row);
    if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    if(original->partial_count)work.partial[work.partial_count++]=original->partial[0];
    w->layout_version=NG2_RING_UPPER_VISIBLE_OFFERS_LAYOUT;
    w->policy_version=w->board_mode=NG2_RING_UPPER_VISIBLE_OFFERS_POLICY;
    w->accepted_rows=1;w->row[0]=left;w->row[1]=sy;memcpy(w->strip_box,strip,sizeof(strip));
    w->scene_state=options->scene->state;w->scene_goods=options->scene->goods;w->actual_gold_cells=gold;
    for(int k=-1;k<=3;k++) {
        int cx=left+36*k;int32_t bright_box[4]={0};
        int bright=upper_visible_body137(rgba,cx,sy,bright_box);
        if(k<0||k>2) {if(bright>=24)return NG2_RING_OK;continue;}
        if(bright<24||!upper_visible_body_box137(bright_box,cx,sy))return NG2_RING_OK;
        NG2RingSlot *slot=&row->slots[k];
        status=upper_stock_identity137(rgba,obs,options,&work,slot);
        if(status){*result=work;return status;}
        result->checks=work.checks;result->finished_ns=work.finished_ns;
        if(slot->kind==R94_BANK_NONTARGET) {
            memcpy(w->item_boxes[k],slot->non_target_icon_box,sizeof(w->item_boxes[k]));
            memcpy(w->name_boxes[k],slot->non_target_name_box,sizeof(w->name_boxes[k]));w->non_target_items++;
        } else if(slot->kind==R94_BANK_IGNORED_CONTAINER) {
            memcpy(w->item_boxes[k],slot->ignored_icon_box,sizeof(w->item_boxes[k]));w->ignored_containers++;
        } else return NG2_RING_OK;
        w->observed_items++;
    }
    /* Count only the three independently visible prices. Closed-body neutral
     * trim inside a positively identified icon cannot extend its price. */
    price_witness(obs,row,w);
    if(w->observed_prices!=3||w->unmatched_prices)return NG2_RING_OK;
    for(int side=0;side<2;side++) {
        int cx=left+(side?108:-36);NG2RingEndcap *cap=&w->endcaps[side];
        if(side==near) {if(!endcap_witness(rgba,obs,cx,sy,cap))return NG2_RING_OK;}
        else {
            int32_t half[4]={cx-12,sy+36,25,12};if(!box_valid(half))return NG2_RING_OK;
            *cap=material_sample(rgba,half[0],half[1],25,12);cap->floor_upper=material_floor(*cap);
        }
        if(!upper_visible_cap137(cap,cx,sy,side==near))return NG2_RING_OK;
    }
    work.coverage=NG2_RING_COVERAGE_COMPLETE;work.selected_row=0;work.selected_partial=-1;
    /* An otherwise valid maximum can straddle an excluded HUD. Its numerical
     * validator then holds the original incomplete result rather than fail. */
    if(!upper_visible_negative137(&work))return NG2_RING_OK;
    status=checkpoint(options,&work);*result=work;return status;
}

/* TEST147 (policy 24): absence of the target from visible evidence only.
 * It runs once every scene-specific proof has left the result UNKNOWN. The
 * physical row is the kernel's row (and its aliases within 2 px across and
 * 6 px down); one full SHOP face with its glyph, at the row's left or right
 * sign place, ties it to the normal 1-1 shop, and every listed sign
 * component lies in one of the row's two sign places or wholly in one offer
 * cell. The scene holds
 * exactly the row's three ITEM cells with their exact halo; the cells under
 * them and beside them are FLOOR, or UNKNOWN only where the image judgement
 * cannot read the cell (its 25x25 box touches a cell overlay box).
 *
 * Pixels an overlay may hide (ng2_overlay_unseen_hit: the drawn fixed
 * overlays and the beat marker band) are never evidence: the item area of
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
static int visible_masked_cell147(int x,int y) {
    int cx=448+36*x,cy=207+36*y;
    return ng2_overlay_hit(cx-12,cy-12,cx+13,cy+13);
}
static int visible_tile147(const NG2Scene *s,int x,int y,int want) {
    int tile=structural_tile(s,x,y);
    return tile==want||(tile==NG2_TILE_UNKNOWN&&x>=-11&&x<=11&&y>=-5&&y<=4&&visible_masked_cell147(x,y));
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
    if(!gold)return 0;
    for(int x=*ax;x<=*ax+2;x++)if(!visible_tile147(s,x,*ay+1,NG2_TILE_FLOOR))return 0;
    return visible_tile147(s,*ax-1,*ay,NG2_TILE_FLOOR)&&visible_tile147(s,*ax+3,*ay,NG2_TILE_FLOOR);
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
static int visible_sweep147(const unsigned char *rgba,const RingObservation *observation,
                            const NG2RingOptions *options,NG2RingResult *result,
                            const NG2RingResult *prior,const int aliases[4],int count,int selected,
                            OfferSweepProof proofs[4]) {
    if(count<1||count>2)return NG2_RING_KERNEL;
    int x0=RING_W,y0=RING_HH,x1=0,y1=0;
    for(int i=0;i<count;i++) {
        if(aliases[i]<0||aliases[i]>=result->row_count)return NG2_RING_KERNEL;
        const NG2RingRow *row=&result->rows[aliases[i]];
        int32_t strip[4]={row->left-54,row->sy+24,180,67};if(!visible_frame147(strip))return NG2_RING_KERNEL;
        if(strip[0]<x0)x0=strip[0];
        if(strip[1]<y0)y0=strip[1];
        if(strip[0]+180>x1)x1=strip[0]+180;
        if(strip[1]+67>y1)y1=strip[1]+67;
    }
    NG2BoundCache121 cache={.x0=x0,.y0=y0,.width=x1-x0,.height=y1-y0};
    size_t sprite_count=sizeof(sprites)/sizeof(sprites[0]);
    if(cache.width<1||cache.width>184||cache.height<1||cache.height>87)return NG2_RING_KERNEL;
    cache.area=(size_t)cache.width*(size_t)cache.height;
    if(cache.area>SIZE_MAX/sprite_count||cache.area*sprite_count>SIZE_MAX/sizeof(double))return NG2_RING_ALLOCATION;
    size_t total=cache.area*sprite_count;
    cache.values=malloc(total*sizeof(*cache.values));cache.valid=calloc(total,1);
    if(!cache.values||!cache.valid){free(cache.values);free(cache.valid);cache.values=NULL;cache.valid=NULL;}
    int status=alias_sweep_cached123(rgba,observation,options,result,prior,aliases,count,selected,proofs,&cache);
    free(cache.values);free(cache.valid);return status;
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
                               NG2RingResult *result,const NG2RingResult *original,OfferSweepProof proofs[4]) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||!options->scene||result->outcome!=NG2_RING_UNKNOWN
       ||result->coverage==NG2_RING_COVERAGE_COMPLETE||original->row_count<1||original->row_count>2)return NG2_RING_OK;
    NG2RingResult work=*original,prior=*result;NG2RingCoverage *w=&work.certificate;
    int selected=-1,anchored=0,ax=0,ay=0,status;
    for(int r=0;r<original->row_count&&selected<0;r++) {
        memset(w,0,sizeof(*w));
        status=visible_anchor147(rgba,signs,sign_count,original->rows[r].left,original->rows[r].sy,options,&work,w,&anchored);
        if(status){result->checks=work.checks;result->finished_ns=work.finished_ns;return status;}
        if(anchored&&!w->unmatched_boards)selected=r;
    }
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    /* The merchant above the middle offer is the other anchor (.94/.95). */
    for(int r=0;r<original->row_count&&selected<0;r++) {
        memset(w,0,sizeof(*w));
        status=visible_anchor147(rgba,signs,sign_count,original->rows[r].left,original->rows[r].sy,options,&work,w,&anchored);
        if(status||w->unmatched_boards){result->checks=work.checks;result->finished_ns=work.finished_ns;if(status)return status;continue;}
        memset(w,0,sizeof(*w));
        for(int p=0;p<R94_MERCHANT_COUNT;p++) {
            double score,coverage;int32_t pose[4];
            status=bank_icon(rgba,original->rows[r].left+36,original->rows[r].sy,&r94_merchants[p],options,&work,&score,&coverage,pose,1);
            if(status){result->checks=work.checks;result->finished_ns=work.finished_ns;return status;}
            if(score>=.94&&coverage>=.95&&score>w->merchant_score) {
                w->merchant_score=score;w->merchant_coverage=coverage;memcpy(w->merchant_box,pose,sizeof(pose));
            }
        }
        const int32_t *m=w->merchant_box;
        if(w->merchant_score&&visible_seen147(m)&&m[2]==36&&m[3]==36&&m[0]>=original->rows[r].left+15
           &&m[0]<=original->rows[r].left+21&&m[1]>=original->rows[r].sy-39&&m[1]<=original->rows[r].sy-33)selected=r;
    }
    result->checks=work.checks;result->finished_ns=work.finished_ns;
    if(selected<0)return NG2_RING_OK;
    const NG2RingRow base=original->rows[selected];
    if(!visible_scene147(options->scene,base.left,base.sy,&ax,&ay))return NG2_RING_OK;
    int aliases[4]={0,1,2,3},n=original->row_count;
    for(int r=0;r<n;r++) {
        const NG2RingRow *row=&original->rows[r];int x,y;
        if(abs(row->left-base.left)>2||abs(row->sy-base.sy)>6||!visible_scene147(options->scene,row->left,row->sy,&x,&y)
           ||x!=ax||y!=ay||!visible_cells_seen147(row->left,row->sy))return NG2_RING_OK;
        if(r>=prior.row_count||prior.rows[r].left!=row->left||prior.rows[r].sy!=row->sy)prior.coverage=NG2_RING_COVERAGE_UNKNOWN;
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
    status=visible_sweep147(rgba,observation,options,&work,&prior,aliases,n,selected,proofs);
    if(status||work.outcome!=NG2_RING_UNKNOWN){*result=work;return status;}
    work.partial_count=0;
    for(int r=0;r<n;r++)for(int h=0;h<2;h++)work.partial[work.partial_count++]=proofs[r].partial[h];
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
        for(int s=0;s<3;s++)if(!visible_cell147(&alias->slots[s],alias->left+36*s,alias->sy,s)
            ||!word_metadata121(&alias->slots[s]))return 0;
        for(int h=0;h<2;h++)if(!visible_cell147(&result->partial[2*r+h],alias->left+(h?108:-36),alias->sy,0)
            ||!word_metadata121(&result->partial[2*r+h]))return 0;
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

int ng2_ring_negative_certificate(const NG2RingResult *result) {
    if(result&&result->certificate.policy_version==NG2_RING_VISIBLE_EVIDENCE_POLICY)return visible_negative147(result);
    if(result&&result->certificate.policy_version==NG2_RING_UPPER_VISIBLE_OFFERS_POLICY)return upper_visible_negative137(result);
    if(result&&result->certificate.policy_version==NG2_RING_TWO_SIGN_POLICY)return two_sign_negative_certificate123(result);
    if(result&&result->certificate.policy_version==NG2_RING_PRICE_INDEPENDENT_POLICY)
        return price_independent_negative_certificate122(result);
    if(result&&(result->certificate.policy_version==NG2_RING_RELATIVE_SIGN_POLICY
        ||result->certificate.policy_version==NG2_RING_GROUPED_SIGN_POLICY))return coverage121_negative_certificate(result);
    if(result&&result->certificate.layout_version==3)return separate_price_negative_certificate(result);
    if(result&&result->certificate.layout_version==2)return closed_color_negative_certificate(result);
    if(result&&result->certificate.policy_version==10)return closed_offer_negative_certificate(result);
    if(result&&(result->certificate.policy_version==9||result->certificate.policy_version==11||result->certificate.policy_version==17
        ||result->certificate.policy_version==18
        ||result->certificate.policy_version==15))return offer_footprint_negative_certificate(result,-1);
    if(result&&result->certificate.policy_version==8)return bottom_entry_negative_certificate(result,-1);
    if(result&&result->certificate.policy_version==7)return single_sign_negative_certificate(result,-1);
    if(result&&(result->certificate.policy_version==3||result->certificate.policy_version==4
        ||result->certificate.policy_version==5||result->certificate.policy_version==6))return structural_negative_certificate(result,-1);
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
       ||result->partial_count<0||result->partial_count>12||result->selected_row<0
       ||result->selected_row>=result->row_count||result->selected_partial!=-1||result->partial_safe_no_positive)return 0;
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row=&result->rows[result->selected_row];
    int binary=w->policy_version==2;
    if(row->left<54||row->left>RING_W-126||row->sy<0||row->sy>RING_HH-91
       ||w->layout_version!=1||(w->policy_version!=1&&!binary)||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->row[0]!=row->left||w->row[1]!=row->sy
       ||w->observed_items!=3||w->observed_prices!=3||w->unmatched_items||w->unmatched_prices||w->unmatched_boards
       ||w->non_target_items<0||w->non_target_items>3||w->ignored_containers<0||w->ignored_containers>3
       ||w->non_target_items+w->ignored_containers!=3
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<1
       ||w->actual_gold_cells>NG2_TILE_COUNT||(w->board_mode!=1&&w->board_mode!=2)
       ||!box_valid(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=(binary||w->ignored_containers?67:65)
       ||!box_valid(w->merchant_box)||!proof_score(w->merchant_score,.94)||!proof_score(w->merchant_coverage,.95))return 0;
    int shop=0;
    for(int side=0;side<2;side++) {
        if(!proof_score(w->sign_iou[side],0.0)||!proof_score(w->sign_coverage[side],0.0))return 0;
        if(w->sign_iou[side]>=.94&&w->sign_coverage[side]>=.95&&box_valid(w->sign_boxes[side]))shop=1;
        const int32_t *board=w->board_boxes[side];const NG2RingEndcap *end=&w->endcaps[side];
        if(!box_valid(board)||w->board_counts[side]<150||w->board_counts[side]>48*40
           ||w->board_counts[side]>board[2]*board[3]||board[2]<18||board[2]>48||board[3]<16||board[3]>40
           ||abs(board[0]+board[2]/2-row->left-72*side)>2||abs(board[1]+board[3]/2-row->sy)>2
           ||!box_valid(end->box)||end->box[0]!=row->left+(side?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!material_floor(*end))return 0;
        if(w->board_mode==2) {
            if(w->board_exterior_count[side])return 0;
            for(int edge=0;edge<4;edge++) {
                int dimension=edge<2?board[2]:board[3],count=w->board_edge_counts[side][edge];
                if(count<0||count>dimension||4*count<3*dimension
                   ||w->board_corner_counts[side][edge]<1||w->board_corner_counts[side][edge]>4)return 0;
            }
        }
    }
    if(!shop||abs(w->board_boxes[1][0]+w->board_boxes[1][2]/2-w->board_boxes[0][0]-w->board_boxes[0][2]/2-72)>2
       ||abs(w->board_boxes[1][1]+w->board_boxes[1][3]/2-w->board_boxes[0][1]-w->board_boxes[0][3]/2)>2)return 0;
    for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)if(!proof_no_candidate(&result->rows[r].slots[s]))return 0;
    for(int s=0;s<result->partial_count;s++)if(!proof_no_candidate(&result->partial[s]))return 0;
    if(binary) {
        if(w->non_target_items!=3||w->ignored_containers||result->partial_count!=2)return 0;
        for(int r=0;r<result->row_count;r++)for(int s=0;s<3;s++)if(!binary_no_candidate(&result->rows[r].slots[s]))return 0;
        for(int s=0;s<3;s++) {
            if(!binary_cell_certificate(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
               ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
               ||!box_valid(w->price_boxes[s])||w->price_boxes[s][0]<row->left+36*s-11
               ||w->price_boxes[s][0]+w->price_boxes[s][2]>row->left+36*s+12
               ||w->price_boxes[s][1]<row->sy+69||w->price_boxes[s][1]+w->price_boxes[s][3]>row->sy+89)return 0;
            for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
        }
        return binary_cell_certificate(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
            &&binary_cell_certificate(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
    }
    int named=0,ignored=0;
    for(int s=0;s<3;s++) {
        const NG2RingSlot *slot=&row->slots[s];const int32_t *pose;
        if(slot->cx!=row->left+36*s||slot->sy!=row->sy||slot->slot!=s||slot->non_target_conflict
           ||!box_valid(w->item_boxes[s])||!box_valid(w->price_boxes[s]))return 0;
        if(slot->kind==R94_BANK_NONTARGET&&slot->outcome==NG2_RING_NON_TARGET&&slot->non_target_id>0
           &&slot->non_target_id<=8&&!slot->ignored_container_id&&proof_score(slot->non_target_icon_score,.94)
           &&proof_score(slot->non_target_name_iou,.94)&&proof_score(slot->non_target_name_coverage,.95)
           &&box_valid(slot->non_target_name_box)&&!memcmp(w->name_boxes[s],slot->non_target_name_box,sizeof(w->name_boxes[s]))) {
            named++;pose=slot->non_target_icon_box;
        } else if(slot->kind==R94_BANK_IGNORED_CONTAINER&&slot->outcome==NG2_RING_IGNORED_CONTAINER&&!slot->non_target_id
            &&(slot->ignored_container_id==9||slot->ignored_container_id==10)&&proof_score(slot->ignored_icon_score,.94)
            &&proof_score(slot->ignored_gold_iou,.94)&&proof_score(slot->ignored_gold_coverage,.95)
            &&proof_score(slot->ignored_dark_iou,.94)&&proof_score(slot->ignored_dark_coverage,.95)) {
            ignored++;pose=slot->ignored_icon_box;
            for(int k=0;k<4;k++)if(w->name_boxes[s][k])return 0;
        } else return 0;
        int bottom=row->sy+(slot->kind==R94_BANK_IGNORED_CONTAINER?90:89);
        const int32_t *price=w->price_boxes[s];
        if(!box_valid(pose)||memcmp(w->item_boxes[s],pose,sizeof(w->item_boxes[s]))||pose[2]>36||pose[3]>36
           ||pose[0]<slot->cx-pose[2]/2-8||pose[0]>slot->cx-pose[2]/2+8||pose[1]<row->sy+24||pose[1]>row->sy+57
           ||pose[0]<w->strip_box[0]||pose[0]+pose[2]>w->strip_box[0]+180||pose[1]+pose[3]>bottom
           ||price[0]<slot->cx-11||price[0]+price[2]>slot->cx+12
           ||price[1]<row->sy+(slot->kind==R94_BANK_IGNORED_CONTAINER?83:69)||price[1]+price[3]>bottom)return 0;
        for(int previous=0;previous<s;previous++) {
            const int32_t *other=w->item_boxes[previous];
            if(pose[0]<other[0]+other[2]&&other[0]<pose[0]+pose[2]&&pose[1]<other[1]+other[3]&&other[1]<pose[1]+pose[3])return 0;
            if(!memcmp(price,w->price_boxes[previous],sizeof(w->price_boxes[s])))return 0;
            if(slot->kind==R94_BANK_NONTARGET&&row->slots[previous].kind==R94_BANK_NONTARGET
               &&!memcmp(w->name_boxes[s],w->name_boxes[previous],sizeof(w->name_boxes[s])))return 0;
        }
    }
    return named==w->non_target_items&&ignored==w->ignored_containers;
}
/* A clipped top shop can have no usable SIGN seed while its ITEM icon is
 * already clear below pause HUD. This finite fallback adds positives only;
 * its shifted kernel probe never supplies a board, price or negative row. */
static int partial_positive124(const unsigned char *rgba,const RingObservation *observation,
                             const NG2RingOptions *options,NG2RingResult *result,int signs) {
    if(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY||!options->scene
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
    if(options->fast) {
        status=candidate_probe(rgba,cx,probe_sy,options,result,&potential,&upper,box);
        if(status)return status;
    }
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
    if((status=checkpoint(options,result)))return status;
    if(result->outcome!=NG2_RING_CANDIDATE)return NG2_RING_OK;
    /* The observed base cell, not the safe probe, owns word association.
     * No shifted price/name promotion can turn this fallback into TARGET. */
    return binary_slot_word(observation,cx,base_sy,options,result,&result->partial[0]);
}
#endif
#if !NG2_HAS_RING_BANK
int ng2_ring_negative_certificate(const NG2RingResult *result){(void)result;return 0;}
#endif
int ng2_ring_assess_rgba(const unsigned char *rgba,size_t bytes,size_t stride,
                         const NG2RingOptions *options,NG2RingResult *result) {
    if (!result) return NG2_RING_INVALID;
    memset(result,0,sizeof(*result));
    result->abi=NG2_RING_ABI;result->size=sizeof(*result);
    result->status=NG2_RING_INVALID;result->selected_row=-1;result->selected_partial=-1;
    if(!rgba||bytes!=RING_RGBA||stride!=RING_W*4||fegetround()!=FE_TONEAREST
       ||(options&&(options->abi!=NG2_RING_ABI||options->size!=sizeof(*options)
            ||options->reserved||options->mode<0||options->mode>NG2_RING_MODE_TARGET_ONLY||options->fast>1
            ||(options->deadline_ns&&!options->now_ns))))return result->status;
    if(options&&options->now_ns)result->started_ns=options->now_ns(options->context);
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
            status=score_slot(rgba,&observation,row->left+36*s,row->sy,s,options,result,&row->slots[s]);
            if(status)goto done;
        }
    }
    NG2RingSign observed_signs[12];int sign_count=0;
    status=partial_slots(rgba,&observation,options,result,observed_signs,&sign_count);
    if(status)goto done;
#if NG2_HAS_RING_BANK
    NG2ShopPriceGeometry separate_price={.lower_slot=-1};
    status=closed_price_row(rgba,&observation,observed_signs,sign_count,options,result,&separate_price);
    if(status)goto done;
#endif
    status=ng2_ring_aggregate(result);
#if NG2_HAS_RING_BANK
    if(!status)status=image_price_promotion(&observation,options,result);
    if(!status&&options&&options->mode==NG2_RING_MODE_TARGET_ONLY)binary_preserve_observed_words(result);
    NG2ContainerMasks containers;
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY))status=container_masks(rgba,options,result,&containers);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&(!options||options->mode!=NG2_RING_MODE_TARGET_ONLY))for(int r=0;r<result->row_count;r++) {
        for(int s=0;s<3;s++) {
            status=bank_slot(rgba,&observation,&containers,options,result,&result->rows[r].slots[s]);
            if(status)goto done;
        }
    }
    NG2RingResult original=*result;OfferSweepProof coverage_proofs[4]={{0}};
    if(!status&&result->outcome==NG2_RING_UNKNOWN)
        status=coverage_witness(rgba,&observation,observed_signs,sign_count,options,result,
            separate_price.lower_slot>=0?&separate_price:NULL,coverage_proofs);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)
        status=coverage121(rgba,&observation,observed_signs,sign_count,options,result,&original,coverage_proofs);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)
        status=price_independent_coverage122(rgba,&observation,observed_signs,sign_count,options,result,&original,coverage_proofs);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)
        status=two_sign_coverage123(rgba,&observation,observed_signs,sign_count,options,result,&original,coverage_proofs);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)
        status=upper_visible_coverage137(rgba,&observation,observed_signs,sign_count,options,result,&original);
    if(!status&&result->outcome==NG2_RING_UNKNOWN&&result->coverage!=NG2_RING_COVERAGE_COMPLETE)
        status=visible_coverage147(rgba,&observation,observed_signs,sign_count,options,result,&original,coverage_proofs);
#endif
    if(!status)status=checkpoint(options,result);
    if(!status&&options&&options->scene&&options->scene->abi_version==NG2_ABI_VERSION
       &&options->scene->struct_size==sizeof(NG2Scene)&&options->scene->state==NG2_FLOOR
       &&options->scene->goods==NG2_GOODS_PARTIAL) {
        result->coverage=NG2_RING_COVERAGE_INCOMPLETE;
        result->partial_safe_no_positive=result->outcome==NG2_RING_UNKNOWN
            &&(result->partial_count>0||result->row_count>0);
    }
#if NG2_HAS_RING_BANK
    if(!status)status=partial_positive124(rgba,&observation,options,result,sign_count);
#endif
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
