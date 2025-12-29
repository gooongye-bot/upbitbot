import pyupbit
import numpy as np
import pandas as pd

# 비트코인 2020년부터 현재까지 데이터 로드
df = pyupbit.get_ohlcv("KRW-BTC", interval="day", count=2000) 

# ------------------------------------------------
# [A] 사용자 전략 (고정 K=0.5, 풀매수)
# ------------------------------------------------
df['range'] = df['high'].shift(1) - df['low'].shift(1)
df['target_A'] = df['open'] + df['range'] * 0.5 
df['ror_A'] = np.where(df['high'] > df['target_A'],
                       df['close'] / df['target_A'] - 0.002, # 수수료/슬리피지 0.2%
                       1)

# 누적 수익률 계산
df['hpr_A'] = df['ror_A'].cumprod()

# ------------------------------------------------
# [B] 추천 전략 (동적 K + 변동성 조절)
# ------------------------------------------------
# 1. 노이즈 계산 (K값 동적 적용)
df['noise'] = 1 - abs(df['open'].shift(1) - df['close'].shift(1)) / df['range']
df['target_B'] = df['open'] + df['range'] * df['noise']

# 2. 변동성 조절 (타겟 변동성 2%)
df['vol'] = df['range'] / df['open'].shift(1)
df['bet_ratio'] = 0.02 / df['vol']
df['bet_ratio'] = df['bet_ratio'].clip(upper=1) # 최대 100%

# 3. 수익률 계산
# 매수 조건 만족 시: (변동폭만큼 수익 * 베팅비율) + (나머지 현금)
df['ror_B'] = np.where(df['high'] > df['target_B'],
                       (df['close'] / df['target_B'] - 0.002) * df['bet_ratio'] + (1 - df['bet_ratio']),
                       1)

df['hpr_B'] = df['ror_B'].cumprod()

# ------------------------------------------------
# [결과 출력]
# ------------------------------------------------
print(f"기간: {df.index[0]} ~ {df.index[-1]}")
print(f"[A] 고정 K 전략 최종 수익률 : {(df['hpr_A'].iloc[-1] - 1)*100:.2f}%")
print(f"[B] 추천 전략 최종 수익률   : {(df['hpr_B'].iloc[-1] - 1)*100:.2f}%")
print("-" * 30)
print("MDD(최대 낙폭) 비교:")
df['dd_A'] = (df['hpr_A'].cummax() - df['hpr_A']) / df['hpr_A'].cummax() * 100
df['dd_B'] = (df['hpr_B'].cummax() - df['hpr_B']) / df['hpr_B'].cummax() * 100
print(f"[A] 최대 낙폭 : -{df['dd_A'].max():.2f}% (위험)")
print(f"[B] 최대 낙폭 : -{df['dd_B'].max():.2f}% (안전)")