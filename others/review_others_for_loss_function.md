# others 文件夹资料审阅：对损失函数与最优律制搜索的启发

本文整理 `others/` 文件夹中组员材料对本项目后续“设计损失函数、搜索最优律制”的帮助。结论先说在前面：最直接可用的是 member3 的原始音程统计数据；member4 已经做出一个损失函数雏形，但其 Excel 数据存在严重的时值导入问题，结果暂时不能直接采信；member1 收集的 ISMIR 2025 论文是最值得借鉴的方法模板，尤其是“144 音程权重矩阵 + 多目标纯音程集合 + 五度边界惩罚 + 全局优化”的框架。

## 一、总体结论

对我们当前任务最有帮助的材料有三类：

1. `others/member3/音程统计2/`  
   已经提供 WTC 的旋律音程和和声音程统计，包括音名拼写、音程名、时值权重。这可以直接作为构造损失函数中权重矩阵 `W` 的基础。

2. `others/member4/巴赫“平均律作品集”律制分析v1/`  
   已经尝试把“出现越多的音程应越协和”写成损失函数，并比较 Equal / Werckmeister III / Kirnberger III / Vallotti。但其 `interval_count_new.xlsx` 中存在 Excel 自动日期转换导致的时值失真，因此“Kirnberger III 最优”的结论需要重新计算验证。

3. `others/member1/KEYBOARD TEMPERAMENT ESTIMATION FROM SYMBOLIC DATA- A CASE STUDY ON BACH’S WELL-TEMPERED CLAVIER(1).pdf`  
   这篇 ISMIR 2025 论文与我们的研究思路高度接近：从符号乐谱统计音程出现权重，再用优化算法寻找最适合该语料的键盘律制。它给出了一套比 member4 更完整的损失函数设计。

较不直接但仍有参考价值的材料：

- `others/member5/不同律制音差的计算/不同律制音差的计算.md` 提供 Werckmeister III、Kirnberger III、Vallotti 的音分和比例推导，可用于校验 preset，但其中历史来源与具体参数仍应回到 Barbour、Lindley、Scala 等可靠来源核对。
- `others/member2/Lehman文献标注版(1).pdf` 对 Lehman 方案有历史讨论价值，但 Lehman 的标题页螺旋解读争议较大，若要写入论文，需要谨慎区分“可作为候选律制”与“已被证明为巴赫原律制”。

## 二、member3 音程统计数据：最适合直接进入模型

member3 的 `README.md` 说明了四份主要 CSV：

- `harmonic_intervals.csv`
- `harmonic_intervals_without_merge.csv`
- `melodic_intervals.csv`
- `melodic_intervals_without_merge.csv`

其中和声音程字段为：

```text
file, bass, upper, interval, duration
```

旋律音程字段为：

```text
file, part, start_pitch, end_pitch, interval, duration
```

这些字段足以构造我们需要的事件表：

```text
event = (file, low_or_start_pitch, high_or_end_pitch, interval_name, duration)
```

再映射为：

```text
root pitch class
target pitch class
interval class
duration weight
piece key
```

### 数据规模

我检查到的数据规模如下：

```text
harmonic_intervals.csv                 6104 行数据，覆盖 77 个文件
harmonic_intervals_without_merge.csv   8688 行数据，覆盖 77 个文件
melodic_intervals.csv                 17477 行数据，覆盖 88 个文件
melodic_intervals_without_merge.csv   27404 行数据，覆盖 88 个文件
```

注意：member3 的曲谱文件共有 88 个 `.krn`，但和声统计只覆盖 77 个文件，缺少：

```text
wtc1_prelude1.krn
wtc1_prelude7.krn
wtc1_prelude12.krn
wtc1_prelude16.krn
wtc1_prelude18.krn
wtc1_prelude19.krn
wtc1_prelude23.krn
wtc1_prelude24.krn
wtc2_prelude3.krn
wtc2_prelude16.krn
wtc2_prelude19.krn
```

原因很可能与这些 prelude 中大量分解和弦、同时发声音程少有关。对 WTC 来说这不是小问题，因为分解和弦在听觉上仍暗示和声。后续若要更严谨，应补一个“近同时/延续和声”的统计方式，例如把持续中的声部、踏板式延音或短时间窗口内的分解和弦也纳入 harmonic weight。

### 音程分布

和声音程按时值排序，最重要的音程大致为：

```text
m3, P5, M3, M6, P4, m6, m7, M2, d5, A4, M7, m2
```

其中 member4 第一版只选了：

