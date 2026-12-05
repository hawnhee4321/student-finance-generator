import json
import math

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

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📑 손익계산서", "🏦 재무상태표", "🧠 재무 진단", "🎓 시기별 분석", "🔎 외부 감사인 검토"]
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
너는 대학생의 재무습관을 돕는 교육용 재무 코치다. 아래 실제 입력 데이터를 비교해서 한국어로 분석해라.
- 데이터가 보여주는 사실과 가능한 원인 추정을 구분해라. 데이터만으로 원인을 확정하지 마라.
- 세 기간을 비교하고, 가장 눈에 띄는 수입/지출 변화와 지출 항목을 구체적인 금액으로 언급해라.
- 저축·잔여율이 음수인 기간이 있다면 적자라고 설명하되 낙인찍지 마라.
- 대학생의 학기/시험/방학 생활을 고려한 실행 가능한 조언 3개를 제안해라.
- 사용자가 입력한 자료 외의 사실을 지어내지 마라.
- 투자 추천이나 확정적 금융 조언은 하지 말고 교육용 설명으로 작성해라.

데이터(JSON):
{json.dumps(payload, ensure_ascii=False, indent=2)}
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
                    st.markdown("#### AI 분석 결과")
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


# -------------------- External auditor-style review --------------------
with tab5:
    st.subheader("🔎 외부 감사인 관점의 재무 검토")
    st.write(
        "입력된 재무자료의 계산 일관성, 분류 및 누락 가능성, 재무 위험을 "
        "검토하고 교육용 검토 의견과 개선 권고를 제공합니다."
    )
    st.info(
        "이 기능은 입력값을 바탕으로 한 교육용 모의 검토입니다. "
        "법정 외부감사, 회계감사 기준에 따른 감사업무 또는 실제 감사의견이 아닙니다."
    )

    # Deterministic checks are performed in Python before asking Gemini to interpret them.
    audit_checks = []

    # 1) Arithmetic and statement consistency
    calculated_income = allowance + wage + other_income
    calculated_expenses = rent + food + transport + phone + shopping + other_expense
    calculated_assets = cash + savings
    calculated_liabilities = loan + card_due
    calculated_net_assets = calculated_assets - calculated_liabilities

    arithmetic_ok = (
        income == calculated_income
        and expenses == calculated_expenses
        and assets == calculated_assets
        and liabilities == calculated_liabilities
        and net_assets == calculated_net_assets
        and net_income == income - expenses
    )
    audit_checks.append({
        "검토 영역": "계산 일관성",
        "결과": "정상" if arithmetic_ok else "확인 필요",
        "검토 내용": "입력 항목 합계와 요약 수치의 일치 여부"
    })

    # 2) Classification and completeness prompts. These are not asserted as errors.
    classification_notes = []
    if card_due > 0:
        classification_notes.append(
            "카드 미결제액이 부채로 반영되어 있습니다. 해당 카드 사용액이 지출에도 이미 포함됐는지 확인해 이중 계산 여부를 점검하세요."
        )
    if loan > 0:
        classification_notes.append(
            "대출·차입금 잔액이 입력되어 있습니다. 상환 예정액, 이자 및 만기 정보를 별도로 확인하세요."
        )
    if cash == 0 and savings == 0:
        classification_notes.append(
            "현금·통장 및 저축·예금 잔액이 모두 0원입니다. 실제 보유 자산의 누락 여부를 확인하세요."
        )
    if other_income > 0 or other_expense > 0:
        classification_notes.append(
            "기타 수입·지출 항목이 존재합니다. 거래 성격을 설명할 수 있도록 세부 내역이나 증빙을 보관하는 것이 좋습니다."
        )
    if not classification_notes:
        classification_notes.append(
            "현재 입력값만으로 뚜렷한 분류 확인 항목은 발견되지 않았습니다. 다만 입력하지 않은 계좌, 현금, 미지급금 등이 없는지는 별도로 확인해야 합니다."
        )

    audit_checks.append({
        "검토 영역": "분류 및 완전성",
        "결과": "추가 확인" if any([card_due > 0, loan > 0, cash == 0 and savings == 0, other_income > 0, other_expense > 0]) else "자료 확인",
        "검토 내용": "카드 미결제액, 차입금, 기타 항목 및 미입력 자산·부채 가능성"
    })

    # 3) Financial risk indicators
    audit_risks = []
    if net_income < 0:
        audit_risks.append("월간 지출이 수입을 초과하여 적자가 발생했습니다.")
    if assets > 0 and debt_ratio >= 50:
        audit_risks.append(f"자산 대비 부채 비율이 {debt_ratio:.1f}%로 계산됩니다. 부채 구성과 상환 능력을 추가 검토하세요.")
    elif assets == 0 and liabilities > 0:
        audit_risks.append("입력된 자산은 0원이고 부채는 존재합니다. 자산 누락 여부와 단기 상환 부담을 확인하세요.")
    if expenses > 0 and reserve_months < 1:
        audit_risks.append(f"현금 잔액으로 감당 가능한 기간이 약 {reserve_months:.1f}개월입니다. 비상자금 부족 가능성이 있습니다.")
    if income > 0 and wage / income < 0.25 and allowance > 0:
        audit_risks.append("총수입 중 용돈 비중이 상대적으로 큽니다. 용돈이 중단될 경우를 가정한 별도 현금흐름 검토가 필요합니다.")
    if not audit_risks:
        audit_risks.append("현재 계산된 주요 지표에서 뚜렷한 경고 신호는 확인되지 않았습니다. 이는 입력자료의 완전성이나 미래의 안정성을 보증하지 않습니다.")

    audit_checks.append({
        "검토 영역": "재무 위험",
        "결과": "주의" if net_income < 0 or (assets > 0 and debt_ratio >= 50) or (expenses > 0 and reserve_months < 1) else "지표 확인",
        "검토 내용": "월간 손익, 부채 비율, 현금 보유 기간 및 수입 의존도"
    })

    audit_df = pd.DataFrame(audit_checks)
    st.markdown("### ① 검토 항목별 결과")
    st.dataframe(audit_df, use_container_width=True, hide_index=True)

    audit_col1, audit_col2, audit_col3 = st.columns(3)
    audit_col1.metric("계산 일관성", "정상" if arithmetic_ok else "확인 필요")
    audit_col2.metric("자산 대비 부채 비율", f"{debt_ratio:.1f}%")
    audit_col3.metric("현금 보유 기간", f"{reserve_months:.1f}개월")

    st.markdown("### ② 확인이 필요한 사항")
    for note in classification_notes:
        st.write(f"• {note}")
    for risk in audit_risks:
        st.warning(risk)

    st.markdown("### ③ 외부 감사인 관점의 검토 범위")
    st.write(
        "- **재무제표 계산:** 입력된 수입·지출·자산·부채 합계 및 순자산 계산을 재검산합니다.\n"
        "- **분류 및 완전성:** 카드 미결제액, 차입금, 기타 항목과 입력 누락 가능성을 확인하도록 안내합니다.\n"
        "- **위험 평가:** 적자, 부채 부담, 현금 보유 기간 및 수입 의존도를 검토합니다.\n"
        "- **증빙 확인:** 실제 거래내역·영수증·계좌 잔액을 확인하지 못하므로 자료의 진위나 완전성을 확정하지 않습니다."
    )

    st.divider()
    st.markdown("### ④ Gemini AI 검토 의견 및 개선 권고")
    st.write(
        "Python이 계산한 지표와 확인 사항을 Gemini에 전달해 종합적인 교육용 검토 보고서를 생성합니다."
    )

    if st.button("🔎 외부 감사인 검토 보고서 생성", type="primary", key="generate_auditor_report", disabled=not ai_available):
        audit_payload = {
            "monthly_financials": {
                "income": income,
                "income_breakdown": {
                    "allowance": allowance,
                    "wage": wage,
                    "other_income": other_income
                },
                "expenses": expenses,
                "expense_breakdown": {
                    "rent": rent,
                    "food": food,
                    "transport": transport,
                    "phone": phone,
                    "shopping_leisure": shopping,
                    "other_expense": other_expense
                },
                "net_income": net_income,
                "assets": assets,
                "asset_breakdown": {"cash": cash, "savings": savings},
                "liabilities": liabilities,
                "liability_breakdown": {"loan": loan, "card_due": card_due},
                "net_assets": net_assets,
                "saving_rate_percent": round(saving_rate, 1),
                "debt_ratio_percent": round(debt_ratio, 1),
                "cash_reserve_months": round(reserve_months, 1)
            },
            "period_comparison": {
                period: {
                    "income": period_data[period]["total_income"],
                    "expenses": period_data[period]["total_expense"],
                    "net": period_data[period]["net"],
                    "saving_rate_percent": round(period_data[period]["saving_rate"], 1)
                }
                for period in period_names
            },
            "independence_plan": {
                "goal_fund": independence_goal,
                "remaining_goal": remaining_goal,
                "required_monthly_saving": round(required_monthly_saving),
                "estimated_independent_monthly_expenses": estimated_independent_expenses,
                "income_without_allowance": income_without_allowance,
                "independent_monthly_balance": independent_monthly_balance
            },
            "python_checks": {
                "arithmetic_consistency": arithmetic_ok,
                "classification_notes": classification_notes,
                "risk_indicators": audit_risks
            }
        }

        audit_prompt = f"""
너는 대학생의 개인 재무자료를 검토하는 교육용 외부 감사인 역할을 수행한다.
아래 제공된 입력 데이터만을 근거로 한국어 검토 보고서를 작성하라.

중요한 제한:
- 이 결과는 교육용 모의 검토이며 법정 외부감사, 실제 회계감사 또는 감사의견이 아니다.
- 실제 증빙, 계좌, 계약서, 영수증을 확인하지 않았으므로 자료의 진위·완전성을 확정하지 마라.
- 확인된 계산 사실, 잠재적 위험, 추가 확인이 필요한 사항을 명확히 구분하라.
- 데이터에 없는 거래나 사실을 만들어내지 마라.
- 오류가 확정되지 않은 경우 '오류'라고 단정하지 말고 '확인 필요' 또는 '누락 가능성'이라고 표현하라.
- 카드 미결제액이 부채로 반영된 점과 카드 사용액이 지출에도 포함됐을 때의 이중 계산 가능성을 검토하라.
- 개인 재무자료이므로 기업회계기준 위반이나 적정/한정/부적정/의견거절 등 법정 감사의견을 부여하지 마라.

다음 목차를 반드시 사용하라:
1. 검토 목적 및 범위
2. 재무제표 계산 일관성 검토
3. 자산·부채 분류 및 누락 가능성
4. 재무 위험 평가
5. 추가로 확인할 증빙 및 질문
6. 개선 권고사항 (우선순위가 높은 순서로 3개)
7. 종합 검토 의견

금액은 원 단위로 구체적으로 언급하고, 입력값으로 확인할 수 없는 부분은 한계를 밝혀라.

검토 데이터(JSON):
{json.dumps(audit_payload, ensure_ascii=False, indent=2)}
"""

        with st.spinner("Gemini가 재무자료를 검토하고 있습니다..."):
            try:
                audit_client = genai.Client(api_key=api_key)
                audit_response = audit_client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=audit_prompt,
                )
                audit_text = audit_response.text

                if audit_text and audit_text.strip():
                    st.markdown("#### 생성된 교육용 검토 보고서")
                    st.markdown(audit_text)
                    st.caption(
                        "본 보고서는 사용자가 입력한 자료를 바탕으로 생성된 교육용 참고자료이며, "
                        "실제 외부감사인의 감사보고서가 아닙니다."
                    )
                else:
                    st.error("Gemini에서 검토 의견을 받지 못했습니다. 잠시 후 다시 시도해 주세요.")
            except Exception as error:
                st.error("외부 감사인 AI 검토 중 오류가 발생했습니다.")
                st.caption("API 키, 모델 사용 가능 여부, 무료 사용량 한도 및 네트워크 상태를 확인해 주세요.")
                st.code(str(error))

    elif not ai_available:
        st.warning("Gemini API 키가 설정되어 있지 않아 AI 검토 보고서를 생성할 수 없습니다. 위의 시기별 분석 탭과 동일한 GEMINI_API_KEY 설정을 사용합니다.")

    st.caption(
        "검토 범위는 현재 입력된 자료에 한정됩니다. 실제 감사처럼 독립적인 증빙 확인이나 "
        "거래처 조회를 수행하지 않으며, 검토 결과가 재무자료의 정확성을 보증하지 않습니다."
    )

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

