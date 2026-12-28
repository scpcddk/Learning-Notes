# 单周期 MIPS 处理器新指令扩展专项特训

> Harris & Harris《Digital Design and Computer Architecture》第 6–7 章 · 32 位单周期 MIPS · 10 道由浅入深的“活学活用”设计题。
> 与同目录 <code>单周期MIPS指令扩展专题.html</code> 同口径同内容；本 Markdown 版把每题数据通路导出为 <code>配图/</code> 下的独立 SVG，便于在 Obsidian / VS Code / Typora 中阅读与打印。

## 基准速查（先把“教材口径”钉死）

- **教材与硬件基准**：Harris & Harris 第 6–7 章，32 位 MIPS 单周期；基础指令 <code>lw</code>、<code>sw</code>、<code>beq</code>、R 型 <code>add/sub/and/or/slt</code>；不使用 RISC-V / x86，不涉及多周期微程序。每题都从这套基础单周期出发，**题内编码自洽**。
- **控制信号（严格按教材命名）**
  - 主译码器：输入 <code>Op[5:0]</code>，输出 <code>RegWrite、RegDst、ALUSrc、Branch、MemWrite、MemtoReg、ALUOp[1:0]</code>。
  - ALU 译码器：输入 <code>ALUOp[1:0]</code> 与 <code>Funct[5:0]</code>，输出 <code>ALUControl[2:0]</code>。
  - <code>PCSrc = Branch AND Zero</code>；<code>PCBranch = PCPlus4 + (SignImm &lt;&lt; 2)</code>，<code>SignImm = SignExt(Instr[15:0])</code>；<code>PCPlus4 = PC + 4</code>。
  - 写回 MUX 由 <code>MemtoReg</code> 选 ALUResult / ReadData；<code>RegDst</code> 选 rt / rd。
- **ALUControl 编码（本资料统一）**：<code>000=AND</code>、<code>001=OR</code>、<code>010=ADD</code>、<code>110=SUB</code>、<code>111=SLT</code>；空闲码 <code>011 / 100 / 101</code> 用于扩展（如 <code>100=SLL</code>）。
- **ALUOp 编码**：<code>00</code>=加、<code>01</code>=减、<code>10</code>=按 funct、<code>11</code>=扩展的“立即数”类（逐题说明，题内不冲突即可）。
- **关键路径参数（课件第 56–58 页）**：<code>t_pcq,PC=30ps</code>、<code>t_mem=250ps</code>、<code>t_RFread=150ps</code>、<code>t_mux=25ps</code>、<code>t_ALU=200ps</code>、<code>t_RFsetup=20ps</code>；lw 基准 <code>30+250+150+200+250+25+20 = 925ps</code>。

**图例**：深灰 = 基础单周期通路；红色 = 本题新增/修改的连线、MUX、门电路、位宽标注；红色标签 = 新增控制信号或位宽变化（<code>×</code> 表示无关项）。

## 目录

| # | 指令 | 主题 | 关键路径结论 |
|---|---|---|---|
| 01 | <code>addi</code> | I 型算术立即数：把“立即数当操作数” | 不比 lw 长 · 675ps |
| 02 | <code>ori</code> | 逻辑立即数：为什么必须新增 ZeroImm 与扩展控制 | 不比 lw 长 · 675ps |
| 03 | <code>j</code> | J 型无条件跳转：PCJump 拼接与 PC 入口 MUX | 不影响关键路径 · ≈325ps |
| 04 | <code>bne</code> | 条件不等分支：最小改动复用 Zero | 不比 lw 长 · ≈700ps |
| 05 | <code>lui</code> | 加载高 16 位：拼接而不是符号扩展 | 不比 lw 长 · 675ps |
| 06 | <code>jal</code> | 函数调用：一条指令两处写状态 | 不比 lw 长 · max≈325ps |
| 07 | <code>jr</code> | 寄存器跳转：RD1 接回 PC，还要防 opcode 撞车 | 不比 lw 长 · ≈475ps |
| 08 | <code>sll</code> | 移位指令：shamt 字段接进 ALU | 不比 lw 长 · 675ps |
| 09 | <code>lwinc</code> | 自定义指令①：一条指令写两个寄存器 | 关键路径不变 · 925ps；+4 支路 650ps |
| 10 | <code>swi</code> | 自定义指令②：基址+变址寻址写内存 | 不比 lw 长 · ≈880ps |


---

## 01 · addi — I 型算术立即数：把“立即数当操作数”

<code>op = 001000₂（0x08）</code> ｜ <code>addi $t0, $t1, 0x1234</code> ｜ <code>0x21281234</code> ｜ **不比 lw 长 · 675ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 001000 |
| <code>rs</code> | 25:21 | $t1=9 |
| <code>rt</code> | 20:16 | $t0=8 目标 |
| <code>imm</code> | 15:0 | 0x1234 |

