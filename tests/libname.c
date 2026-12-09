/* SPDX-License-Identifier: GPL-2.0-or-later
 * Copyright (C) 2026 AERA | Erez Yaary */
/*
 * libname.c - the Library's names and words (src/libname.c), made up here:
 * a Hebrew name comes out in the order it reads on the screen (its letters
 * from the right, numbers and Latin as they read, ".pdf" where it reads), a
 * Latin name as it is, a character the Atari hasn't as '_'; Hebrew typed on
 * the Atari goes to the Gateway in UTF-8, cut only at a whole character.
 *
 *     build/test_libname
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "charset.h"
#include "libname.h"

static int fails;

/* the Atari's bytes for a UTF-8 string, in the order given */
static void atari(const char *utf8, char *out, int n)
{
	long len;
	char *a = cs_to_atari(utf8, (long)strlen(utf8), CS_UTF8, &len);
	snprintf(out, (size_t)n, "%s", a ? a : "");
	free(a);
}

/* a name's screen order against what it must look like: want is written in screen order, left to right */
static void shown(const char *name, const char *want_visual)
{
	char got[128], want[128];
	lib_name_shown(name, got, sizeof got);
	atari(want_visual, want, sizeof want);
	if (strcmp(got, want)) {
		fails++;
		printf("FAIL  shown \"%s\": got", name);
		for (const char *p = got; *p; p++)
			printf(" %02x", (unsigned char)*p);
		printf(", want");
		for (const char *p = want; *p; p++)
			printf(" %02x", (unsigned char)*p);
		printf("\n");
	}
}

static void words(const char *typed_utf8, int n, const char *want)
{
	char a[128], got[128];
	atari(typed_utf8, a, sizeof a);
	lib_typed(a, got, n);
	if (strcmp(got, want)) {
		fails++;
		printf("FAIL  words \"%s\" in %d: got \"%s\", want \"%s\"\n", typed_utf8, n, got, want);
	}
}

int main(void)
{
	/* names (the screen order written left to right) */
	shown("Atari ST Internals.pdf", "Atari ST Internals.pdf");
	shown("\xd7\x9e\xd7\xa8\xd7\xa5.jpg", "jpg.\xd7\xa5\xd7\xa8\xd7\x9e");		/* מרץ.jpg */
	shown("\xd7\x93\xd7\x95\xd7\x97 2026", "2026 \xd7\x97\xd7\x95\xd7\x93");	/* דוח 2026 (a PDF's name is shown without .pdf) */
	shown("Notes \xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d.pdf", "Notes \xd7\x9d\xd7\x95\xd7\x9c\xd7\xa9.pdf");	/* Notes שלום.pdf */
	shown("\xe2\x98\x83!", "_!");	/* (a snowman the Atari hasn't) */
	/* the words typed */
	words("internals", 64, "internals");
	words("\xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d", 64, "\xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d");	/* שלום: UTF-8, logical */
	words("\xd7\xa9\xd7\x9c\xd7\x95\xd7\x9d", 6, "\xd7\xa9\xd7\x9c");	/* (cut at a whole character) */
	words("caf\xc3\xa9", 64, "caf\xc3\xa9");
	printf("libname: %s\n", fails ? "failed" : "all passed");
	return fails ? 1 : 0;
}