# -------------------- Independence readiness assessment --------------------
st.divider()
st.header("🏡 대학생 완전 독립 준비 진단")
st.write(
    "현재 재무 상태와 독립 목표를 바탕으로 목돈 준비 정도와 "
    "부모님 용돈 없이 독립생활을 유지할 수 있는지를 점검합니다."
)

st.subheader("① 나의 독립 목표 설정")
goal_col1, goal_col2, goal_col3 = st.columns(3)

with goal_col1:
    independence_goal = st.number_input(
        "목표 독립 자금 (원)",
        min_value=0,
        value=10_000_000,
        step=500_000,
        key="independence_goal",
        help="보증금, 초기 정착비, 비상금 등을 합산한 목표 금액입니다.",
    )

with goal_col2:
    estimated_independent_expenses = st.number_input(
        "독립 후 예상 월 지출 (원)",
        min_value=0,
        value=max(int(expenses), 800_000),
        step=50_000,
        key="estimated_independent_expenses",
        help="독립생활을 시작한 뒤 매월 지출할 것으로 예상하는 금액입니다.",
    )

with goal_col3:
    target_months = st.number_input(
        "목표 달성 기간 (개월)",
        min_value=1,
        value=24,
        step=1,
        key="independence_target_months",
        help="목표 독립 자금을 모으기까지 계획한 기간입니다.",
    )

