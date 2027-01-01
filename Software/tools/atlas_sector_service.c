/* Synchronous host transaction service, independent of actual /dev/mem.
 * All callbacks must deliver ordered transactions and report link errors;
 * caller owns the session and must drain old work before explicit rearm. */
#include "atlas_sector_service.h"
#include <stddef.h>

enum { DATA_VALID_POLLS = 64 };
typedef struct {
    uint32_t session, id, lba;
    bool write;
} request_tag;

static bool rd(atlas_sector_service *s, unsigned reg, uint32_t *value)
{
    return s->bus.read(s->bus.context, reg, value) == 0;
}
static bool wr(atlas_sector_service *s, unsigned reg, uint32_t value)
{
    return s->bus.write(s->bus.context, reg, value) == 0;
}
static atlas_service_result fail(atlas_sector_service *s, atlas_service_result result)
{
    if (result == ATLAS_SERVICE_PROTOCOL_ERROR ||
        result == ATLAS_SERVICE_LINK_ERROR ||
        result == ATLAS_SERVICE_WRITE_UNCERTAIN) s->faulted = true;
    return result;
}
static bool state_matches(uint32_t state, bool queued, bool write)
{
    return (state & (ATLAS_HPS_ARMED | ATLAS_HPS_BUSY | ATLAS_HPS_QUEUED | ATLAS_HPS_WRITE)) ==
        (ATLAS_HPS_ARMED | ATLAS_HPS_BUSY | (queued ? ATLAS_HPS_QUEUED : 0u) |
            (write ? ATLAS_HPS_WRITE : 0u)) &&
        !(state & (ATLAS_HPS_DONE | ATLAS_HPS_FAILED));
}
static bool read_tag(atlas_sector_service *s, request_tag *t)
{
    return rd(s, ATLAS_HPS_REQ_SESSION, &t->session) &&
        rd(s, ATLAS_HPS_REQ_ID, &t->id) &&
        rd(s, ATLAS_HPS_REQ_LBA, &t->lba);
}
/* Check the live request, not just the host shadow. A reset or CPU ACK
 * may happen between individual transactions; the FPGA also checks
 * the token on each side effect. Never act on a different request. */
static atlas_service_result active(atlas_sector_service *s, const request_tag *tag, bool queued)
{
    uint32_t state, end_state;
    request_tag current;
    if (!rd(s, ATLAS_HPS_STATE, &state)) return ATLAS_SERVICE_LINK_ERROR;
    if (!state_matches(state, queued, tag->write)) return ATLAS_SERVICE_STALE;
    if (!read_tag(s, &current) || !rd(s, ATLAS_HPS_STATE, &end_state))
        return ATLAS_SERVICE_LINK_ERROR;
    if (!state_matches(end_state, queued, tag->write) || current.id != tag->id ||
        current.session != tag->session || current.lba != tag->lba)
        return ATLAS_SERVICE_STALE;
    return ATLAS_SERVICE_COMPLETE; /* active, not a sector completion */
}

atlas_service_result atlas_sector_service_arm(atlas_sector_service *s,
    atlas_sector_bus bus, atlas_disk_image *image, uint32_t session)
{
    if (!s || !bus.read || !bus.write || !image || image->fd < 0 ||
        image->poisoned || session == 0 || s->armed || s->faulted)
        return ATLAS_SERVICE_PROTOCOL_ERROR;
    *s = (atlas_sector_service){ .bus = bus, .image = image, .session = session };
    uint32_t state, status, shadow;
    if (!rd(s, ATLAS_HPS_STATE, &state)) return fail(s, ATLAS_SERVICE_LINK_ERROR);
    /* Never take over an already armed or active session. */
    if (state != 0) return fail(s, ATLAS_SERVICE_PROTOCOL_ERROR);
    if (!wr(s, ATLAS_HPS_SESSION, session) ||
        !rd(s, ATLAS_HPS_SESSION, &shadow) ||
        !wr(s, ATLAS_HPS_ACTION, ATLAS_HPS_CLEAR_REJECT))
        return fail(s, ATLAS_SERVICE_LINK_ERROR);
    if (shadow != session) return fail(s, ATLAS_SERVICE_PROTOCOL_ERROR);
    if (!wr(s, ATLAS_HPS_ACTION, ATLAS_HPS_ARM) ||
        !rd(s, ATLAS_HPS_STATUS, &status) ||
        !rd(s, ATLAS_HPS_STATE, &state)) return fail(s, ATLAS_SERVICE_LINK_ERROR);
    if (!(state & ATLAS_HPS_ARMED) || (status & ATLAS_HPS_REJECTED))
        return fail(s, ATLAS_SERVICE_PROTOCOL_ERROR);
    s->armed = true;
    return ATLAS_SERVICE_ARMED;
}

