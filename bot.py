import time
import pyupbit
import datetime
import csv
import os

# ==========================================
# [설정] 본인의 키를 입력하세요 (이 부분만 수정!)
# ==========================================
access = "kz2dN2ONnQs87g4tWgaCax7ZHo4QvOi8rhr6Caah"
secret = "sSs6O115oZpLKrBSkcglCkvevVp2qJZXW1RFmEyE"

# ==========================================
# [전략] 백테스트로 검증된 '황금 설정값' 적용
# ==========================================
# k: 공격력 (낮을수록 문턱이 낮음)
# noise: 방어력 (낮을수록 깐깐함, 0.9는 필터 해제급)
coin_settings = {
    "KRW-BTC":  {"k": 0.4, "noise": 0.6}, # 비트: 안정성 중시
    "KRW-ETH":  {"k": 0.5, "noise": 0.7}, # 이더: 밸런스
    "KRW-SOL":  {"k": 0.8, "noise": 0.9}, # 솔라나: 한방 노림
    "KRW-DOGE": {"k": 0.7, "noise": 0.9}  # 도지: 야수의 심장
}
tickers = list(coin_settings.keys())

print("✅ Ver 10.0 봇(최종 완결판) 가동 시작!")
print("📊 적용된 코인별 전략:")
for t, s in coin_settings.items():
    print(f"   - {t}: K값 {s['k']} / 노이즈필터 {s['noise']} 이하")
print("💰 자금 운용: 선착순 3종목 풀매수 시스템")

# ------------------------------------------
# [기능 1] 장부 기록 (trade_history.csv)
# ------------------------------------------
def log_trade(action, ticker, price, amount, balance):
    file_name = "trade_history.csv"
    # 파일이 없으면 헤더(제목) 생성
    if not os.path.exists(file_name):
        with open(file_name, mode='w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["시간", "종류", "코인", "체결가", "수량", "매매후_잔고"])

    # 거래 내역 추가
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(file_name, mode='a', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, action, ticker, price, amount, balance])

# ------------------------------------------
# [기능 2] 핵심 계산 함수들
# ------------------------------------------
def get_target_price(ticker, k):
    try:
        df = pyupbit.get_ohlcv(ticker, interval="day", count=2)
        if df is None: return None
        return df.iloc[0]['close'] + (df.iloc[0]['high'] - df.iloc[0]['low']) * k
    except: return None

def get_ma5(ticker):
    try:
        df = pyupbit.get_ohlcv(ticker, interval="day", count=5)
        if df is None: return None
        return df['close'].rolling(5).mean().iloc[-1]
    except: return None

def get_noise_mean(ticker):
    try:
        # 최근 20일간의 평균 노이즈 계산
        df = pyupbit.get_ohlcv(ticker, interval="day", count=20)
        if df is None: return None
        # 노이즈 = 1 - (몸통 / 전체길이)
        df['noise'] = 1 - abs(df['open'] - df['close']) / (df['high'] - df['low'])
        return df['noise'].mean()
    except: return None

def get_start_time(ticker):
    try:
        df = pyupbit.get_ohlcv(ticker, interval="day", count=1)
        if df is None: return None
        return df.index[0]
    except: return None

# 로그인 시도
try:
    upbit = pyupbit.Upbit(access, secret)
except: pass

# ==========================================
# [메인] 무한 반복 루프 (24시간 감시)
# ==========================================
while True:
    try:
        now = datetime.datetime.now()
        start_time = get_start_time("KRW-BTC")
        
        # 서버 통신 오류 등으로 시간 못 가져오면 대기
        if start_time is None:
            time.sleep(5)
            continue
            
        end_time = start_time + datetime.timedelta(days=1)

        # --------------------------------------
        # [1] 매수 타임 (09:00:00 ~ 다음날 08:59:50)
        # --------------------------------------
        if start_time < now < end_time - datetime.timedelta(seconds=10):
            for ticker in tickers:
                # 1. 보유 여부 확인 (중복 매수 방지)
                my_coin = upbit.get_balance(ticker)
                current_price = pyupbit.get_current_price(ticker)
                
                if my_coin is not None and current_price is not None:
                    # 5000원 이상 있으면 이미 산 것으로 간주
                    if my_coin * current_price > 5000:
                        continue 

                # 2. 데이터 계산 (코인별 설정값 적용)
                settings = coin_settings[ticker]
                my_k = settings["k"]
                my_noise_limit = settings["noise"]
                
                target = get_target_price(ticker, my_k)
                ma5 = get_ma5(ticker)
                noise = get_noise_mean(ticker)
                
                if target is None or ma5 is None or noise is None: continue

                # 3. 매수 조건 확인 (핵심 로직)
                # (1) 목표가 돌파
                # (2) 5일 이평선 위 (상승추세)
                # (3) 노이즈가 설정값보다 낮을 것 (깨끗한 차트 or 필터해제)
                if (target < current_price) and (current_price > ma5) and (noise < my_noise_limit):
                    
                    krw = upbit.get_balance("KRW")
                    if krw is not None and krw > 5000:
                        
                        # 자금 운용: 현재 보유 종목 수 체크
                        held_count = 0
                        for t in tickers:
                            b = upbit.get_balance(t)
                            c = pyupbit.get_current_price(t)
                            if b is not None and c is not None and b * c > 5000:
                                held_count += 1

                        # 선착순 3명에게 자금 배분 (50% -> 50% -> 100%)
                        if held_count == 0: buy_ratio = 0.5
                        elif held_count == 1: buy_ratio = 0.5
                        else: buy_ratio = 0.9995

                        buy_amount = krw * buy_ratio
                        
                        if buy_amount > 5000:
                            # 시장가 매수
                            upbit.buy_market_order(ticker, buy_amount * 0.9995)
                            print(f"🔥 [{ticker}] 매수 체결! (K={my_k}, 노이즈={noise:.2f})")
                            
                            # 장부 기록
                            time.sleep(1)
                            balance = upbit.get_balance("KRW")
                            log_trade("매수", ticker, current_price, buy_amount, balance)
                            time.sleep(1)

        # --------------------------------------
        # [2] 매도 타임 (08:59:50 ~ 09:00:00)
        # --------------------------------------
        else:
            for ticker in tickers:
                my_coin = upbit.get_balance(ticker)
                current_price = pyupbit.get_current_price(ticker)
                
                # 보유 중인 코인 전량 매도
                if my_coin is not None and current_price is not None:
                    if my_coin * current_price > 5000:
                        upbit.sell_market_order(ticker, my_coin)
                        print(f"🌊 [{ticker}] 장 마감 전량 매도 완료")
                        
                        # 장부 기록
                        time.sleep(1)
                        balance = upbit.get_balance("KRW")
                        log_trade("매도", ticker, current_price, my_coin, balance)

            time.sleep(1) # 매도 타임에는 루프를 빠르게 돔
            
        time.sleep(3) # 평소에는 3초 대기

    except Exception as e:
        print(f"⚠️ 에러 발생(무시하고 계속 실행): {e}")
        time.sleep(3)