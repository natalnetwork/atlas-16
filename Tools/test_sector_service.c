#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "../Software/tools/atlas_sector_service.h"

static unsigned checks;
#define CHECK(expr) do { ++checks; if (!(expr)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)

/* Independent fixture implements the documented HPS word aperture.
 * Tracks exact stage/claim/word ownership and delayed index validity. */
typedef struct {
    unsigned phase; /* 0 unarmed, 1 idle, 2 queued, 3 claimed, 4 done, 5 failed */
    uint32_t session, id, lba, shadow_session, shadow_id, host_error;
    bool direction_write, rejected, pending_data;
    unsigned index, delay, words, claims, successes, failures;
    unsigned cancel_after_words, lose_link_after_words;
    bool never_valid;
    uint16_t ram[256];
    bool seen[256];
    unsigned reads, writes;
} fake_bus;

static fake_bus *cancel_after_media, *link_lost_after_media;
static unsigned media_writes, media_reads;
static atlas_image_status fixture_image_read(atlas_disk_image *im, uint32_t lba, uint8_t *sector)
{
    ++media_reads;
    return atlas_image_read(im, lba, sector);
}
static atlas_image_status fixture_image_write(atlas_disk_image *im, uint32_t lba, const uint8_t *sector)
{
    ++media_writes;
    atlas_image_status r = atlas_image_write(im, lba, sector);
    if (cancel_after_media) cancel_after_media->phase = 5;
    if (link_lost_after_media) link_lost_after_media->lose_link_after_words = 256;
    return r;
}
#define atlas_image_read fixture_image_read
#define atlas_image_write fixture_image_write
#include "../Software/tools/atlas_sector_service.c"
#undef atlas_image_read
#undef atlas_image_write

static bool token_ok(const fake_bus *b)
{
    return b->shadow_session == b->session && b->shadow_id == b->id;
}

static int fake_read(void *ctx, unsigned reg, uint32_t *value)
{
    fake_bus *b = ctx;
    ++b->reads;
    if (b->lose_link_after_words && b->words >= b->lose_link_after_words) return -1;
    if (b->cancel_after_words && b->words >= b->cancel_after_words && b->phase == 3)
        b->phase = 5;
    switch (reg) {
    case ATLAS_HPS_STATE:
        *value = b->phase ? ATLAS_HPS_ARMED : 0;
        if (b->phase == 2) *value |= ATLAS_HPS_QUEUED;
        if (b->phase == 2 || b->phase == 3) {
            *value |= ATLAS_HPS_BUSY;
            if (b->direction_write) *value |= ATLAS_HPS_WRITE;
        }
        if (b->phase == 4 || b->phase == 5) *value |= ATLAS_HPS_DONE;
        if (b->phase == 5) *value |= ATLAS_HPS_FAILED;
        if (b->phase == 4 && !b->direction_write) *value |= ATLAS_HPS_BUFFER_VALID;
        break;
    case ATLAS_HPS_REQ_SESSION: *value = b->session; break;
    case ATLAS_HPS_REQ_ID: *value = b->id; break;
    case ATLAS_HPS_REQ_LBA: *value = b->lba; break;
    case ATLAS_HPS_SESSION: *value = b->shadow_session; break;
    case ATLAS_HPS_ID: *value = b->shadow_id; break;
    case ATLAS_HPS_STATUS:
        if (b->delay && !b->never_valid) --b->delay;
        *value = b->rejected ? ATLAS_HPS_REJECTED : 0;
        if (b->phase == 3 && b->direction_write && token_ok(b) &&
            b->pending_data && !b->delay && !b->never_valid) *value |= ATLAS_HPS_READ_VALID;
        break;
    case ATLAS_HPS_DATA:
        CHECK(b->phase == 3 && b->direction_write && token_ok(b) &&
              b->pending_data && !b->delay && !b->never_valid);
        *value = b->ram[b->index]; b->pending_data = false;
        break;
    default: CHECK(0); break;
    }
    return 0;
}