atlas_service_result atlas_sector_service_arm_readonly(atlas_sector_service *s,
    atlas_sector_bus bus, atlas_disk_image *image, uint32_t session)
{
    if (!image || image->writable) return ATLAS_SERVICE_PROTOCOL_ERROR;
    atlas_service_result result = atlas_sector_service_arm(s, bus, image, session);
    if (result == ATLAS_SERVICE_ARMED) s->readonly_boot = true;
    return result;
}

/* Return COMPLETE if action was accepted. CPU may ACK terminal state
 * or queue its next ID before we reread; same still-armed session and
 * no sticky reject suffice for a fast ACK, never for a reset. */
static atlas_service_result finish(atlas_sector_service *s, const request_tag *tag,
                                   unsigned action, unsigned host_error)
{
    atlas_service_result a = active(s, tag, false);
    if (a != ATLAS_SERVICE_COMPLETE) return a;
    if (!wr(s, ATLAS_HPS_ACTION, action | (host_error << 8)))
        return ATLAS_SERVICE_LINK_ERROR;
    uint32_t status, state, current_session, current_id;
    if (!rd(s, ATLAS_HPS_STATUS, &status) || !rd(s, ATLAS_HPS_STATE, &state) ||
        !rd(s, ATLAS_HPS_REQ_SESSION, &current_session) ||
        !rd(s, ATLAS_HPS_REQ_ID, &current_id)) return ATLAS_SERVICE_LINK_ERROR;
    if (!(state & ATLAS_HPS_ARMED) || current_session != tag->session ||
        (status & ATLAS_HPS_REJECTED)) return ATLAS_SERVICE_STALE;
    if (current_id == tag->id) {
        if (state & ATLAS_HPS_BUSY) return ATLAS_SERVICE_PROTOCOL_ERROR;
        if ((state & ATLAS_HPS_DONE) &&
            ((state & ATLAS_HPS_FAILED) != (action == ATLAS_HPS_FAIL ? ATLAS_HPS_FAILED : 0u)))
            return ATLAS_SERVICE_PROTOCOL_ERROR;
    } else if (current_id <= tag->id) return ATLAS_SERVICE_STALE;
    return ATLAS_SERVICE_COMPLETE;
}

static atlas_service_result status_checked(atlas_sector_service *s, const request_tag *tag,
                                            uint32_t *status)
{
    atlas_service_result a = active(s, tag, false);
    if (a != ATLAS_SERVICE_COMPLETE) return a;
    if (!rd(s, ATLAS_HPS_STATUS, status)) return ATLAS_SERVICE_LINK_ERROR;
    if (*status & ATLAS_HPS_REJECTED) return ATLAS_SERVICE_PROTOCOL_ERROR;
    return ATLAS_SERVICE_COMPLETE;
}

static atlas_service_result transfer_read(atlas_sector_service *s, const request_tag *tag, const uint8_t *sector)
{
    for (unsigned i = 0; i < 256; ++i) {
        atlas_service_result a = active(s, tag, false);
        if (a != ATLAS_SERVICE_COMPLETE) return a;
        uint32_t data = (uint32_t)sector[2*i] | ((uint32_t)sector[2*i+1] << 8);
        if (!wr(s, ATLAS_HPS_INDEX, i) || !wr(s, ATLAS_HPS_DATA, data))
            return ATLAS_SERVICE_LINK_ERROR;
        uint32_t status;
        a = status_checked(s, tag, &status);
        if (a != ATLAS_SERVICE_COMPLETE) return a;
    }
    return ATLAS_SERVICE_COMPLETE;
}

static atlas_service_result transfer_write(atlas_sector_service *s, const request_tag *tag, uint8_t *sector)
{
    for (unsigned i = 0; i < 256; ++i) {
        atlas_service_result a = active(s, tag, false);
        if (a != ATLAS_SERVICE_COMPLETE) return a;
        if (!wr(s, ATLAS_HPS_INDEX, i)) return ATLAS_SERVICE_LINK_ERROR;
        uint32_t status = 0, data;
        for (unsigned poll = 0; poll < DATA_VALID_POLLS; ++poll) {
            a = status_checked(s, tag, &status);
            if (a != ATLAS_SERVICE_COMPLETE) return a;
            if (status & ATLAS_HPS_READ_VALID) break;
        }
        if (!(status & ATLAS_HPS_READ_VALID)) return ATLAS_SERVICE_PROTOCOL_ERROR;
        if (!rd(s, ATLAS_HPS_DATA, &data)) return ATLAS_SERVICE_LINK_ERROR;
        a = active(s, tag, false);
        if (a != ATLAS_SERVICE_COMPLETE) return a;
        if (data > 0xffffu) return ATLAS_SERVICE_PROTOCOL_ERROR;
        sector[2*i] = (uint8_t)data;
        sector[2*i+1] = (uint8_t)(data >> 8);
    }
    return ATLAS_SERVICE_COMPLETE;
}

