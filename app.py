import streamlit as st
import math

# -----------------------------------------------------------
# 1. [로직] 낙찰수수료
# -----------------------------------------------------------
def get_auction_fee(price, route):
    if route == "셀프":
        if price <= 1000000: return 75000
        elif price <= 5000000: return 185000
        elif price <= 10000000: return 245000
        elif price <= 20000000: return 250000
        elif price <= 30000000: return 250000
        else: return 360000
    elif route == "제로":
        if price <= 1000000: return 140000
        elif price <= 5000000: return 300000
        elif price <= 10000000: return 365000
        elif price <= 15000000: return 365000
        elif price <= 30000000: return 395000
        elif price <= 40000000: return 475000
        else: return 505000
    else:
        return 0

# -----------------------------------------------------------
# 2. [로직] 매입등록비 (2,855만원 기준 / 사업자는 부가세 10% 제외 공급가액 기준)
# -----------------------------------------------------------
def get_reg_cost(bid_price, p_type, threshold=28550001):
    rate = 0.0105
    if p_type == "개인":
        if bid_price >= threshold: return int(bid_price * rate)
        else: return 0
    else:
        supply_price = bid_price / 1.1
        if supply_price >= threshold: return int(supply_price * rate)
        else: return 0

# -----------------------------------------------------------
# 3. [로직] v3.0 매입원가 구간별 이자 계산 (월 0.79% 인상 반영)
# -----------------------------------------------------------
def get_interest_cost_v3(bid, fee, reg):
    principal = bid + fee + reg  # 매입원가 (매입가 + 낙찰수수료 + 매입등록비)
    if principal <= 30000000:
        rate = 0.011   # 3,000만 원 이하: 1.1%
    elif principal < 50000000:
        rate = 0.0115  # 3,000만 원 초과 ~ 5,000만 원 미만: 1.15%
    else:
        rate = 0.012   # 5,000만 원 이상: 1.2%
    return int(principal * rate)

