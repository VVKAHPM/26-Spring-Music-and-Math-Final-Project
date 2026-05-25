# 损失函数设计说明

本文整理本项目后续 `src/optimize/` 模块所需的损失函数设计思路，目标是为“根据 WTC 语料估计一个最适合的键盘律制”提供一套可实现、可解释、且历史上较合理的建模方案。

需要先说明的是：模型优化得到的结果应表述为 **our model 下对该语料的 best-fitting temperament**，而不应直接表述为 “Bach 实际使用的律制”。这是因为作品的音程分布本身已经受到作曲家调性选择、和声语法与律制适应的共同影响。

## 1. 设计目标

我们希望损失函数同时满足以下几点：

1. 能利用 WTC 乐谱中的音程统计信息；
2. 能奖励作品中高权重音程接近历史上可接受的协和比例；
3. 不会为了少数三度更纯而产生不可接受的 wolf fifth；
4. 保留 well temperament 的历史特征，即 24 个调都可用，但不必完全同色；
5. 能自然地在本项目的 `alpha` 参数化中实现。

本项目不直接在 12 个音级的 cents 向量上优化，而是在五度收缩向量 `alpha` 上优化：

```text
alpha[i] = 第 i 个五度相对纯五度 701.955 cents 的收窄量
```

作为第一版的可选历史先验，可取：

```text
sum(alpha) = PYTHAGOREAN_COMMA
alpha[i] >= 0
```

这里 `alpha[i] >= 0` 表示“所有 tempering 通过收窄若干五度实现”。这不是数学上的硬性要求；若后续希望研究更一般的循环律制，也可以允许少量 `alpha[i] < 0`，即某些五度略宽于纯五度。

这种参数化更符合历史律制的描述方式，也更方便表达“误差如何沿五度圈分配”。

## 2. 数据表示

### 2.1 数据源：.krn 文件

本项目拥有 WTC I & II 完整的 **kern (.krn) 格式** 谱面文件（`bach-wtc/kern/`），共 96 个文件（每卷 24 首前奏曲 + 24 首赋格）。**.krn 天然保留音高拼写**（F# vs Gb、增四 vs 减五），不需要 MIDI + heuristic 的拼写推断。member3 此前在 `data/音程统计/wtc_scores/` 上完成了和声音程提取，输出在 `others/member3/音程统计2/harmonic_intervals.csv`。后续可在 `bach-wtc/kern/` 这一更完整的源上重新运行提取，格式为：

```
file,bass,upper,interval,duration
wtc1_fugue1.krn,F#,C,d5,2.125
wtc1_fugue1.krn,C,F#,A4,1.25
```

增四（A4）和减五（d5）已分开标注。后续 melody 和 beat-strength 加权可在此基础上逐步加入。

### 2.2 损失函数的统计单位

参考 ISMIR 2025 论文，损失函数使用的语料表示为：

```text
W[root_pc, semitone_distance]
```

其中：

- `root_pc` 为根音键位，取值 `0..11`；
- `semitone_distance` 为键盘上升半音数，取值 `1..11`；
- `W` 为归一化后的加权出现率。

### 2.3 为何不按拼写拆分母项

.krn 可以区分 A4 和 d5，但**键盘上 F# 和 Gb 是同一个键**——在 12 键物理约束下，`c_tritone(alpha)` 只有一个值。如果把 A4 和 d5 拆成两个独立的损失项：

```text
w_A4 * (c_tritone - 590.22)^2 + w_d5 * (c_tritone - 609.78)^2
```

两项会同时拉扯同一个参数。对于目标差 ~20 分的情况，论文的 `min` 策略反而更诚实：它承认键盘只有 12 个音的物理事实，让优化器根据三度、五度等更重要音程的约束来自然决定 tritone 的位置。

因此，**损失函数保持按 `semitone_distance` 分组，每组一个目标集合用 `min` 选取最近目标**。.krn 拼写信息用于：
1. 验证目标集合中哪些比例是真实相关的（例如确认 d5 确实出现，`64/45` 应留在集合中）；
2. 计算同一半音距离内各拼写的相对频率，这些频率反映在 `r_i` 中（即使它们共享同一个目标集合）。

### 2.4 权重来源

第一版直接使用 member3 和声音程统计的时值权重：

```text
r_i = duration_i / sum_j duration_j
```

后续可逐步扩展为：

```text
r_i = harmonic_duration_weight + eta * melodic_duration_weight
```

再进一步加入强拍权重（beat strength）。

## 3. 2025 论文的主要启发

`Keyboard Temperament Estimation from Symbolic Data: A Case Study on Bach's Well-Tempered Clavier` 提供了三个最重要的启发：