```text
m3, M3, P4, P5, m6, M6
```

这覆盖了和声统计中约 75% 的时值，是一个合理的第一版。但被排除的 `m7`、`M2`、`d5/A4` 加起来仍不小，后续最好不要简单丢弃，而是给它们多个可接受目标比例。

### pitch spelling 问题

member3 数据保留了音名拼写，例如：

```text
B-
E-
C##
B--
```

这很重要，因为 WTC 中 D# 与 E- 在音乐语义上不同。但是标准 12 键键盘最终只有一个黑键，因此损失函数中要区分两个层面：

1. 输入统计时保留 spelling，用于判断音程名和调性语境。
2. 实际律制评分时映射到 12 个键位，因为键盘不能给 D# 和 E- 两个不同频率。

这也意味着不能用简单字符串拼接再 `split("-")` 处理音名，因为 Humdrum/music21 数据里降号本身就是 `-`。

## 三、member4 损失函数雏形：思路可继承，数据要重算

member4 的核心假设是：

> 乐谱中出现次数或持续时间越多的音程，应该越接近协和比例；若某律制让这些常用音程偏离纯律目标太远，就不太可能是适合 WTC 的律制。

它的损失函数可以概括为：

```text
loss = Σ duration * | temperament_interval - just_interval |
```

候选律制包括：

```text
Equal Temperament
Werckmeister III
Kirnberger III
Vallotti
```

目标音程包括：

```text
m3 = 6/5
M3 = 5/4
P4 = 4/3
P5 = 3/2
m6 = 8/5
M6 = 5/3
```

这一思路非常适合作为 baseline。它的优点是简单、可解释、容易和历史律制比较。

但我检查到一个关键问题：`interval_count_new.xlsx` 存在 Excel 自动日期转换。原始 CSV 中的分数时值如：

```text
17/6
11/6
```

在 Excel 中被读成了日期序列值，例如：

```text
46190
46332
```

我在表中看到 181 行 `duration > 1000`，这在四分音符计时的音程时值里明显不合理。例如：

```text
wtc1_prelude6.krn,D,F,m3,17/6
```

被 Excel 版本变成约 `46190`。这会把少数行的权重放大上万倍，严重改变损失函数结果。因此 member4 得出的：

```text
Kirnberger III 最优
```

暂时不能直接作为结论引用。

我用 member3 原始 CSV、正确解析分数时值后，按 member4 的六类目标音程重算了一版简单 harmonic loss，结果为：

```text
equal          weighted MAE ≈ 10.756 cents
werckmeister3  weighted MAE ≈ 11.138 cents
kirnberger3    weighted MAE ≈ 11.254 cents
vallotti       weighted MAE ≈ 11.184 cents
```

这说明一个重要事实：如果损失函数只奖励常用音程接近纯律目标，结果可能反而偏向平均律。这不是 member4 的想法没用，而是说明损失函数还缺少其他音乐学约束，例如调性色彩、五度边界、历史 well temperament 结构等。

## 四、ISMIR 2025 论文详解

论文题目：

```text
Keyboard Temperament Estimation from Symbolic Data:
A Case Study on Bach's Well-Tempered Clavier
```

作者：

```text
Peter van Kranenburg
Gerben Bisschop
```

会议：

```text
Proceedings of the 26th International Society for Music Information Retrieval Conference, 2025
```

这篇论文的研究目标与我们非常接近：给定一批键盘作品的符号乐谱，寻找一个 12 键键盘律制，使乐曲中实际出现的音程尽量接近可接受的纯音程比例。

它的定位不是历史证明，而是计算模型：

> 如果只根据作品中的音程使用情况来估计，一个怎样的键盘律制最适合这批作品？

这句话对我们很重要。模型得到的是“适合作品的律制”，不等于“巴赫实际使用的律制”。二者之间存在识别问题：巴赫的写作本身可能已经适应了某个律制，因此从作品反推律制并不是单向因果。

### 1. 律制表示

论文把律制表示为 12 维音分向量：

```text
p = (p0, p1, ..., p11)
```

其中：

```text
p0 = 0
```

代表 C，其余维度代表 C#, D, ..., B 相对 C 的音分值。任意两个键之间的音程大小为：

```text
c_i = (p_k - p_j) mod 1200
```

这和本项目中的 `Tuning.cents` 基本一致。区别在于：论文直接在 12 个 pitch-class cents 上优化，而我们的项目已经设计了 `alpha` 参数化，即五度收缩向量：

```text
alpha[i] = 第 i 个五度比纯五度收窄的音分数
```

