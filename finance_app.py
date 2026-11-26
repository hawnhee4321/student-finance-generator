import streamlit as st
import pandas as pd

st.set_page_config(page_title="자취생 가상 재무제표", page_icon="💸", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:1.6rem;max-width:1150px}
[data-testid='stMetric']{background:#f4f7fb;padding:16px 18px;border-radius:14px;border:1px solid #e4eaf2}
.hero{padding:22px 24px;border-radius:18px;background:linear-gradient(120deg,#10243d,#1e456b);color:white;margin-bottom:18px}
.hero h1{color:white;margin:0}.hero p{color:#dce8f5;margin:6px 0 0}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>💸 자취생 가상 재무제표</h1><p>내 돈의 흐름을 기록하고, 재무 상태를 쉽게 이해해 보세요.</p></div>', unsafe_allow_html=True)
st.caption("교육용 시뮬레이션입니다. 입력값은 이 화면에서 계산되며, 실제 금융·세무 조언을 대체하지 않습니다.")

with st.sidebar:
    st.header("🧾 이번 달 데이터")
    st.write("아래 항목을 입력하면 재무제표가 자동으로 계산됩니다.")
    st.subheader("수입")
    allowance = st.number_input("용돈 (원)", min_value=0, value=300000, step=10000)
    wage = st.number_input("알바·근로 수입 (원)", min_value=0, value=600000, step=10000)
    other_income = st.number_input("기타 수입 (원)", min_value=0, value=0, step=10000)
    st.subheader("지출")
    rent = st.number_input("월세·관리비 (원)", min_value=0, value=350000, step=10000)
    food = st.number_input("식비 (원)", min_value=0, value=250000, step=10000)
    transport = st.number_input("교통비 (원)", min_value=0, value=60000, step=10000)
    phone = st.number_input("통신비 (원)", min_value=0, value=50000, step=10000)
    shopping = st.number_input("쇼핑·여가 (원)", min_value=0, value=120000, step=10000)
    other_expense = st.number_input("기타 지출 (원)", min_value=0, value=30000, step=10000)
    st.subheader("자산")
    cash = st.number_input("현금·통장 잔액 (원)", min_value=0, value=800000, step=50000)
    savings = st.number_input("저축·예금 (원)", min_value=0, value=500000, step=50000)
    st.subheader("부채")
    loan = st.number_input("빌린 돈·대출 잔액 (원)", min_value=0, value=0, step=50000)
    card_due = st.number_input("이번 달 카드 미결제액 (원)", min_value=0, value=80000, step=10000)

income = allowance + wage + other_income
expenses = rent + food + transport + phone + shopping + other_expense
net_income = income - expenses
assets = cash + savings
liabilities = loan + card_due
net_assets = assets - liabilities

# Main summary
st.subheader("📊 재무 요약")
k1,k2,k3,k4=st.columns(4)
k1.metric("월 총수입", f"{income:,.0f}원")
k2.metric("월 총지출", f"{expenses:,.0f}원")
k3.metric("월 순손익", f"{net_income:,.0f}원", delta=f"{net_income:,.0f}원")
k4.metric("순자산", f"{net_assets:,.0f}원")

tab1,tab2,tab3=st.tabs(["📑 손익계산서","🏦 재무상태표","🧠 재무 진단"])
with tab1:
    st.subheader("월간 손익계산서")
    income_df=pd.DataFrame({"항목":["용돈","알바·근로 수입","기타 수입","총수입","월세·관리비","식비","교통비","통신비","쇼핑·여가","기타 지출","총지출","당기순손익"],"금액(원)":[allowance,wage,other_income,income,rent,food,transport,phone,shopping,other_expense,expenses,net_income]})
    st.dataframe(income_df,use_container_width=True,hide_index=True)
    if income:
        st.markdown("**지출 비중**")
        expense_df=pd.DataFrame({"지출 항목":["월세·관리비","식비","교통비","통신비","쇼핑·여가","기타"],"금액":[rent,food,transport,phone,shopping,other_expense]})
        st.bar_chart(expense_df.set_index("지출 항목"))
with tab2:
    st.subheader("현재 재무상태표")
    left,right=st.columns(2)
    with left:
        st.markdown("#### 자산")
        st.write(f"현금·통장 잔액: **{cash:,.0f}원**")
        st.write(f"저축·예금: **{savings:,.0f}원**")
        st.success(f"총자산: {assets:,.0f}원")
    with right:
        st.markdown("#### 부채 및 순자산")
        st.write(f"대출·빌린 돈: **{loan:,.0f}원**")
        st.write(f"카드 미결제액: **{card_due:,.0f}원**")
        st.warning(f"총부채: {liabilities:,.0f}원")
        st.info(f"순자산(자산−부채): {net_assets:,.0f}원")
    bs=pd.DataFrame({"구분":["현금·통장","저축·예금","총자산","대출·빌린 돈","카드 미결제","총부채","순자산"],"금액(원)":[cash,savings,assets,loan,card_due,liabilities,net_assets]})
    st.dataframe(bs,use_container_width=True,hide_index=True)
with tab3:
    st.subheader("재무 건강 진단")
    saving_rate = (net_income/income*100) if income else 0
    debt_ratio = (liabilities/assets*100) if assets else (100 if liabilities else 0)
    reserve_months = cash/expenses if expenses else 0
    c1,c2,c3=st.columns(3)
    c1.metric("소득 대비 저축·잔여율",f"{saving_rate:.1f}%")
    c2.metric("자산 대비 부채 비율",f"{debt_ratio:.1f}%")
    c3.metric("현금으로 버틸 수 있는 기간",f"{reserve_months:.1f}개월")
    st.markdown("#### 자동 진단 결과")
    feedback=[]
    if net_income < 0:
        feedback.append("🔴 이번 달 지출이 수입보다 많습니다. 우선 쇼핑·여가 및 변동 지출 항목부터 조정해 보세요.")
    elif saving_rate < 10:
        feedback.append("🟡 수입 중 남는 금액이 적은 편입니다. 작은 금액부터 저축 목표를 정하고 고정 지출을 점검해 보세요.")
    else:
        feedback.append("🟢 이번 달 수입보다 지출이 적어 잔액이 발생했습니다. 이 흐름을 지속할 수 있도록 저축 목표를 세워 보세요.")
    if assets and debt_ratio >= 50:
        feedback.append("🟠 자산 대비 부채 비율이 높은 편으로 계산됩니다. 부채 내역과 상환 계획을 확인해 보세요.")
    elif liabilities==0:
        feedback.append("🟢 입력한 부채가 없습니다. 카드 사용액도 결제 전에 지출로 관리하는 습관을 유지해 보세요.")
    if reserve_months < 1:
        feedback.append("🟡 현재 현금 잔액은 입력한 월 지출 기준 1개월 미만입니다. 예상치 못한 지출에 대비한 비상금을 고려해 보세요.")
    else:
        feedback.append(f"🟢 현재 현금 잔액은 입력한 월 지출 기준 약 {reserve_months:.1f}개월을 감당할 수 있는 수준입니다.")
    for f in feedback: st.write(f)
    st.divider()
    st.markdown("#### 생성형 AI 피드백 연결 준비")
    st.info("현재 버전은 입력 데이터에 기반한 규칙형 진단입니다. 실제 생성형 AI API를 연결하면 이 재무 요약을 바탕으로 개인화된 설명과 실행 가능한 조언을 자연어로 생성하도록 확장할 수 있습니다.")
    prompt=f"대학생의 재무 상태를 쉬운 말로 설명하고, 실행 가능한 조언 3가지를 제시해 주세요. 총수입 {income}원, 총지출 {expenses}원, 순손익 {net_income}원, 총자산 {assets}원, 총부채 {liabilities}원, 순자산 {net_assets}원. 교육용이며 단정적 금융 조언은 피해주세요."
    with st.expander("AI에 전달할 프롬프트 예시"):
        st.code(prompt)

st.divider()
# export
all_rows=pd.concat([income_df,bs],ignore_index=True)
col1,col2=st.columns([1,3])
with col1:
    st.download_button("📥 재무 데이터 CSV 다운로드",all_rows.to_csv(index=False).encode("utf-8-sig"),file_name="my_financial_statements.csv",mime="text/csv",use_container_width=True)
with col2:
    st.caption("시연용 예시값이 기본 입력되어 있습니다. 사이드바에서 자신의 상황에 맞게 숫자를 바꿔보세요.")
