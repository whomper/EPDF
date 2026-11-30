/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * zstream.c - deflate.c's zlib stream made a piece at a time (zs_open,
 * zs_write, zs_close) against the whole (zdeflate): for tests/zstream.py,
 * which inflates both with Python's zlib. Writes RAW, WHOLE and PIECES
 * for the data kind given, in pieces of the sizes the seed gives.
 *
 *     zstream KIND SEED DIR
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "deflate.h"

int (*cv_turn)(void);
const char *cv_phase;

static void put(const char *dir, const char *name, const void *d, long n)
{
	char p[512];
	FILE *f;

	snprintf(p, sizeof p, "%s/%s", dir, name);
	f = fopen(p, "wb");
	if (!f || fwrite(d, 1, (size_t)n, f) != (size_t)n)
		exit(2);
	fclose(f);
}

int main(int argc, char **argv)
{
	long n = 640L * 905, i, at = 0;
	unsigned char *d;
	SBUF whole, pieces;
	ZSTREAM *z;
	unsigned seed;

	if (argc != 4)
		return 2;
	seed = (unsigned)atoi(argv[2]);
	srand(seed);
	d = malloc((size_t)n);
	for (i = 0; i < n; i++) {
		long x = i % 640, y = i / 640;

		switch (argv[1][0]) {
		case 'z': d[i] = 0; break;					/* white page */
		case 'r': d[i] = (unsigned char)rand(); break;		/* noise */
		case 'd': d[i] = (unsigned char)(((x ^ y) & 3) * 40 + (y / 64) * 3); break;	/* a dither's pattern */
		default: d[i] = (unsigned char)((x / 7 + y / 11) % 5 == 0 ? rand() % 256 : 15); break;	/* text on white */
		}
	}
	sb_init(&whole);
	sb_init(&pieces);
	if (zdeflate(d, n, &whole))
		return 1;
	if (!(z = zs_open(&pieces)))
		return 1;
	while (at < n) {
		long k = 1 + rand() % (seed & 1 ? 70000 : 5000);

		if (k > n - at)
			k = n - at;
		if (zs_write(z, d + at, k))
			return 1;
		at += k;
	}
	if (zs_close(z))
		return 1;
	put(argv[3], "RAW", d, n);
	put(argv[3], "WHOLE", whole.s, whole.len);
	put(argv[3], "PIECES", pieces.s, pieces.len);
	printf("%ld %ld %ld\n", n, (long)whole.len, (long)pieces.len);
	sb_free(&whole);
	sb_free(&pieces);
	free(d);
	return 0;
}
