import json

import pandas as pd
import streamlit as st
from google import genai

# -------------------- Page setup --------------------
st.set_page_config(page_title="자취생 가상 재무제표", page_icon="💸", layout="wide")

# Gemini model used for the AI analysis.
# If this model is unavailable for your API key, check the model list in Google AI Studio.
GEMINI_MODEL = "gemini-3.8-flash"

st.markdown("""
<style>
.block-container{padding-top:1.6rem;max-width:1200px}
[data-testid='stMetric']{background:#f4f7fb;padding:16px 18px;border-radius:14px;border:1px solid #e4eaf2}
.hero{padding:22px 24px;border-radius:18px;background:linear-gradient(120deg,#10243d,#1e456b);color:white;margin-bottom:18px}
.hero h1{color:white;margin:0}.hero p{color:#dce8f5;margin:6px 0 0}
.section-note{padding:12px 16px;background:#f4f7fb;border-radius:12px;margin-bottom:10px}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="hero"><h1>💸 자취생 가상 재무제표</h1>'
    '<p>내 돈의 흐름을 기록하고, 대학생활 시기별 소비 패턴까지 분석해 보세요.</p></div>',
    unsafe_allow_html=True,
)
st.caption(
    "교육용 시뮬레이션입니다. 입력값은 분석에 사용되며 실제 금융·세무 조언을 대체하지 않습니다."
)

# -------------------- Sidebar: Current month --------------------
with st.sidebar:
    st.header("🧾 이번 달 데이터")
    st.write("현재 월의 수입·지출·자산·부채를 입력하세요.")
    st.subheader("수입")
    allowance = st.number_input("용돈 (원)", min_value=0, value=300000, step=10000, key="current_allowance")
    wage = st.number_input("알바·근로 수입 (원)", min_value=0, value=600000, step=10000, key="current_wage")
    other_income = st.number_input("기타 수입 (원)", min_value=0, value=0, step=10000, key="current_other_income")

    st.subheader("지출")
    rent = st.number_input("월세·관리비 (원)", min_value=0, value=350000, step=10000, key="current_rent")
    food = st.number_input("식비 (원)", min_value=0, value=250000, step=10000, key="current_food")
    transport = st.number_input("교통비 (원)", min_value=0, value=60000, step=10000, key="current_transport")
    phone = st.number_input("통신비 (원)", min_value=0, value=50000, step=10000, key="current_phone")
    shopping = st.number_input("쇼핑·여가 (원)", min_value=0, value=120000, step=10000, key="current_shopping")
    other_expense = st.number_input("기타 지출 (원)", min_value=0, value=30000, step=10000, key="current_other_expense")

    st.subheader("자산")
    cash = st.number_input("현금·통장 잔액 (원)", min_value=0, value=800000, step=50000, key="current_cash")
    savings = st.number_input("저축·예금 (원)", min_value=0, value=500000, step=50000, key="current_savings")

    st.subheader("부채")
    loan = st.number_input("빌린 돈·대출 잔액 (원)", min_value=0, value=0, step=50000, key="current_loan")
    card_due = st.number_input("이번 달 카드 미결제액 (원)", min_value=0, value=80000, step=10000, key="current_card_due")

income = allowance + wage + other_income
expenses = rent + food + transport + phone + shopping + other_expense
net_income = income - expenses
assets = cash + savings
liabilities = loan + card_due
net_assets = assets - liabilities

# -------------------- Main summary --------------------
st.subheader("📊 재무 요약")
k1, k2, k3, k4 = st.columns(4)
k1.metric("월 총수입", f"{income:,.0f}원")
k2.metric("월 총지출", f"{expenses:,.0f}원")
k3.metric("월 순손익", f"{net_income:,.0f}원", delta=f"{net_income:,.0f}원")
k4.metric("순자산", f"{net_assets:,.0f}원")

tab1, tab2, tab3, tab4 = st.tabs(
    ["📑 손익계산서", "🏦 재무상태표", "🧠 재무 진단", "🎓 시기별 분석"]
)

with tab1:
    st.subheader("월간 손익계산서")
    income_df = pd.DataFrame({
        "항목": [
            "용돈", "알바·근로 수입", "기타 수입", "총수입",
            "월세·관리비", "식비", "교통비", "통신비", "쇼핑·여가",
            "기타 지출", "총지출", "당기순손익",
        ],
        "금액(원)": [
            allowance, wage, other_income, income, rent, food, transport,
            phone, shopping, other_expense, expenses, net_income,
        ],
    })
    st.dataframe(income_df, use_container_width=True, hide_index=True)
    if income:
        st.markdown("**지출 비중**")
        expense_df = pd.DataFrame({
            "지출 항목": ["월세·관리비", "식비", "교통비", "통신비", "쇼핑·여가", "기타"],
            "금액": [rent, food, transport, phone, shopping, other_expense],
        })
        st.bar_chart(expense_df.set_index("지출 항목"))

with tab2:
    st.subheader("현재 재무상태표")
    left, right = st.columns(2)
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

    bs = pd.DataFrame({
        "구분": ["현금·통장", "저축·예금", "총자산", "대출·빌린 돈", "카드 미결제", "총부채", "순자산"],
        "금액(원)": [cash, savings, assets, loan, card_due, liabilities, net_assets],
    })
    st.dataframe(bs, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("재무 건강 진단")
    saving_rate = (net_income / income * 100) if income else 0
    debt_ratio = (liabilities / assets * 100) if assets else (100 if liabilities else 0)
    reserve_months = cash / expenses if expenses else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("소득 대비 저축·잔여율", f"{saving_rate:.1f}%")
    c2.metric("자산 대비 부채 비율", f"{debt_ratio:.1f}%")
    c3.metric("현금으로 버틸 수 있는 기간", f"{reserve_months:.1f}개월")

    st.markdown("#### 자동 진단 결과")
    feedback = []
    if net_income < 0:
        feedback.append("🔴 이번 달 지출이 수입보다 많습니다. 우선 쇼핑·여가 및 변동 지출 항목부터 조정해 보세요.")
    elif saving_rate < 10:
        feedback.append("🟡 수입 중 남는 금액이 적은 편입니다. 작은 금액부터 저축 목표를 정하고 고정 지출을 점검해 보세요.")
    else:
        feedback.append("🟢 이번 달 수입보다 지출이 적어 잔액이 발생했습니다. 이 흐름을 지속할 수 있도록 저축 목표를 세워 보세요.")

    if assets and debt_ratio >= 50:
        feedback.append("🟠 자산 대비 부채 비율이 높은 편으로 계산됩니다. 부채 내역과 상환 계획을 확인해 보세요.")
    elif liabilities == 0:
        feedback.append("🟢 입력한 부채가 없습니다. 카드 사용액도 결제 전에 지출로 관리하는 습관을 유지해 보세요.")

    if reserve_months < 1:
        feedback.append("🟡 현재 현금 잔액은 입력한 월 지출 기준 1개월 미만입니다. 예상치 못한 지출에 대비한 비상금을 고려해 보세요.")
    else:
        feedback.append(f"🟢 현재 현금 잔액은 입력한 월 지출 기준 약 {reserve_months:.1f}개월을 감당할 수 있는 수준입니다.")

    for message in feedback:
        st.write(message)

    st.divider()
    st.markdown("#### 생성형 AI 피드백")
    st.info(
        "기본 재무 진단은 규칙 기반으로 작동합니다. "
        "아래 '시기별 분석' 탭에서는 기간별 데이터를 비교하고 Gemini API를 이용해 추가 분석을 요청할 수 있습니다."
    )

# -------------------- Period comparison and Gemini AI --------------------
with tab4:
    st.subheader("🎓 대학생활 시기별 재무 패턴 분석")
    st.write(
        "학기 중, 시험기간, 방학 데이터를 각각 입력하면 Python이 기간별 차이를 계산합니다. "
        "AI 분석은 입력한 데이터가 충분할 때 더 유용합니다."
    )

    period_names = ["학기 중", "시험기간", "방학기간"]
    period_fields = [
        ("용돈", "allowance"),
        ("알바·근로 수입", "wage"),
        ("기타 수입", "other_income"),
        ("월세·관리비", "rent"),
        ("식비", "food"),
        ("교통비", "transport"),
        ("통신비", "phone"),
        ("카페·배달", "cafe_delivery"),
        ("쇼핑·여가", "shopping"),
        ("교재·학업", "study"),
        ("기타 지출", "other_expense"),
    ]

    default_values = {
        "학기 중": {
            "allowance": 300000, "wage": 400000, "other_income": 0,
            "rent": 350000, "food": 250000, "transport": 60000,
            "phone": 50000, "cafe_delivery": 50000, "shopping": 80000,
            "study": 30000, "other_expense": 30000,
        },
        "시험기간": {
            "allowance": 300000, "wage": 300000, "other_income": 0,
            "rent": 350000, "food": 300000, "transport": 60000,
            "phone": 50000, "cafe_delivery": 120000, "shopping": 50000,
            "study": 50000, "other_expense": 30000,
        },
        "방학기간": {
            "allowance": 300000, "wage": 800000, "other_income": 0,
            "rent": 350000, "food": 200000, "transport": 30000,
            "phone": 50000, "cafe_delivery": 30000, "shopping": 150000,
            "study": 50000, "other_expense": 30000,
        },
    }

    st.caption(
        "입력창은 예시값이 포함되어 있습니다. 본인 데이터가 없다면 0으로 바꾸거나, "
        "예시를 참고해 가상의 시연 데이터를 사용할 수 있습니다."
    )

    period_data = {}
    period_cols = st.columns(3)

    for idx, period_name in enumerate(period_names):
        with period_cols[idx]:
            emoji = "🌸" if period_name == "학기 중" else "📚" if period_name == "시험기간" else "🏖️"
            st.markdown(f"### {emoji} {period_name}")
            with st.container(border=True):
                values = {}
                for label, key in period_fields:
                    values[key] = st.number_input(
                        f"{label} (원)",
                        min_value=0,
                        value=default_values[period_name][key],
                        step=10000,
                        key=f"period_{period_name}_{key}",
                    )

            p_income = values["allowance"] + values["wage"] + values["other_income"]
            p_expense = sum(
                values[key]
                for key in [
                    "rent", "food", "transport", "phone",
                    "cafe_delivery", "shopping", "study", "other_expense",
                ]
            )
            values["total_income"] = p_income
            values["total_expense"] = p_expense
            values["net"] = p_income - p_expense
            values["saving_rate"] = (values["net"] / p_income * 100) if p_income else 0
            period_data[period_name] = values

            st.metric("총수입", f"{p_income:,.0f}원")
            st.metric("총지출", f"{p_expense:,.0f}원")
            st.metric("월 순손익", f"{p_income - p_expense:,.0f}원")

    # Build comparison dataframe
    comparison_df = pd.DataFrame({
        "시기": period_names,
        "총수입": [period_data[p]["total_income"] for p in period_names],
        "총지출": [period_data[p]["total_expense"] for p in period_names],
        "순손익": [period_data[p]["net"] for p in period_names],
        "저축·잔여율(%)": [round(period_data[p]["saving_rate"], 1) for p in period_names],
    })

    st.divider()
    st.markdown("### 📈 기간별 비교")
    st.dataframe(comparison_df, use_container_width=True, hide_index=True)
    chart_df = comparison_df.set_index("시기")[["총수입", "총지출"]]
    st.bar_chart(chart_df)

    st.markdown("#### 항목별 지출 비교")
    category_labels = {
        "rent": "월세·관리비",
        "food": "식비",
        "transport": "교통비",
        "phone": "통신비",
        "cafe_delivery": "카페·배달",
        "shopping": "쇼핑·여가",
        "study": "교재·학업",
        "other_expense": "기타 지출",
    }
    category_compare = pd.DataFrame({
        "시기": period_names,
        **{
            label: [period_data[p][key] for p in period_names]
            for key, label in category_labels.items()
        },
    }).set_index("시기")
    st.bar_chart(category_compare)

    # Calculate changes against semester period
    base = period_data["학기 중"]
    insights = []
    for period in ["시험기간", "방학기간"]:
        data = period_data[period]
        income_diff = data["total_income"] - base["total_income"]
        expense_diff = data["total_expense"] - base["total_expense"]
        income_pct = income_diff / base["total_income"] * 100 if base["total_income"] else 0
        expense_pct = expense_diff / base["total_expense"] * 100 if base["total_expense"] else 0
        insights.append(
            f"**{period}**: 학기 중 대비 수입 {income_diff:+,.0f}원 ({income_pct:+.1f}%), "
            f"지출 {expense_diff:+,.0f}원 ({expense_pct:+.1f}%)"
        )

    st.markdown("#### 자동 비교 요약")
    for item in insights:
        st.write(item)

    st.divider()
    st.markdown("### 🤖 Gemini 생성형 AI 맞춤 분석")
    st.write(
        "아래 버튼을 누르면 기간별 수입·지출·항목 변화 데이터가 Gemini에 전달되어 "
        "해석과 실천 제안을 생성합니다."
    )

    # Read the Gemini API key from Streamlit Cloud Secrets.
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

    ai_available = bool(api_key)
    if not ai_available:
        st.warning(
            "Gemini API 키가 아직 설정되지 않았습니다. "
            "비교 그래프와 자동 비교 요약은 API 키 없이도 작동합니다."
        )
        with st.expander("Streamlit Cloud에 Gemini API 키 설정하기"):
            st.markdown("""
1. [Google AI Studio](https://aistudio.google.com/apikey)에서 Gemini API 키를 발급받습니다.
2. Streamlit Cloud에서 배포 앱의 **Settings → Secrets**로 이동합니다.
3. 아래 내용을 입력하고 저장합니다.

```toml
GEMINI_API_KEY = "여기에_본인의_Gemini_API_키"
```

4. 앱이 재시작된 뒤 이 탭을 새로고침합니다.
5. API 키를 GitHub 코드에 직접 입력하거나 공개하지 마세요.
""")
    else:
        st.success(f"Gemini API 키가 설정되어 있습니다. 분석 모델: `{GEMINI_MODEL}`")

    if st.button("✨ 시기별 AI 분석 생성", type="primary", disabled=not ai_available):
        payload = {
            period: {
                "income": period_data[period]["total_income"],
                "expenses": period_data[period]["total_expense"],
                "net": period_data[period]["net"],
                "saving_rate_percent": round(period_data[period]["saving_rate"], 1),
                "expense_breakdown": {
                    label: period_data[period][key]
                    for key, label in category_labels.items()
                },
                "income_breakdown": {
                    "allowance": period_data[period]["allowance"],
                    "wage": period_data[period]["wage"],
                    "other_income": period_data[period]["other_income"],
                },
            }
            for period in period_names
        }

     
prompt = f"""
너는 독립적이고 객관적인 외부 감사인의 관점에서
대학생 개인 재무제표를 검토하는 전문 AI 감사인이다.

다음은 사용자가 입력한 학기 중, 시험기간, 방학의
수입 및 지출 데이터이다.

[감사 목적]
사용자의 재무 상태를 객관적으로 검토하고
재무적 위험요소와 개선사항을 발견한다.

[검토 절차]

1. 재무제표 검토
- 총수입과 총지출의 계산 관계 확인
- 기간별 순손익 검토
- 지출 항목별 비중 및 변화 분석
- 제공된 자료만으로 확인할 수 없는 사항은
  확인 불가라고 명시한다.

2. 위험요소 발견
- 특정 기간의 과도한 지출
- 수입 대비 지출 비율 증가
- 반복적인 적자 발생 가능성
- 저축 여력 및 비상자금 부족 가능성
- 시기별 소비패턴의 변화

3. 외부 감사인 검토 의견
다음 세 가지 중 하나로 평가한다.
- 양호: 중대한 재무 위험이 발견되지 않음
- 주의: 개선이 필요한 재무 항목이 발견됨
- 위험: 중요한 재무 위험이 발견됨

평가 근거와 구체적인 수치를 반드시 제시한다.
입력 자료만으로 판단할 수 없는 사항은 추측하지 않는다.

4. 개선 권고사항
- 대학생의 학기 및 시험기간 생활패턴 고려
- 방학기간 수입 활용 방안 제시
- 구체적인 지출 개선 방법 3가지 제시
- 다음 학기 재무관리 전략 제안

[보고서 출력 형식]

# 외부 감사인 재무 검토 보고서

## 1. 종합 검토 의견
## 2. 재무제표 검토 결과
## 3. 주요 위험요소 및 발견사항
## 4. 기간별 재무패턴 분석
## 5. 감사인 개선 권고사항
## 6. 최종 검토 의견

객관적이고 전문적인 보고서 문체로 작성한다.
수치와 판단 근거를 구분한다.
실제 공인회계사의 법정 감사의견인 것처럼 표현하지 않는다.

[사용자 재무 데이터]
{payload}
"""


        with st.spinner("Gemini가 입력한 시기별 데이터를 비교하고 있습니다..."):
            try:
                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                )
                analysis_text = response.text

                if analysis_text and analysis_text.strip():
                    st.markdown("####📋 AI 외부 감사인 검토 보고서")
                    st.markdown(analysis_text)
                else:
                    st.error(
                        "Gemini에서 분석 문장을 받지 못했습니다. "
                        "다른 모델을 선택하거나 잠시 후 다시 시도해 주세요."
                    )
            except Exception as error:
                st.error("Gemini AI 분석 중 오류가 발생했습니다.")
                st.caption(
                    "오류 상세 내용을 확인해 주세요. API 키, 모델 사용 가능 여부, "
                    "무료 사용량 한도 및 네트워크 상태를 점검하면 됩니다."
                )
                st.code(str(error))

# -------------------- Export --------------------
st.divider()
all_rows = pd.concat([income_df, bs], ignore_index=True)
col1, col2 = st.columns([1, 3])

with col1:
    st.download_button(
        "📥 현재 재무 데이터 CSV 다운로드",
        all_rows.to_csv(index=False).encode("utf-8-sig"),
        file_name="my_financial_statements.csv",
        mime="text/csv",
        use_container_width=True,
    )

with col2:
    st.caption(
        "현재 재무 데이터 CSV에는 손익계산서·재무상태표가 포함됩니다. "
        "시기별 분석 자료는 아래 별도 파일로 내려받을 수 있습니다."
    )

period_export_rows = []
for period in period_names:
    values = period_data[period]
    period_export_rows.append({
        "시기": period,
        "총수입": values["total_income"],
        "총지출": values["total_expense"],
        "순손익": values["net"],
        "저축·잔여율(%)": round(values["saving_rate"], 1),
    })
    for key, label in category_labels.items():
        period_export_rows.append({
            "시기": period,
            "항목": label,
            "금액(원)": values[key],
        })

period_export_df = pd.DataFrame(period_export_rows)
st.download_button(
    "📥 시기별 분석 데이터 CSV 다운로드",
    period_export_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="period_finance_comparison.csv",
    mime="text/csv",
)

# -------------------- 독립 가능성 체크 (맨 끝 추가용) --------------------
st.divider()
st.subheader("🚀 완전 독립 가능성 체크")
st.caption("입력한 현재 재무 상태(순자산·월 순손익·용돈 제외 수입)와 목표 금액을 기준으로 독립 준비 정도를 확인합니다.")

g1, g2, g3 = st.columns(3)
with g1:
    target_goal = st.number_input("목표 독립 자금 (원)", min_value=0, value=8000000, step=500000, key="goal_seed_money")
with g2:
    target_monthly_exp = st.number_input("독립 후 예상 월 지출 (원)", min_value=100000, value=max(int(expenses), 800000), step=50000, key="goal_monthly_exp")
with g3:
    target_months = st.number_input("목표 달성 기간 (개월)", min_value=1, max_value=60, value=12, step=1, key="goal_months")

self_income = wage + other_income
remaining = max(target_goal - net_assets, 0)
monthly_needed = remaining / target_months
progress = min(max(net_assets / target_goal, 0.0), 1.0) if target_goal > 0 else 1.0
diff_self = self_income - target_monthly_exp

st.markdown("#### 1️⃣ 목표 자금까지 남은 금액")
m1, m2, m3, m4 = st.columns(4)
m1.metric("현재 순자산", f"{net_assets:,.0f}원")
m2.metric("목표까지 남은 금액", f"{remaining:,.0f}원")
m3.metric("월 필요 저축액", f"{monthly_needed:,.0f}원")
m4.metric("현재 월 순손익", f"{net_income:,.0f}원")

st.progress(progress, text=f"목표 달성률: {progress * 100:.1f}%")

if remaining == 0:
    st.success("목표 독립 자금 기준을 충족했습니다.")
elif net_income <= 0:
    st.warning(f"목표까지 {remaining:,.0f}원이 남았고, 현재 월 순손익은 {net_income:,.0f}원입니다. 지출 조정이나 수입 증가로 먼저 흑자를 만드는 것이 좋습니다.")
elif net_income >= monthly_needed:
    est_months = remaining / net_income
    st.info(f"현재 월 순손익({net_income:,.0f}원)으로 목표 저축액({monthly_needed:,.0f}원)을 감당할 수 있습니다. 이 추세면 약 {est_months:.1f}개월 뒤 도달 가능합니다.")
else:
    st.warning(f"목표 기간 내 달성을 위해 매월 {monthly_needed - net_income:,.0f}원의 추가 여유가 필요합니다.")

st.markdown("#### 2️⃣ 용돈 없이 월 지출 감당 가능 여부")
s1, s2, s3 = st.columns(3)
s1.metric("용돈 제외 월 수입", f"{self_income:,.0f}원")
s2.metric("독립 후 예상 월 지출", f"{target_monthly_exp:,.0f}원")
s3.metric("월 여유 / 부족액", f"{diff_self:+,.0f}원")

if diff_self >= 0:
    st.success(f"용돈 없이도 예상 월 지출을 감당할 수 있습니다. (월 여유 {diff_self:,.0f}원)")
else:
    st.warning(f"용돈 없이 생활하려면 월 {abs(diff_self):,.0f}원이 부족합니다. 근로·기타 수입을 늘리거나 예상 월 지출을 낮춰야 합니다.")