# -----------------------------------------------------------
# 4. 메인 앱 (V47 - v3.0 / v2.0 / v1.0 버전 선택)
# -----------------------------------------------------------
def smart_purchase_calculator_final_v47():
    st.set_page_config(page_title="매입견적서 by 김희주", layout="wide")
    
    st.markdown("""
    <style>
        html, body, [class*="css"] { font-size: 16px; }
        @media (max-width: 600px) { html, body, [class*="css"] { font-size: 14px; } }
        
        h1 { font-size: clamp(1.5rem, 4vw, 2.5rem) !important; font-weight: 800 !important; }
        
        .big-price { 
            font-size: clamp(1.1rem, 2.8vw, 1.8rem); 
            font-weight: 900; 
            color: #4dabf7; 
            white-space: nowrap;
            line-height: 1.2;
        }
        .real-income { font-size: clamp(1.4rem, 2.5vw, 1.8rem); font-weight: bold; }
        .margin-rate { font-size: clamp(2.0rem, 4vw, 2.5rem); font-weight: 900; color: #ff6b6b; }
        
        .input-check {
            font-size: 0.9rem;
            color: #2e7d32;
            font-weight: bold;
            margin-top: -10px;
            margin-bottom: 20px;
        }
        
        .section-header {
            font-size: 1.1rem;
            font-weight: bold;
            margin-bottom: 15px;
            border-left: 4px solid #4dabf7;
            padding-left: 10px;
        }

        .comparison-box {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 5px;
            margin-bottom: 15px;
            background: rgba(128, 128, 128, 0.05);
            padding: 10px;
            border-radius: 8px;
        }
        .comparison-item { flex: 1; min-width: 0; }
        .comparison-label { 
            font-size: clamp(0.7rem, 2vw, 0.85rem); 
            font-weight: bold; 
            opacity: 0.8; 
            margin-bottom: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .price-divider { 
            font-size: 1.2rem; 
            color: #666; 
            font-weight: 300; 
            padding: 0 5px;
            margin-top: 15px;
        }

        .detail-table-container { width: 100%; max-width: 450px; margin: 0 auto; }
        .detail-table { width: 100%; border-collapse: collapse; font-size: clamp(0.9rem, 2.5vw, 1.1rem); }
        .detail-table td { padding: 6px 10px; border-bottom: 1px solid #555; }
        @media (prefers-color-scheme: light) { .detail-table td { border-bottom: 1px solid #ddd; } }
        .detail-label { font-weight: bold; opacity: 0.9; white-space: nowrap; }
        .detail-value { text-align: right; font-weight: bold; }
        
        .block-container { padding-top: 1.5rem !important; padding-bottom: 3rem !important; }
    </style>
    """, unsafe_allow_html=True)

    # [초기화]
    if 'p_type' not in st.session_state: st.session_state['p_type'] = "개인"
    if 'p_route' not in st.session_state: st.session_state['p_route'] = "셀프"
    if 't_cost' not in st.session_state: st.session_state['t_cost'] = 30000
    if 'check_cost' not in st.session_state: st.session_state['check_cost'] = 66000
    if 'cost_dent' not in st.session_state: st.session_state['cost_dent'] = 0
    if 'cost_wheel' not in st.session_state: st.session_state['cost_wheel'] = 0
    if 'cost_etc' not in st.session_state: st.session_state['cost_etc'] = 0

    def smart_unit_converter(key):
        val = st.session_state[key]
        if 0 < val <= 20000: 
            st.session_state[key] = val * 10000

    st.title("매입견적서 by 김희주")

    # 계산 로직 버전 선택 (항상 최신 v3.0이 index=0 기본값)
    calc_mode = st.selectbox(
        "⚙️ 계산 로직 버전 선택",
        [
            "v3.0 (최신 - 목표 4.0% / 구간이자 1.1~1.2%)",
            "v2.0 (목표 3.5% / 수수료포함 이자 1.0%)",
            "v1.0 (구형 - 5.5% 공제 / 기본이자 1.0%)"
        ],
        index=0
    )

    is_v3 = calc_mode.startswith("v3.0")
    is_v2 = calc_mode.startswith("v2.0")

    # Step 1. 상단 정보
    col1, col2, col3 = st.columns([1.5, 1, 1])
    with col1:
        sales_input = st.number_input("판매 예정가 (단위: 만원)", value=3500, step=10, format="%d")
        sales_price = sales_input * 10000
        st.markdown(f"<div class='input-check'>확인: {sales_price:,} 원</div>", unsafe_allow_html=True)
    with col2:
        p_type = st.radio("매입유형", ["개인", "사업자"], key='p_type')
    with col3:
        p_route = st.selectbox("매입루트", ["셀프", "제로", "개인거래"], key='p_route')

    st.markdown("---")

    # Step 2. 메인 입력
    left_col, right_col = st.columns([1, 1], gap="large")

    with left_col:
        st.markdown("<div class='section-header'>상품화 비용 입력</div>", unsafe_allow_html=True)
        cost_perf = st.radio("성능점검비", [44000, 66000], key='check_cost', horizontal=True)
        transport_options = [30000, 50000, 80000, 130000, 170000, 200000, 600000]
        cost_transport = st.selectbox("교통비", transport_options, key='t_cost')
        
        st.caption("※ 비용/입찰가 입력 팁: 17 입력시 → 170,000원 / 3500 입력시 → 3,500만원")
        
        cost_dent = st.number_input("판금/도색", step=10000, format="%d", key='cost_dent', on_change=smart_unit_converter, args=('cost_dent',))
        cost_wheel = st.number_input("휠/타이어", step=10000, format="%d", key='cost_wheel', on_change=smart_unit_converter, args=('cost_wheel',))
        cost_etc = st.number_input("기타비용", step=10000, format="%d", key='cost_etc', on_change=smart_unit_converter, args=('cost_etc',))

        HIDDEN_AD = 275000
        HIDDEN_POLISH = 120000
        HIDDEN_DEPOSIT = 60000
        st.caption(f"※ 광고({HIDDEN_AD//10000}만), 광택({HIDDEN_POLISH//10000}만), 입금({HIDDEN_DEPOSIT//10000}만) 자동 포함")
        cost_repair_total = cost_dent + cost_wheel + cost_etc

    # -----------------------------------------------------------
    # 버전별 적정 매입가(Guide) 역산 로직
    # -----------------------------------------------------------
    guide_bid = 0
    guide_label = "적정 매입가"

    if is_v3 or is_v2:
        target_rate = 4.0 if is_v3 else 3.5
        ver_tag = "v3.0" if is_v3 else "v2.0"
        guide_label = f"적정 매입가 ({ver_tag} · 목표 {target_rate:.1f}%)"
        
        sum_vat_fixed = cost_perf + HIDDEN_AD
        sum_non_vat_costs = cost_transport + cost_repair_total + HIDDEN_POLISH + HIDDEN_DEPOSIT
        min_diff = float('inf')

        if sales_price > 0:
            start_search = (sales_price // 10000) * 10000
            for bid in range(start_search, 0, -10000):
                fee = get_auction_fee(bid, p_route)
                reg = get_reg_cost(bid, p_type, threshold=28550001)
                
                if is_v3:
                    interest = get_interest_cost_v3(bid, fee, reg)
                else:
                    interest = int((bid + fee + reg) * 0.01)
                
                sum_vat_costs = sum_vat_fixed + fee
                gross_margin = sales_price - bid - sum_vat_costs
                dealer_income = int(gross_margin / 1.1)
                
                tax_base = dealer_income - reg
                tax_33 = int(tax_base * 0.033) if tax_base > 0 else 0
                
                income = dealer_income - (sum_non_vat_costs + reg + interest + tax_33)
                margin_rate = (income / bid) * 100 if bid > 0 else 0
                
                diff = abs(margin_rate - target_rate)
                if diff < min_diff:
                    min_diff = diff
                    guide_bid = bid
                
                if margin_rate > target_rate + 1.0:
                    break
    else:
        # v1.0 (구형 5.5% 공제 방식)
        guide_label = "적정 매입가 (v1.0 · 5.5% 공제)"
        fixed_costs = (cost_perf + HIDDEN_AD + cost_transport + cost_repair_total + HIDDEN_POLISH + HIDDEN_DEPOSIT)
        budget_after_55 = int(sales_price * 0.945)
        
        raw_start = budget_after_55 - fixed_costs
        start_point = (raw_start // 10000) * 10000
        for bid in range(start_point, start_point - 5000000, -10000):
            fee = get_auction_fee(bid, p_route)
            reg = get_reg_cost(bid, p_type, threshold=28550001)
            if (bid + fixed_costs + fee + reg) <= budget_after_55:
                guide_bid = bid
                break

    # Guide 동기화
    if 'prev_guide_bid' not in st.session_state:
        st.session_state['prev_guide_bid'] = -1
    if guide_bid != st.session_state['prev_guide_bid']:
        st.session_state['my_bid_input'] = guide_bid
        st.session_state['prev_guide_bid'] = guide_bid

    with right_col:
        st.markdown("<div class='section-header'>입찰 금액 결정</div>", unsafe_allow_html=True)
        
        current_my_bid = st.session_state.get('my_bid_input', guide_bid)
        
        st.markdown(f"""
            <div class='comparison-box'>
                <div class='comparison-item'>
                    <div class='comparison-label'>{guide_label}</div>
                    <div class='big-price'>{guide_bid:,}원</div>
                </div>
                <div class='price-divider'>/</div>
                <div class='comparison-item'>
                    <div class='comparison-label'>실제 입찰가</div>
                    <div class='big-price' style='color: #367fa9;'>{current_my_bid:,}원</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.write("")
        st.markdown("**▼ 실제 입찰금액 입력**")
        my_bid = st.number_input("입찰가 입력", step=10000, format="%d", label_visibility="collapsed", key='my_bid_input', on_change=smart_unit_converter, args=('my_bid_input',))
        
        bid_ratio = (my_bid / sales_price) * 100 if sales_price > 0 else 0
        st.markdown(f"<div class='input-check' style='text-align:right;'>확인: ({bid_ratio:.1f}%) {my_bid:,} 원</div>", unsafe_allow_html=True)

    st.markdown("---")

    # Step 3. 최종 결과 (선택된 버전 기준)
    real_fee = get_auction_fee(my_bid, p_route)
    real_reg = get_reg_cost(my_bid, p_type, threshold=28550001)
    
    if is_v3:
        real_interest = get_interest_cost_v3(my_bid, real_fee, real_reg)
    elif is_v2:
        real_interest = int((my_bid + real_fee + real_reg) * 0.01)
    else:
        real_interest = int(my_bid * 0.01)
    
    sum_vat_costs = cost_perf + HIDDEN_AD + real_fee
    sum_non_vat_costs = cost_transport + cost_repair_total + HIDDEN_POLISH + HIDDEN_DEPOSIT
    
    gross_margin = sales_price - my_bid - sum_vat_costs
    dealer_income = int(gross_margin / 1.1)
    
    tax_base = dealer_income - real_reg
    tax_33 = int(tax_base * 0.033) if tax_base > 0 else 0
    
    real_income = dealer_income - (sum_non_vat_costs + real_reg + real_interest + tax_33)
    real_margin_rate = (real_income / my_bid) * 100 if my_bid > 0 else 0

    total_cost = my_bid + sum_vat_costs + sum_non_vat_costs + real_reg + real_interest

    c_final1, c_final2 = st.columns(2)
    with c_final1:
        st.markdown("<div style='text-align:center;'>예상 실소득액</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='text-align:center;' class='real-income'>{real_income:,} 원</div>", unsafe_allow_html=True)
    with c_final2:
        st.markdown("<div style='text-align:center;'>예상 이익률 (매입가 대비)</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='text-align:center;' class='margin-rate'>{real_margin_rate:.2f} %</div>", unsafe_allow_html=True)

    st.write("")

    # Step 4. 상세 내역서
    with st.expander("🧾 상세 견적 및 복사 (펼치기)", expanded=True):
        d_col1, d_col2 = st.columns([1, 1], gap="medium")
        with d_col1:
            st.caption("▼ 상세 내역 (확인용) 수수료 및 매입세액 원가포함")
            st.markdown(f"""
            <div class='detail-table-container'>
                <table class='detail-table'>
                    <tr><td class='detail-label'>판매가</td><td class='detail-value'>{sales_price:,} 원</td></tr>
                    <tr><td class='detail-label'>매입가</td><td class='detail-value' style='color:#4dabf7;'>{my_bid:,} 원</td></tr>
                    <tr><td class='detail-label'>총 소요원가</td><td class='detail-value' style='color:#aaa;'>{total_cost:,} 원</td></tr>
                    <tr><td colspan='2' style='height:8px; border-bottom:1px dashed #777;'></td></tr>
                    <tr><td class='detail-label'>예상이익율</td><td class='detail-value' style='color:#ff6b6b;'>{real_margin_rate:.2f} %</td></tr>
                    <tr><td class='detail-label'>실소득액</td><td class='detail-value'>{real_income:,} 원</td></tr>
                    <tr><td colspan='2' style='height:8px; border-bottom:1px dashed #777;'></td></tr>
                    <tr><td class='detail-label'>교통비</td><td class='detail-value'>{cost_transport:,} 원</td></tr>
                    <tr><td class='detail-label'>판금/도색</td><td class='detail-value'>{cost_dent:,} 원</td></tr>
                    <tr><td class='detail-label'>휠/타이어</td><td class='detail-value'>{cost_wheel:,} 원</td></tr>
                    <tr><td class='detail-label'>기타비용</td><td class='detail-value'>{cost_etc:,} 원</td></tr>
                    <tr><td class='detail-label'>매입등록비</td><td class='detail-value'>{real_reg:,} 원</td></tr>
                    <tr><td class='detail-label'>낙찰수수료</td><td class='detail-value'>{real_fee:,} 원</td></tr>
                </table>
            </div>
            """, unsafe_allow_html=True)
            
        with d_col2:
            st.caption("▼ 복사 전용 텍스트 (우측상단 아이콘 클릭)")
            copy_text = f"""판매가    : {sales_price:,} 원
매입가    : {my_bid:,} 원
예상이익율 : {real_margin_rate:.2f} %
실소득액   : {real_income:,} 원
-------------------------
교통비     : {cost_transport:,} 원
판금/도색   : {cost_dent:,} 원
휠/타이어   : {cost_wheel:,} 원
기타비용   : {cost_etc:,} 원
매입등록비 : {real_reg:,} 원
낙찰수수료 : {real_fee:,} 원"""
            st.code(copy_text, language="text")

if __name__ == "__main__":
    smart_purchase_calculator_final_v47()
