/* bass-(inter)face - prototype v1 - sandbox helper (not part of the product)
 *
 * glibc's tmpfile() always creates its file in /tmp and ignores $TMPDIR.
 * Inside the Claude Code sandbox /tmp is read-only, so `ngspice -b deck.cir`
 * aborts with "tmpfile(): Read-only file system" before it simulates anything.
 * This LD_PRELOAD shim makes tmpfile() honour $TMPDIR. It changes nothing in
 * ngspice, the decks, the limits or the check scripts.
 *
 * Build:  gcc -shared -fPIC -O2 -o tmpfile_shim.so tmpfile_shim.c
 * Use:    LD_PRELOAD=$PWD/support/ngspice-sandbox-shim/tmpfile_shim.so ngspice -b deck.cir
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

FILE *tmpfile(void)
{
    const char *dir = getenv("TMPDIR");
    char path[4096];
    int fd;
    FILE *f;

    if (!dir || !*dir)
        dir = "/tmp";
    snprintf(path, sizeof path, "%s/tmpf_XXXXXX", dir);
    fd = mkstemp(path);
    if (fd < 0)
        return NULL;
    unlink(path);
    f = fdopen(fd, "w+");
    if (!f)
        close(fd);
    return f;
}

FILE *tmpfile64(void) { return tmpfile(); }