1. 不应只保留少数“最标准”的纯律音程，而应允许一个半音距离对应多个可接受目标比例；
2. 基础数据项可写为“实际音程到最近可接受目标的加权误差”；
3. 必须加入五度边界约束，否则优化器会倾向制造 wolf fifth。

这篇论文没有把“调性色彩”作为独立目标显式建模。若我们的研究问题不仅是“拟合作品音程分布”，还希望解释 well temperament 的音乐思想，则可以在论文框架基础上加入一个较温和的 key-color 约束项。

## 4. 推荐的损失函数结构

建议从如下总损失开始：

```text
L(alpha)
= L_data(alpha)
+ lambda_fifth * P_fifth(alpha)
+ lambda_color * P_color(alpha)
```

其中：

- `L_data`：数据拟合项，衡量作品中高权重音程与可接受目标比例的距离；
- `P_fifth`：五度边界惩罚，避免出现狼五度；
- `P_color`：调性色彩约束，避免结果塌缩成“几乎平均律”。

其中 `lambda_color` 应保持较小，只作为辅助约束，而不应压倒主要的数据项。

## 5. 数据拟合项

### 5.1 基本形式

对每个音程 bin `i`，记：

```text
c_i(alpha) = 当前律制下该音程的音分值
```

其与目标集合的距离定义为：

```text
d_i(alpha) = min_{t in T[s_i]} dist_cents(c_i(alpha), t)
```

其中：

- `s_i` 为该音程的半音距离；
- `T[s_i]` 为该半音距离对应的目标集合；
- `dist_cents` 为环形音分距离。

于是数据项定义为：

```text
L_data(alpha) = sum_i r_i * rho(d_i(alpha))
```

建议第一版取：

```text
rho(x) = x^2
```

即加权均方误差。原因是平方误差会更强惩罚极端糟糕的音程。

### 5.2 `min` 的非光滑性与替代方案

`d_i(alpha) = min_{t in T[s_i]} dist_cents(c_i(alpha), t)` 在最近目标切换时产生不可微的折痕。论文使用 Basin Hopping / Differential Evolution / Dual Annealing 三种无需梯度的全局优化方法避开了这个问题。

如果需要使用梯度方法，可替换为 soft-min：

```text
d_i(alpha) = -tau * log( sum_{t in T[s_i]} exp(-dist_cents(c_i(alpha), t) / tau) )
```

`tau → 0` 退化为硬 min，`tau` 较大时更平滑。对于 12 维问题，无梯度方法（如 scipy 的 Differential Evolution）已足够，第一版暂不需要处理平滑化。

### 5.3 为什么不用单一目标

`member4` 的第一版思路是：

```text
loss = sum duration * |temperament_interval - just_interval|
```

并只保留 `m3, M3, P4, P5, m6, M6` 等音程。这可以作为 baseline，但不适合作为最终版本，因为：

1. `M2`、`m7`、`d5/A4` 在历史上并非”没有合理目标”，而是往往有多个可接受比例；
2. 若只保留少数音程，模型容易被迫朝”平均而保守”的方向收缩；
3. 会丢失一部分 WTC 中真实有音乐意义的音程信息。

## 6. 目标音程集合

建议给每个半音距离设置一个候选目标集合，而不是只设置一个”标准纯律值”。可从以下简化版开始（对应论文的 `T_just` 子集）：

```text
1 semitone:  {16/15}
2 semitones: {9/8, 10/9}
3 semitones: {6/5}
4 semitones: {5/4, 81/64}
5 semitones: {4/3}
6 semitones: {45/32, 64/45}
7 semitones: {3/2}
8 semitones: {8/5}
9 semitones: {5/3, 27/16}
10 semitones:{16/9, 9/5}
11 semitones:{15/8}
```

其中半音距离 6 同时保留了 `45/32`（增四，≈590.22¢）和 `64/45`（减五，≈609.78¢）。尽管 .krn 可以区分 A4 和 d5 的拼写，但如第 2.3 节所述，键盘上二者是同一对物理琴键，律制只给一个 cent 值。`min` 策略在此处是合理的——优化器根据三度、五度等其他音程的约束决定 tritone 的最终位置，自动靠近两个目标中更近的那个。

这些集合并不一定是最终版本，但比”忽略复杂音程”更合理。后续如需写入正式报告，仍应回到 Barbour、Lindley、Scala archive 等可靠资料核验目标集合的历史合理性。

## 7. 五度边界惩罚

well temperament 的关键不是“局部三度尽量纯”，而是“所有调可用，且不出现不可接受的狼五度”。因此必须加入五度边界约束。

