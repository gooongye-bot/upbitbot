import pyupbit
import numpy as np
import time

# ======================================================
# [설정] Ver 10.0의 코인별 설정값 그대로 적용
# ======================================================
coin_settings = {
    "KRW-BTC":  {"k": 0.4, "noise": 0.6},
    "KRW-ETH":  {"k": 0.5, "noise": 0.7},
    "KRW-SOL":  {"k": 0.8, "noise": 0.9},
    "KRW-DOGE": {"k": 0.7, "noise": 0.9}
}
period = 730  # 최근 2년
# ======================================================

print(f"📊 [통계 분석] 최근 {period}일간 매매 횟수 시뮬레이션 중...\n")
print(f"{'코인명':<10} | {'총 매수 횟수':<10} | {'평균 매매 주기':<15} | {'설정값'}")
print("-" * 75)

for ticker, settings in coin_settings.items():
    try:
        # 데이터 가져오기
        df = pyupbit.get_ohlcv(ticker, count=period)
        time.sleep(0.1)
        if df is None: continue

        # 지표 계산
        k = settings['k']
        noise_limit = settings['noise']

        # 1. 노이즈 계산
        df['noise'] = 1 - abs(df['open'] - df['close']) / (df['high'] - df['low'])
        
        # 2. 목표가 & 이평선
        df['range'] = (df['high'] - df['low']) * k
        df['target'] = df['open'] + df['range'].shift(1)
        df['ma5'] = df['close'].rolling(window=5).mean().shift(1)

        # 3. 매수 조건 (Boolean 배열)
        # (목표가 돌파) & (이평선 위) & (어제 노이즈가 기준 미만)
        cond = (df['high'] > df['target']) & (df['open'] > df['ma5']) & (df['noise'].shift(1) < noise_limit)

        # 4. 통계 산출
        buy_count = cond.sum() # True인 날의 개수 (매수 횟수)
        
        if buy_count > 0:
            avg_days = f"{period / buy_count:.1f}일마다"
        else:
            avg_days = "매매 없음"

        # 출력
        name = ticker.replace("KRW-", "")
        print(f"{name:<10} | {str(buy_count)+'회':<10} | {avg_days:<15} | K={k}, N<{noise_limit}")

    except Exception as e:
        print(f"에러 ({ticker}): {e}")

print("-" * 75)
print("💡 해석 가이드:")
print("   - 50회 미만: 아주 신중함 (스나이퍼)")
print("   - 50회 ~ 150회: 가장 이상적임 (약 5일~15일에 한 번 매매)")
print("   - 200회 이상: 너무 자주 사고파는 것일 수 있음 (수수료 주의)")