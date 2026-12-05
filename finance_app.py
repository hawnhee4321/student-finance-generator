"""GitHub 교체용 단일 파일. 실행: streamlit run app.py
finance_core.py 등 별도 계산 모듈은 필요하지 않습니다.
"""
from __future__ import annotations

import hashlib
import json

import pandas as pd
import streamlit as st

# -------------------- 단일 파일 계산 함수 시작 --------------------
import math
from collections.abc import Mapping

INCOME_LABELS = {
    "allowance": "용돈",
    "wage": "알바·근로 수입",
    "other_income": "기타 수입",
}
CURRENT_EXPENSE_LABELS = {
    "rent": "월세·관리비",
    "food": "식비",
    "transport": "교통비",
    "phone": "통신비",
    "shopping": "쇼핑·여가",
    "other_expense": "기타 지출",
}
PERIOD_EXPENSE_LABELS = {
    "rent": "월세·관리비",
    "food": "식비(카페·배달 제외)",
    "transport": "교통비",
    "phone": "통신비",
    "cafe_delivery": "카페·배달",
    "shopping": "쇼핑·여가",
    "study": "교재·학업",
    "other_expense": "기타 지출",
}
ASSET_LABELS = {"cash": "현금·통장 잔액", "savings": "저축·예금"}
LIABILITY_LABELS = {"loan": "빌린 돈·대출 잔액", "card_due": "카드 미결제액"}
PERIOD_NAMES = ("학기 중", "시험기간", "방학기간")


