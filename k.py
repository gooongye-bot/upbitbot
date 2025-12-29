import pyupbit
import numpy as np
import time

# ======================================================
# [설정] 검사할 코인 목록 (자동으로 다 돌려봅니다)
# ======================================================
tickers = ["KRW-BTC", "KRW-ETH", "KRW-SOL", "KRW-DOGE"]
period = 730  # 최근 2년치 데이터 (충분함)
# ======================================================

print(f"🧪 [통합 실험실] {len(tickers)}개 코인의 '황금 조합(K + 노이즈)' 찾는 중...")
print("⏳ 데이터 양에 따라 10~20초 정도 걸립니다. 잠시만 기다려주세요...\n")

def find_best_strategy(ticker):
    try:
        # 데이터 가져오기
        df = pyupbit.get_ohlcv(ticker, count=period)
        time.sleep(0.1) # 서버 보호
        
        if df is None: return None

        # 1. 기본 지표 계산
        # 노이즈 = 1 - 절대값(시가-종가) / (고가-저가)
        df['noise'] = 1 - abs(df['open'] - df['close']) / (df['high'] - df['low'])
        # 5일 이평선
        df['ma5'] = df['close'].rolling(window=5).mean().shift(1)
        
        best_ror = 0
        best_k = 0.5
        best_noise = 0.5
        best_mdd = 0

        # 2. 모든 경우의 수 대입 (그리드 서치)
        # K값: 0.4 ~ 0.9 (0.1 단위)
        for k in np.arange(0.4, 1.0, 0.1):
            # 노이즈: 0.3 ~ 0.8 (0.1 단위)
            for noise_th in np.arange(0.3, 0.9, 0.1):
                
                # 전략 적용
                df['range'] = (df['high'] - df['low']) * k
                df['target'] = df['open'] + df['range'].shift(1)
                
                # 매수 조건: (목표가 돌파) & (이평선 위) & (노이즈 < 기준)
                # shift(1)은 '어제' 데이터를 의미함
                cond = (df['high'] > df['target']) & (df['open'] > df['ma5']) & (df['noise'].shift(1) < noise_th)
                
                # 수익률 계산 (수수료 0.2% 차감)
                ror = np.where(cond, df['close'] / df['target'] - 0.002, 1)
                
                # 누적 수익률
                hpr = ror.cumprod()
                final_ror = hpr[-1]
                
                # MDD 계산
                dd = (np.maximum.accumulate(hpr) - hpr) / np.maximum.accumulate(hpr) * 100
                mdd = dd.max()

                # 최고 기록 갱신
                if final_ror > best_ror:
                    best_ror = final_ror
                    best_k = k
                    best_noise = noise_th
                    best_mdd = mdd
                    
        return best_k, best_noise, best_ror, best_mdd

    except Exception as e:
        print(f"에러 발생 ({ticker}): {e}")
        return None

# 결과 출력 루프
print(f"{'코인명':<10} | {'추천 K값':<8} | {'추천 노이즈':<10} | {'예상 수익률':<12} | {'MDD(낙폭)':<10}")
print("-" * 70)

results = {}

for ticker in tickers:
    res = find_best_strategy(ticker)
    if res:
        k, n, ror, mdd = res
        results[ticker] = {'k': k, 'noise': n}
        
        # 보기 좋게 출력
        coin_name = ticker.replace("KRW-", "")
        ror_pct = (ror * 100) - 100
        print(f"{coin_name:<10} | {k:.1f}      | {n:.1f} 이하     | {ror_pct:>9.2f}%  | -{mdd:.2f}%")
    else:
        print(f"{ticker} 데이터 조회 실패")

print("-" * 70)
print("💡 팁 1: '추천 노이즈'가 0.8 이상이면 필터가 필요 없다는 뜻입니다.")
print("💡 팁 2: 위 숫자를 보고 Ver 10.0(최종) 설정을 요청해주세요.")