在历史 well temperament 问题上，`alpha` 比直接优化 cents 更合适，因为它天然对应“如何分配毕达哥拉斯音差”这一音乐学问题。

### 2. 语料表示：144 种音程权重

论文将语料压缩成 144 种可能音程的加权出现率：

```text
12 个根音 × 12 个键盘半音距离 = 144 个 interval bins
```

他们记一个音程为：

```text
I[j, k]
```

其中 `j` 是根音键位，`k` 是键盘半音距离。例如：

```text
I[0, 5]  = 以 C 为根的 5 半音音程，通常对应纯四度
I[7, 2]  = 以 G 为根的 2 半音音程，通常对应大二度
```

这个设计对我们很有用。我们的 `src/analysis/` 未来也可以输出类似矩阵：

```text
W[root_pc, semitone_distance]
```

如果要按调性分析，还可以扩展为：

```text
W[key, root_pc, semitone_distance]
```

### 3. 音程统计：旋律 + 和声

论文同时统计两类音程：

1. 和声音程  
   使用 `music21.chordify()` 把乐谱切成同时发声的和弦片段。每当任意声部发生变化，就形成一个新的 slice。然后统计该和弦中所有 distinct ascending intervals。

2. 旋律音程  
   对每个声部统计相邻音之间的音程。

每个音程事件有两个权重：

```text
weight = duration_weight * beat_strength_weight
```

其中 duration weight 反映音符或和弦片段持续时间；beat strength weight 反映节拍位置的重要性。一个经过音式的 16 分音符，与终止式强拍上的长和弦，听觉重要性显然不同。

这比 member3 当前统计多了一层 beat strength。我们的实现路线可以分两步：

1. 第一版只使用 member3 已有的 `duration`。
2. 第二版回到 `.krn` 或 music21 score，补上 beat strength。

最后，论文会把所有 weighted occurrence rates 归一化：

```text
Σ r_i = 1
```

这样不同语料规模之间可以比较损失值。

### 4. 目标音程集合：不是只有一套纯律

这是论文比 member4 更成熟的地方。

member4 第一版因为某些音程有多种可接受比例，于是干脆忽略了大二度、小七度、三全音等。但 ISMIR 论文的做法是：保留这些音程，并给每个半音距离设置一组可接受目标比例。

论文使用两套 target set：

```text
Tall  = 所有可接受的简单整数比目标
Tjust = 五限纯律中的目标
```

例如：

```text
大二度可以接近 9/8  = 203.91 cents
大二度也可以接近 10/9 = 182.40 cents
```

大三度也不只一种：

```text
5/4   = 386.31 cents
81/64 = 407.82 cents
```

因此，对于某个实际音程 `c_i`，它不强行比较唯一目标，而是比较最近的可接受目标：

```text
min_t |c_i - t|
```

这给我们的启发是：不应该简单丢弃复杂音程。对于 `M2`、`m7`、`A4/d5`，可以建立多个 target，然后取最近值。

### 5. 基础损失函数

论文的基础损失是加权均方误差：

```text
L_MSE(p) = Σ_i r_i * [ min_{t in T_x,s} |c_i - t| ]^2
```

其中：

- `r_i` 是第 `i` 个音程在语料中的加权出现率；
- `c_i` 是当前律制下该音程的音分；
- `T_x,s` 是该半音距离 `s` 对应的目标集合；
- `x` 可以是 `all` 或 `just`，即使用 `Tall` 或 `Tjust`。

这个损失函数的直觉很清楚：

> 作品中越常出现的音程，如果离可接受比例越远，惩罚越大。

注意他们用的是平方误差，而 member4 用的是绝对误差。平方误差会更强烈惩罚少数特别糟糕的音程，因此更容易避免极端难听音程；但如果没有额外边界，也可能为了整体三度更好而牺牲某个五度。

### 6. 纯音程奖励项

论文不只惩罚偏差，还加入了一个“纯音程奖励”：

```text
R_pure = α_i * exp(-β * min_t |c_i - t|)
```

这个奖励只有在最近目标属于 `Tjust` 时生效。它的作用是：当某个音程已经接近五限纯律比例时，鼓励优化器继续把它“吸附”到纯比例上。

完整损失写成：

```text
L(p) = Σ_i r_i * ( [min_t |c_i - t|]^2 - R_pure )
```

论文中设置：

```text
α_i = 10
β = 2
```

作者也承认这些参数没有完整搜索，只是选择了合理值。对我们来说，这提示：如果加入 reward，最终论文里必须说明参数选择依据，不能让它显得像调参调出来的结论。