# Current net assets and monthly net income are calculated from the
# financial data entered in the sidebar above.
remaining_goal = max(independence_goal - net_assets, 0)
required_monthly_saving = (
    remaining_goal / target_months if target_months > 0 else 0
)
achievement_rate = (
    max(0, min(net_assets / independence_goal * 100, 100))
    if independence_goal > 0
    else 100
)

st.subheader("② 독립 자금 준비 현황")
ind_col1, ind_col2, ind_col3, ind_col4 = st.columns(4)

ind_col1.metric("현재 순자산", f"{net_assets:,.0f}원")
ind_col2.metric("목표까지 남은 금액", f"{remaining_goal:,.0f}원")
ind_col3.metric("월 필요 저축액", f"{required_monthly_saving:,.0f}원")
ind_col4.metric("현재 월 순손익", f"{net_income:,.0f}원")

st.markdown("**독립 자금 목표 달성률**")
st.progress(achievement_rate / 100)
st.caption(
    f"현재 순자산 기준 목표 달성률: {achievement_rate:.1f}% "
    f"({net_assets:,.0f}원 / 목표 {independence_goal:,.0f}원)"
)

if independence_goal <= 0:
    st.info("목표 독립 자금을 0원보다 큰 금액으로 설정하면 달성 상태를 확인할 수 있습니다.")
