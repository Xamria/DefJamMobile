
/data/data/com.termux/files/home/storage/shared/Download/Def.Jam.Fight.for.NY_PS2/NORG_000.00:	file format elf32-mips

Disassembly of section .text:

0011b6e4 <getOptNumberFromFilename>:
  11b6e4: e0 ff bd 27  	addiu	$sp, $sp, -0x20 <key_value+0xffffffffff605c98>
  11b6e8: 10 00 be ff  	sd	$fp, 0x10($sp)
  11b6ec: 18 00 bf ff  	sd	$ra, 0x18($sp)
  11b6f0: 2d f0 a0 03  	move	$fp, $sp
  11b6f4: 00 00 c4 af  	sw	$4, 0x0($fp)
  11b6f8: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11b6fc: d8 19 84 24  	addiu	$4, $4, 0x19d8 <o_right+0x19c0>
  11b700: 5e 6c 04 0c  	jal	0x11b178 <gcc2_compiled.>
  11b704: 00 00 c5 8f  	lw	$5, 0x0($fp)
  11b708: 04 00 c0 af  	sw	$zero, 0x4($fp)
  11b70c: 65 73 04 0c  	jal	0x11cd94 <getTotalOptions>
  11b710: 00 00 00 00  	nop <o_c>
  11b714: 04 00 c3 8f  	lw	$3, 0x4($fp)
  11b718: 2a 10 62 00  	slt	$2, $3, $2
  11b71c: 03 00 40 14  	bnez	$2, 0x11b72c <getOptNumberFromFilename+0x48>
  11b720: 00 00 00 00  	nop <o_c>
  11b724: 16 00 00 10  	b	0x11b780 <getOptNumberFromFilename+0x9c>
  11b728: 00 00 00 00  	nop <o_c>
  11b72c: 04 00 c4 8f  	lw	$4, 0x4($fp)
  11b730: 60 88 85 27  	addiu	$5, $gp, -0x77a0 <key_value+0xffffffffff5fe518>
  11b734: d3 73 04 0c  	jal	0x11cf4c <getOptGlobalValue>
  11b738: 00 00 00 00  	nop <o_c>
  11b73c: 0c 00 40 10  	beqz	$2, 0x11b770 <getOptNumberFromFilename+0x8c>
  11b740: 00 00 00 00  	nop <o_c>
  11b744: 04 00 c4 8f  	lw	$4, 0x4($fp)
  11b748: 60 88 85 27  	addiu	$5, $gp, -0x77a0 <key_value+0xffffffffff5fe518>
  11b74c: d3 73 04 0c  	jal	0x11cf4c <getOptGlobalValue>
  11b750: 00 00 00 00  	nop <o_c>
  11b754: 2d 20 40 00  	move	$4, $2
  11b758: a1 09 05 0c  	jal	0x142684 <strcmp>
  11b75c: 00 00 c5 8f  	lw	$5, 0x0($fp)
  11b760: 03 00 40 14  	bnez	$2, 0x11b770 <getOptNumberFromFilename+0x8c>
  11b764: 00 00 00 00  	nop <o_c>
  11b768: 11 00 00 10  	b	0x11b7b0 <getOptNumberFromFilename+0xcc>
  11b76c: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11b770: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11b774: 01 00 42 24  	addiu	$2, $2, 0x1 <o_c+0x1>
  11b778: e4 ff 00 10  	b	0x11b70c <getOptNumberFromFilename+0x28>
  11b77c: 04 00 c2 af  	sw	$2, 0x4($fp)
  11b780: 65 73 04 0c  	jal	0x11cd94 <getTotalOptions>
  11b784: 00 00 00 00  	nop <o_c>
  11b788: 2d 18 40 00  	move	$3, $2
  11b78c: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11b790: 06 00 43 14  	bne	$2, $3, 0x11b7ac <getOptNumberFromFilename+0xc8>
  11b794: 00 00 00 00  	nop <o_c>
  11b798: 2a 00 04 3c  	lui	$4, 0x2a <o_right+0x12>
  11b79c: 5e 6c 04 0c  	jal	0x11b178 <gcc2_compiled.>
  11b7a0: 00 1a 84 24  	addiu	$4, $4, 0x1a00 <o_right+0x19e8>
  11b7a4: 02 00 00 10  	b	0x11b7b0 <getOptNumberFromFilename+0xcc>
  11b7a8: 2d 10 00 00  	move	$2, $zero
  11b7ac: 2d 10 00 00  	move	$2, $zero
  11b7b0: 2d e8 c0 03  	move	$sp, $fp
  11b7b4: 10 00 be df  	ld	$fp, 0x10($sp)
  11b7b8: 18 00 bf df  	ld	$ra, 0x18($sp)
  11b7bc: 08 00 e0 03  	jr	$ra
  11b7c0: 20 00 bd 27  	addiu	$sp, $sp, 0x20 <o_right+0x8>

