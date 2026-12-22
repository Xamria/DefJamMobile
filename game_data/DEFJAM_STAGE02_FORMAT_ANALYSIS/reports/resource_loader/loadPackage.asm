
/data/data/com.termux/files/home/storage/shared/Download/Def.Jam.Fight.for.NY_PS2/NORG_000.00:	file format elf32-mips

Disassembly of section .text:

0011a42c <loadPackage>:
  11a42c: e0 ff bd 27  	addiu	$sp, $sp, -0x20 <key_value+0xffffffffff605c98>
  11a430: 10 00 be ff  	sd	$fp, 0x10($sp)
  11a434: 18 00 bf ff  	sd	$ra, 0x18($sp)
  11a438: 2d f0 a0 03  	move	$fp, $sp
  11a43c: 40 00 04 24  	addiu	$4, $zero, 0x40 <o_right+0x28>
  11a440: 80 03 05 0c  	jal	0x140e00 <memalign>
  11a444: 20 00 05 3c  	lui	$5, 0x20 <o_right+0x8>
  11a448: 64 86 82 af  	sw	$2, -0x799c($gp)
  11a44c: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11a450: e8 16 84 24  	addiu	$4, $4, 0x16e8 <o_right+0x16d0>
  11a454: 64 86 85 8f  	lw	$5, -0x799c($gp)
  11a458: 6a 09 04 0c  	jal	0x1025a8 <sceeFontLoadFile>
  11a45c: 20 00 06 3c  	lui	$6, 0x20 <o_right+0x8>
  11a460: 88 68 04 0c  	jal	0x11a220 <packageGetNextParamStr>
  11a464: 00 00 00 00  	nop <o_c>
  11a468: ce 68 04 0c  	jal	0x11a338 <packageGetNextParamInt>
  11a46c: 00 00 c2 af  	sw	$2, 0x0($fp)
  11a470: 08 00 c2 af  	sw	$2, 0x8($fp)
  11a474: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11a478: 00 17 84 24  	addiu	$4, $4, 0x1700 <o_right+0x16e8>
  11a47c: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a480: 08 00 c5 8f  	lw	$5, 0x8($fp)
  11a484: 00 00 c0 af  	sw	$zero, 0x0($fp)
  11a488: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11a48c: 08 00 c3 8f  	lw	$3, 0x8($fp)
  11a490: 2a 10 43 00  	slt	$2, $2, $3
  11a494: 03 00 40 14  	bnez	$2, 0x11a4a4 <loadPackage+0x78>
  11a498: 00 00 00 00  	nop <o_c>
  11a49c: 39 00 00 10  	b	0x11a584 <loadPackage+0x158>
  11a4a0: 00 00 00 00  	nop <o_c>
  11a4a4: 88 68 04 0c  	jal	0x11a220 <packageGetNextParamStr>
  11a4a8: 00 00 00 00  	nop <o_c>
  11a4ac: 2d 28 40 00  	move	$5, $2
  11a4b0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a4b4: 2d 10 60 00  	move	$2, $3
  11a4b8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a4bc: 21 10 43 00  	addu	$2, $2, $3
  11a4c0: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a4c4: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a4c8: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a4cc: 21 10 62 00  	addu	$2, $3, $2
  11a4d0: f2 09 05 0c  	jal	0x1427c8 <strcpy>
  11a4d4: 2d 20 40 00  	move	$4, $2
  11a4d8: ce 68 04 0c  	jal	0x11a338 <packageGetNextParamInt>
  11a4dc: 00 00 00 00  	nop <o_c>
  11a4e0: 2d 20 40 00  	move	$4, $2
  11a4e4: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a4e8: 2d 10 60 00  	move	$2, $3
  11a4ec: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a4f0: 21 10 43 00  	addu	$2, $2, $3
  11a4f4: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a4f8: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a4fc: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a500: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a504: 21 10 43 00  	addu	$2, $2, $3
  11a508: 00 00 44 ac  	sw	$4, 0x0($2)
  11a50c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a510: 2d 10 60 00  	move	$2, $3
  11a514: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a518: 21 10 43 00  	addu	$2, $2, $3
  11a51c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a520: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a524: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a528: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a52c: 21 10 43 00  	addu	$2, $2, $3
  11a530: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11a534: 10 17 84 24  	addiu	$4, $4, 0x1710 <o_right+0x16f8>
  11a538: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a53c: 00 00 45 8c  	lw	$5, 0x0($2)
  11a540: ce 68 04 0c  	jal	0x11a338 <packageGetNextParamInt>
  11a544: 00 00 00 00  	nop <o_c>
  11a548: 2d 20 40 00  	move	$4, $2
  11a54c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a550: 2d 10 60 00  	move	$2, $3
  11a554: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a558: 21 10 43 00  	addu	$2, $2, $3
  11a55c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a560: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a564: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a568: 3c 0a 42 24  	addiu	$2, $2, 0xa3c <o_right+0xa24>
  11a56c: 21 10 43 00  	addu	$2, $2, $3
  11a570: 00 00 44 ac  	sw	$4, 0x0($2)
  11a574: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11a578: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11a57c: c2 ff 00 10  	b	0x11a488 <loadPackage+0x5c>
  11a580: 00 00 c2 af  	sw	$2, 0x0($fp)
  11a584: 00 00 00 00  	nop <o_c>
  11a588: 64 86 82 8f  	lw	$2, -0x799c($gp)
  11a58c: 3f 00 42 30  	andi	$2, $2, 0x3f <o_right+0x27>
  11a590: 03 00 40 14  	bnez	$2, 0x11a5a0 <loadPackage+0x174>
  11a594: 00 00 00 00  	nop <o_c>
  11a598: 06 00 00 10  	b	0x11a5b4 <loadPackage+0x188>
  11a59c: 00 00 00 00  	nop <o_c>
  11a5a0: 64 86 82 8f  	lw	$2, -0x799c($gp)
  11a5a4: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11a5a8: 64 86 82 af  	sw	$2, -0x799c($gp)
  11a5ac: f6 ff 00 10  	b	0x11a588 <loadPackage+0x15c>
  11a5b0: 00 00 00 00  	nop <o_c>
  11a5b4: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11a5b8: 20 17 84 24  	addiu	$4, $4, 0x1720 <o_right+0x1708>
  11a5bc: 64 86 85 8f  	lw	$5, -0x799c($gp)
  11a5c0: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a5c4: 00 00 00 00  	nop <o_c>
  11a5c8: 64 86 82 8f  	lw	$2, -0x799c($gp)
  11a5cc: 04 00 c2 af  	sw	$2, 0x4($fp)
  11a5d0: 00 00 c0 af  	sw	$zero, 0x0($fp)
  11a5d4: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11a5d8: 08 00 c3 8f  	lw	$3, 0x8($fp)
  11a5dc: 2a 10 43 00  	slt	$2, $2, $3
  11a5e0: 03 00 40 14  	bnez	$2, 0x11a5f0 <loadPackage+0x1c4>
  11a5e4: 00 00 00 00  	nop <o_c>
  11a5e8: db 02 00 10  	b	0x11b158 <loadPackage+0xd2c>
  11a5ec: 00 00 00 00  	nop <o_c>
  11a5f0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a5f4: 2d 10 60 00  	move	$2, $3
  11a5f8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a5fc: 21 10 43 00  	addu	$2, $2, $3
  11a600: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a604: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a608: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a60c: 21 10 62 00  	addu	$2, $3, $2
  11a610: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11a614: 30 17 84 24  	addiu	$4, $4, 0x1730 <o_right+0x1718>
  11a618: 00 00 c5 8f  	lw	$5, 0x0($fp)
  11a61c: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a620: 2d 30 40 00  	move	$6, $2
  11a624: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a628: 2d 10 60 00  	move	$2, $3
  11a62c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a630: 21 10 43 00  	addu	$2, $2, $3
  11a634: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a638: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a63c: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a640: 21 10 62 00  	addu	$2, $3, $2
  11a644: 2d 20 40 00  	move	$4, $2
  11a648: 20 87 85 27  	addiu	$5, $gp, -0x78e0 <key_value+0xffffffffff5fe3d8>
  11a64c: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a650: 00 00 00 00  	nop <o_c>
  11a654: 12 00 40 14  	bnez	$2, 0x11a6a0 <loadPackage+0x274>
  11a658: 00 00 00 00  	nop <o_c>
  11a65c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a660: 2d 10 60 00  	move	$2, $3
  11a664: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a668: 21 10 43 00  	addu	$2, $2, $3
  11a66c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a670: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a674: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a678: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a67c: 21 10 43 00  	addu	$2, $2, $3
  11a680: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a684: 00 00 42 8c  	lw	$2, 0x0($2)
  11a688: 21 10 62 00  	addu	$2, $3, $2
  11a68c: c8 87 82 af  	sw	$2, -0x7838($gp)
  11a690: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a694: 20 87 85 27  	addiu	$5, $gp, -0x78e0 <key_value+0xffffffffff5fe3d8>
  11a698: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a69c: 00 00 00 00  	nop <o_c>
  11a6a0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a6a4: 2d 10 60 00  	move	$2, $3
  11a6a8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a6ac: 21 10 43 00  	addu	$2, $2, $3
  11a6b0: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a6b4: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a6b8: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a6bc: 21 10 62 00  	addu	$2, $3, $2
  11a6c0: 2d 20 40 00  	move	$4, $2
  11a6c4: 30 87 85 27  	addiu	$5, $gp, -0x78d0 <key_value+0xffffffffff5fe3e8>
  11a6c8: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a6cc: 00 00 00 00  	nop <o_c>
  11a6d0: 12 00 40 14  	bnez	$2, 0x11a71c <loadPackage+0x2f0>
  11a6d4: 00 00 00 00  	nop <o_c>
  11a6d8: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a6dc: 2d 10 60 00  	move	$2, $3
  11a6e0: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a6e4: 21 10 43 00  	addu	$2, $2, $3
  11a6e8: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a6ec: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a6f0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a6f4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a6f8: 21 10 43 00  	addu	$2, $2, $3
  11a6fc: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a700: 00 00 42 8c  	lw	$2, 0x0($2)
  11a704: 21 10 62 00  	addu	$2, $3, $2
  11a708: cc 87 82 af  	sw	$2, -0x7834($gp)
  11a70c: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a710: 30 87 85 27  	addiu	$5, $gp, -0x78d0 <key_value+0xffffffffff5fe3e8>
  11a714: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a718: 00 00 00 00  	nop <o_c>
  11a71c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a720: 2d 10 60 00  	move	$2, $3
  11a724: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a728: 21 10 43 00  	addu	$2, $2, $3
  11a72c: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a730: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a734: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a738: 21 10 62 00  	addu	$2, $3, $2
  11a73c: 2d 20 40 00  	move	$4, $2
  11a740: 38 87 85 27  	addiu	$5, $gp, -0x78c8 <key_value+0xffffffffff5fe3f0>
  11a744: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a748: 00 00 00 00  	nop <o_c>
  11a74c: 12 00 40 14  	bnez	$2, 0x11a798 <loadPackage+0x36c>
  11a750: 00 00 00 00  	nop <o_c>
  11a754: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a758: 2d 10 60 00  	move	$2, $3
  11a75c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a760: 21 10 43 00  	addu	$2, $2, $3
  11a764: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a768: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a76c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a770: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a774: 21 10 43 00  	addu	$2, $2, $3
  11a778: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a77c: 00 00 42 8c  	lw	$2, 0x0($2)
  11a780: 21 10 62 00  	addu	$2, $3, $2
  11a784: d0 87 82 af  	sw	$2, -0x7830($gp)
  11a788: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a78c: 38 87 85 27  	addiu	$5, $gp, -0x78c8 <key_value+0xffffffffff5fe3f0>
  11a790: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a794: 00 00 00 00  	nop <o_c>
  11a798: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a79c: 2d 10 60 00  	move	$2, $3
  11a7a0: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a7a4: 21 10 43 00  	addu	$2, $2, $3
  11a7a8: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a7ac: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a7b0: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a7b4: 21 10 62 00  	addu	$2, $3, $2
  11a7b8: 2d 20 40 00  	move	$4, $2
  11a7bc: 40 87 85 27  	addiu	$5, $gp, -0x78c0 <key_value+0xffffffffff5fe3f8>
  11a7c0: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a7c4: 00 00 00 00  	nop <o_c>
  11a7c8: 12 00 40 14  	bnez	$2, 0x11a814 <loadPackage+0x3e8>
  11a7cc: 00 00 00 00  	nop <o_c>
  11a7d0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a7d4: 2d 10 60 00  	move	$2, $3
  11a7d8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a7dc: 21 10 43 00  	addu	$2, $2, $3
  11a7e0: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a7e4: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a7e8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a7ec: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a7f0: 21 10 43 00  	addu	$2, $2, $3
  11a7f4: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a7f8: 00 00 42 8c  	lw	$2, 0x0($2)
  11a7fc: 21 10 62 00  	addu	$2, $3, $2
  11a800: d4 87 82 af  	sw	$2, -0x782c($gp)
  11a804: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a808: 40 87 85 27  	addiu	$5, $gp, -0x78c0 <key_value+0xffffffffff5fe3f8>
  11a80c: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a810: 00 00 00 00  	nop <o_c>
  11a814: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a818: 2d 10 60 00  	move	$2, $3
  11a81c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a820: 21 10 43 00  	addu	$2, $2, $3
  11a824: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a828: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a82c: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a830: 21 10 62 00  	addu	$2, $3, $2
  11a834: 2d 20 40 00  	move	$4, $2
  11a838: 48 87 85 27  	addiu	$5, $gp, -0x78b8 <key_value+0xffffffffff5fe400>
  11a83c: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a840: 00 00 00 00  	nop <o_c>
  11a844: 12 00 40 14  	bnez	$2, 0x11a890 <loadPackage+0x464>
  11a848: 00 00 00 00  	nop <o_c>
  11a84c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a850: 2d 10 60 00  	move	$2, $3
  11a854: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a858: 21 10 43 00  	addu	$2, $2, $3
  11a85c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a860: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a864: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a868: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a86c: 21 10 43 00  	addu	$2, $2, $3
  11a870: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a874: 00 00 42 8c  	lw	$2, 0x0($2)
  11a878: 21 10 62 00  	addu	$2, $3, $2
  11a87c: d8 87 82 af  	sw	$2, -0x7828($gp)
  11a880: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a884: 48 87 85 27  	addiu	$5, $gp, -0x78b8 <key_value+0xffffffffff5fe400>
  11a888: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a88c: 00 00 00 00  	nop <o_c>
  11a890: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a894: 2d 10 60 00  	move	$2, $3
  11a898: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a89c: 21 10 43 00  	addu	$2, $2, $3
  11a8a0: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a8a4: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a8a8: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a8ac: 21 10 62 00  	addu	$2, $3, $2
  11a8b0: 2d 20 40 00  	move	$4, $2
  11a8b4: 50 87 85 27  	addiu	$5, $gp, -0x78b0 <key_value+0xffffffffff5fe408>
  11a8b8: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a8bc: 00 00 00 00  	nop <o_c>
  11a8c0: 12 00 40 14  	bnez	$2, 0x11a90c <loadPackage+0x4e0>
  11a8c4: 00 00 00 00  	nop <o_c>
  11a8c8: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a8cc: 2d 10 60 00  	move	$2, $3
  11a8d0: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a8d4: 21 10 43 00  	addu	$2, $2, $3
  11a8d8: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a8dc: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a8e0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a8e4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a8e8: 21 10 43 00  	addu	$2, $2, $3
  11a8ec: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a8f0: 00 00 42 8c  	lw	$2, 0x0($2)
  11a8f4: 21 10 62 00  	addu	$2, $3, $2
  11a8f8: e0 87 82 af  	sw	$2, -0x7820($gp)
  11a8fc: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a900: 50 87 85 27  	addiu	$5, $gp, -0x78b0 <key_value+0xffffffffff5fe408>
  11a904: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a908: 00 00 00 00  	nop <o_c>
  11a90c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a910: 2d 10 60 00  	move	$2, $3
  11a914: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a918: 21 10 43 00  	addu	$2, $2, $3
  11a91c: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a920: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a924: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a928: 21 10 62 00  	addu	$2, $3, $2
  11a92c: 2d 20 40 00  	move	$4, $2
  11a930: 58 87 85 27  	addiu	$5, $gp, -0x78a8 <key_value+0xffffffffff5fe410>
  11a934: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a938: 00 00 00 00  	nop <o_c>
  11a93c: 12 00 40 14  	bnez	$2, 0x11a988 <loadPackage+0x55c>
  11a940: 00 00 00 00  	nop <o_c>
  11a944: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a948: 2d 10 60 00  	move	$2, $3
  11a94c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a950: 21 10 43 00  	addu	$2, $2, $3
  11a954: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a958: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a95c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a960: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a964: 21 10 43 00  	addu	$2, $2, $3
  11a968: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a96c: 00 00 42 8c  	lw	$2, 0x0($2)
  11a970: 21 10 62 00  	addu	$2, $3, $2
  11a974: e4 87 82 af  	sw	$2, -0x781c($gp)
  11a978: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a97c: 58 87 85 27  	addiu	$5, $gp, -0x78a8 <key_value+0xffffffffff5fe410>
  11a980: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11a984: 00 00 00 00  	nop <o_c>
  11a988: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a98c: 2d 10 60 00  	move	$2, $3
  11a990: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a994: 21 10 43 00  	addu	$2, $2, $3
  11a998: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11a99c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a9a0: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a9a4: 21 10 62 00  	addu	$2, $3, $2
  11a9a8: 2d 20 40 00  	move	$4, $2
  11a9ac: 60 87 85 27  	addiu	$5, $gp, -0x78a0 <key_value+0xffffffffff5fe418>
  11a9b0: a1 09 05 0c  	jal	0x142684 <strcmp>
  11a9b4: 00 00 00 00  	nop <o_c>
  11a9b8: 12 00 40 14  	bnez	$2, 0x11aa04 <loadPackage+0x5d8>
  11a9bc: 00 00 00 00  	nop <o_c>
  11a9c0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11a9c4: 2d 10 60 00  	move	$2, $3
  11a9c8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11a9cc: 21 10 43 00  	addu	$2, $2, $3
  11a9d0: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11a9d4: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11a9d8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11a9dc: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11a9e0: 21 10 43 00  	addu	$2, $2, $3
  11a9e4: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11a9e8: 00 00 42 8c  	lw	$2, 0x0($2)
  11a9ec: 21 10 62 00  	addu	$2, $3, $2
  11a9f0: e8 87 82 af  	sw	$2, -0x7818($gp)
  11a9f4: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11a9f8: 60 87 85 27  	addiu	$5, $gp, -0x78a0 <key_value+0xffffffffff5fe418>
  11a9fc: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11aa00: 00 00 00 00  	nop <o_c>
  11aa04: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11aa08: 2d 10 60 00  	move	$2, $3
  11aa0c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11aa10: 21 10 43 00  	addu	$2, $2, $3
  11aa14: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11aa18: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11aa1c: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aa20: 21 10 62 00  	addu	$2, $3, $2
  11aa24: 2d 20 40 00  	move	$4, $2
  11aa28: 68 87 85 27  	addiu	$5, $gp, -0x7898 <key_value+0xffffffffff5fe420>
  11aa2c: a1 09 05 0c  	jal	0x142684 <strcmp>
  11aa30: 00 00 00 00  	nop <o_c>
  11aa34: 12 00 40 14  	bnez	$2, 0x11aa80 <loadPackage+0x654>
  11aa38: 00 00 00 00  	nop <o_c>
  11aa3c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11aa40: 2d 10 60 00  	move	$2, $3
  11aa44: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11aa48: 21 10 43 00  	addu	$2, $2, $3
  11aa4c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11aa50: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11aa54: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11aa58: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aa5c: 21 10 43 00  	addu	$2, $2, $3
  11aa60: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11aa64: 00 00 42 8c  	lw	$2, 0x0($2)
  11aa68: 21 10 62 00  	addu	$2, $3, $2
  11aa6c: ec 87 82 af  	sw	$2, -0x7814($gp)
  11aa70: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11aa74: 68 87 85 27  	addiu	$5, $gp, -0x7898 <key_value+0xffffffffff5fe420>
  11aa78: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11aa7c: 00 00 00 00  	nop <o_c>
  11aa80: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11aa84: 2d 10 60 00  	move	$2, $3
  11aa88: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11aa8c: 21 10 43 00  	addu	$2, $2, $3
  11aa90: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11aa94: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11aa98: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aa9c: 21 10 62 00  	addu	$2, $3, $2
  11aaa0: 2d 20 40 00  	move	$4, $2
  11aaa4: 70 87 85 27  	addiu	$5, $gp, -0x7890 <key_value+0xffffffffff5fe428>
  11aaa8: a1 09 05 0c  	jal	0x142684 <strcmp>
  11aaac: 00 00 00 00  	nop <o_c>
  11aab0: 12 00 40 14  	bnez	$2, 0x11aafc <loadPackage+0x6d0>
  11aab4: 00 00 00 00  	nop <o_c>
  11aab8: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11aabc: 2d 10 60 00  	move	$2, $3
  11aac0: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11aac4: 21 10 43 00  	addu	$2, $2, $3
  11aac8: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11aacc: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11aad0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11aad4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aad8: 21 10 43 00  	addu	$2, $2, $3
  11aadc: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11aae0: 00 00 42 8c  	lw	$2, 0x0($2)
  11aae4: 21 10 62 00  	addu	$2, $3, $2
  11aae8: f0 87 82 af  	sw	$2, -0x7810($gp)
  11aaec: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11aaf0: 70 87 85 27  	addiu	$5, $gp, -0x7890 <key_value+0xffffffffff5fe428>
  11aaf4: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11aaf8: 00 00 00 00  	nop <o_c>
  11aafc: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ab00: 2d 10 60 00  	move	$2, $3
  11ab04: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ab08: 21 10 43 00  	addu	$2, $2, $3
  11ab0c: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ab10: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ab14: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ab18: 21 10 62 00  	addu	$2, $3, $2
  11ab1c: 2d 20 40 00  	move	$4, $2
  11ab20: 78 87 85 27  	addiu	$5, $gp, -0x7888 <key_value+0xffffffffff5fe430>
  11ab24: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ab28: 00 00 00 00  	nop <o_c>
  11ab2c: 12 00 40 14  	bnez	$2, 0x11ab78 <loadPackage+0x74c>
  11ab30: 00 00 00 00  	nop <o_c>
  11ab34: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ab38: 2d 10 60 00  	move	$2, $3
  11ab3c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ab40: 21 10 43 00  	addu	$2, $2, $3
  11ab44: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11ab48: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11ab4c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ab50: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ab54: 21 10 43 00  	addu	$2, $2, $3
  11ab58: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11ab5c: 00 00 42 8c  	lw	$2, 0x0($2)
  11ab60: 21 10 62 00  	addu	$2, $3, $2
  11ab64: f4 87 82 af  	sw	$2, -0x780c($gp)
  11ab68: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11ab6c: 78 87 85 27  	addiu	$5, $gp, -0x7888 <key_value+0xffffffffff5fe430>
  11ab70: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11ab74: 00 00 00 00  	nop <o_c>
  11ab78: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ab7c: 2d 10 60 00  	move	$2, $3
  11ab80: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ab84: 21 10 43 00  	addu	$2, $2, $3
  11ab88: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ab8c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ab90: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ab94: 21 10 62 00  	addu	$2, $3, $2
  11ab98: 2d 20 40 00  	move	$4, $2
  11ab9c: 80 87 85 27  	addiu	$5, $gp, -0x7880 <key_value+0xffffffffff5fe438>
  11aba0: a1 09 05 0c  	jal	0x142684 <strcmp>
  11aba4: 00 00 00 00  	nop <o_c>
  11aba8: 12 00 40 14  	bnez	$2, 0x11abf4 <loadPackage+0x7c8>
  11abac: 00 00 00 00  	nop <o_c>
  11abb0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11abb4: 2d 10 60 00  	move	$2, $3
  11abb8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11abbc: 21 10 43 00  	addu	$2, $2, $3
  11abc0: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11abc4: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11abc8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11abcc: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11abd0: 21 10 43 00  	addu	$2, $2, $3
  11abd4: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11abd8: 00 00 42 8c  	lw	$2, 0x0($2)
  11abdc: 21 10 62 00  	addu	$2, $3, $2
  11abe0: f8 87 82 af  	sw	$2, -0x7808($gp)
  11abe4: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11abe8: 80 87 85 27  	addiu	$5, $gp, -0x7880 <key_value+0xffffffffff5fe438>
  11abec: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11abf0: 00 00 00 00  	nop <o_c>
  11abf4: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11abf8: 2d 10 60 00  	move	$2, $3
  11abfc: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ac00: 21 10 43 00  	addu	$2, $2, $3
  11ac04: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ac08: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ac0c: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ac10: 21 10 62 00  	addu	$2, $3, $2
  11ac14: 2d 20 40 00  	move	$4, $2
  11ac18: 88 87 85 27  	addiu	$5, $gp, -0x7878 <key_value+0xffffffffff5fe440>
  11ac1c: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ac20: 00 00 00 00  	nop <o_c>
  11ac24: 12 00 40 14  	bnez	$2, 0x11ac70 <loadPackage+0x844>
  11ac28: 00 00 00 00  	nop <o_c>
  11ac2c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ac30: 2d 10 60 00  	move	$2, $3
  11ac34: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ac38: 21 10 43 00  	addu	$2, $2, $3
  11ac3c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11ac40: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11ac44: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ac48: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ac4c: 21 10 43 00  	addu	$2, $2, $3
  11ac50: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11ac54: 00 00 42 8c  	lw	$2, 0x0($2)
  11ac58: 21 10 62 00  	addu	$2, $3, $2
  11ac5c: fc 87 82 af  	sw	$2, -0x7804($gp)
  11ac60: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11ac64: 88 87 85 27  	addiu	$5, $gp, -0x7878 <key_value+0xffffffffff5fe440>
  11ac68: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11ac6c: 00 00 00 00  	nop <o_c>
  11ac70: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ac74: 2d 10 60 00  	move	$2, $3
  11ac78: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ac7c: 21 10 43 00  	addu	$2, $2, $3
  11ac80: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ac84: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ac88: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ac8c: 21 10 62 00  	addu	$2, $3, $2
  11ac90: 2d 20 40 00  	move	$4, $2
  11ac94: 90 87 85 27  	addiu	$5, $gp, -0x7870 <key_value+0xffffffffff5fe448>
  11ac98: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ac9c: 00 00 00 00  	nop <o_c>
  11aca0: 12 00 40 14  	bnez	$2, 0x11acec <loadPackage+0x8c0>
  11aca4: 00 00 00 00  	nop <o_c>
  11aca8: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11acac: 2d 10 60 00  	move	$2, $3
  11acb0: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11acb4: 21 10 43 00  	addu	$2, $2, $3
  11acb8: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11acbc: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11acc0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11acc4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11acc8: 21 10 43 00  	addu	$2, $2, $3
  11accc: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11acd0: 00 00 42 8c  	lw	$2, 0x0($2)
  11acd4: 21 10 62 00  	addu	$2, $3, $2
  11acd8: 00 88 82 af  	sw	$2, -0x7800($gp)
  11acdc: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11ace0: 90 87 85 27  	addiu	$5, $gp, -0x7870 <key_value+0xffffffffff5fe448>
  11ace4: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11ace8: 00 00 00 00  	nop <o_c>
  11acec: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11acf0: 2d 10 60 00  	move	$2, $3
  11acf4: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11acf8: 21 10 43 00  	addu	$2, $2, $3
  11acfc: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ad00: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ad04: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ad08: 21 10 62 00  	addu	$2, $3, $2
  11ad0c: 2d 20 40 00  	move	$4, $2
  11ad10: 98 87 85 27  	addiu	$5, $gp, -0x7868 <key_value+0xffffffffff5fe450>
  11ad14: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ad18: 00 00 00 00  	nop <o_c>
  11ad1c: 12 00 40 14  	bnez	$2, 0x11ad68 <loadPackage+0x93c>
  11ad20: 00 00 00 00  	nop <o_c>
  11ad24: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ad28: 2d 10 60 00  	move	$2, $3
  11ad2c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ad30: 21 10 43 00  	addu	$2, $2, $3
  11ad34: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11ad38: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11ad3c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ad40: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ad44: 21 10 43 00  	addu	$2, $2, $3
  11ad48: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11ad4c: 00 00 42 8c  	lw	$2, 0x0($2)
  11ad50: 21 10 62 00  	addu	$2, $3, $2
  11ad54: 04 88 82 af  	sw	$2, -0x77fc($gp)
  11ad58: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11ad5c: 98 87 85 27  	addiu	$5, $gp, -0x7868 <key_value+0xffffffffff5fe450>
  11ad60: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11ad64: 00 00 00 00  	nop <o_c>
  11ad68: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ad6c: 2d 10 60 00  	move	$2, $3
  11ad70: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ad74: 21 10 43 00  	addu	$2, $2, $3
  11ad78: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ad7c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ad80: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ad84: 21 10 62 00  	addu	$2, $3, $2
  11ad88: 2d 20 40 00  	move	$4, $2
  11ad8c: a0 87 85 27  	addiu	$5, $gp, -0x7860 <key_value+0xffffffffff5fe458>
  11ad90: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ad94: 00 00 00 00  	nop <o_c>
  11ad98: 12 00 40 14  	bnez	$2, 0x11ade4 <loadPackage+0x9b8>
  11ad9c: 00 00 00 00  	nop <o_c>
  11ada0: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ada4: 2d 10 60 00  	move	$2, $3
  11ada8: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11adac: 21 10 43 00  	addu	$2, $2, $3
  11adb0: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11adb4: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11adb8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11adbc: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11adc0: 21 10 43 00  	addu	$2, $2, $3
  11adc4: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11adc8: 00 00 42 8c  	lw	$2, 0x0($2)
  11adcc: 21 10 62 00  	addu	$2, $3, $2
  11add0: 08 88 82 af  	sw	$2, -0x77f8($gp)
  11add4: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11add8: a0 87 85 27  	addiu	$5, $gp, -0x7860 <key_value+0xffffffffff5fe458>
  11addc: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11ade0: 00 00 00 00  	nop <o_c>
  11ade4: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ade8: 2d 10 60 00  	move	$2, $3
  11adec: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11adf0: 21 10 43 00  	addu	$2, $2, $3
  11adf4: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11adf8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11adfc: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ae00: 21 10 62 00  	addu	$2, $3, $2
  11ae04: 2d 20 40 00  	move	$4, $2
  11ae08: a8 87 85 27  	addiu	$5, $gp, -0x7858 <key_value+0xffffffffff5fe460>
  11ae0c: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ae10: 00 00 00 00  	nop <o_c>
  11ae14: 12 00 40 14  	bnez	$2, 0x11ae60 <loadPackage+0xa34>
  11ae18: 00 00 00 00  	nop <o_c>
  11ae1c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ae20: 2d 10 60 00  	move	$2, $3
  11ae24: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ae28: 21 10 43 00  	addu	$2, $2, $3
  11ae2c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11ae30: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11ae34: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ae38: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ae3c: 21 10 43 00  	addu	$2, $2, $3
  11ae40: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11ae44: 00 00 42 8c  	lw	$2, 0x0($2)
  11ae48: 21 10 62 00  	addu	$2, $3, $2
  11ae4c: 0c 88 82 af  	sw	$2, -0x77f4($gp)
  11ae50: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11ae54: a8 87 85 27  	addiu	$5, $gp, -0x7858 <key_value+0xffffffffff5fe460>
  11ae58: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11ae5c: 00 00 00 00  	nop <o_c>
  11ae60: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ae64: 2d 10 60 00  	move	$2, $3
  11ae68: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11ae6c: 21 10 43 00  	addu	$2, $2, $3
  11ae70: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11ae74: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11ae78: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11ae7c: 21 10 62 00  	addu	$2, $3, $2
  11ae80: 2d 20 40 00  	move	$4, $2
  11ae84: 2a 00 05 3c  	lui	$5, 0x2a <o_right+0x12>
  11ae88: a1 09 05 0c  	jal	0x142684 <strcmp>
  11ae8c: 48 17 a5 24  	addiu	$5, $5, 0x1748 <o_right+0x1730>
  11ae90: 12 00 40 14  	bnez	$2, 0x11aedc <loadPackage+0xab0>
  11ae94: 00 00 00 00  	nop <o_c>
  11ae98: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11ae9c: 2d 10 60 00  	move	$2, $3
  11aea0: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11aea4: 21 10 43 00  	addu	$2, $2, $3
  11aea8: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11aeac: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11aeb0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11aeb4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aeb8: 21 10 43 00  	addu	$2, $2, $3
  11aebc: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11aec0: 00 00 42 8c  	lw	$2, 0x0($2)
  11aec4: 21 10 62 00  	addu	$2, $3, $2
  11aec8: 10 88 82 af  	sw	$2, -0x77f0($gp)
  11aecc: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11aed0: 2a 00 05 3c  	lui	$5, 0x2a <o_right+0x12>
  11aed4: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11aed8: 48 17 a5 24  	addiu	$5, $5, 0x1748 <o_right+0x1730>
  11aedc: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11aee0: 2d 10 60 00  	move	$2, $3
  11aee4: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11aee8: 21 10 43 00  	addu	$2, $2, $3
  11aeec: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11aef0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11aef4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aef8: 21 10 62 00  	addu	$2, $3, $2
  11aefc: 2d 20 40 00  	move	$4, $2
  11af00: b0 87 85 27  	addiu	$5, $gp, -0x7850 <key_value+0xffffffffff5fe468>
  11af04: a1 09 05 0c  	jal	0x142684 <strcmp>
  11af08: 00 00 00 00  	nop <o_c>
  11af0c: 12 00 40 14  	bnez	$2, 0x11af58 <loadPackage+0xb2c>
  11af10: 00 00 00 00  	nop <o_c>
  11af14: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11af18: 2d 10 60 00  	move	$2, $3
  11af1c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11af20: 21 10 43 00  	addu	$2, $2, $3
  11af24: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11af28: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11af2c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11af30: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11af34: 21 10 43 00  	addu	$2, $2, $3
  11af38: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11af3c: 00 00 42 8c  	lw	$2, 0x0($2)
  11af40: 21 10 62 00  	addu	$2, $3, $2
  11af44: 14 88 82 af  	sw	$2, -0x77ec($gp)
  11af48: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11af4c: b0 87 85 27  	addiu	$5, $gp, -0x7850 <key_value+0xffffffffff5fe468>
  11af50: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11af54: 00 00 00 00  	nop <o_c>
  11af58: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11af5c: 2d 10 60 00  	move	$2, $3
  11af60: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11af64: 21 10 43 00  	addu	$2, $2, $3
  11af68: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11af6c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11af70: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11af74: 21 10 62 00  	addu	$2, $3, $2
  11af78: 2d 20 40 00  	move	$4, $2
  11af7c: b8 87 85 27  	addiu	$5, $gp, -0x7848 <key_value+0xffffffffff5fe470>
  11af80: a1 09 05 0c  	jal	0x142684 <strcmp>
  11af84: 00 00 00 00  	nop <o_c>
  11af88: 12 00 40 14  	bnez	$2, 0x11afd4 <loadPackage+0xba8>
  11af8c: 00 00 00 00  	nop <o_c>
  11af90: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11af94: 2d 10 60 00  	move	$2, $3
  11af98: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11af9c: 21 10 43 00  	addu	$2, $2, $3
  11afa0: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11afa4: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11afa8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11afac: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11afb0: 21 10 43 00  	addu	$2, $2, $3
  11afb4: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11afb8: 00 00 42 8c  	lw	$2, 0x0($2)
  11afbc: 21 10 62 00  	addu	$2, $3, $2
  11afc0: 18 88 82 af  	sw	$2, -0x77e8($gp)
  11afc4: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11afc8: b8 87 85 27  	addiu	$5, $gp, -0x7848 <key_value+0xffffffffff5fe470>
  11afcc: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11afd0: 00 00 00 00  	nop <o_c>
  11afd4: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11afd8: 2d 10 60 00  	move	$2, $3
  11afdc: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11afe0: 21 10 43 00  	addu	$2, $2, $3
  11afe4: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11afe8: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11afec: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11aff0: 21 10 62 00  	addu	$2, $3, $2
  11aff4: 2d 20 40 00  	move	$4, $2
  11aff8: 2a 00 05 3c  	lui	$5, 0x2a <o_right+0x12>
  11affc: a1 09 05 0c  	jal	0x142684 <strcmp>
  11b000: 58 17 a5 24  	addiu	$5, $5, 0x1758 <o_right+0x1740>
  11b004: 12 00 40 14  	bnez	$2, 0x11b050 <loadPackage+0xc24>
  11b008: 00 00 00 00  	nop <o_c>
  11b00c: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11b010: 2d 10 60 00  	move	$2, $3
  11b014: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11b018: 21 10 43 00  	addu	$2, $2, $3
  11b01c: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11b020: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11b024: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11b028: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11b02c: 21 10 43 00  	addu	$2, $2, $3
  11b030: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11b034: 00 00 42 8c  	lw	$2, 0x0($2)
  11b038: 21 10 62 00  	addu	$2, $3, $2
  11b03c: 1c 88 82 af  	sw	$2, -0x77e4($gp)
  11b040: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11b044: 2a 00 05 3c  	lui	$5, 0x2a <o_right+0x12>
  11b048: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11b04c: 58 17 a5 24  	addiu	$5, $5, 0x1758 <o_right+0x1740>
  11b050: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11b054: 2d 10 60 00  	move	$2, $3
  11b058: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11b05c: 21 10 43 00  	addu	$2, $2, $3
  11b060: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11b064: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11b068: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11b06c: 21 10 62 00  	addu	$2, $3, $2
  11b070: 2d 20 40 00  	move	$4, $2
  11b074: 2a 00 05 3c  	lui	$5, 0x2a <o_right+0x12>
  11b078: a1 09 05 0c  	jal	0x142684 <strcmp>
  11b07c: 68 17 a5 24  	addiu	$5, $5, 0x1768 <o_right+0x1750>
  11b080: 12 00 40 14  	bnez	$2, 0x11b0cc <loadPackage+0xca0>
  11b084: 00 00 00 00  	nop <o_c>
  11b088: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11b08c: 2d 10 60 00  	move	$2, $3
  11b090: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11b094: 21 10 43 00  	addu	$2, $2, $3
  11b098: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11b09c: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11b0a0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11b0a4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11b0a8: 21 10 43 00  	addu	$2, $2, $3
  11b0ac: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11b0b0: 00 00 42 8c  	lw	$2, 0x0($2)
  11b0b4: 21 10 62 00  	addu	$2, $3, $2
  11b0b8: 20 88 82 af  	sw	$2, -0x77e0($gp)
  11b0bc: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11b0c0: 2a 00 05 3c  	lui	$5, 0x2a <o_right+0x12>
  11b0c4: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11b0c8: 68 17 a5 24  	addiu	$5, $5, 0x1768 <o_right+0x1750>
  11b0cc: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11b0d0: 2d 10 60 00  	move	$2, $3
  11b0d4: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11b0d8: 21 10 43 00  	addu	$2, $2, $3
  11b0dc: c0 18 02 00  	sll	$3, $2, 0x3 <o_c+0x3>
  11b0e0: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11b0e4: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11b0e8: 21 10 62 00  	addu	$2, $3, $2
  11b0ec: 2d 20 40 00  	move	$4, $2
  11b0f0: c0 87 85 27  	addiu	$5, $gp, -0x7840 <key_value+0xffffffffff5fe478>
  11b0f4: a1 09 05 0c  	jal	0x142684 <strcmp>
  11b0f8: 00 00 00 00  	nop <o_c>
  11b0fc: 12 00 40 14  	bnez	$2, 0x11b148 <loadPackage+0xd1c>
  11b100: 00 00 00 00  	nop <o_c>
  11b104: 00 00 c3 8f  	lw	$3, 0x0($fp)
  11b108: 2d 10 60 00  	move	$2, $3
  11b10c: 40 11 02 00  	sll	$2, $2, 0x5 <o_fx_int+0x1>
  11b110: 21 10 43 00  	addu	$2, $2, $3
  11b114: c0 10 02 00  	sll	$2, $2, 0x3 <o_c+0x3>
  11b118: 00 01 43 24  	addiu	$3, $2, 0x100 <o_right+0xe8>
  11b11c: 16 00 02 3c  	lui	$2, 0x16 <o_left+0x2>
  11b120: 38 0a 42 24  	addiu	$2, $2, 0xa38 <o_right+0xa20>
  11b124: 21 10 43 00  	addu	$2, $2, $3
  11b128: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11b12c: 00 00 42 8c  	lw	$2, 0x0($2)
  11b130: 21 10 62 00  	addu	$2, $3, $2
  11b134: dc 87 82 af  	sw	$2, -0x7824($gp)
  11b138: 28 87 84 27  	addiu	$4, $gp, -0x78d8 <key_value+0xffffffffff5fe3e0>
  11b13c: c0 87 85 27  	addiu	$5, $gp, -0x7840 <key_value+0xffffffffff5fe478>
  11b140: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11b144: 00 00 00 00  	nop <o_c>
  11b148: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11b14c: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11b150: 20 fd 00 10  	b	0x11a5d4 <loadPackage+0x1a8>
  11b154: 00 00 c2 af  	sw	$2, 0x0($fp)
  11b158: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11b15c: a9 36 04 0c  	jal	0x10daa4 <gcc2_compiled.>
  11b160: 78 17 84 24  	addiu	$4, $4, 0x1778 <o_right+0x1760>
  11b164: 2d e8 c0 03  	move	$sp, $fp
  11b168: 10 00 be df  	ld	$fp, 0x10($sp)
  11b16c: 18 00 bf df  	ld	$ra, 0x18($sp)