### 7. 五度边界惩罚：避免 wolf fifth

这篇论文最重要的经验之一是：只用纯音程目标优化，会出现 wolf fifth。

为此他们加入五度边界惩罚：

```text
P7 = γ * Σ_j (1 - exp(-δ * v_j))
```

其中 `v_j` 是第 `j` 个五度越界的音分数。例如规定五度不能低于 696 cents，若某个五度是 691 cents，则：

```text
v_j = 5
```

论文设置：

```text
γ = 100
δ = 1
```

加入边界惩罚后：

```text
L_bounded(p) = L(p) + P7
```

他们在 WTC 实验中使用过五度边界：

```text
696 cents <= fifth <= 705 cents
```

这对我们非常关键。因为 well temperament 的核心不是让所有三度尽量纯，而是在所有调可用的前提下分配五度误差。没有五度边界，优化器可能为了常用三度给出历史上不可接受的狼五度。

### 8. 优化算法

由于损失函数里有：

```text
min_t
```

所以它不是连续可导函数。论文没有用普通梯度下降，而用了三种全局启发式优化：

```text
Basin Hopping
Differential Evolution
Dual Annealing
```

实验结论大致是：

- Differential Evolution 速度最快；
- Dual Annealing 稳定性较好；
- Basin Hopping 表现相对较弱。

对我们项目而言，如果引入 `scipy`，可以优先从 `differential_evolution` 开始。更重要的是，我们应在 `alpha` 空间中优化，而不是直接在 12 个 cents 中优化。

### 9. 合成数据验证

论文先用两个合成语料验证方法：

```text
CC   = 模拟 C major 作品，并包含属调、下属调、关系小调转调
Cuni = 144 种音程均匀分布
```

`CC` 的生成还参考了 Krumhansl-Kessler pitch profiles，并设定调性比例大致为：

```text
40% tonic
30% dominant
20% subdominant
20% relative minor
```

然后作者把优化结果与 Scala scale archive 中约 1500 个 12 音律制比较。结果显示，他们的优化方法能找到比 Scala 中现有律制 loss 更低的解。

但这里也暴露出问题：在 `Cuni + Tall` 情况下，优化结果会出现一个很窄的 wolf fifth。这说明“数学上最小 loss”不一定是“音乐上可用律制”。因此五度边界惩罚不是装饰项，而是必要项。

### 10. WTC 实验结果

论文把完整 WTC 作为 case study，先评估 Scala 中已有律制，再用优化算法直接估计最优律制。

已有 Scala 律制评估结果：

1. 使用 `Tall` 且不限制五度时，得分最高的是 Kirnberger 1766 相关变体。  
   这些变体通常有一个非常窄的五度，约 680 cents，严格来说接近 wolf fifth。

2. 使用 `Tall` 且限制五度在 696 到 705 cents 时，得分较好的是 Herbert Kelletat 相关方案。

3. 使用 `Tjust` 时，结果接近平均律。

论文自己的优化结果：

```text
Tall, unbounded:
  一个窄狼五度在 G 附近，C 和 A 附近有 schismatic fifth

Tall, bounded:
  类似 Kelletat，收缩五度分布在 F, C, G, D, A 一带

Tjust:
  几乎是平均律，只保留 D 和 A 两个纯五度
```

这个结果特别值得我们借鉴：如果目标集合太窄，只使用五限纯律目标，优化会偏向平均律；如果目标集合较宽但不限制五度，会出现 wolf fifth；只有加入合理五度边界后，结果才更接近历史 well temperament。

### 11. 历史讨论

论文认为其结果支持重新关注 Kirnberger / Kelletat 一类方案。它并没有声称“巴赫一定使用 Kirnberger”，而是说：在他们的损失函数和 WTC 语料下，Kirnberger 相关方案表现突出。

论文也提到历史上的争议：

- Kirnberger 是 Bach 的学生，后人因此常把 Kirnberger 的不平均律与 Bach 联系起来。
- Marpurg 等人则曾主张 Bach 更接近所谓 equal temperament。
- 19 世纪后，“Kirnberger”这个名称有时泛指一族不平均律，而非唯一固定方案。
- Kelletat 在 1960 年代提出 Bach 可能使用 Kirnberger 相关律制。
- Lehman 后来从 WTC 标题页螺旋图案解释 Bach 律制，但争议较大。

因此，这篇论文的历史结论应谨慎表述为：