0011b7c4 <gcc2_compiled.>:
  11b7c4: 80 ff bd 27  	addiu	$sp, $sp, -0x80 <key_value+0xffffffffff605c38>
  11b7c8: 10 00 be ff  	sd	$fp, 0x10($sp)
  11b7cc: 2d f0 a0 03  	move	$fp, $sp
  11b7d0: 48 00 c5 ff  	sd	$5, 0x48($fp)
  11b7d4: 50 00 c6 ff  	sd	$6, 0x50($fp)
  11b7d8: 58 00 c7 ff  	sd	$7, 0x58($fp)
  11b7dc: 60 00 c8 ff  	sd	$8, 0x60($fp)
  11b7e0: 68 00 c9 ff  	sd	$9, 0x68($fp)
  11b7e4: 70 00 ca ff  	sd	$10, 0x70($fp)
  11b7e8: 78 00 cb ff  	sd	$11, 0x78($fp)
  11b7ec: 28 00 cc e7  	swc1	$f12, 0x28($fp)
  11b7f0: 2c 00 cd e7  	swc1	$f13, 0x2c($fp)
  11b7f4: 30 00 ce e7  	swc1	$f14, 0x30($fp)
  11b7f8: 34 00 cf e7  	swc1	$f15, 0x34($fp)
  11b7fc: 38 00 d0 e7  	swc1	$f16, 0x38($fp)
  11b800: 3c 00 d1 e7  	swc1	$f17, 0x3c($fp)
  11b804: 40 00 d2 e7  	swc1	$f18, 0x40($fp)
  11b808: 44 00 d3 e7  	swc1	$f19, 0x44($fp)
  11b80c: 00 00 c4 af  	sw	$4, 0x0($fp)
  11b810: 2d 10 00 00  	move	$2, $zero
  11b814: 2d e8 c0 03  	move	$sp, $fp
  11b818: 10 00 be df  	ld	$fp, 0x10($sp)
  11b81c: 08 00 e0 03  	jr	$ra
  11b820: 80 00 bd 27  	addiu	$sp, $sp, 0x80 <o_right+0x68>