**位宽**：6 + 5 + 5 + 16 = 32 位；addi 的 rt 是**目标**，rd 字段不存在（它就是 imm 的一部分）

    R[rt] ← R[rs] + SignExt(imm16)；PC ← PC + 4

基础通路已有 rs 读出、符号扩展、ALU 加法与 ALU 结果写回，**数据通路零新增**，只需主译码器识别 <code>op=001000</code> 并给出正确的 7 个控制信号。

最大的坑：addi 的 <code>Instr[5:0]</code> 是立即数的低 6 位，**不是 funct**。所以 ALUOp 必须给 <code>00</code>（主译码器直接定 ADD），绝不能给 <code>10</code>，否则 ALU 译码器会去读那 6 位“假 funct”。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![addi 数据通路改造](配图/q01_addi_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc | Branch | MemWrite | MemtoReg | ALUOp |
|---|---|---|---|---|---|---|---|
| lw　<code>100011</code> | 1 | 0 | 1 | 0 | 0 | 1 | 00 |
| sw　<code>101011</code> | 0 | × | 1 | 0 | 1 | × | 00 |
| beq　<code>000100</code> | 0 | × | 0 | 1 | 0 | × | 01 |
| R-type　<code>000000</code> | 1 | 1 | 0 | 0 | 0 | 0 | 10 |
| **addi**　<code>001000</code> | **1** | **0** | **1** | **0** | **0** | **0** | **00** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD |
| 01 | × | 110 | SUB（beq） |
| 10 | 100000 | 010 | add |
| 10 | 100010 | 110 | sub |
| 10 | 100100 | 000 | and |
| 10 | 100101 | 001 | or |
| 10 | 101010 | 111 | slt |

> addi **不新增 ALU 译码行**：复用 <code>ALUOp=00 → 010</code> 这一行，Funct 填 ×。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　PC → IM → 寄存器堆读 RD1／SignExt → ALUSrc MUX → ALU → MemtoReg MUX → 寄存器堆写回；**不访问数据存储器**。

> **逐段延时**：30(PCQ) + 250(IM) + 150(RFread) + 200(ALU) + 25(MUX) + 20(setup) = **675ps**
>
> **结论**：675ps < lw 的 925ps：**不比 lw 长**（省掉了 250ps 的数据存储器读）。关键路径仍由 lw 决定，时钟周期不变。


**结论标签**：不比 lw 长 · 675ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. I 型先认清字段：op 认 addi，**rt 是目标**、rs 是源，rd 位置其实是立即数——RegDst 必须给 0。
2. 立即数先符号扩展再进 ALU：ALUOp 直接给 <code>00</code> 锁死加法，绝不能给 <code>10</code> 去看“假 funct”。
3. 写回走 ALU 结果：ALUSrc=1、MemtoReg=0；Branch=MemWrite=0，不碰 PC 与数据内存。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 02 · ori — 逻辑立即数：为什么必须新增 ZeroImm 与扩展控制

<code>op = 001101₂（0x0D）</code> ｜ <code>ori $t0, $t1, 0x8000</code> ｜ <code>0x35288000</code> ｜ **不比 lw 长 · 675ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 001101 |
| <code>rs</code> | 25:21 | $t1 |
| <code>rt</code> | 20:16 | $t0 目标 |
| <code>imm</code> | 15:0 | 0x8000（无符号） |

**位宽**：6 + 5 + 5 + 16 = 32 位；逻辑立即数按<b>无符号</b>解释，这是与 addi 的根本区别

    R[rt] ← R[rs] OR ZeroExt(imm16)；PC ← PC + 4；ZeroImm = {16'b0, imm[15:0]}

三处改造，缺一不可：

- **新增零扩展单元** ZeroImm = {16'b0, imm[15:0]}。
- **ALUSrc 由 1 位扩为 2 位**，MUX 由 2:1 变 3:1：<code>00=RD2，01=SignImm，10=ZeroImm</code>。
- **ALU 译码器新增一行**：ALUOp=<code>11</code>（原来的空闲编码）→ ALUControl=<code>001</code> OR，Funct=×。

为什么不能直接用 SignImm？当 imm=0x8000 时，SignExt 得 0xFFFF8000，与 rs 相或后高 16 位全变 1，结果 0xFFFF8000，而正确答案是 0x00008000。**符号/零扩展选错，逻辑运算会整片污染**。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![ori 数据通路改造](配图/q02_ori_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc[1:0] | Branch | MemWrite | MemtoReg | ALUOp |
|---|---|---|---|---|---|---|---|
| lw　<code>100011</code> | 1 | 0 | 01 | 0 | 0 | 1 | 00 |
| sw　<code>101011</code> | 0 | × | 01 | 0 | 1 | × | 00 |
| beq　<code>000100</code> | 0 | × | 00 | 1 | 0 | × | 01 |
| R-type　<code>000000</code> | 1 | 1 | 00 | 0 | 0 | 0 | 10 |
| **ori**　<code>001101</code> | **1** | **0** | **10** | **0** | **0** | **0** | **11** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD |
| 01 | × | 110 | SUB |
| 10 | 100000 | 010 | add |
| 10 | 100010 | 110 | sub |
| 10 | 100100 | 000 | and |
| 10 | 100101 | 001 | or |
| 10 | 101010 | 111 | slt |
| **11** | **×** | **001** | **ori → OR** |

> 必须新增最后一行：<code>ALUOp=11</code> 是“立即数逻辑”分类，直接给 001，**不看 Funct**。原 10 行继续只服务 R 型。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　与 addi 相同：PC → IM → 寄存器堆 → ALUSrc MUX（3:1）→ ALU → MemtoReg MUX → 写回；不访问数据存储器。

> **逐段延时**：30 + 250 + 150 + 200 + 25 + 20 = **675ps**（若把 3:1 MUX 实现为两级 2:1，则约 700ps）
>
> **结论**：仍 **短于 lw 的 925ps**。新增的一档 MUX 只增加几十 ps，远小于数据存储器读的 250ps；关键路径仍由 lw 决定。


**结论标签**：不比 lw 长 · 675ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. ori 的立即数必须**零扩展**：高 16 位补 0；用 SignImm 会把 0x8000 扩成 0xFFFF8000。
2. 一个 ALUSrc 位不够用：扩成 2 位，把 ALUSrc MUX 变 3:1（00=RD2，01=SignImm，10=ZeroImm）。
3. ALUOp 用空闲编码 <code>11</code>，译码器新增 11→001 OR；立即数指令一律不看 funct。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 03 · j — J 型无条件跳转：PCJump 拼接与 PC 入口 MUX

<code>op = 000010₂（0x02）</code> ｜ <code>j 0x00400020</code> ｜ <code>0x08100008</code> ｜ **不影响关键路径 · ≈325ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 000010 |
| <code>target</code> | 25:0 | 0x00100008（字地址） |

**位宽**：6 + 26 = 32 位；target 是<b>字地址</b>，硬件里要左移 2 位变字节地址

    PC ← {PCPlus4[31:28], target[25:0], 2'b00}；PCPlus4 ← PC + 4 照常计算

三件套：

- 主译码器新增 <code>Jump</code> 输出（op=000010 时为 1）。
- 新增 **PCJump 拼接**：target 左移 2 位得 28 位，再取 PC+4 的高 4 位拼成 32 位，低 2 位补 0。
- PC 入口 MUX 增一档：先由 <code>PCSrc=Branch·Zero</code> 在 PC+4/PCBranch 中选，再由 Jump 选 PCJump（也可直接做成 3:1）。

注意：虽然 j 不写寄存器、不访存，但 **PCPlus4 的加法器不能停**——PCJump 的高 4 位正是从 PCPlus4 取的。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![j 数据通路改造](配图/q03_j_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc | Branch | MemWrite | MemtoReg | ALUOp | Jump |
|---|---|---|---|---|---|---|---|---|
| lw | 1 | 0 | 1 | 0 | 0 | 1 | 00 | 0 |
| sw | 0 | × | 1 | 0 | 1 | × | 00 | 0 |
| beq | 0 | × | 0 | 1 | 0 | × | 01 | 0 |
| R-type | 1 | 1 | 0 | 0 | 0 | 0 | 10 | 0 |
| **j**　<code>000010</code> | **0** | **×** | **×** | **0** | **0** | **×** | **××** | **1** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD |
| 01 | × | 110 | SUB |
| 10 | 按 funct | 000/001/010/110/111 | R 型 |

> j 不使用 ALU 结果，ALUOp 填 ×（或 00）即可，**ALU 译码表不新增行**。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　j 只改“下一条指令在哪”：PC → IM → 取 Instr[25:0] →（连线左移 2 位）→ 拼接 → PC 入口 MUX → PC。

> **逐段延时**：30(PCQ) + 250(IM) + 25(MUX) + 20(PC setup) ≈ **325ps**
>
> **结论**：远短于 lw 的 925ps，**不成为新的关键路径**；时钟周期仍由 lw 决定。


**结论标签**：不影响关键路径 · ≈325ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. J 型 26 位是**字地址**：先左移 2 位变 28 位，再拼 PC+4 的最高 4 位，低 2 位补 00。
2. Jump 只加到 PC 入口 MUX：RegWrite=MemWrite=0，不写寄存器、不写内存、也不改 ALU。
3. PC+4 加法器不能停：PCJump 的高 4 位要从 PCPlus4 取，拼接的两段都必须有效。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 04 · bne — 条件不等分支：最小改动复用 Zero

<code>op = 000101₂（0x05）</code> ｜ <code>bne $t0, $t1, -4</code> ｜ <code>0x1509FFFC</code> ｜ **不比 lw 长 · ≈700ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 000101 |
| <code>rs</code> | 25:21 | $t0 |
| <code>rt</code> | 20:16 | $t1 |
| <code>imm</code> | 15:0 | 0xFFFC = −4 |

**位宽**：格式与 beq 完全相同，只是 opcode 换成 000101

    if (R[rs] ≠ R[rt]) PC ← PCBranch else PC ← PCPlus4；PCBranch = PCPlus4 + (SignExt(imm)<<2)

“最小改动”的正确姿势：

- ALU 照旧做减法（ALUOp=<code>01</code> → 110），**Zero 的含义仍是“两数相等”**，完全复用。
- 只在 Zero 到与门之间插一个 **XOR 门**，新增 1 位控制 <code>BNE</code>：
<code>PCSrc = Branch ∧ (Zero ⊕ BNE)</code>。
- beq 令 BNE=0，bne 令 BNE=1，其他指令 Branch=0 不受影响。

不要复制一个 ALU、也不要再加比较器：Zero 已经有了，只差“取反与否”这一个选择。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![bne 数据通路改造](配图/q04_bne_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc | Branch | MemWrite | MemtoReg | ALUOp | BNE |
|---|---|---|---|---|---|---|---|---|
| beq　<code>000100</code> | 0 | × | 0 | 1 | 0 | × | 01 | 0 |
| lw / sw / R-type | — | — | — | 0 | — | — | 00/10 | 0 |
| **bne**　<code>000101</code> | **0** | **×** | **0** | **1** | **0** | **×** | **01** | **1** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 01 | × | 110 | SUB（beq / bne） |
| 00 | × | 010 | ADD |
| 10 | 按 funct | — | R 型 |

> ALU 译码表**一行都不加**：bne 复用 <code>01 → 110 SUB</code>。变的只是 Zero 之后的门电路。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　分支路径：PC → IM → 寄存器堆 → ALU(SUB) → Zero → XOR → AND → PC 入口 MUX → PC。

> **逐段延时**：30 + 250 + 150 + 200 + 25 + 20 ≈ 675ps，再加 XOR/AND 门约 20~50ps ≈ **700~725ps**
>
> **结论**：仍远小于 lw 的 925ps；**不比 lw 长**，关键路径不变。bne 自身比 beq 多一个 XOR 门延时。


**结论标签**：不比 lw 长 · ≈700ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. bne 的 ALU 仍做减法：ALUOp 给 <code>01</code>（译码出 110 SUB），Zero=1 表示“相等”。
2. 别复制 ALU：只在 Zero 后插一个 XOR 门 + 新增 BNE 控制位，<code>PCSrc=Branch·(Zero⊕BNE)</code>。
3. Branch 照样给 1，分支目标公式、SignImm<<2、加法器全部与 beq 共用，BNE=0 就退化为 beq。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 05 · lui — 加载高 16 位：拼接而不是符号扩展

<code>op = 001111₂（0x0F）</code> ｜ <code>lui $t0, 0xDEAD</code> ｜ <code>0x3C08DEAD</code> ｜ **不比 lw 长 · 675ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 001111 |
| <code>rs</code> | 25:21 | 00000 固定 |
| <code>rt</code> | 20:16 | $t0 目标 |
| <code>imm</code> | 15:0 | 0xDEAD |

**位宽**：6 + 5 + 5 + 16 = 32 位；结果 = {imm[15:0], 16'b0}，等价于 imm << 16

    R[rt] ← {imm[15:0], 16'b0}；PC ← PC + 4

lui 的本质是“把 16 位放到高半字”：

- 新增拼接单元 <code>{imm[15:0], 16'b0}</code>（也可写成 SignImm<<16，但左移会丢掉扩展出来的高位，本质仍是拼接）。
- ALUSrc 扩 2 位，新档 <code>10</code> 选这个 32 位值。
- MIPS 规范规定 lui 的 rs 恒为 00000，于是 RD1 = R[0] = 0；ALU 用 **OR**（ALUOp=11→001）即可得到结果。若不想依赖这条约定，也可把拼接值旁路 ALU 直送写回 MUX。

用 SignImm 直接写回会错：imm=0xDEAD 会被扩成 0xFFFFDEAD。lui 只拼低 16 位，高 16 位由 imm 填充。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![lui 数据通路改造](配图/q05_lui_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc[1:0] | Branch | MemWrite | MemtoReg | ALUOp |
|---|---|---|---|---|---|---|---|
| lw / sw | — | — | 01 | 0 | — | — | 00 |
| beq | 0 | × | 00 | 1 | 0 | × | 01 |
| R-type | 1 | 1 | 00 | 0 | 0 | 0 | 10 |
| **lui**　<code>001111</code> | **1** | **0** | **10** | **0** | **0** | **0** | **11** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD |
| 01 | × | 110 | SUB |
| 10 | 按 funct | 000/001/010/110/111 | R 型 |
| **11** | **×** | **001** | **lui → OR** |

> 新增 <code>ALUOp=11 → 001 OR</code> 一行（Funct=×）；与 ori 共用同一编码，属于“立即数逻辑”类。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　与 addi 同形：PC → IM → 寄存器堆 → ALUSrc MUX（选拼接值）→ ALU(OR) → MemtoReg MUX → 写回；不访存。

> **逐段延时**：30 + 250 + 150 + 200 + 25 + 20 = **675ps**
>
> **结论**：**不比 lw 长**：少了数据存储器读，拼接只是连线、不增加门延时；关键路径仍是 lw。


**结论标签**：不比 lw 长 · 675ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. lui 就是 <code>{imm[15:0], 16'b0}</code>：立即数占高 16 位，低 16 位补 0，**绝不做符号扩展**。
2. rs 规范为 00000 ⇒ R[0]=0，所以 ALU 用 OR（ALUOp=11→001）即可；写回 rt、MemtoReg=0、RegDst=0。
3. 要动的是 ALUSrc：位数扩成 2 位、MUX 变 3:1，新档 10 接拼接值——不要只改 ALUControl 就交卷。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 06 · jal — 函数调用：一条指令两处写状态

<code>op = 000011₂（0x03）</code> ｜ <code>jal 0x00400020</code> ｜ <code>0x0C100008</code> ｜ **不比 lw 长 · max≈325ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 000011 |
| <code>target</code> | 25:0 | 0x00100008 |

**位宽**：J 型格式；但 jal 的语义比 j 多一条写回：R[31] ← PC+4

    R[31] ← PC+4；PC ← {PCPlus4[31:28], target[25:0], 2'b00}

jal 一次完成两件事，硬件也要两条路：

- **跳转**：与 j 完全相同的 Jump 信号、PCJump 拼接与 PC 入口 MUX 新增档。
- **链接**：写 <code>$31</code>。1 位 RegDst 只有 rt/rd 两档，必须扩成 2 位：<code>00=rt，01=rd，10=5'd31</code>。
- **写回值**：1 位 MemtoReg 只有 ALUResult/ReadData，必须扩成 2 位：<code>00=ALUResult，01=ReadData，10=PCPlus4</code>，并把 PC+4 的线接到写回 MUX。

踩分点：写 $31 和写 PC 是两条独立通路；只加 Jump 忘了链接，或只加链接忘了跳转，都会丢一半分。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![jal 数据通路改造](配图/q06_jal_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst[1:0] | ALUSrc | Branch | MemWrite | MemtoReg[1:0] | ALUOp | Jump |
|---|---|---|---|---|---|---|---|---|
| lw | 1 | 00 | 1 | 0 | 0 | 01 | 00 | 0 |
| sw | 0 | × | 1 | 0 | 1 | × | 00 | 0 |
| beq | 0 | × | 0 | 1 | 0 | × | 01 | 0 |
| R-type | 1 | 01 | 0 | 0 | 0 | 00 | 10 | 0 |
| **jal**　<code>000011</code> | **1** | **10** | **×** | **0** | **0** | **10** | **××** | **1** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD |
| 01 | × | 110 | SUB |
| 10 | 按 funct | — | R 型 |

> jal 不用 ALU 结果（ALUOp=××），ALU 译码表不新增行；关键在写地址与写回源的选择。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　两条相关路径：① 跳转 PC → IM → 拼接 → MUX → PC；② 链接 PC+4 → 写回 MUX → $31 的 WD3。

> **逐段延时**：① 30 + 250 + 25 + 20 ≈ 325ps；② 30(PCQ) + 200(+4) + 25(MUX) + 20(setup) = **275ps**
>
> **结论**：两条都远短于 lw 的 925ps：**不比 lw 长**，关键路径仍由 lw 决定，时钟周期不变。


**结论标签**：不比 lw 长 · max≈325ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. jal 两件事：<code>$31 ← PC+4</code> 与 <code>PC ← 跳转目标</code>，写回和跳转两条通路都要画出来。
2. 1 位不够用：RegDst 扩 2 位（10 选 $31），MemtoReg 扩 2 位（10 选 PCPlus4），并新增 Jump 与 PC MUX 档位。
3. 跳转算法与 j 完全相同：{PCPlus4[31:28], target, 2'b00}；RegWrite=1 别忘了开。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 07 · jr — 寄存器跳转：RD1 接回 PC，还要防 opcode 撞车

<code>op = 000000，funct = 001000₂（0x08）</code> ｜ <code>jr $ra</code> ｜ <code>0x03E00008</code> ｜ **不比 lw 长 · ≈475ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 000000 |
| <code>rs</code> | 25:21 | $ra=31 |
| <code>rt</code> | 20:16 | 0 |
| <code>rd</code> | 15:11 | 0 |
| <code>shamt</code> | 10:6 | 0 |
| <code>funct</code> | 5:0 | 001000 |

**位宽**：R 型格式，但 funct=001000 表示 jr；rt/rd/shamt 必须为 0

    PC ← R[rs]；不写寄存器、不写内存

两个“活”点：

- **数据通路**：把 RD1 接到 PC 入口 MUX 的第 3 档（不左移、不拼接、不过 ALU）。
- **译码陷阱**：jr 的 opcode 与 R 型同为 000000。主译码器原来只看 Op[5:0]，会把 jr 当成 R 型（误开 RegWrite、误选 rd）。必须给它增加 <code>Funct[5:0]</code> 输入（或加一级辅助译码），识别 <code>Funct=001000</code> 后输出 <code>JR=1、RegWrite=0</code>。

这是“整章最容易丢分”的细节：同 opcode 的扩展指令，主译码器必须同时看 funct。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![jr 数据通路改造](配图/q07_jr_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc | Branch | MemWrite | MemtoReg | ALUOp | JR |
|---|---|---|---|---|---|---|---|---|
| R-type　<code>000000</code> | 1 | 1 | 0 | 0 | 0 | 0 | 10 | 0 |
| lw / sw / beq | — | — | — | — | — | — | 00/01 | 0 |
| **jr**　<code>000000 / 001000</code> | **0** | **×** | **×** | **0** | **0** | **×** | **××** | **1** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 10 | 001000（不送 ALU 译码） | — | jr 由主译码器截获 |
| 10 | 其他 funct | — | R 型 |

> jr 不使用 ALU，ALUOp 填 ×× 即可，ALU 译码表不新增行；但主译码器必须新增 Funct 输入。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　PC 更新路径：PC → IM → 寄存器堆读 RD1 → PC 入口 MUX → PC。

> **逐段延时**：30 + 250 + 150(RFread) + 25(MUX) + 20(setup) ≈ **475ps**
>
> **结论**：远短于 lw 的 925ps：**不比 lw 长**。它是一种很短的“寄存器间接跳转”。


**结论标签**：不比 lw 长 · ≈475ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. jr 的 opcode 也是 000000：主译码器必须**同时看 Funct=001000**，否则会误当 R 型写回。
2. 目标地址直接取 RD1（R[rs]），不左移、不拼接、不过 ALU，只在 PC 入口 MUX 多接一档。
3. RegWrite=0、MemWrite=0：jr 不改任何寄存器与内存；JUMP 类指令都不产生 ALU 结果。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 08 · sll — 移位指令：shamt 字段接进 ALU

<code>op = 000000，funct = 000000₂（0x00）</code> ｜ <code>sll $t0, $t1, 4</code> ｜ <code>0x00094100</code> ｜ **不比 lw 长 · 675ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 000000 |
| <code>rs</code> | 25:21 | 00000 固定 |
| <code>rt</code> | 20:16 | $t1 数据 |
| <code>rd</code> | 15:11 | $t0 目标 |
| <code>shamt</code> | 10:6 | 4 |
| <code>funct</code> | 5:0 | 000000 |

**位宽**：R 型格式；rs 固定 0，移位量在 shamt[4:0]，数据在 rt，目标在 rd

    R[rd] ← R[rt] << shamt；PC ← PC + 4

三个新增：

- **shamt 支路**：shamt 只有 5 位，零扩展成 32 位（{27'b0, shamt}）后送到 ALU 的 B 口。
- **ALUSrc 扩 2 位**，新档 <code>10=ZeroExt(shamt)</code>；注意 sll 与 R 型同 opcode，**主译码器必须读 Funct 才能知道要选 shamt**（否则 R 型全都误选）。
- **ALU 内加左移器**：ALUControl 新增 <code>100=SLL</code>（原 011/100/101 为空闲码），ALU 译码器新增 <code>10+000000 → 100</code> 一行。

移位数据来自 RD2（rt），不是 RD1（rs）；rs 字段固定 0，若把 RD1 接进移位器，结果永远是 0。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![sll 数据通路改造](配图/q08_sll_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc[1:0] | Branch | MemWrite | MemtoReg | ALUOp |
|---|---|---|---|---|---|---|---|
| lw / sw | — | — | 01 | 0 | — | — | 00 |
| beq | 0 | × | 00 | 1 | 0 | × | 01 |
| R-type（add 等） | 1 | 1 | 00 | 0 | 0 | 0 | 10 |
| **sll**　<code>000000 / 000000</code> | **1** | **1** | **10** | **0** | **0** | **0** | **10** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD |
| 01 | × | 110 | SUB |
| 10 | 100000 | 010 | add |
| 10 | 100010 | 110 | sub |
| 10 | 100100 | 000 | and |
| 10 | 100101 | 001 | or |
| 10 | 101010 | 111 | slt |
| **10** | **000000** | **100** | **sll** |

> 新增一行 <code>10 + 000000 → 100（SLL）</code>。注意 funct=000000 与“没有 funct”的错觉：它确实是一个有效 funct 编码。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　与 R 型同形：PC → IM → 寄存器堆 → ALUSrc MUX（选 shamt）→ ALU（左移）→ MemtoReg MUX → 写回。

> **逐段延时**：30 + 250 + 150 + 200 + 25 + 20 = **675ps**（ALU 统一按 200ps 计，含移位器）
>
> **结论**：**不比 lw 长**，与 R 型等长；桶形移位器在 ALU 内部，不额外串一个长部件。


**结论标签**：不比 lw 长 · 675ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. sll 的数据来自 rt（RD2），目标在 rd；rs 固定 0，别把 RD1 接进移位器。
2. shamt 只有 5 位：零扩展成 32 位后走 ALUSrc 新档 <code>10</code>，ALUControl 新增 <code>100=SLL</code>。
3. opcode=0 时主译码器必须看 Funct；ALU 译码器新增 <code>funct=000000→100</code> 一行，两个译码器都要改。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 09 · lwinc — 自定义指令①：一条指令写两个寄存器

<code>op = 011000₂（0x18，占用未定义编码）</code> ｜ <code>lwinc $t0, 4($t1)</code> ｜ <code>0x61280004</code> ｜ **关键路径不变 · 925ps；+4 支路 650ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 011000 自定义 |
| <code>rs</code> | 25:21 | $t1 基址/自增 |
| <code>rt</code> | 20:16 | $t0 目标 |
| <code>imm</code> | 15:0 | 4 |

**位宽**：I 型格式；语义 = 读内存 + 同时把基址寄存器加 4

    R[rt] ← Mem[R[rs] + SignExt(imm16)]；R[rs] ← R[rs] + 4；PC ← PC + 4

一条指令、两个寄存器目标，硬件必须“多一个写口”：

- **寄存器堆第二写端口**：A4 直接接 <code>rs[25:21]</code>（只有 lwinc 用它，无需 MUX），WD4 接 RD1+4，WE4 由新控制 <code>RegWrite2</code> 驱动。
- **新增 +4 加法器**：输入直接取 RD1（旧值），输出 WD4；它与 ALU→数据存储器的路径并行，不与 ALU 抢。
- 原有写口不变：RegWrite=1、RegDst=0、MemtoReg=1 写 rt；ALUOp=00 算地址，MemWrite=0。

必须写明冲突规则：若 rs==rt，两个写口会在同一沿写同一寄存器。工程上可规定“该编码非法（Unda-fined）”，或定义写口优先级并在译码时检测。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![lwinc 数据通路改造](配图/q09_lwinc_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc | Branch | MemWrite | MemtoReg | ALUOp | RegWrite2 |
|---|---|---|---|---|---|---|---|---|
| lw | 1 | 0 | 1 | 0 | 0 | 1 | 00 | 0 |
| sw | 0 | × | 1 | 0 | 1 | × | 00 | 0 |
| beq | 0 | × | 0 | 1 | 0 | × | 01 | 0 |
| R-type | 1 | 1 | 0 | 0 | 0 | 0 | 10 | 0 |
| **lwinc**　<code>011000</code> | **1** | **0** | **1** | **0** | **0** | **1** | **00** | **1** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD（算地址） |
| 01 | × | 110 | SUB |
| 10 | 按 funct | — | R 型 |

> 地址仍是 rs+SignExt(imm)，ALU 译码表不新增行：<code>ALUOp=00 → 010 ADD</code>。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　访存路径与 lw 完全相同（925ps 不变）；新增的 +4 支路从 RD1 分叉，与 ALU→DM 并行。

> **逐段延时**：lw 路径 = **925ps**；+4 路径 = 30 + 250 + 150 + 200(+4 加法器) + 20 = **650ps**
>
> **结论**：**不比 lw 长**：+4 加法器在 650ps 前就稳定，早于 925ps 的写沿，可安全写入第二端口。


**结论标签**：关键路径不变 · 925ps；+4 支路 650ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. lwinc = 两条写回：rt ← Mem[rs+SignExt(imm)]，rs ← rs+4，同一拍完成，一条指令写两个寄存器。
2. 访存地址照走 ALU→DM；rs+4 用**独立 +4 加法器**从 RD1 取旧值并行算，不要挤占 ALU 的第二功能。
3. 寄存器堆加第二写端口（A4=rs、WD4=RD1+4、WE4=RegWrite2），主译码器新增 RegWrite2；写明 rs==rt 的冲突规则。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 10 · swi — 自定义指令②：基址+变址寻址写内存

<code>op = 011001₂（0x19，占用未定义编码）</code> ｜ <code>swi $t0, $t1, $t2</code> ｜ <code>0x65285000</code> ｜ **不比 lw 长 · ≈880ps**

### ① 指令格式（32 位字段）与 RTL 语义

| 字段 | 位段 | 本例题值 / 含义 |
|---|---|---|
| <code>op</code> | 31:26 | 011001 自定义 |
| <code>rs</code> | 25:21 | $t1 基址 |
| <code>rt</code> | 20:16 | $t0 写数据 |
| <code>rd</code> | 15:11 | $t2 变址 |
| <code>shamt</code> | 10:6 | 0 |
| <code>funct</code> | 5:0 | 0 |

**位宽**：借用 R 型布局：rs=基址，rt=写数据，rd=变址；shamt/funct 填 0

    Mem[R[rs] + R[rd]] ← R[rt]；PC ← PC + 4

“基址+变址”需要三个寄存器值同拍可用：

- **寄存器堆第三读端口**：A=rd[15:11] → RD3（原有两个读口不够：RD1=rs、RD2=rt 已经各有用途，而 rt 是写数据，不能再当变址）。
- **ALU 的 B 口 3:1**：<code>00=RD2，01=SignImm，10=RD3</code>；ALUOp=00 固定 ADD，算出 <code>rs+rd</code>。
- **写内存**：MemWrite=1、RegWrite=0；DM 的 WD 仍接 RD2（rt），**不能**被新 MUX 换掉。

常见丢分：把 rd 当成写回目标（RegDst=1）去写寄存器；swi 只写内存，不写寄存器堆。

### ② 数据通路改造（红色 = 本题新增 / 修改）

![swi 数据通路改造](配图/q10_swi_datapath.svg)

> 深灰为基础单周期数据通路；**红色**为本题新增/修改的连线、MUX、门电路与位宽标注；带 <code>00/01/10</code> 的红色档位是扩展后的选择编码。

### ③ 主译码器 / ALU 译码器增量真值表

**主译码器**

| 指令 | RegWrite | RegDst | ALUSrc[1:0] | Branch | MemWrite | MemtoReg | ALUOp |
|---|---|---|---|---|---|---|---|
| lw | 1 | 0 | 01 | 0 | 0 | 1 | 00 |
| sw | 0 | × | 01 | 0 | 1 | × | 00 |
| beq | 0 | × | 00 | 1 | 0 | × | 01 |
| R-type | 1 | 1 | 00 | 0 | 0 | 0 | 10 |
| **swi**　<code>011001</code> | **0** | **×** | **10** | **0** | **1** | **×** | **00** |

> 加粗单元格 = 本题新增或改写的取值；<code>×</code> = 无关项（不影响规定的状态变化）。 表中的 2 位列（<code>ALUSrc[1:0]</code> / <code>RegDst[1:0]</code> / <code>MemtoReg[1:0]</code>）是扩展后的编码，基准行已按新编码折算：原 1 位的 0/1 对应 00/01。

**ALU 译码器**

| ALUOp | Funct[5:0] | ALUControl | 运算 |
|---|---|---|---|
| 00 | × | 010 | ADD（地址） |
| 01 | × | 110 | SUB |
| 10 | 按 funct | — | R 型 |

> 地址加法复用 <code>ALUOp=00 → 010</code>，不新增 ALU 译码行；新增的是 ALU 的 B 口档位，不是 ALU 功能。

### ④ 关键路径影响：是否比 lw 更长？

**关键路径**　与 sw 同形，只是地址多一个源：PC → IM → 寄存器堆（RD1=rs，RD3=rd）→ ALUSrc MUX（选 RD3）→ ALU(ADD) → DM 写。

> **逐段延时**：30 + 250 + 150 + 200 + 250(DM 写) ≈ **880ps**（无写回 MUX 与寄存器 setup）
>
> **结论**：与 lw 同数量级，**不比 lw 长**（按课件参数）；关键路径仍由 lw 的 925ps 决定。


**结论标签**：不比 lw 长 · ≈880ps

### ⑤ 考场黑笔手画踩分点（3 条口诀）

1. swi 三个字段分工：rs=基址、rd=变址、rt=写数据；地址=RD1+RD3，需要寄存器堆第三读端口。
2. ALU 的 B 口由 2 档扩 3 档（新档 10=RD3）；MemWrite=1、RegWrite=0，写数据仍从 RD2 直送 DM。
3. ALUOp 给 00 固定加法；别把 rd 当写回目标，也别把 WD 换成 RD3——写进内存的是 rt。

> 考场写法：先写 RTL 语义 → 画红色增量 → 列控制信号 → 一句话结论“不比 lw 长 / 长 xx ps”。

---

## 附：来源与使用说明

- 章节笔记：<code>笔记/章节笔记/第七章 CPU设计/第七章.md</code>（控制信号总表、ALU 译码表、925ps 参数）。
- 交互版：同目录 <code>单周期MIPS指令扩展专题.html</code>（自测折叠、进度条、错题筛选、A4 横向打印）。
- 配图：<code>配图/q01_addi_datapath.svg</code> … <code>配图/q10_swi_datapath.svg</code>，均为同一视图框（1280×740）的独立矢量图，可直接单独打印。
- 打印建议：A4 横向；Markdown 导出 PDF 时请开启“嵌入图片/保留 SVG”。
