# 巴赫 WTC 律制估计

本项目参考 van Kranenburg & Bisschop (ISMIR 2025) 的数据驱动方法：从 WTC 乐谱中提取和声与旋律音程的统计分布，定义度量律制偏离纯律程度的损失函数，在 alpha（五度收窄量）空间中搜索最优律制。

## 环境配置

```bash
# Python 依赖
pip install -r requirements.txt

# 音频渲染（macOS）
brew install fluid-synth
```

依赖项：`music21`（乐谱解析）、`scipy`（全局优化）、`numpy`、`mido`、`pytest`。

## 快速开始

### 1. 运行优化

```bash
# 默认：同时跑 T_just + T_all，并排对比
python scripts/optimize_tuning.py

# 只跑一个目标集
python scripts/optimize_tuning.py --targets just

# 加入调性色彩约束，打破平均律的均摊优势
python scripts/optimize_tuning.py --lambda-color 0.1

# 调高五度惩罚 + 更多迭代
python scripts/optimize_tuning.py --lambda-fifth 10 --maxiter 1000
```

约 60–90 秒后输出：

- 五种历史律制（equal / lehman2 / werckmeister3 / kirnberger3 / vallotti）的评分、M3 方差
- T_just 与 T_all 的预设排名对比、最优 cent 值和 alpha 并排对比
- 调性色彩统计（M3 方差 spread）
- 结果自动保存为 `data/scl/optimized_v1_just.scl` 和 `data/scl/optimized_v1_all.scl`

主要参数：

| 参数 | 默认 | 说明 |
|------|------|------|
| `--targets` | `both` | `just` / `all` / `both` |
| `--lambda-fifth` | 1.0 | 五度边界惩罚权重 |
| `--lambda-color` | 0.1 | 调性色彩惩罚权重（0=禁用） |
| `--maxiter` | 500 | DE 最大迭代次数 |
| `--seed` | 42 | 随机种子（固定 seed 可复现） |

### 2. 试听优化结果

```bash
# 优化结果
python scripts/render.py --midi data/midi/wtc1p1.mid \
        --scl data/scl/optimized_v1_just.scl \
        --soundfont data/soundfonts/Shin_Harpsichord.sf2 \
        --output data/output/wtc1p1_just.wav --a4 415
```

### 3. 重建音程统计数据（可选）

```bash
python scripts/rebuild_paper.py
```

从 `bach-wtc/kern/` 的 96 个 `.krn` 乐谱出发，按 ISMIR 2025 论文方法重新提取和声与旋律音程，生成新的 CSV 文件供分析模块加载。

---

## 优化方法

### alpha 参数化

一个律制由 12 个 **alpha** 值定义——每个五度比纯五度（701.96¢）收窄的量。五度按照五度圈排列：C→G→D→A→E→B→F#→C#→G#→D#→A#→F→C。

12 个 alpha 必须满足闭合约束，这意味着只有 11 个 alpha 是自由参数——第 12 个由约束推出。

损失函数

$$L(\alpha) = L_{\text{data}} + \lambda_{\text{fifth}} \cdot P_{\text{fifth}} + \lambda_{\text{color}} \cdot P_{\text{color}}$$

| 项 | 公式 | 作用 |
|---|------|------|
| L_data | $\sum w_i \cdot \min_{t \in T[s_i]}(c_i - t)^2$ | 让音程尽量靠近纯律目标 |
| P_fifth | $\sum_j \max(0, 696 - f_j)^2 + \max(0, f_j - 705)^2$ | 防止出现狼五度 |
| P_color | $\max(0, 10 - s)^2 + \max(0, s - 50)^2$ | 保持调性色彩（$s$ = M3 方差） |

### 音程目标集合的选择

通过 `--targets` 参数切换（默认 `just`）：

| | T_just | T_all |
|---|---|---|
| 目标数 | 17 | 37 |
| 来源 | 五度律纯律（5-limit just intonation） | 论文 Table 1 全部 |
| 历史依据 | 有（Barbour, Lindley） | 混杂 Pythagorean、纯律、七音限、十三音限 |
| 最优 preset | equal (82.24) | kirnberger3 (17.78) |
| 优化结果 | 近乎平均律，无狼五度 | Kirnberger 型，出现 3 个狼五度 |

**T_just 目标集**（`--targets just`，默认）：