> 数据驱动模型使 Kirnberger/Kelletat 相关候选律制值得重新比较，但不能单独证明 Bach 的实际调律。

## 五、对我们损失函数的建议

结合 member3、member4 和 ISMIR 论文，我建议我们不要直接照搬任何一个已有方案，而是建立如下版本：

```text
L(alpha) =
  Σ_i r_i * ρ( min_t |c_i(alpha) - t| )
  - λ_pure * R_pure(alpha)
  + λ_fifth * P_fifth(alpha)
  + λ_shape * P_historical_shape(alpha)
  - λ_color * R_key_color(alpha)
```

其中：

### 1. 数据项

```text
Σ_i r_i * ρ( min_t |c_i(alpha) - t| )
```

来自 member3 的音程统计。第一版可以只用和声音程，第二版加入旋律音程，第三版加入 beat strength。

`ρ` 可以先用平方误差：

```text
ρ(x) = x^2
```

这样能更重罚极端不协和音程。

### 2. 多目标 target set

不要只使用：

```text
m3, M3, P4, P5, m6, M6
```

建议建立类似 ISMIR 的 target table，让 `M2`、`m7`、`A4/d5` 等也进入模型：

```text
M2: 9/8, 10/9
m7: 16/9, 9/5
A4/d5: 45/32, 64/45, 7/5 等可讨论目标
```

对每个事件取最近目标：

```text
min_t |c_i - t|
```

### 3. 五度边界惩罚

必须加入。可先使用：

```text
696 <= fifth <= 705
```

作为参考范围，再根据历史律制调整。也可以在 alpha 空间中写成：

```text
0 <= alpha_i <= upper_bound
```

因为：

```text
fifth_i = pure_fifth - alpha_i
```

若禁止偏宽五度，则：

```text
alpha_i >= 0
```

若禁止过窄五度，则：

```text
alpha_i <= pure_fifth - lower_bound
```

### 4. 历史形状约束

我们的优势是已有 alpha 参数化。可以加入：

```text
sum(alpha) = PYTHAGOREAN_COMMA
```

并偏好历史上常见的 well temperament 形状：

- 大部分五度接近纯五度；
- 少数连续五度承担主要收缩；
- 不出现极端孤立 wolf fifth；
- 可以比较 Werckmeister III、Vallotti、Kirnberger III、Lehman/Kelletat 等候选 alpha 模式。

### 5. 调性色彩奖励

单纯逼近纯律会偏向平均律，而平均律的问题是调性色彩消失。可以加入一个温和的 key color reward，例如基于 12 个大三度大小的方差：

```text
R_key_color = bounded_variance(major_thirds)
```

但必须设上下限，避免为了制造色彩而得到过于极端的远关系调。

## 六、下一步实现建议

建议按以下顺序推进：

1. 写一个 `src/analysis/interval_inventory.py`  
   从 member3 CSV 或 `.krn` 文件生成：

   ```text
   W[root_pc, semitone_distance]
   ```

2. 写一个 `src/optimize/loss.py`  
   实现：

   ```text
   interval_loss
   pure_reward
   fifth_penalty
   alpha_shape_penalty
   key_color_reward
   ```

3. 先做候选律制评分  
   对现有 presets：

   ```text
   equal
   werckmeister3
   kirnberger3
   vallotti
   ```

   用同一套 loss 打分，作为 baseline。

4. 再做 alpha 搜索  
   第一版可用随机搜索或 differential evolution。若不想马上加 scipy，也可以先做约束随机采样：

   ```text
   alpha_i >= 0
   sum(alpha_i) = PYTHAGOREAN_COMMA
   ```

5. 最终报告中谨慎措辞  
   优化结果应称为：

   ```text
   best-fitting temperament under our model
   ```

   而不是：

   ```text
   Bach's actual temperament
   ```

## 七、可引用的谨慎结论

目前可以写入项目报告的结论大致是：

> 组员提供的音程统计数据可以作为数据驱动损失函数的基础。member4 的损失函数雏形验证了“以常用音程偏离纯律目标作为损失”的可行性，但其 Excel 汇总表存在时值导入错误，暂不能采信其候选律制排名。ISMIR 2025 的 van Kranenburg 与 Bisschop 论文提供了更完整的建模框架：将语料表示为 144 种键盘音程的加权出现率，使用多个可接受整数比作为目标，最小化实际音程与最近目标的加权均方误差，并通过纯音程奖励和五度边界惩罚避免不现实解。该框架启发我们在 alpha 五度收缩空间中构造损失函数，并额外加入历史形状约束与调性色彩项。