static int fake_write(void *ctx, unsigned reg, uint32_t value)
{
    fake_bus *b = ctx; ++b->writes;
    if (b->lose_link_after_words && b->words >= b->lose_link_after_words) return -1;
    switch (reg) {
    case ATLAS_HPS_SESSION: b->shadow_session = value; b->pending_data = false; break;
    case ATLAS_HPS_ID: b->shadow_id = value; b->pending_data = false; break;
    case ATLAS_HPS_ACTION:
        if (value == ATLAS_HPS_ARM) {
            CHECK(b->phase == 0 && b->shadow_session != 0);
            b->session = b->shadow_session; b->phase = 1;
        } else if (value == ATLAS_HPS_CLEAR_REJECT) b->rejected = false;
        else if (value == ATLAS_HPS_CLAIM) {
            if (b->phase != 2 || !token_ok(b)) b->rejected = true;
            else { b->phase = 3; ++b->claims; }
        } else if (value == ATLAS_HPS_SUCCESS) {
            if (b->phase != 3 || !token_ok(b) || b->words != 256) b->rejected = true;
            else { b->phase = 4; ++b->successes; }
        } else if ((value & 0xffu) == ATLAS_HPS_FAIL) {
            if (b->phase != 3 || !token_ok(b)) b->rejected = true;
            else { b->phase = 5; b->host_error = value >> 8; ++b->failures; }
        } else CHECK(0);
        b->pending_data = false; break;
    case ATLAS_HPS_INDEX:
        CHECK(b->phase == 3 && token_ok(b) && value < 256);
        b->index = value;
        if (b->direction_write) {
            CHECK(!b->seen[value]); b->seen[value] = true; ++b->words;
            b->pending_data = true; b->delay = 3;
        }
        break;
    case ATLAS_HPS_DATA:
        CHECK(b->phase == 3 && token_ok(b) && !b->direction_write && value <= 0xffffu);
        CHECK(!b->seen[b->index]); b->seen[b->index] = true; ++b->words;
        b->ram[b->index] = (uint16_t)value; break;
    default: CHECK(0); break;
    }
    return 0;
}
static void queue(fake_bus *b, uint32_t id, uint32_t lba, bool write)
{
    CHECK(b->phase == 1 || b->phase == 4 || b->phase == 5);
    b->phase = 2; b->id = id; b->lba = lba; b->direction_write = write;
    b->words = 0; b->pending_data = false; b->host_error = 0;
    b->cancel_after_words = b->lose_link_after_words = 0; b->never_valid = false;
    memset(b->seen, 0, sizeof b->seen);
}
static uint16_t word(unsigned i) { return (uint16_t)(0x6ab7u ^ (i << 8) ^ i); }
static void payload(fake_bus *b) { for (unsigned i = 0; i < 256; ++i) b->ram[i] = word(i); }
static atlas_sector_bus bus(fake_bus *b) {
    return (atlas_sector_bus){ .context = b, .read = fake_read, .write = fake_write };
}
static void arm(atlas_sector_service *s, fake_bus *b, atlas_disk_image *im, uint32_t session)
{
    *b = (fake_bus){0};
    *s = (atlas_sector_service){0};
    CHECK(atlas_sector_service_arm(s, bus(b), im, session) == ATLAS_SERVICE_ARMED);
    CHECK(b->phase == 1 && b->session == session);
}

