import pandas as pd

'''硬编码部分'''
#律制：W,K,V为历史律制首字母，just为纯律(未使用），well-temper即平均律，pure为纯律中公认的比例
W_dic={'C': 0.0, 'C#': 90.225, 'Cb': 1092.18, 'C##': 192.18, 'Cbb': 996.09, 'Cx': 192.18, 'D': 192.18, 'D#': 294.135, 'Db': 90.225, 'D##': 390.225, 'Dbb': 0.0, 'Dx': 390.225, 'E': 390.225, 'E#': 498.045, 'Eb': 294.135, 'E##': 588.27, 'Ebb': 192.18, 'Ex': 588.27, 'F': 498.045, 'F#': 588.27, 'Fb': 390.225, 'F##': 696.09, 'Fbb': 294.135, 'Fx': 696.09, 'G': 696.09, 'G#': 792.18, 'Gb': 588.27, 'G##': 888.27, 'Gbb': 498.045, 'Gx': 888.27, 'A': 888.27, 'A#': 996.09, 'Ab': 792.18, 'A##': 1092.18, 'Abb': 696.09, 'Ax': 1092.18, 'B': 1092.18, 'B#': 0.0, 'Bb': 996.09, 'B##': 90.225, 'Bbb': 888.27, 'Bx': 90.225}
K_dic={'C': 0.0, 'C#': 90.225, 'Cb': 1088.269, 'C##': 193.157, 'Cbb': 996.09, 'Cx': 193.157, 'D': 193.157, 'D#': 294.135, 'Db': 90.225, 'D##': 386.314, 'Dbb': 0.0, 'Dx': 386.314, 'E': 386.314, 'E#': 498.045, 'Eb': 294.135, 'E##': 590.224, 'Ebb': 193.157, 'Ex': 590.224, 'F': 498.045, 'F#': 590.224, 'Fb': 386.314, 'F##': 696.578, 'Fbb': 294.135, 'Fx': 696.578, 'G': 696.578, 'G#': 792.18, 'Gb': 590.224, 'G##': 889.735, 'Gbb': 498.045, 'Gx': 889.735, 'A': 889.735, 'A#': 996.09, 'Ab': 792.18, 'A##': 1088.269, 'Abb': 696.578, 'Ax': 1088.269, 'B': 1088.269, 'B#': 0.0, 'Bb': 996.09, 'B##': 90.225, 'Bbb': 889.735, 'Bx': 90.225}
V_dic={'C': 0.0, 'C#': 94.135, 'Cb': 1090.225, 'C##': 196.09, 'Cbb': 1000.0, 'Cx': 196.09, 'D': 196.09, 'D#': 298.045, 'Db': 94.135, 'D##': 392.18, 'Dbb': 0.0, 'Dx': 392.18, 'E': 392.18, 'E#': 501.955, 'Eb': 298.045, 'E##': 592.18, 'Ebb': 196.09, 'Ex': 592.18, 'F': 501.955, 'F#': 592.18, 'Fb': 392.18, 'F##': 698.045, 'Fbb': 298.045, 'Fx': 698.045, 'G': 698.045, 'G#': 796.09, 'Gb': 592.18, 'G##': 894.135, 'Gbb': 501.955, 'Gx': 894.135, 'A': 894.135, 'A#': 1000.0, 'Ab': 796.09, 'A##': 1090.225, 'Abb': 698.045, 'Ax': 1090.225, 'B': 1090.225, 'B#': 0.0, 'Bb': 1000.0, 'B##': 94.135, 'Bbb': 894.135, 'Bx': 94.135}
just_scale={'C': 0.0, 'D': 203.91, 'E': 386.31, 'F': 498.04, 'G': 701.96, 'A': 884.36, 'B': 1088.27, 'C8': 1200.0}
well_temper={'C': 0, 'C#': 100, 'Cb': 1100, 'C##': 200, 'Cx': 200, 'Cbb': 1000, 'D': 200, 'D#': 300, 'Db': 100, 'D##': 400, 'Dx': 400, 'Dbb': 0, 'E': 400, 'E#': 500, 'Eb': 300, 'E##': 600, 'Ex': 600, 'Ebb': 200, 'F': 500, 'F#': 600, 'Fb': 400, 'F##': 700, 'Fx': 700, 'Fbb': 300, 'G': 700, 'G#': 800, 'Gb': 600, 'G##': 900, 'Gx': 900, 'Gbb': 500, 'A': 900, 'A#': 1000, 'Ab': 800, 'A##': 1100, 'Ax': 1100, 'Abb': 700, 'B': 1100, 'B#': 0, 'Bb': 1000, 'B##': 100, 'Bx': 100, 'Bbb': 900}
pure_ratios_cents = {
    "P1": 0.00,       # 1:1
    "m3": 315.64,     # 6:5
    "M3": 386.31,     # 5:4
    "P4": 498.04,     # 4:3
    "P5": 701.96,     # 3:2
    "m6": 813.69,     # 8:5
    "M6": 884.36,     # 5:3
    "P8": 1200.00     # 2:1
}

'''读取输入部分'''
df=pd.read_excel('interval_count_new.xlsx')
df = df.dropna(subset=['combination_时值统计'])
# 若有多余的 duration 为 0 且 interval 为空的行，也删除
df = df[df['combination_时值统计'].apply(lambda x: isinstance(x, str) and x.strip() != '')]
interval=list(df['combination_时值统计'])
duration=list(df['时值统计'])
n = len(interval)
duration = duration[:n] #去掉多余的0

def bias_analyse(interval,duration,tonysytem,standard):
    bias=0
    for inte,dura in zip(interval,duration):
        bass,upper,inte_name=inte.split('-')
        if inte_name in standard.keys():
            bias+=abs(((tonysytem[upper]-tonysytem[bass])%1200-standard[inte_name]))*dura/1000000
    return bias

print('平均律的损失值为：',bias_analyse(interval,duration,well_temper,pure_ratios_cents))
print('W律的损失值为：',bias_analyse(interval,duration,W_dic,pure_ratios_cents))
print('K律的损失值为：',bias_analyse(interval,duration,K_dic,pure_ratios_cents))
print('V律的损失值为：',bias_analyse(interval,duration,V_dic,pure_ratios_cents))

#依据运行结果，K律最优