对第 `j` 个五度，定义：

```text
fifth_j(alpha) = 701.955 - alpha_j
```

参考 2025 论文，可先采用软边界：

```text
696 <= fifth_j <= 705
```

于是惩罚项可写为：

```text
P_fifth(alpha)
= sum_j [
    max(0, 696 - fifth_j(alpha))^2
  + max(0, fifth_j(alpha) - 705)^2
]
```

如果后续希望更接近历史 well temperament，也可以把上界收紧到几乎不允许偏宽五度，只保留“收窄若干五度”的方案。

## 8. 调性色彩约束

### 8.1 为什么需要这一项

2025 论文没有显式建模调性色彩，但对本项目而言，这是一个值得加入的扩展方向。

如果只要求“高频音程尽量接近纯律目标”，那么优化结果可能会趋向于：

```text
所有调都比较平均
```

这会削弱 well temperament 的一个核心特征：**各调都可用，但不必完全同色**。

因此，`P_color` 的目的不是“把调性差异做得越大越好”，而是避免结果塌缩成“近乎平均律”，同时也防止出现过强的极端调性分化。

### 8.2 推荐写法

建议将调性色彩写成一个双边约束，而不是单纯的奖励项。

对每个调 `k`，定义一个调性色彩分数：

```text
Color_k(alpha) = 该调中若干核心音程的平均失谐画像
```

例如可以只用：

- 主和弦大三度；
- 属和弦纯五度；
- 下属和弦相关三度；
- 终止中高频关键音程。

然后定义：

```text
spread(alpha) = variance_k(Color_k(alpha))
```

并写成：

```text
P_color(alpha)
= penalty_if_spread_too_small
+ penalty_if_spread_too_large
+ penalty_if_adjacent_keys_change_too_abruptly
```

其含义是：

- 方差太小：色彩被平均律式地抹平；
- 方差太大：调间差异过激，可能导致远关系调不可用；
- 相邻调跳变太大：不符合五度圈上渐变的听觉直觉。

第一版实现时，如果这部分太复杂，也可以先不加入，只在文档中保留为 V2 扩展项。

## 9. 一个可落地的分阶段方案

### V1：稳健 baseline

```text
L(alpha) = L_data(alpha) + lambda_fifth * P_fifth(alpha)
```

特点：

- 直接可实现；
- 可先用 member3 的和声音程统计；
- 可先对现有 presets 打分；
- 能避免明显不现实的 wolf fifth。

### V2：加入调性色彩的版本

```text
L(alpha)
= L_data(alpha)
+ lambda_fifth * P_fifth(alpha)
+ lambda_color * P_color(alpha)
```

特点：

- 将“调性色彩”纳入模型；
- 更适合在课程报告中讨论 “well temperament 的音乐思想”；
- 但也更需要谨慎说明参数与历史解释之间的关系。

## 10. 实现建议

建议按如下顺序推进实现：

1. 在 `src/analysis/` 中从 `bach-wtc/kern/` 的完整 .krn 集合生成 `W[root_pc, semitone_distance]`（12×11 矩阵，根音为 pitch class 0..11，半音距离 1..11）：
   - 将 bass/upper 的拼写名称映射为 pitch class（semitone_distance 无需拼写——增四和减五都是 6）；
   - 按 `root_pc × semitone_distance` 聚合 duration 权重并归一化；
2. 在 `src/optimize/loss.py` 中实现：
   - `interval_distance_to_targets`（含 `min` over targets）
   - `data_loss`
   - `fifth_penalty`
   - `color_penalty`（可后做）
3. 先对现有 preset 评分：
   - `equal`
   - `werckmeister3`
   - `kirnberger3`
   - `vallotti`
4. 再在 `alpha` 空间用 scipy 全局优化方法（Differential Evolution 或 Dual Annealing）搜索；
5. 最终报告中把结果表述为：

```text
the best-fitting temperament under our model
```

而不是：

```text
Bach's actual temperament
```

## 11. 当前结论

综合组员材料与 2025 论文，较合理的损失函数设计不是单一的“高频音程离纯律有多远”，而应至少包含：

1. 对作品中高权重音程的多目标加权拟合；
2. 对五度边界的约束；
3. 在研究需要时，对调性色彩的温和约束。

其中，最推荐的起点是：

```text
L(alpha) = L_data(alpha) + lambda_fifth * P_fifth(alpha)
```

再逐步扩展到 `P_color`。这样既便于实现，也能在方法论上与 2025 论文对话，同时保留本项目对调性色彩问题的关注。