int main(int argc, char **argv)
{
    CHECK(argc == 2);
    char path[1024]; int n = snprintf(path, sizeof path, "%s/scratch.img", argv[1]);
    CHECK(n > 0 && (size_t)n < sizeof path);
    int fd = open(path, O_CREAT | O_EXCL | O_RDWR, 0600);
    CHECK(fd >= 0 && ftruncate(fd, 3 * 512) == 0 && close(fd) == 0);
    atlas_disk_image image = ATLAS_DISK_IMAGE_INIT;
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_OK);
    atlas_sector_service s = {0}; fake_bus b = {0};
    CHECK(atlas_sector_service_arm(&s, bus(&b), &image, 0) == ATLAS_SERVICE_PROTOCOL_ERROR);
    arm(&s, &b, &image, 0xdeadbeefu);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_IDLE);
    queue(&b, 1, 1, true); payload(&b);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_COMPLETE);
    CHECK(b.successes == 1 && b.claims == 1 && b.words == 256 && media_writes == 1);
    uint8_t data[512];
    CHECK(atlas_image_read(&image, 1, data) == ATLAS_IMAGE_OK);
    for (unsigned i = 0; i < 256; ++i) CHECK(data[i*2] == (word(i)&255) && data[i*2+1] == (word(i)>>8));
    queue(&b, 2, 1, false);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_COMPLETE);
    CHECK(media_reads == 1 && b.successes == 2 && b.words == 256);
    for (unsigned i = 0; i < 256; ++i) CHECK(b.ram[i] == word(i));
    queue(&b, 3, 5, false);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_MEDIA_ERROR);
    CHECK(b.host_error == ATLAS_IMAGE_BOUNDS && b.failures == 1 && b.words == 0);
    queue(&b, 4, 0, true); payload(&b); b.cancel_after_words = 100;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_STALE);
    CHECK(media_writes == 1 && b.successes == 2);
    CHECK(atlas_image_read(&image, 0, data) == ATLAS_IMAGE_OK);
    for (unsigned i = 0; i < 512; ++i) CHECK(data[i] == 0);
    arm(&s, &b, &image, 0x11223344u);
    queue(&b, 1, 0, true); payload(&b);
    cancel_after_media = &b;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_WRITE_UNCERTAIN);
    CHECK(media_writes == 2 && b.successes == 0 && s.faulted);
    CHECK(atlas_sector_service_poll(&s) != ATLAS_SERVICE_COMPLETE && media_writes == 2);
    cancel_after_media = NULL;
    arm(&s, &b, &image, 0xaabbccddu);
    queue(&b, 1, 2, true); payload(&b); b.never_valid = true;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_PROTOCOL_ERROR);
    CHECK(b.host_error == ATLAS_HPS_ERR_PROTOCOL && b.failures == 1 && media_writes == 2);
    arm(&s, &b, &image, 0x04123456u);
    queue(&b, 1, 2, false); b.lose_link_after_words = 25;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_LINK_ERROR && s.faulted);
    CHECK(b.successes == 0);
    arm(&s, &b, &image, 0xdeadcafeu);
    queue(&b, 1, 2, true); b.session ^= 1; payload(&b);
    unsigned claims = b.claims;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_STALE);
    CHECK(b.claims == claims && media_writes == 2);
    arm(&s, &b, &image, 0x76543210u);
    queue(&b, 1, 1, false);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_COMPLETE);
    queue(&b, 1, 2, true); payload(&b);
    claims = b.claims;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_STALE);
    CHECK(b.claims == claims && media_writes == 2);
    arm(&s, &b, &image, 0x7f6e5d4cu);
    queue(&b, 1, 2, true); payload(&b);
    link_lost_after_media = &b;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_WRITE_UNCERTAIN);
    CHECK(media_writes == 3 && s.faulted && b.successes == 0);
    CHECK(atlas_sector_service_poll(&s) != ATLAS_SERVICE_COMPLETE && media_writes == 3);
    link_lost_after_media = NULL;
    atlas_image_close(&image);
    CHECK(atlas_image_open(&image, path, false) == ATLAS_IMAGE_OK);
    arm(&s, &b, &image, 0x43543212u);
    queue(&b, 1, 2, true); payload(&b);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_MEDIA_ERROR);
    CHECK(b.host_error == ATLAS_IMAGE_READ_ONLY && b.failures == 1 && media_writes == 4);
    queue(&b, 2, 2, false);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_COMPLETE);
    for (unsigned i = 0; i < 256; ++i) CHECK(b.ram[i] == word(i));
    /* Boot image mode rejects a guest write before reading its stage or
     * calling a media mutation, but a later legitimate read is accepted. */
    b = (fake_bus){0}; s = (atlas_sector_service){0};
    CHECK(atlas_sector_service_arm_readonly(&s, bus(&b), &image, 0x91827364u) == ATLAS_SERVICE_ARMED);
    queue(&b, 1, 2, true); payload(&b); b.never_valid = true;
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_MEDIA_ERROR);
    CHECK(b.host_error == ATLAS_IMAGE_READ_ONLY && b.failures == 1 && b.words == 0 && !b.pending_data && media_writes == 4);
    queue(&b, 2, 2, false);
    CHECK(atlas_sector_service_poll(&s) == ATLAS_SERVICE_COMPLETE);
    for (unsigned i = 0; i < 256; ++i) CHECK(b.ram[i] == word(i));
    atlas_image_close(&image);
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_OK);
    b = (fake_bus){0}; s = (atlas_sector_service){0};
    CHECK(atlas_sector_service_arm_readonly(&s, bus(&b), &image, 0x91827364u) == ATLAS_SERVICE_PROTOCOL_ERROR && b.writes == 0);
    atlas_image_close(&image);
    printf("PASS sector host service %u checks, real scratch image and mock ordered HPS bus\n", checks);
    return 0;
}