def _amounts(values: Mapping, keys) -> dict[str, int]:
    """누락·음수·소수 금액을 조용히 0원으로 바꾸지 않고 명확히 거부한다."""
    result = {}
    for key in keys:
        value = values[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{key}: 숫자 금액이 필요합니다.")
        if not math.isfinite(value) or value < 0 or int(value) != value:
            raise ValueError(f"{key}: 0 이상의 정수 금액이 필요합니다.")
        result[key] = int(value)
    return result


def percentage(numerator: int | float, denominator: int | float):
    """분모가 0이면 계산 불가(None). 무한대·가짜 0%를 만들지 않는다."""
    return numerator / denominator * 100 if denominator > 0 else None


def monthly_snapshot(values: Mapping) -> dict:
    keys = [*INCOME_LABELS, *CURRENT_EXPENSE_LABELS, *ASSET_LABELS, *LIABILITY_LABELS]
    amounts = _amounts(values, keys)
    income = sum(amounts[k] for k in INCOME_LABELS)
    expenses = sum(amounts[k] for k in CURRENT_EXPENSE_LABELS)
    assets = sum(amounts[k] for k in ASSET_LABELS)
    liabilities = sum(amounts[k] for k in LIABILITY_LABELS)
    net = income - expenses
    return {
        "amounts": amounts,
        "income": income,
        "expenses": expenses,
        "net_income": net,
        "assets": assets,
        "liabilities": liabilities,
        "net_assets": assets - liabilities,
        "saving_rate_percent": percentage(net, income),
        "debt_ratio_percent": percentage(liabilities, assets),
        "cash_reserve_months": amounts["cash"] / expenses if expenses > 0 else None,
        "allowance_share_percent": percentage(amounts["allowance"], income),
    }


def period_snapshot(values: Mapping) -> dict:
    amounts = _amounts(values, [*INCOME_LABELS, *PERIOD_EXPENSE_LABELS])
    income = sum(amounts[k] for k in INCOME_LABELS)
    expenses = sum(amounts[k] for k in PERIOD_EXPENSE_LABELS)
    net = income - expenses
    return {
        "amounts": amounts,
        "total_income": income,
        "total_expense": expenses,
        "net": net,
        "saving_rate_percent": percentage(net, income),
    }


def period_changes(periods: Mapping) -> list[dict]:
    base = periods["학기 중"]
    result = []
    for name in ("시험기간", "방학기간"):
        data = periods[name]
        income_diff = data["total_income"] - base["total_income"]
        expense_diff = data["total_expense"] - base["total_expense"]
        result.append({
            "period": name,
            "income_difference": income_diff,
            "expense_difference": expense_diff,
            "income_change_percent": percentage(income_diff, base["total_income"]),
            "expense_change_percent": percentage(expense_diff, base["total_expense"]),
        })
    return result


def independence_plan(snapshot: Mapping, goal: int, expected_expenses: int, months: int) -> dict:
    goal = _amounts({"goal": goal}, ["goal"])["goal"]
    expected_expenses = _amounts({"expenses": expected_expenses}, ["expenses"])["expenses"]
    months = _amounts({"months": months}, ["months"])["months"]
    if months < 1:
        raise ValueError("목표 달성 기간은 1개월 이상이어야 합니다.")
    net_assets = snapshot["net_assets"]
    net_income = snapshot["net_income"]
    remaining = max(goal - net_assets, 0) if goal > 0 else None
    # 원 단위로 올림해 목표에 모자라는 저축액을 제시하지 않는다.
    required = math.ceil(remaining / months) if remaining is not None else None
    achievement = max(0.0, min(net_assets / goal * 100, 100.0)) if goal > 0 else None
    if remaining == 0:
        estimated_months = 0
    elif remaining is not None and net_income > 0:
        estimated_months = math.ceil(remaining / net_income)
    else:
        estimated_months = None
    income_without_allowance = snapshot["amounts"]["wage"] + snapshot["amounts"]["other_income"]
    return {
        "goal_fund": goal,
        "target_months": months,
        "remaining_goal": remaining,
        "required_monthly_saving": required,
        "achievement_rate_percent": achievement,
        "estimated_months_to_goal": estimated_months,
        "estimated_independent_monthly_expenses": expected_expenses,
        "income_without_allowance": income_without_allowance,
        "independent_monthly_balance": income_without_allowance - expected_expenses,
    }


def review_snapshot(snapshot: Mapping) -> dict:
    """재집계는 프로그램 내부 자기점검이지 증빙 감사가 아니다."""
    a = snapshot["amounts"]
    income = sum(a[k] for k in INCOME_LABELS)
    expenses = sum(a[k] for k in CURRENT_EXPENSE_LABELS)
    assets = sum(a[k] for k in ASSET_LABELS)
    liabilities = sum(a[k] for k in LIABILITY_LABELS)
    arithmetic_ok = (
        snapshot["income"] == income
        and snapshot["expenses"] == expenses
        and snapshot["assets"] == assets
        and snapshot["liabilities"] == liabilities
        and snapshot["net_assets"] == assets - liabilities
        and snapshot["net_income"] == income - expenses
    )
    notes = []
    if a["card_due"] > 0:
        notes.append(
            "카드로 구입한 생활비를 지출에, 아직 갚지 않은 금액을 부채에 함께 반영하는 것 자체는 "
            "중복 계산이 아닙니다. 카드 사용 때 지출로 기록했다면 결제대금 납부 때 같은 금액을 "
            "다시 지출로 더하지 않았는지 확인하세요. 과거 달 카드 사용액도 이번 달 지출에 "
            "무조건 다시 포함하지 마세요."
        )
    if a["loan"] > 0:
        notes.append(
            "차입금 잔액의 만기·이자·상환 예정액을 별도로 확인하세요. 대출 원금 수령은 일반 수입, "
            "원금 상환은 생활비 지출과 구분해야 합니다. 이 앱에는 별도 현금흐름표가 없습니다."
        )
    if assets == 0:
        notes.append("입력한 자산이 0원입니다. 실제로 보유한 현금·예금·기타 자산이 누락되지 않았는지 확인하세요.")
    if a["other_income"] > 0 or a["other_expense"] > 0:
        notes.append("기타 수입·지출의 거래 성격과 증빙을 확인하세요. 내부 계좌이체·저축이 중복 지출로 기록되지 않도록 구분하세요.")
    notes.append(
        "수입·지출은 같은 한 달의 금액, 자산·부채는 같은 월말의 잔액으로 맞추세요. "
        "현재 입력만으로 전월 대비 순자산 증감과 당월 순손익을 대사할 수는 없습니다."
    )
    risks = []
    if snapshot["net_income"] < 0:
        risks.append(f"월간 지출이 수입보다 {-snapshot['net_income']:,}원 많습니다.")
    ratio = snapshot["debt_ratio_percent"]
    if assets == 0 and liabilities > 0:
        risks.append("입력 자산은 0원이고 부채가 있습니다. 부채비율은 계산 불가이며 자산 누락과 상환 부담을 확인해야 합니다.")
    elif ratio is not None and ratio >= 50:
        risks.append(f"자산 대비 부채 비율은 {ratio:.1f}%입니다. 부채 구성과 상환 계획을 확인하세요.")
    reserve = snapshot["cash_reserve_months"]
    if reserve is not None and reserve < 1:
        risks.append(f"현금 잔액은 입력한 월 지출의 약 {reserve:.1f}개월분입니다. 비상자금을 점검하세요.")
    allowance_share = snapshot["allowance_share_percent"]
    if allowance_share is not None and allowance_share >= 50:
        risks.append(f"용돈이 총수입의 {allowance_share:.1f}%입니다. 용돈 중단 시 생활비 부족 여부를 별도로 점검하세요.")
    return {
        "arithmetic_consistency": arithmetic_ok,
        "classification_notes": notes,
        "risk_indicators": risks,
        "limitations": [
            "재집계는 같은 입력값을 이용한 프로그램 내부 점검이며 자료의 진위·완전성을 검증하지 않습니다.",
            "부채비율 50%, 현금 1개월분, 용돈 비중 50%는 교육용 안내 기준이며 보편적·공식적 판정 기준이 아닙니다.",
            "실제 증빙, 계좌, 계약서, 전월말 잔액 및 별도 현금흐름 자료를 확인하지 않았습니다.",
        ],
    }

# -------------------- 단일 파일 계산 함수 끝 --------------------

try:
    from google import genai
except ImportError:
    genai = None

# Streamlit의 첫 화면 설정 명령
st.set_page_config(page_title="자취생 가상 재무제표", page_icon="💸", layout="wide")

DEFAULT_MODEL = "gemini-3.5-flash"
CURRENT_DEFAULTS = {
    "allowance": 300_000, "wage": 600_000, "other_income": 0,
    "rent": 350_000, "food": 250_000, "transport": 60_000,
    "phone": 50_000, "shopping": 120_000, "other_expense": 30_000,
    "cash": 800_000, "savings": 500_000, "loan": 0, "card_due": 80_000,
}
PERIOD_DEFAULTS = {
    "학기 중": {
        "allowance": 300_000, "wage": 400_000, "other_income": 0,
        "rent": 350_000, "food": 250_000, "transport": 60_000,
        "phone": 50_000, "cafe_delivery": 50_000, "shopping": 80_000,
        "study": 30_000, "other_expense": 30_000,
    },
    "시험기간": {
        "allowance": 300_000, "wage": 300_000, "other_income": 0,
        "rent": 350_000, "food": 300_000, "transport": 60_000,
        "phone": 50_000, "cafe_delivery": 120_000, "shopping": 50_000,
        "study": 50_000, "other_expense": 30_000,
    },
    "방학기간": {
        "allowance": 300_000, "wage": 800_000, "other_income": 0,
        "rent": 350_000, "food": 200_000, "transport": 30_000,
        "phone": 50_000, "cafe_delivery": 30_000, "shopping": 150_000,
        "study": 50_000, "other_expense": 30_000,
    },
}


def money(value, signed=False):
    if value is None:
        return "계산 불가"
    return f"{value:+,.0f}원" if signed else f"{value:,.0f}원"


def percent(value):
    return "계산 불가" if value is None else f"{value:.1f}%"


def months_text(value):
    return "계산 불가" if value is None else f"{value:.1f}개월"


def secret(name, default=""):
    # 로컬 secrets 파일이 없어도 규칙 기반 기능은 계속 작동한다.
    try:
        value = st.secrets.get(name, default)
    except Exception:
        return default
    return str(value).strip() if value is not None else default


def csv_bytes(frame):
    # 한글 Excel 호환을 위해 UTF-8 BOM을 포함한다.
    return frame.to_csv(index=False).encode("utf-8-sig")


def render_ai_panel(panel_key, title, button_label, payload, instructions, api_key, model):
    """버튼을 눌렀을 때만 호출하고, 같은 입력의 결과만 세션에 다시 표시한다."""
    st.markdown(f"### {title}")
    st.caption(
        "AI는 아래 분석에 필요한 입력 금액·자료 성격·계산 결과를 Google Gemini로 전송합니다. "
        "이름·학번·계좌번호는 입력하지 마세요. API 키는 서버의 Secrets에서만 읽습니다."
    )
    ready = bool(api_key) and genai is not None and bool(model)
    if not api_key:
        st.warning("Gemini API 키가 없어 AI 생성만 비활성화되어 있습니다. 계산·비교·CSV 다운로드는 사용할 수 있습니다.")
    if genai is None:
        st.warning("AI 기능을 사용하려면 requirements.txt의 google-genai를 설치하세요.")
    if not model:
        st.warning("사이드바의 AI 설정에 사용 가능한 모델 ID를 입력하세요.")

    with st.expander("AI로 전송할 데이터 확인"):
        st.json(payload, expanded=False)
    consent = st.checkbox(
        "입력한 재무 데이터를 Gemini에 전송하는 데 동의합니다.",
        key=f"{panel_key}_consent",
    )
    signature = hashlib.sha256(
        json.dumps({"model": model, "payload": payload, "instructions": instructions},
                   ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")
    ).hexdigest()
    state_key = f"{panel_key}_result"
    if st.button(button_label, type="primary", key=f"{panel_key}_generate", disabled=not (ready and consent)):
        prompt = (
            instructions
            + "\n\n공통 규칙: 한국어로 작성하라. 입력 데이터만 근거로 삼아라. "
            "금액 계산은 제공된 Python 계산 결과를 우선하고, null은 계산 불가로 설명하라. "
            "예시·가상 데이터라면 실제 사용자의 생활이나 실제 관측값이라고 표현하지 마라. "
            "확인된 사실과 가능한 원인 추정을 구분하고 원인을 단정하지 마라. "
            "투자 추천이나 확정적 금융 조언을 하지 마라.\n\n데이터(JSON):\n"
            + json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
        )
        with st.spinner("Gemini가 입력 자료를 분석하고 있습니다…"):
            try:
                with genai.Client(api_key=api_key) as client:
                    response = client.models.generate_content(model=model, contents=prompt)
                    text = response.text
                if not text or not text.strip():
                    st.error("분석 문장을 받지 못했습니다. 잠시 후 다시 시도하거나 모델 설정을 확인하세요.")
                else:
                    st.session_state[state_key] = {"signature": signature, "text": text.strip()}
            except Exception as error:
                # 예외 문자열에는 요청 정보가 포함될 수 있으므로 키·원문을 화면에 노출하지 않는다.
                code = getattr(error, "code", None)
                suffix = f" (상태 코드: {code})" if isinstance(code, int) else ""
                st.error("AI 요청에 실패했습니다." + suffix)
                st.caption(
                    "API 키, 모델 접근 권한, 할당량·결제 설정, 네트워크 상태를 확인하세요. "
                    "무료 이용 가능 여부는 계정과 모델에 따라 다릅니다."
                )
    previous = st.session_state.get(state_key)
    if previous:
        if previous["signature"] == signature:
            st.markdown("#### AI 생성 결과")
            st.markdown(previous["text"])
            st.download_button(
                "📄 AI 결과 Markdown 다운로드",
                previous["text"].encode("utf-8"),
                file_name=f"{panel_key}_report.md",
                mime="text/markdown",
                key=f"{panel_key}_download",
            )
        else:
            st.info("입력값 또는 모델이 변경되어 이전 AI 결과를 숨겼습니다. 현재 데이터로 다시 생성하세요.")


def render_independence(snapshot):
    st.divider()
    st.header("🏡 대학생 완전 독립 준비 진단")
    st.write("목표 목돈과 부모님 용돈 없이 생활할 때의 월 수지를 따로 점검합니다.")
    st.subheader("① 나의 독립 목표 설정")
    c1, c2, c3 = st.columns(3)
    with c1:
        goal = st.number_input(
            "목표 독립 자금 (원)", min_value=0, value=10_000_000, step=500_000,
            key="independence_goal", help="보증금·초기 정착비·비상금 등을 합산하세요. 0원은 목표 미설정입니다.",
        )
    with c2:
        expected = st.number_input(
            "독립 후 예상 월 지출 (원)", min_value=0,
            value=max(snapshot["expenses"], 800_000), step=50_000,
            key="estimated_independent_expenses",
            help="처음 표시되는 예시값입니다. 사이드바 지출을 바꿔도 이 입력값은 자동으로 덮어쓰지 않습니다.",
        )
    with c3:
        target = st.number_input(
            "목표 달성 기간 (개월)", min_value=1, value=24, step=1,
            key="independence_target_months",
        )
    plan = independence_plan(snapshot, goal, expected, target)
    st.subheader("② 독립 자금 준비 현황")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("현재 순자산", money(snapshot["net_assets"]))
    c2.metric("목표까지 남은 금액", money(plan["remaining_goal"]) if goal else "목표 미설정")
    c3.metric("월 필요 저축액", money(plan["required_monthly_saving"]) if goal else "목표 미설정")
    c4.metric("현재 월 순손익", money(snapshot["net_income"]))
    if goal == 0:
        st.info("목표 독립 자금을 0원보다 크게 설정하면 달성률과 필요 저축액을 계산합니다.")
    else:
        st.progress(plan["achievement_rate_percent"] / 100)
        st.caption(
            f"현재 순자산 기준 목표 달성률: {plan['achievement_rate_percent']:.1f}% "
            f"({money(snapshot['net_assets'])} / 목표 {money(goal)}). 달성률 표시는 0~100%로 제한합니다."
        )
        if plan["remaining_goal"] == 0:
            st.success("현재 순자산이 목표 독립 자금 이상입니다. 실제 사용 가능한 현금과 초기 비용을 다시 확인하세요.")
        elif snapshot["net_income"] <= 0:
            st.warning("현재 월 순손익이 0원 이하입니다. 목표 자금을 모으려면 월간 수지 개선이 먼저 필요합니다.")
        elif snapshot["net_income"] >= plan["required_monthly_saving"]:
            st.success(
                f"현재 월 순손익을 모두 저축하고 같은 상태가 유지된다고 가정하면 "
                f"약 {plan['estimated_months_to_goal']}개월 후 목표에 도달할 수 있습니다."
            )
        else:
            shortfall = plan["required_monthly_saving"] - snapshot["net_income"]
            st.warning(f"설정한 목표 기간을 맞추려면 매월 약 {money(shortfall)}의 추가 여유 자금이 필요합니다.")
    st.caption(
        "단순 가정: 현재 순자산을 모두 독립 자금으로 활용하고 월 순손익을 매월 저축합니다. "
        "이자·물가·일시 지출은 반영하지 않았으며, 월 필요 저축액은 원 단위로 올림했습니다. "
        "아래의 용돈 제외 생활비 진단과는 별도의 계산입니다."
    )
    st.subheader("③ 부모님 용돈 없이 독립생활 유지하기")
    c1, c2, c3 = st.columns(3)
    c1.metric("용돈 제외 월수입", money(plan["income_without_allowance"]))
    c2.metric("독립 후 예상 월 지출", money(expected))
    balance = plan["independent_monthly_balance"]
    c3.metric("월 여유 / 부족액", money(balance, signed=True))
    if expected == 0:
        st.warning("예상 월 지출이 0원입니다. 생활비 누락 여부를 확인하기 전에는 독립 가능 여부를 판단하기 어렵습니다.")
    elif balance > 0:
        st.success(f"입력한 수입과 지출만 비교하면 매월 {money(balance)}의 여유가 있습니다.")
    elif balance == 0:
        st.info("입력상 월수지가 0원으로 균형입니다. 비상 지출이나 추가 저축을 위한 여유는 없습니다.")
    else:
        st.warning(f"용돈 제외 수입으로는 매월 {money(-balance)}이 부족합니다. 수입 확보 또는 예상 지출 조정이 필요합니다.")
    st.caption(
        "근로·기타 수입의 지속 가능성, 대출 원금 상환, 초기 정착비와 예상치 못한 지출은 별도로 확인해야 합니다."
    )
    return plan


st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1200px;}
[data-testid='stMetric'] {background: #f4f7fb; padding: 16px 18px;
 border-radius: 14px; border: 1px solid #e4eaf2;}
.hero {padding: 22px 24px; border-radius: 18px;
 background: linear-gradient(120deg, #10243d, #1e456b); color: white; margin-bottom: 18px;}
.hero h1 {color: white; margin: 0; font-size: 2rem;}
.hero p {color: #dce8f5; margin: 6px 0 0;}
</style>
<div class="hero"><h1>💸 자취생 가상 재무제표</h1>
<p>내 돈의 흐름을 기록하고 대학생활 시기별 소비 패턴을 비교해 보세요.</p></div>
""", unsafe_allow_html=True)
st.caption("교육용 단순 모형입니다. 기업의 정식 재무제표·금융 조언·실제 감사보고서를 대신하지 않습니다.")

api_key = secret("GEMINI_API_KEY")
with st.sidebar:
    st.header("🧾 이번 달 데이터")
    current_source = st.radio(
        "이번 달 자료의 성격", ["예시·가상 데이터", "직접 입력한 실제 데이터"], key="current_source",
    )
    st.caption("수입·지출은 같은 한 달, 자산·부채는 그 월말 잔액을 입력하세요. 초기값은 시연용 예시입니다.")
    current_values = {}
    for heading, labels in [
        ("수입", INCOME_LABELS), ("지출", CURRENT_EXPENSE_LABELS),
        ("자산", ASSET_LABELS), ("부채", LIABILITY_LABELS),
    ]:
        st.subheader(heading)
        for key, label in labels.items():
            current_values[key] = st.number_input(
                f"{label} (원)", min_value=0, value=CURRENT_DEFAULTS[key],
                step=50_000 if key in ASSET_LABELS or key == "loan" else 10_000,
                key=f"current_{key}",
            )
    with st.expander("입력 시 주의사항"):
        st.write(
            "• 수입·지출과 월말 잔액을 각각 입력합니다. 두 자료는 전월 잔액 없이 자동 대사되지 않습니다.\n"
            "• 저축계좌로 옮긴 돈과 계좌 간 이체는 생활비 지출에 중복 입력하지 마세요.\n"
            "• 카드 사용액을 지출로 기록했다면 카드대금 납부 때 같은 거래를 다시 지출로 넣지 마세요.\n"
            "• 대출 원금 수령·상환은 일반 생활 수입·지출과 구분하세요."
        )
    with st.expander("🤖 AI 설정"):
        model = st.text_input(
            "Gemini 모델 ID", value=secret("GEMINI_MODEL", DEFAULT_MODEL), key="gemini_model",
            help="계정에서 이용 가능한 정확한 모델 ID를 입력하세요.",
        ).strip()
        st.caption("API 키는 코드에 넣지 말고 Streamlit Secrets에 설정하세요.")
        st.markdown("[Google AI Studio에서 키 관리](https://aistudio.google.com/apikey)")
        st.code('GEMINI_API_KEY = "발급받은_API_키"\nGEMINI_MODEL = "gemini-3.5-flash"', language="toml")
        st.caption("Cloud: 앱 Settings → Secrets. 로컬: .streamlit/secrets.toml")

snapshot = monthly_snapshot(current_values)
st.subheader("📊 재무 요약")
k1, k2, k3, k4 = st.columns(4)
k1.metric("월 총수입", money(snapshot["income"]))
k2.metric("월 총지출", money(snapshot["expenses"]))
k3.metric("월 순손익", money(snapshot["net_income"]))
k4.metric("순자산", money(snapshot["net_assets"]))
st.caption(f"이번 달 자료 성격: {current_source}. 순손익은 수입−지출, 순자산은 자산−부채입니다.")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📑 손익계산서", "🏦 재무상태표", "🧠 재무 진단", "🎓 시기별 분석", "🔎 외부 감사인 검토",
])

with tab1:
    st.subheader("월간 손익계산서 · 교육용")
    income_rows = []
    for group, labels in [("수입", INCOME_LABELS), ("지출", CURRENT_EXPENSE_LABELS)]:
        for key, label in labels.items():
            income_rows.append({"구분": group, "항목": label, "금액(원)": current_values[key]})
        total = snapshot["income"] if group == "수입" else snapshot["expenses"]
        income_rows.append({"구분": group, "항목": f"총{group}", "금액(원)": total})
    income_rows.append({"구분": "손익", "항목": "당기순손익", "금액(원)": snapshot["net_income"]})
    income_df = pd.DataFrame(income_rows)
    st.dataframe(income_df, width="stretch", hide_index=True)
    st.markdown("#### 항목별 지출액 (원)")
    if snapshot["expenses"] > 0:
        expense_df = pd.DataFrame({
            "지출 항목": list(CURRENT_EXPENSE_LABELS.values()),
            "금액(원)": [current_values[k] for k in CURRENT_EXPENSE_LABELS],
        }).set_index("지출 항목")
        st.bar_chart(expense_df)
    else:
        st.info("입력한 지출이 0원입니다.")
    st.caption("용돈 등을 생활 수입으로 보는 개인 재무 교육용 분류이며 기업회계의 수익 인식 모형과는 다릅니다.")

with tab2:
    st.subheader("현재 재무상태표 · 교육용")
    left, right = st.columns(2)
    with left:
        st.markdown("#### 자산")
        for key, label in ASSET_LABELS.items():
            st.write(f"{label}: **{money(current_values[key])}**")
        st.success(f"총자산: {money(snapshot['assets'])}")
    with right:
        st.markdown("#### 부채 및 순자산")
        for key, label in LIABILITY_LABELS.items():
            st.write(f"{label}: **{money(current_values[key])}**")
        st.warning(f"총부채: {money(snapshot['liabilities'])}")
        st.info(f"순자산(자산−부채): {money(snapshot['net_assets'])}")
    balance_rows = [
        {"구분": "자산", "항목": label, "금액(원)": current_values[key]}
        for key, label in ASSET_LABELS.items()
    ]
    balance_rows.append({"구분": "자산", "항목": "총자산", "금액(원)": snapshot["assets"]})
    balance_rows.extend([
        {"구분": "부채", "항목": label, "금액(원)": current_values[key]}
        for key, label in LIABILITY_LABELS.items()
    ])
    balance_rows.extend([
        {"구분": "부채", "항목": "총부채", "금액(원)": snapshot["liabilities"]},
        {"구분": "순자산", "항목": "순자산", "금액(원)": snapshot["net_assets"]},
    ])
    balance_df = pd.DataFrame(balance_rows)
    st.dataframe(balance_df, width="stretch", hide_index=True)

with tab3:
    st.subheader("재무 건강 진단")
    c1, c2, c3 = st.columns(3)
    c1.metric("수입 대비 잔여율", percent(snapshot["saving_rate_percent"]))
    c2.metric("자산 대비 부채 비율", percent(snapshot["debt_ratio_percent"]))
    c3.metric("현금으로 버틸 수 있는 기간", months_text(snapshot["cash_reserve_months"]))
    st.caption("잔여율은 (수입−지출)÷수입이며 실제 저축계좌 입금률이 아닙니다. 분모가 0인 지표는 '계산 불가'입니다.")
    st.markdown("#### 자동 진단 결과")
    if snapshot["income"] == 0:
        st.warning("수입이 0원이므로 수입 대비 잔여율은 계산할 수 없습니다. 수입 누락과 지출 충당 방법을 확인하세요.")
    if snapshot["net_income"] < 0:
        st.error(f"이번 달 지출이 수입보다 {money(-snapshot['net_income'])} 많습니다. 조정 가능한 변동 지출부터 살펴보세요.")
    elif snapshot["income"] > 0 and snapshot["saving_rate_percent"] < 10:
        st.warning("수입 중 남는 비중이 10% 미만입니다. 작은 저축 목표와 고정 지출을 점검하세요.")
    elif snapshot["income"] > 0:
        st.success("입력한 월 수지가 흑자입니다. 이 금액을 실제로 저축할 수 있는지 확인하고 목표를 세워보세요.")
    ratio = snapshot["debt_ratio_percent"]
    if snapshot["assets"] == 0 and snapshot["liabilities"] > 0:
        st.warning("자산이 0원인데 부채가 있습니다. 부채비율을 100%로 가정하지 않으며 자산 누락과 상환 계획을 확인해야 합니다.")
    elif ratio is not None and ratio >= 50:
        st.warning("자산 대비 부채 비율이 교육용 안내선인 50% 이상입니다. 부채 성격과 상환 일정을 함께 보세요.")
    elif snapshot["liabilities"] == 0:
        st.info("입력한 부채가 없습니다. 입력하지 않은 미지급금이 없는지도 확인하세요.")
    reserve = snapshot["cash_reserve_months"]
    if reserve is None:
        st.info("월 지출이 0원이므로 현금 보유 기간을 계산하지 않습니다. 지출 누락 여부를 확인하세요.")
    elif reserve < 1:
        st.warning("현금 잔액이 입력한 월 지출의 1개월분 미만입니다. 예기치 못한 지출에 대비한 비상금을 고려하세요.")
    else:
        st.success(f"현금 잔액은 입력한 월 지출의 약 {reserve:.1f}개월분입니다.")
    st.caption("10%·50%·1개월은 이 앱의 교육용 안내 기준이며 개인별 적정 수준이나 공식 판정 기준이 아닙니다.")
    st.info("생성형 AI 분석은 '시기별 분석'과 '외부 감사인 검토' 탭에서 별도 버튼을 눌러 요청할 수 있습니다.")

with tab4:
    st.subheader("🎓 대학생활 시기별 재무 패턴 분석")
    st.write("학기 중·시험기간·방학기간을 모두 '한 달 기준' 금액으로 입력해 비교합니다.")
    st.caption(
        "이 입력은 사이드바의 이번 달 자료와 별개입니다. 기간 길이가 다르면 먼저 한 달 기준으로 환산하세요. "
        "초기값은 예시이며, 식비에는 별도 카페·배달 금액을 다시 넣지 마세요."
    )
    period_source = st.radio(
        "시기별 자료의 성격", ["예시·가상 데이터", "직접 입력한 실제 데이터"],
        horizontal=True, key="period_source",
    )
    period_data = {}
    period_cols = st.columns(3)
    for idx, name in enumerate(PERIOD_NAMES):
        with period_cols[idx]:
            emoji = ["🌸", "📚", "🏖️"][idx]
            st.markdown(f"### {emoji} {name}")
            values = {}
            with st.container(border=True):
                for key, label in {**INCOME_LABELS, **PERIOD_EXPENSE_LABELS}.items():
                    values[key] = st.number_input(
                        f"{label} (원)", min_value=0, value=PERIOD_DEFAULTS[name][key],
                        step=10_000, key=f"period_{name}_{key}",
                    )
            data = period_snapshot(values)
            period_data[name] = data
            st.metric("총수입", money(data["total_income"]))
            st.metric("총지출", money(data["total_expense"]))
            st.metric("월 순손익", money(data["net"]))
    comparison_df = pd.DataFrame([
        {
            "시기": name, "총수입": data["total_income"], "총지출": data["total_expense"],
            "순손익": data["net"],
            "수입 대비 잔여율(%)": None if data["saving_rate_percent"] is None else round(data["saving_rate_percent"], 1),
        }
        for name, data in period_data.items()
    ])
    st.divider()
    st.markdown("### 📈 기간별 비교 · 월 기준")
    st.dataframe(comparison_df, width="stretch", hide_index=True)
    st.caption("수입이 0원인 시기의 잔여율은 빈칸(계산 불가)으로 표시합니다.")
    st.bar_chart(comparison_df.set_index("시기")[["총수입", "총지출"]], stack=False)
    st.markdown("#### 항목별 지출 비교 (원)")
    category_compare = pd.DataFrame({
        label: [period_data[p]["amounts"][key] for p in PERIOD_NAMES]
        for key, label in PERIOD_EXPENSE_LABELS.items()
    }, index=list(PERIOD_NAMES))
    category_compare.index.name = "시기"
    st.bar_chart(category_compare)
    changes = period_changes(period_data)
    st.markdown("#### 자동 비교 요약")
    for item in changes:
        ip = item["income_change_percent"]
        ep = item["expense_change_percent"]
        income_change = "기준 수입 0원: 증감률 계산 불가" if ip is None else f"{ip:+.1f}%"
        expense_change = "기준 지출 0원: 증감률 계산 불가" if ep is None else f"{ep:+.1f}%"
        st.write(
            f"**{item['period']}**: 학기 중 대비 수입 {money(item['income_difference'], signed=True)} "
            f"({income_change}), 지출 {money(item['expense_difference'], signed=True)} ({expense_change})"
        )
    period_payload = {
        "data_source": period_source,
        "comparison_unit": "모든 기간은 월 기준 원 단위",
        "expense_classification": "식비는 별도 카페·배달 지출을 제외함",
        "periods": {
            name: {
                "income": data["total_income"], "expenses": data["total_expense"],
                "net": data["net"], "saving_rate_percent": data["saving_rate_percent"],
                "income_breakdown": {label: data["amounts"][k] for k, label in INCOME_LABELS.items()},
                "expense_breakdown": {label: data["amounts"][k] for k, label in PERIOD_EXPENSE_LABELS.items()},
            }
            for name, data in period_data.items()
        },
        "changes_from_semester": changes,
    }
    st.divider()
    render_ai_panel(
        "period", "🤖 Gemini 생성형 AI 맞춤 분석", "✨ 시기별 AI 분석 생성", period_payload,
        "너는 대학생 재무습관을 돕는 교육용 코치다. 세 시기의 수입·지출·잔여율을 비교하고 "
        "눈에 띄는 변화와 항목을 구체적인 금액으로 설명하라. 음수 수지는 적자로 설명하되 낙인찍지 마라. "
        "대학의 학기·시험·방학을 고려한 실행 가능한 제안 3개를 제시하라. "
        "기간 길이는 모두 한 달로 통일되었다는 점을 지켜라.",
        api_key, model,
    )

# 기존 화면의 다섯 탭과 하단 독립 진단 위치를 유지한다.
# 먼저 독립 진단을 계산한 다음, 아래에서 이미 만든 tab5 컨테이너를 채운다.
# Streamlit은 with tab5: 블록의 코드 위치와 관계없이 내용을 해당 탭 안에 표시한다.
st.divider()
st.subheader("📥 데이터 내려받기")
current_export = pd.concat([
    income_df.assign(재무제표="손익계산서"),
    balance_df.assign(재무제표="재무상태표"),
], ignore_index=True)
current_export["자료 성격"] = current_source
current_export = current_export[["자료 성격", "재무제표", "구분", "항목", "금액(원)"]]
st.download_button(
    "📥 현재 재무 데이터 CSV 다운로드", csv_bytes(current_export),
    file_name="my_financial_statements.csv", mime="text/csv", width="stretch",
)
period_export_rows = []
for name, data in period_data.items():
    for group, labels in [("수입", INCOME_LABELS), ("지출", PERIOD_EXPENSE_LABELS)]:
        for key, label in labels.items():
            period_export_rows.append({
                "자료 성격": period_source, "시기": name, "구분": group,
                "항목": label, "값": data["amounts"][key], "단위": "원",
            })
    for label, value, unit in [
        ("총수입", data["total_income"], "원"), ("총지출", data["total_expense"], "원"),
        ("순손익", data["net"], "원"), ("수입 대비 잔여율", data["saving_rate_percent"], "%"),
    ]:
        period_export_rows.append({
            "자료 성격": period_source, "시기": name, "구분": "요약", "항목": label,
            "값": None if value is None else round(value, 2), "단위": unit,
        })
period_export_df = pd.DataFrame(period_export_rows)
st.download_button(
    "📥 시기별 분석 데이터 CSV 다운로드", csv_bytes(period_export_df),
    file_name="period_finance_comparison.csv", mime="text/csv", width="stretch",
)
st.caption("금액 상세와 합계 행이 함께 들어 있습니다. 합계 행까지 다시 더하면 이중 합산되므로 구분해서 사용하세요.")

# 중요: 이 함수가 반환한 plan을 받은 뒤에만 감사 payload를 만든다.
plan = render_independence(snapshot)

with tab5:
    st.subheader("🔎 외부 감사인 관점의 재무 검토")
    st.info(
        "입력값만 살펴보는 교육용 모의 검토입니다. 실제 증빙 확인이나 독립적인 잔액 조회를 하지 않으며 "
        "실제 회계감사·감사의견이 아닙니다."
    )
    review = review_snapshot(snapshot)
    arithmetic_ok = review["arithmetic_consistency"]
    audit_df = pd.DataFrame([
        {
            "검토 영역": "계산 일관성", "결과": "내부 재집계 일치" if arithmetic_ok else "확인 필요",
            "검토 내용": "같은 입력값을 다시 더한 프로그램 내부 점검. 증빙의 정확성을 뜻하지 않음.",
        },
        {
            "검토 영역": "분류 및 완전성", "결과": "추가 확인 필요",
            "검토 내용": "카드대금·차입금·계좌이체·미입력 자산·부채의 원자료 확인 필요.",
        },
        {
            "검토 영역": "재무 위험", "결과": "주의 항목 있음" if review["risk_indicators"] else "입력 지표 확인",
            "검토 내용": "월 수지·부채·현금 보유 기간·실제 용돈 비중을 함께 확인.",
        },
    ])
    st.markdown("### ① 검토 항목별 결과")
    st.dataframe(audit_df, width="stretch", hide_index=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("계산 일관성", "내부 재집계 일치" if arithmetic_ok else "확인 필요")
    c2.metric("자산 대비 부채 비율", percent(snapshot["debt_ratio_percent"]))
    c3.metric("현금 보유 기간", months_text(snapshot["cash_reserve_months"]))
    st.markdown("### ② 확인이 필요한 사항")
    for note in review["classification_notes"]:
        st.write(f"• {note}")
    for risk in review["risk_indicators"]:
        st.warning(risk)
    if not review["risk_indicators"]:
        st.info("설정한 교육용 경고 조건에 해당하는 항목이 없습니다. 자료의 완전성이나 미래의 안정성을 보장하지는 않습니다.")
    st.markdown("### ③ 검토 범위 및 한계")
    for limitation in review["limitations"]:
        st.write(f"• {limitation}")
    audit_payload = {
        "current_data_source": current_source,
        "monthly_financials": snapshot,
        "input_labels": {
            **INCOME_LABELS, **CURRENT_EXPENSE_LABELS, **ASSET_LABELS, **LIABILITY_LABELS,
        },
        "period_comparison": period_payload,
        "independence_plan": plan,
        "python_checks": review,
        "assumptions": [
            "수입·지출은 같은 월의 교육용 생활 수지, 자산·부채는 같은 월말 잔액으로 가정함.",
            "독립 자금은 순자산 전액 활용 및 월 순손익 저축을 가정하며 현금흐름표는 제공하지 않음.",
            "세금·대출 원금 상환·일시 지출 등은 별도 확인이 필요함.",
        ],
    }
    st.divider()
    render_ai_panel(
        "auditor", "④ Gemini AI 검토 의견 및 개선 권고", "🔎 외부 감사인 검토 보고서 생성", audit_payload,
        "너는 대학생 개인 재무자료를 검토하는 교육용 모의 검토자다. 실제 감사업무나 감사의견이 "
        "아니라는 점을 명시하라. 증빙을 확인하지 않았으므로 진위·완전성을 확정하지 마라. "
        "확인된 계산 사실·잠재 위험·추가 확인을 구분하고 오류가 확정되지 않았다면 단정하지 마라. "
        "카드 사용액을 지출에, 미결제액을 부채에 함께 기록하는 것 자체는 중복이 아니다. "
        "사용 때와 결제 때 같은 거래를 지출로 두 번 기록했는지 확인하도록 안내하라. "
        "같은 입력값의 내부 재집계 일치를 실제 거래 검증으로 표현하지 마라. "
        "기업회계기준 위반이라고 단정하거나 적정·한정·부적정·의견거절 같은 감사의견을 부여하지 마라. "
        "반드시 다음 목차로 작성하라: "
        "1. 검토 목적 및 범위 / 2. 재무제표 계산 일관성 검토 / "
        "3. 자산·부채 분류 및 누락 가능성 / 4. 재무 위험 평가 / "
        "5. 추가로 확인할 증빙 및 질문 / 6. 개선 권고사항(우선순위순 3개) / 7. 종합 검토 의견. "
        "금액을 원 단위로 구체적으로 제시하고 확인할 수 없는 사항의 한계를 밝혀라.",
        api_key, model,
    )
    st.caption("검토 결과는 사용자가 입력한 자료의 정확성을 보증하지 않습니다.")