0011b824 <mypad_init>:
  11b824: f0 ff bd 27  	addiu	$sp, $sp, -0x10 <key_value+0xffffffffff605ca8>
  11b828: 00 00 be ff  	sd	$fp, 0x0($sp)
  11b82c: 08 00 bf ff  	sd	$ra, 0x8($sp)
  11b830: 2d f0 a0 03  	move	$fp, $sp
  11b834: 84 b3 04 0c  	jal	0x12ce10 <scePadInit>
  11b838: 2d 20 00 00  	move	$4, $zero
  11b83c: 2d 20 00 00  	move	$4, $zero
  11b840: 2d 28 00 00  	move	$5, $zero
  11b844: 26 00 06 3c  	lui	$6, 0x26 <o_right+0xe>
  11b848: 80 ad c6 24  	addiu	$6, $6, -0x5280 <key_value+0xffffffffff600a38>
  11b84c: 1c b4 04 0c  	jal	0x12d070 <scePadPortOpen>
  11b850: 00 00 00 00  	nop <o_c>
  11b854: 01 00 04 24  	addiu	$4, $zero, 0x1 <o_c+0x1>
  11b858: 2d 28 00 00  	move	$5, $zero
  11b85c: 26 00 06 3c  	lui	$6, 0x26 <o_right+0xe>
  11b860: 80 ae c6 24  	addiu	$6, $6, -0x5180 <key_value+0xffffffffff600b38>
  11b864: 1c b4 04 0c  	jal	0x12d070 <scePadPortOpen>
  11b868: 00 00 00 00  	nop <o_c>
  11b86c: 2d 20 00 00  	move	$4, $zero
  11b870: 2d 28 00 00  	move	$5, $zero
  11b874: 04 00 06 24  	addiu	$6, $zero, 0x4 <o_fx_int>
  11b878: 56 b6 04 0c  	jal	0x12d958 <scePadSetMainMode>
  11b87c: 03 00 07 24  	addiu	$7, $zero, 0x3 <o_c+0x3>
  11b880: 01 00 04 24  	addiu	$4, $zero, 0x1 <o_c+0x1>
  11b884: 2d 28 00 00  	move	$5, $zero
  11b888: 04 00 06 24  	addiu	$6, $zero, 0x4 <o_fx_int>
  11b88c: 56 b6 04 0c  	jal	0x12d958 <scePadSetMainMode>
  11b890: 03 00 07 24  	addiu	$7, $zero, 0x3 <o_c+0x3>
  11b894: 2d e8 c0 03  	move	$sp, $fp
  11b898: 00 00 be df  	ld	$fp, 0x0($sp)
  11b89c: 08 00 bf df  	ld	$ra, 0x8($sp)
  11b8a0: 08 00 e0 03  	jr	$ra
  11b8a4: 10 00 bd 27  	addiu	$sp, $sp, 0x10 <o_sadd>