| 半音距离 | 音程 | 目标音分（比例） |
|---------|------|-----------------|
| 1 | m2 | 111.73 (16/15) |
| 2 | M2 | 203.91 (9/8), 182.40 (10/9) |
| 3 | m3 | 315.64 (6/5) |
| 4 | M3 | 386.31 (5/4), 407.82 (81/64) |
| 5 | P4 | 498.04 (4/3) |
| 6 | A4/d5 | 590.22 (45/32), 609.78 (64/45) |
| 7 | P5 | 701.96 (3/2) |
| 8 | m6 | 813.69 (8/5) |
| 9 | M6 | 884.36 (5/3), 905.87 (27/16) |
| 10 | m7 | 996.09 (16/9), 1017.60 (9/5) |
| 11 | M7 | 1088.27 (15/8) |

### 优化算法

`scipy.optimize.differential_evolution`——无需梯度的全局优化器，适合 `min`-over-targets 产生的不可微损失面。搜索空间为 11 维 alpha 单纯形。V1 包含三项：L_data（音程拟合）、P_fifth（五度边界）、P_color（调性色彩，可选）。

### P_color：调性色彩约束

纯靠 L_data + P_fifth，T_just 下优化器会塌缩到近乎平均律——因为 L² 惩罚下"均匀分摊误差"数学上最优。但 well temperament 的核心特征恰是**各调可用但不必同色**。

P_color 通过约束 M3 方差来打破均摊优势。对每个 tuning 计算 12 个调的大三度音分值，取方差：

```text
spread = Var(M3_C, M3_C#, ..., M3_B)
P_color = [max(0, spread_min - spread)]² + [max(0, spread - spread_max)]²
```

边界 ∈ [10, 50]，覆盖历史 well temperament 的典型范围：

| 律制 | M3 方差 |
|------|--------|
| equal | 0 |
| lehman2 | 19.1 |
| werckmeister3 | 36.3 |
| vallotti | 35.7 |
| kirnberger3 | 47.9 |

用 `--lambda-color 0.1` 即可打破平均律垄断——优化器会主动偏离纯均分策略，进入 M3 方差 ≥ 15 的 well temperament 区域。这是一个双边约束：既防止塌缩成平均律（方差太小），也防止出现极端调性分化（方差太大）。

---

## 数据流水线

```
bach-wtc/kern/*.krn (96 个文件, WTC I & II 完整)
        │
        ▼
scripts/rebuild_paper.py      ← ISMIR 2025 提取方法：
        │                        chordify，和弦内所有音对，
        │                        beatStrength 强拍加权，
        │                        min-duration 旋律权重
        ▼
harmonic_intervals_paper.csv  ← 93,739 行
melodic_intervals_paper.csv   ← 74,135 行
        │
        ▼
src/analysis/extract.py       ← 加载 → 聚合 → 12×12 W 矩阵
        │
        ▼
src/optimize/                 ← 损失函数 + DE 搜索 → 最优 Tuning
```

两种提取方法可通过 `analyze_corpus(method=...)` 切换：

| 方法 | 和声音程 | 权重 |
|------|---------|------|
| `paper`（默认） | 和弦内所有音对 | beatStrength × quarterLength |
| `member3`（旧版） | 低音→上方音 | quarterLength |

---

## 项目结构

```
src/
  tuning/         Tuning 数据结构，alpha↔cents 转换，Scala 文件 I/O，历史预设
  analysis/       加载音程 CSV → W[root_pc, semitone_distance] 矩阵
  optimize/       损失函数，alpha 约束，DE 优化器，预设评分
  audio/          MIDI 改律（分通道音高弯音），WAV 渲染
scripts/
  optimize_tuning.py   运行优化管线，自动保存 .scl
  render.py            MIDI + 律制 → WAV
  rebuild_paper.py     从 .krn 乐谱重建音程统计 CSV（ISMIR 2025 方法）
  rebuild_csvs.py      从 .krn 乐谱重建音程统计 CSV（member3 旧版方法）
  make_presets.py      重新生成内置预设的 Scala .scl 文件
  balance_wav.py       修复 SoundFont 立体声偏音问题
data/
  midi/           WTC MIDI 文件
  soundfonts/     羽管键琴 SoundFont (.sf2)
  scl/            ~5400 个 Scala 律制文件（档案 + 内置预设 + 优化结果）
  output/         渲染的 WAV 文件
bach-wtc/kern/    Humdrum **kern 谱面（WTC I & II, 96 个文件）
others/           小组成员贡献（音程统计、文献等）
tests/            53 个单元测试
```

4. 
