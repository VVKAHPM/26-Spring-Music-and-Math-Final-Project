import pandas as pd
import math

tonysytem=pd.read_excel('不同律制音分值.xlsx')
W_dic=dict(zip(tonysytem['音级'],tonysytem['Werckmeister III']))
K_dic=dict(zip(tonysytem['音级'],tonysytem['Kirnberger III']))
V_dic=dict(zip(tonysytem['音级'],tonysytem['Vallotti Temperament']))


def expand_enharmonics(note_map):
    """
    根据基础12音映射，生成包含所有等音（单升/降、重升/降）的完整字典。

    参数 note_map: 必须包含12个标准键（使用升号表示黑键）：
        'C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'
    """
    # 1. 提取标准顺序的值列表（半音上行，从C开始）
    standard_order = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    values = [note_map[k] for k in standard_order]

    # 2. 音名字母的自然半音位置（相对C=0）
    base_semitone = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

    # 3. 变音记号 → 半音偏移量
    acc_offset = {
        '': 0,
        '#': 1, 'b': -1,
        '##': 2, 'x': 2,  # 重升
        'bb': -2  # 重降
    }

    # 4. 需要生成的所有字母和所有变音记号组合
    letters = ['C', 'D', 'E', 'F', 'G', 'A', 'B']
    # 包含无记号、单升/降、重升/降（## 和 x 都代表重升，会生成两个键但值相同）
    accidentals = ['', '#', 'b', '##', 'bb', 'x']

    full_map = {}
    for letter in letters:
        for acc in accidentals:
            note_name = letter + acc
            offset = acc_offset[acc]
            # 计算半音位置（0~11）
            semitone = (base_semitone[letter] + offset) % 12
            full_map[note_name] = values[semitone]

    return full_map
W_dic=expand_enharmonics(W_dic);K_dic=expand_enharmonics(K_dic);V_dic=expand_enharmonics(V_dic)

def ideal_just_scale():
    """返回 C 大调 5-limit 纯律音阶 (C4=0 cents)"""
    ratios = {
        'C': 1/1,
        'D': 9/8,
        'E': 5/4,
        'F': 4/3,
        'G': 3/2,
        'A': 5/3,
        'B': 15/8,
        'C8': 2/1   # 高八度C（可用于检查八度纯度）
    }
    return {note: round(1200 * math.log2(r),2) for note, r in ratios.items()}


def equal_temperament_with_enharmonics():
    # 十二个半音位置的标准音名（使用升号表示黑键）
    semitone_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    # 自然音的半音位置
    natural_semitones = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    acc_offsets = {'': 0, '#': 1, 'b': -1, '##': 2, 'x': 2, 'bb': -2}

    et = {}
    for letter in natural_semitones:
        base = natural_semitones[letter]
        for acc, offset in acc_offsets.items():
            semitone = (base + offset) % 12
            note = letter + acc
            et[note] = semitone * 100  # 平均律，每个半音100音分
    return et



EQUAL_TEMPERAMENT_FULL = equal_temperament_with_enharmonics()

print(EQUAL_TEMPERAMENT_FULL)