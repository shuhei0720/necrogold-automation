/* Host-only replay shim for the TEST142 controller trace; never shipped.
 * It compiles the product controller unchanged in this translation unit and
 * adds access to the saved state image for tools/replay_trace.py and its
 * tests. The image is the controller bytes before its trace member. */
#include "NG2Controller.c"

size_t ng2_replay_image_bytes(void){return TRACE_IMAGE_BYTES;}

/* The struct sizes this build records in a trace header, in header order:
 * image, Scene, signature offset, signature, status, call record, Scene
 * record, structure input, ABI version, irregular observation. */
void ng2_replay_layout(uint32_t out[10]){
    out[0]=(uint32_t)TRACE_IMAGE_BYTES;out[1]=(uint32_t)sizeof(NG2Scene);
    out[2]=(uint32_t)TRACE_SIGNATURE_OFFSET;out[3]=(uint32_t)TRACE_SIGNATURE_BYTES;
    out[4]=(uint32_t)sizeof(NG2ControllerStatus);out[5]=TRACE_CALL_RECORD;out[6]=(uint32_t)TRACE_SCENE_RECORD;
    out[7]=(uint32_t)TRACE_BLOB_BYTES;out[8]=NG2_ABI_VERSION;out[9]=(uint32_t)sizeof(NG2IrregularObservation);
}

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
    if(p->trace){
        NG2TracePart *part=p->trace->ready_head;
        while(part){NG2TracePart *next=part->next;free(part);part=next;}
        free(p->trace->part);
    }
    free(p->trace);p->trace=NULL;
    return 1;
}

uint32_t ng2_replay_trace_depth(const NG2Controller *p){
    return p&&p->trace?(uint32_t)p->trace->depth:0;
}

/* The decision tests name their own levels and commands. A controller from
 * before trace version 2 (replay --core) has no decisions. */
#ifdef TRACE_DECISIONS
void ng2_replay_set_restarts(NG2Controller *p,int32_t restarts){if(p)p->s.restarts=restarts;}
void ng2_replay_decision(NG2Controller *p,uint64_t id,int32_t kind,int32_t direction,uint64_t source){
    NG2Command command;
    if(!p||!p->trace)return;
    memset(&command,0,sizeof(command));
    command.id=id;command.kind=kind;command.direction=direction;command.source_capture_id=source;
    trace_decision(p,p->trace->calls,&command);
}
#endif