elif net_assets >= independence_goal:
    st.success(
        "🎉 현재 순자산이 목표 독립 자금 이상입니다. "
        "다만 실제 독립 전에는 보증금, 이사비, 초기 생활비와 비상금 등을 "
        "다시 확인하는 것이 좋습니다."
    )
elif net_income <= 0:
    st.warning(
        "현재 월 순손익이 0원 이하입니다. 독립 자금을 모으기 전에 "
        "고정·변동 지출을 점검하거나 수입을 늘려 월간 흑자로 전환하는 것이 우선입니다."
    )
elif net_income >= required_monthly_saving:
    estimated_months_to_goal = math.ceil(remaining_goal / net_income)
    st.success(
        f"현재 월 순손익이 목표 기간 내 월 필요 저축액 이상입니다. "
        f"현재 순손익이 매월 유지된다고 가정하면 약 "
        f"{estimated_months_to_goal}개월 후 목표 자금에 도달할 수 있습니다."
    )
else:
    monthly_shortfall = required_monthly_saving - net_income
    st.warning(
        f"현재 월 순손익만으로는 설정한 기간 안에 목표 자금을 모으기 어렵습니다. "
        f"목표 기간을 맞추려면 매월 약 {monthly_shortfall:,.0f}원의 "
        f"추가 여유 자금이 필요합니다."
    )

st.caption(
    "계산 가정: 현재 순자산을 독립 자금으로 활용할 수 있고, "
    "현재 월 순손익을 매월 저축할 수 있다고 단순 가정합니다. "
    "실제 자금 도달 시점은 수입·지출 변화와 자금 사용 여부에 따라 달라집니다."
)

st.divider()
st.subheader("③ 부모님 용돈 없이 독립생활 유지하기")
income_without_allowance = wage + other_income
independent_monthly_balance = (
    income_without_allowance - estimated_independent_expenses
)

ind2_col1, ind2_col2, ind2_col3 = st.columns(3)
ind2_col1.metric(
    "용돈 제외 월수입",
    f"{income_without_allowance:,.0f}원",
)
ind2_col2.metric(
    "독립 후 예상 월 지출",
    f"{estimated_independent_expenses:,.0f}원",
)
ind2_col3.metric(
    "월 여유 / 부족액",
    f"{independent_monthly_balance:+,.0f}원",
    delta=f"{independent_monthly_balance:+,.0f}원",
)

if independent_monthly_balance >= 0:
    st.success(
        f"✅ 현재 입력한 알바·근로 수입과 기타 수입만으로 "
        f"예상 독립 생활비를 감당할 수 있습니다. "
        f"매월 약 {independent_monthly_balance:,.0f}원의 여유가 있습니다."
    )
else:
    monthly_income_gap = abs(independent_monthly_balance)
    st.warning(
        f"현재는 부모님 용돈을 제외한 수입만으로 독립 후 생활비를 "
        f"충당하기 어렵습니다. 매월 약 {monthly_income_gap:,.0f}원의 "
        f"수입을 추가로 확보하거나 같은 금액만큼 예상 지출을 줄여야 합니다."
    )

st.caption(
    "이 진단은 입력한 월 근로·기타 수입과 예상 생활비만 비교합니다. "
    "수입의 지속 가능성, 보증금 대출 상환, 초기 정착비, 세금 및 예상치 못한 지출은 "
    "별도로 고려해야 합니다."
)