static atlas_service_result transfer_failure(atlas_sector_service *s, const request_tag *tag,
                                             atlas_service_result a)
{
    if (a == ATLAS_SERVICE_PROTOCOL_ERROR) {
        atlas_service_result terminal = finish(s, tag, ATLAS_HPS_FAIL, ATLAS_HPS_ERR_PROTOCOL);
        if (terminal != ATLAS_SERVICE_COMPLETE) return fail(s, terminal);
    }
    return fail(s, a);
}

atlas_service_result atlas_sector_service_poll(atlas_sector_service *s)
{
    if (!s || !s->armed || s->faulted) return ATLAS_SERVICE_PROTOCOL_ERROR;
    uint32_t state, status;
    if (!rd(s, ATLAS_HPS_STATE, &state)) return fail(s, ATLAS_SERVICE_LINK_ERROR);
    if (!(state & ATLAS_HPS_ARMED)) { s->armed = false; return ATLAS_SERVICE_STALE; }
    if (!(state & ATLAS_HPS_QUEUED)) {
        if (state & ATLAS_HPS_BUSY) return fail(s, ATLAS_SERVICE_PROTOCOL_ERROR);
        return ATLAS_SERVICE_IDLE;
    }
    request_tag tag = { .write = (state & ATLAS_HPS_WRITE) != 0 };
    if (!read_tag(s, &tag)) return fail(s, ATLAS_SERVICE_LINK_ERROR);
    if (tag.session != s->session || tag.id == 0 || tag.id <= s->last_id) {
        s->faulted = true; return ATLAS_SERVICE_STALE;
    }
    atlas_service_result a = active(s, &tag, true);
    if (a != ATLAS_SERVICE_COMPLETE) return fail(s, a);
    /* Write shadows only. Claim is atomic at the FPGA; retrying an ID
     * after uncertain bus delivery is forbidden. */
    if (!wr(s, ATLAS_HPS_SESSION, tag.session) || !wr(s, ATLAS_HPS_ID, tag.id) ||
        !wr(s, ATLAS_HPS_ACTION, ATLAS_HPS_CLEAR_REJECT)) return fail(s, ATLAS_SERVICE_LINK_ERROR);
    a = active(s, &tag, true);
    if (a != ATLAS_SERVICE_COMPLETE) return fail(s, a);
    s->last_id = tag.id;
    if (!wr(s, ATLAS_HPS_ACTION, ATLAS_HPS_CLAIM)) return fail(s, ATLAS_SERVICE_LINK_ERROR);
    a = status_checked(s, &tag, &status);
    if (a != ATLAS_SERVICE_COMPLETE) return fail(s, a);

    /* Each sector is a fixed 512-byte array; no guest path or allocation.
     * Full guest write stage before any host media mutation. */
    uint8_t sector[ATLAS_SECTOR_BYTES];
    s->media_status = ATLAS_IMAGE_OK;
    if (tag.write && s->readonly_boot) {
        /* Claim and terminal status still use the verified current token;
         * no guest payload, media read or media write is required. */
        s->media_status = ATLAS_IMAGE_READ_ONLY;
    } else if (tag.write) {
        a = transfer_write(s, &tag, sector);
        if (a != ATLAS_SERVICE_COMPLETE) return transfer_failure(s, &tag, a);
        a = active(s, &tag, false);
        if (a != ATLAS_SERVICE_COMPLETE) return fail(s, a);
        s->media_status = atlas_image_write(s->image, tag.lba, sector);
    } else {
        s->media_status = atlas_image_read(s->image, tag.lba, sector);
        a = active(s, &tag, false);
        if (a != ATLAS_SERVICE_COMPLETE) return fail(s, a);
        if (s->media_status == ATLAS_IMAGE_OK) {
            a = transfer_read(s, &tag, sector);
            if (a != ATLAS_SERVICE_COMPLETE) return transfer_failure(s, &tag, a);
        }
    }

    bool uncertain = s->media_status == ATLAS_IMAGE_WRITE_UNCERTAIN;
    bool write_may_have_reached_image = tag.write && (s->media_status == ATLAS_IMAGE_OK || uncertain);
    if (s->media_status != ATLAS_IMAGE_OK) {
        a = finish(s, &tag, ATLAS_HPS_FAIL, (unsigned)s->media_status);
        if (uncertain) return fail(s, ATLAS_SERVICE_WRITE_UNCERTAIN);
        if (a != ATLAS_SERVICE_COMPLETE) return fail(s, a);
        return ATLAS_SERVICE_MEDIA_ERROR;
    }
    a = finish(s, &tag, ATLAS_HPS_SUCCESS, 0);
    if (a != ATLAS_SERVICE_COMPLETE && write_may_have_reached_image)
        return fail(s, ATLAS_SERVICE_WRITE_UNCERTAIN);
    return fail(s, a);
}
