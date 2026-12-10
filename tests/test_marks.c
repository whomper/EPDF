/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * test_marks.c - src/view/marks.c: the extractor's highlight marks to the
 * store's text and its runs.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "marks.h"

static int fails;

static void check(const char *name, int ok)
{
	printf("%s %s\n", ok ? "ok  " : "FAIL", name);
	if (!ok)
		fails++;
}

static char *conv(const char *u, long *len, MKSPAN *sp, int max, int *n)
{
	return mk_to_atari(u, (long)strlen(u), len, sp, max, n);
}

int main(void)
{
	MKSPAN sp[4];
	long len;
	int n;
	char *a, buf[64];

	a = conv("Alpha \x01" "0FFBeta Gamma\x02 Delta", &len, sp, 4, &n);
	check("a run: the text without its marks", a && len == 22 && !memcmp(a, "Alpha Beta Gamma Delta", 22));
	check("a run: its place and colour", n == 1 && sp[0].off == 6 && sp[0].len == 10 && sp[0].rgb == 0x0FF);
	free(a);

	/* a Hebrew word (two bytes a letter in UTF-8, one in the store) */
	a = conv("ab \x01" "FF0\xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d\x02 cd", &len, sp, 4, &n);
	check("Hebrew: offsets in the store's bytes", a && len == 10 && n == 1 && sp[0].off == 3 && sp[0].len == 4);
	free(a);

	a = conv("\x01" "F00one\x02 two \x01" "00Fthree\x02", &len, sp, 4, &n);
	check("two runs, two colours", a && n == 2 && sp[0].off == 0 && sp[0].len == 3 && sp[0].rgb == 0xF00 &&
	      sp[1].off == 8 && sp[1].len == 5 && sp[1].rgb == 0x00F);
	free(a);

	a = conv("\x01" "F00a\x02 \x01" "F00b\x02 \x01" "F00c\x02", &len, sp, 1, &n);
	check("no more runs than room", a && len == 5 && n == 1);
	free(a);

	a = conv("plain text", &len, sp, 4, &n);
	check("no marks: as cs_to_atari", a && len == 10 && n == 0 && !memcmp(a, "plain text", 10));
	free(a);

	strcpy(buf, "x \x01" "123y\x02 z");
	len = mk_strip(buf, (long)strlen(buf));
	check("mk_strip", len == 5 && !memcmp(buf, "x y z", 5));

	printf(fails ? "marks: %d failed\n" : "marks: all passed\n", fails);
	return fails != 0;
}