0011b8a8 <mypad_read>:
  11b8a8: a0 ff bd 27  	addiu	$sp, $sp, -0x60 <key_value+0xffffffffff605c58>
  11b8ac: 50 00 be ff  	sd	$fp, 0x50($sp)
  11b8b0: 58 00 bf ff  	sd	$ra, 0x58($sp)
  11b8b4: 2d f0 a0 03  	move	$fp, $sp
  11b8b8: 00 00 c4 af  	sw	$4, 0x0($fp)
  11b8bc: 04 00 c5 af  	sw	$5, 0x4($fp)
  11b8c0: 08 00 c6 af  	sw	$6, 0x8($fp)
  11b8c4: 0c 00 c7 af  	sw	$7, 0xc($fp)
  11b8c8: 10 00 c0 af  	sw	$zero, 0x10($fp)
  11b8cc: 40 00 c0 af  	sw	$zero, 0x40($fp)
  11b8d0: 00 00 c2 8f  	lw	$2, 0x0($fp)
  11b8d4: 00 00 40 ac  	sw	$zero, 0x0($2)
  11b8d8: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11b8dc: 00 00 40 ac  	sw	$zero, 0x0($2)
  11b8e0: 08 00 c2 8f  	lw	$2, 0x8($fp)
  11b8e4: 00 00 40 ac  	sw	$zero, 0x0($2)
  11b8e8: 0c 00 c2 8f  	lw	$2, 0xc($fp)
  11b8ec: 00 00 40 ac  	sw	$zero, 0x0($2)
  11b8f0: 20 00 c2 27  	addiu	$2, $fp, 0x20 <o_right+0x8>
  11b8f4: 2d 20 00 00  	move	$4, $zero
  11b8f8: 2d 28 00 00  	move	$5, $zero
  11b8fc: f0 b4 04 0c  	jal	0x12d3c0 <scePadRead>
  11b900: 2d 30 40 00  	move	$6, $2
  11b904: 09 00 40 18  	blez	$2, 0x11b92c <mypad_read+0x84>
  11b908: 00 00 00 00  	nop <o_c>
  11b90c: 22 00 c2 93  	lbu	$2, 0x22($fp)
  11b910: 00 1a 02 00  	sll	$3, $2, 0x8 <o_cu>
  11b914: 23 00 c2 93  	lbu	$2, 0x23($fp)
  11b918: 25 10 62 00  	or	$2, $3, $2
  11b91c: ff ff 43 38  	xori	$3, $2, 0xffff <o_right+0xffe7>
  11b920: 10 00 c2 8f  	lw	$2, 0x10($fp)
  11b924: 25 10 43 00  	or	$2, $2, $3
  11b928: 10 00 c2 af  	sw	$2, 0x10($fp)
  11b92c: 21 00 c2 93  	lbu	$2, 0x21($fp)
  11b930: 02 11 02 00  	srl	$2, $2, 0x4 <o_fx_int>
  11b934: ff 00 43 30  	andi	$3, $2, 0xff <o_right+0xe7>
  11b938: 07 00 02 24  	addiu	$2, $zero, 0x7 <o_fx_int+0x3>
  11b93c: 89 00 62 14  	bne	$3, $2, 0x11bb64 <mypad_read+0x2bc>
  11b940: 00 00 00 00  	nop <o_c>
  11b944: 27 00 c2 93  	lbu	$2, 0x27($fp)
  11b948: 40 00 c2 af  	sw	$2, 0x40($fp)
  11b94c: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b950: 80 ff 42 24  	addiu	$2, $2, -0x80 <key_value+0xffffffffff605c38>
  11b954: 40 00 c2 af  	sw	$2, 0x40($fp)
  11b958: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b95c: e0 ff 42 28  	slti	$2, $2, -0x20 <key_value+0xffffffffff605c98>
  11b960: 07 00 40 14  	bnez	$2, 0x11b980 <mypad_read+0xd8>
  11b964: 00 00 00 00  	nop <o_c>
  11b968: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b96c: 21 00 42 28  	slti	$2, $2, 0x21 <o_right+0x9>
  11b970: 03 00 40 10  	beqz	$2, 0x11b980 <mypad_read+0xd8>
  11b974: 00 00 00 00  	nop <o_c>
  11b978: 0e 00 00 10  	b	0x11b9b4 <mypad_read+0x10c>
  11b97c: 40 00 c0 af  	sw	$zero, 0x40($fp)
  11b980: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b984: 05 00 40 18  	blez	$2, 0x11b99c <mypad_read+0xf4>
  11b988: 00 00 00 00  	nop <o_c>
  11b98c: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b990: e0 ff 42 24  	addiu	$2, $2, -0x20 <key_value+0xffffffffff605c98>
  11b994: 07 00 00 10  	b	0x11b9b4 <mypad_read+0x10c>
  11b998: 40 00 c2 af  	sw	$2, 0x40($fp)
  11b99c: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b9a0: 04 00 41 04  	bgez	$2, 0x11b9b4 <mypad_read+0x10c>
  11b9a4: 00 00 00 00  	nop <o_c>
  11b9a8: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b9ac: 20 00 42 24  	addiu	$2, $2, 0x20 <o_right+0x8>
  11b9b0: 40 00 c2 af  	sw	$2, 0x40($fp)
  11b9b4: 04 00 c4 8f  	lw	$4, 0x4($fp)
  11b9b8: 04 00 c2 8f  	lw	$2, 0x4($fp)
  11b9bc: 00 00 43 8c  	lw	$3, 0x0($2)
  11b9c0: 40 00 c2 8f  	lw	$2, 0x40($fp)
  11b9c4: 21 10 62 00  	addu	$2, $3, $2
  11b9c8: 00 00 82 ac  	sw	$2, 0x0($4)
  11b9cc: 26 00 c2 93  	lbu	$2, 0x26($fp)
