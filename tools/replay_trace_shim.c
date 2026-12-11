/* Host-only replay shim for the TEST142 controller trace; never shipped.
 * It compiles the product controller unchanged in this translation unit and
 * adds access to the saved state image for tools/replay_trace.py and its
 * tests. The image is the controller bytes before its trace member. */
#include "NG2Controller.c"

size_t ng2_replay_image_bytes(void){return TRACE_IMAGE_BYTES;}

int ng2_replay_restore(NG2Controller *p,const uint8_t *image,size_t size){
    if(!p||!image||size!=TRACE_IMAGE_BYTES)return 0;
    memcpy(p,image,size);
    return 1;
}

size_t ng2_replay_state(const NG2Controller *p,uint8_t *out,size_t size){
    if(!p||!out||size<TRACE_IMAGE_BYTES)return 0;
    memcpy(out,p,TRACE_IMAGE_BYTES);
    return TRACE_IMAGE_BYTES;
}

/* A controller whose trace allocation failed: the same calls must give the
 * same results with no record. */
int ng2_replay_drop_trace(NG2Controller *p){
    if(!p)return 0;
    free(p->trace);p->trace=NULL;
    return 1;
}

uint32_t ng2_replay_trace_depth(const NG2Controller *p){
    return p&&p->trace?(uint32_t)p->trace->depth:0;
}
