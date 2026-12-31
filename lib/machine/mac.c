/* `statx` for macOS, which has only `lstat`: the fields that disk.blood reads, in the places where Linux has them. */
#ifdef __APPLE__
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>

struct when { int64_t sec; uint32_t nsec; int32_t pad; };
struct seen {
    uint32_t mask, blksize; uint64_t attributes; uint32_t nlink, uid, gid; uint16_t mode, pad0; uint64_t ino, size, blocks, attributes_mask;
    struct when atime, btime, ctime, mtime;
    uint32_t rdev_major, rdev_minor, dev_major, dev_minor; uint64_t spare[14];
};
_Static_assert(sizeof(struct seen) == 256, "as Linux has it");

/* 0x100: a link itself. */
int statx(int dir, const char *path, int flags, unsigned mask, struct seen *out) {
    struct stat s;
    (void)dir; (void)mask;
    if ((flags & 0x100 ? lstat(path, &s) : stat(path, &s)) != 0) return -1;
    memset(out, 0, sizeof *out);
    out->mask = 0xfff;
    out->blksize = (uint32_t)s.st_blksize;
    out->nlink = s.st_nlink;
    out->uid = s.st_uid;
    out->gid = s.st_gid;
    out->mode = s.st_mode;
    out->ino = s.st_ino;
    out->size = (uint64_t)s.st_size;
    out->blocks = (uint64_t)s.st_blocks;
    out->atime = (struct when){s.st_atimespec.tv_sec, (uint32_t)s.st_atimespec.tv_nsec, 0};
    out->btime = (struct when){s.st_birthtimespec.tv_sec, (uint32_t)s.st_birthtimespec.tv_nsec, 0};
    out->ctime = (struct when){s.st_ctimespec.tv_sec, (uint32_t)s.st_ctimespec.tv_nsec, 0};
    out->mtime = (struct when){s.st_mtimespec.tv_sec, (uint32_t)s.st_mtimespec.tv_nsec, 0};
    out->dev_major = (uint32_t)major(s.st_dev);
    out->dev_minor = (uint32_t)minor(s.st_dev);
    return 0;
}
#endif
