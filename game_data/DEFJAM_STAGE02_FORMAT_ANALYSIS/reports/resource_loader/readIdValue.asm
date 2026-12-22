
/data/data/com.termux/files/home/storage/shared/Download/Def.Jam.Fight.for.NY_PS2/NORG_000.00:	file format elf32-mips

Disassembly of section .text:

0011c1dc <readIdValue>:
  11c1dc: d0 ff bd 27  	addiu	$sp, $sp, -0x30 <key_value+0xffffffffff605c88>
  11c1e0: 20 00 be ff  	sd	$fp, 0x20($sp)
  11c1e4: 28 00 bf ff  	sd	$ra, 0x28($sp)
  11c1e8: 2d f0 a0 03  	move	$fp, $sp
  11c1ec: 00 00 c4 af  	sw	$4, 0x0($fp)
  11c1f0: 04 00 c5 af  	sw	$5, 0x4($fp)
  11c1f4: 08 00 c6 af  	sw	$6, 0x8($fp)
  11c1f8: 0c 00 c7 af  	sw	$7, 0xc($fp)
  11c1fc: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c200: 14 00 c2 af  	sw	$2, 0x14($fp)
  11c204: 10 00 c0 af  	sw	$zero, 0x10($fp)
  11c208: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c20c: 00 00 42 90  	lbu	$2, 0x0($2)
  11c210: 0f 00 40 10  	beqz	$2, 0x11c250 <readIdValue+0x74>
  11c214: 00 00 00 00  	nop <o_c>
  11c218: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c21c: 00 00 43 90  	lbu	$3, 0x0($2)
  11c220: 3d 00 02 24  	addiu	$2, $zero, 0x3d <o_right+0x25>
  11c224: 03 00 62 14  	bne	$3, $2, 0x11c234 <readIdValue+0x58>
  11c228: 00 00 00 00  	nop <o_c>
  11c22c: 08 00 00 10  	b	0x11c250 <readIdValue+0x74>
  11c230: 00 00 00 00  	nop <o_c>
  11c234: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c238: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11c23c: 00 00 c2 af  	sw	$2, 0x0($fp)
  11c240: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11c244: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11c248: ef ff 00 10  	b	0x11c208 <readIdValue+0x2c>
  11c24c: 10 00 c2 af  	sw	$2, 0x10($fp)
  11c250: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11c254: 02 00 42 24  	addiu	$2, $2, 0x2 <o_c+0x2>
  11c258: 0c 04 05 0c  	jal	0x141030 <malloc>
  11c25c: 2d 20 40 00  	move	$4, $2
  11c260: 2d 18 40 00  	move	$3, $2
  11c264: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11c268: 00 00 43 ac  	sw	$3, 0x0($2)
  11c26c: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11c270: 00 00 44 8c  	lw	$4, 0x0($2)
  11c274: 14 00 c5 8f  	lw	$5, 0x14($fp)
  11c278: f4 0a 05 0c  	jal	0x142bd0 <strncpy>
  11c27c: 10 00 c6 8f  	lw	$6, 0x10($fp)
  11c280: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11c284: 00 00 43 8c  	lw	$3, 0x0($2)
  11c288: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11c28c: 21 10 62 00  	addu	$2, $3, $2
  11c290: 00 00 40 a0  	sb	$zero, 0x0($2)
  11c294: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c298: 00 00 42 90  	lbu	$2, 0x0($2)
  11c29c: 07 00 40 14  	bnez	$2, 0x11c2bc <readIdValue+0xe0>
  11c2a0: 00 00 00 00  	nop <o_c>
  11c2a4: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11c2a8: 08 1b 84 24  	addiu	$4, $4, 0x1b08 <o_right+0x1af0>
  11c2ac: 7c 6f 04 0c  	jal	0x11bdf0 <gcc2_compiled.>
  11c2b0: 00 00 c5 8f  	lw	$5, 0x0($fp)
  11c2b4: 18 75 04 0c  	jal	0x11d460 <fatalError>
  11c2b8: 00 00 00 00  	nop <o_c>
  11c2bc: 10 00 c0 af  	sw	$zero, 0x10($fp)
  11c2c0: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c2c4: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11c2c8: 00 00 c2 af  	sw	$2, 0x0($fp)
  11c2cc: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c2d0: 14 00 c2 af  	sw	$2, 0x14($fp)
  11c2d4: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c2d8: 00 00 42 90  	lbu	$2, 0x0($2)
  11c2dc: 03 00 40 14  	bnez	$2, 0x11c2ec <readIdValue+0x110>
  11c2e0: 00 00 00 00  	nop <o_c>
  11c2e4: 08 00 00 10  	b	0x11c308 <readIdValue+0x12c>
  11c2e8: 00 00 00 00  	nop <o_c>
  11c2ec: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11c2f0: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11c2f4: 00 00 c2 af  	sw	$2, 0x0($fp)
  11c2f8: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11c2fc: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11c300: f4 ff 00 10  	b	0x11c2d4 <readIdValue+0xf8>
  11c304: 10 00 c2 af  	sw	$2, 0x10($fp)
  11c308: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11c30c: 02 00 42 24  	addiu	$2, $2, 0x2 <o_c+0x2>
  11c310: 0c 04 05 0c  	jal	0x141030 <malloc>
  11c314: 2d 20 40 00  	move	$4, $2
  11c318: 2d 18 40 00  	move	$3, $2
  11c31c: 08 00 c2 8f  	lw	$2, 0x8($fp)
  11c320: 00 00 43 ac  	sw	$3, 0x0($2)
  11c324: 08 00 c2 8f  	lw	$2, 0x8($fp)
  11c328: 00 00 44 8c  	lw	$4, 0x0($2)
  11c32c: 14 00 c5 8f  	lw	$5, 0x14($fp)
  11c330: f4 0a 05 0c  	jal	0x142bd0 <strncpy>
  11c334: 10 00 c6 8f  	lw	$6, 0x10($fp)
  11c338: 08 00 c2 8f  	lw	$2, 0x8($fp)
  11c33c: 00 00 43 8c  	lw	$3, 0x0($2)
  11c340: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11c344: 21 10 62 00  	addu	$2, $3, $2
  11c348: 00 00 40 a0  	sb	$zero, 0x0($2)
  11c34c: 2d e8 c0 03  	move	$sp, $fp
  11c350: 20 00 be df  	ld	$fp, 0x20($sp)
  11c354: 28 00 bf df  	ld	$ra, 0x28($sp)
  11c358: 08 00 e0 03  	jr	$ra
  11c35c: 30 00 bd 27  	addiu	$sp, $sp, 0x30 <o_right+0x18>
