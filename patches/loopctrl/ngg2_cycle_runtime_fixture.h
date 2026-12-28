#ifndef NGG2_CYCLE_RUNTIME_FIXTURE_H
#define NGG2_CYCLE_RUNTIME_FIXTURE_H
#include "ngg2/NG2Core.h"
#include "ngg2/NG2Controller.h"
#include "ngg2/NG2Ring.h"
/* Procedural worker proof for host control/callback tests only. This is never
 * compiled into the runner and does not assert image or device accuracy. */
void ng2_fixture_cycle_result(const NG2Scene *, uint64_t started_ns,
    uint64_t finished_ns, int outcome, NG2RingResult *);
/* Same procedural RGBA source for Swift callbacks and the C preflight.
 * variant0 is the original world; variant1 changes six observed peripheral
 * floor patches to textured STONE, without editing Scene/fingerprint output.
 * goods0=CLEAR, goods1=VISIBLE, goods2=PARTIAL; no device pixels are embedded. */
int ng2_fixture_cycle_search_rgba(uint8_t *out, size_t length, int32_t world_x,
    int32_t variant, int32_t goods);
int ng2_fixture_cracked_wall(uint8_t *, size_t, int column, int row);
void ng2_fixture_partial_unknown110(const NG2Scene *, uint64_t, uint64_t, NG2RingResult *);
int ng2_fixture_irregular110(uint8_t *, size_t, int, int, int);
int ng2_fixture_drawn_shop_rgba(uint8_t *, size_t, int, int, double);
typedef void (*NG2FixtureBegin)(void *, uint64_t, uint64_t, int32_t);
void ng2_fixture_begin_install(NG2FixtureBegin, void *);
uint64_t ng2_fixture_not_before(uint64_t);
void ng2_fixture_stop_detail(int32_t, const NG2ControllerStopDetail *);
#endif
