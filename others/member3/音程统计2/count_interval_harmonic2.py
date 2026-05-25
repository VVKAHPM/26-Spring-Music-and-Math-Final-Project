from music21 import converter, interval
from collections import Counter
import csv

filelist = [
    [f'wtc1_fugue{i}.krn' for i in range(1, 25)],
    [f'wtc1_prelude{i}.krn' for i in range(1, 25)],
    [f'wtc2_fugue{i}.krn' for i in range(1, 25)],
    [f'wtc2_prelude{i}.krn' for i in [1, 2, 3, 4, 6, 8, 9, 10, 15, 16, 18, 19, 20, 22, 23, 24]]
]

with open("harmonic_intervals_without_merge.csv", "w", newline = '') as f:

    writer = csv.writer(f)

    # 表头
    writer.writerow([
        'file',
        'bass',
        'upper',
        'interval',
        'duration'
    ])

    for group in range(4):
        
        for filename in filelist[group]:

            # 读取 krn 文件
            score = converter.parse('wtc_scores/' + filename)
            mode = ''

            # 压缩为纵向和弦流
            reduction = score.chordify()

            # 统计器
            counter = Counter()

            # 遍历所有和弦事件
            for chord in reduction.recurse().getElementsByClass('Chord'):

                # 至少需要两个音
                if len(chord.notes) < 2:
                    continue

                # 当前和弦持续时间
                dur = chord.duration.quarterLength

                # 最低音（bass）
                bass = chord.bass()

                # 遍历其它上方音
                for upper in chord.notes:

                    # 跳过 bass 本身
                    if upper == bass:
                        continue

                    # 计算音程
                    iv = interval.Interval(bass, upper)
                    if iv.simpleName == 'P1':
                        continue
                    # 构造统计 key
                    key = (
                        # bass.pitch.name,      # 基音
                        # upper.pitch.name,     # 上方音
                        bass.name,      # 基音
                        upper.name,     # 上方音
                        iv.simpleName,         # 简单音程
                        dur
                    )

                    # 按时值加权
                    counter[key] += 1

            # 输出结果
            for k, v in counter.items():
            #     print(k, v)
                writer.writerow([
                    filename,
                    k[0],
                    k[1],
                    k[2],
                    k[3]
                ])
            