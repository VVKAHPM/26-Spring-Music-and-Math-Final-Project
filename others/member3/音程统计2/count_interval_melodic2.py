from music21 import converter, interval, chord
from collections import Counter
import csv

filelist = [
    [f'wtc1_fugue{i}.krn' for i in range(1, 25)],
    [f'wtc1_prelude{i}.krn' for i in range(1, 25)],
    [f'wtc2_fugue{i}.krn' for i in range(1, 25)],
    [f'wtc2_prelude{i}.krn' for i in [1, 2, 3, 4, 6, 8, 9, 10, 15, 16, 18, 19, 20, 22, 23, 24]]
]

with open("melodic_intervals_without_merge.csv", "w", newline = '') as f:

    writer = csv.writer(f)

    # 表头
    writer.writerow([
        'file',
        'part',
        'start_pitch',
        'end_pitch',
        'interval',
        'duration'
    ])

    for group in range(4):
        
        for filename in filelist[group]:

            # 读取 krn 文件
            score = converter.parse('wtc_scores/' + filename)
            mode = ''

            # 统计器
            counter = Counter()

            # 遍历声部
            for part_idx, part in enumerate(score.parts):

                # 提取音符（不含休止符）
                notes = list(part.recurse().notes)

                # 至少两个音
                if len(notes) < 2:
                    continue    

                # 相邻音统计
                for i in range(len(notes) - 1):

                    n1 = notes[i]
                    n2 = notes[i + 1]
                    
                    # 当前音持续时间
                    dur = n1.duration.quarterLength

                    # 取最高音
                    if (type(n1) == chord.Chord):
                        n1 = n1.sortAscending().pitches[-1]
                    if (type(n2) == chord.Chord):
                        n2 = n2.sortAscending().pitches[-1]

                    # 计算旋律音程
                    iv = interval.Interval(n1, n2)

                    # 构造统计 key
                    key = (
                        part_idx,        # 声部编号
                        n1.name,      # 前音
                        n2.name,     # 后音
                        iv.directedSimpleName,         # 简单音程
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
                    k[3],
                    k[4]
                ])
            