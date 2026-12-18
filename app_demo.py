# app_demo.py — демо предсказания успеваемости студента
# Запуск: streamlit run app_demo.py

import os
import io
import json
import urllib.request

import numpy as np
import pandas as pd
import joblib
import streamlit as st

# ---------- Настройки ----------
MODEL_PATH = os.getenv("MODEL_PATH", "models/final_model.pkl")
CSV_PATH = os.getenv("DATA_PATH", r"C:/Mother/Inno/Global_project/student_performance_project/data/raw/StudentPerformanceFactors.csv")
API_URL = os.getenv("API_URL", "http://localhost:8000/predict")
RISK_THRESHOLD = 60  # ниже этого балла студент в группе риска

st.set_page_config(page_title="Прогноз успеваемости", page_icon="🎓", layout="wide")

NUMERIC_COLS = [
    "Hours_Studied", "Attendance", "Previous_Scores",
    "Sleep_Hours", "Tutoring_Sessions", "Physical_Activity",
]
CAT_LEVELS = {
    "Parental_Involvement": ["Low", "Medium", "High"],
    "Access_to_Resources": ["Low", "Medium", "High"],
    "Extracurricular_Activities": ["No", "Yes"],
    "Motivation_Level": ["Low", "Medium", "High"],
    "Internet_Access": ["No", "Yes"],
    "Family_Income": ["Low", "Medium", "High"],
    "Teacher_Quality": ["Low", "Medium", "High"],
    "School_Type": ["Public", "Private"],
    "Peer_Influence": ["Negative", "Neutral", "Positive"],
    "Learning_Disabilities": ["No", "Yes"],
    "Parental_Education_Level": ["High School", "College", "Postgraduate"],
    "Distance_from_Home": ["Near", "Moderate", "Far"],
    "Gender": ["Male", "Female"],
}
RU = {
    "Hours_Studied": "Часов занятий в неделю", "Attendance": "Посещаемость, %",
    "Previous_Scores": "Предыдущие оценки", "Sleep_Hours": "Часов сна",
    "Tutoring_Sessions": "Занятия с репетитором", "Physical_Activity": "Физическая активность, ч/нед",
    "Parental_Involvement": "Вовлечённость родителей", "Access_to_Resources": "Доступ к ресурсам",
    "Extracurricular_Activities": "Внеучебные занятия", "Motivation_Level": "Мотивация",
    "Internet_Access": "Доступ в интернет", "Family_Income": "Доход семьи",
    "Teacher_Quality": "Качество преподавателей", "School_Type": "Тип школы",
    "Peer_Influence": "Влияние сверстников", "Learning_Disabilities": "Особенности обучения",
    "Parental_Education_Level": "Образование родителей", "Distance_from_Home": "Расстояние до школы",
    "Gender": "Пол",
}

# ---------- Загрузка / обучение модели ----------
@st.cache_resource
@st.cache_resource
def load_or_train():
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH), "загружена из models/final_model.pkl"
    df = pd.read_csv(CSV_PATH)
    df = df[df["Exam_Score"] <= 100].copy()
    for col in ["Teacher_Quality", "Parental_Education_Level", "Distance_from_Home"]:
        df[col] = df[col].fillna("Unknown")
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import Pipeline
    X, y = df.drop(columns=["Exam_Score"]), df["Exam_Score"]
    model = Pipeline([
        ("prep", ColumnTransformer([
            ("num", "passthrough", NUMERIC_COLS),
            ("cat", OneHotEncoder(handle_unknown="ignore"), list(CAT_LEVELS)),
        ])),
        ("reg", Ridge(alpha=1.0)),
    ])
    model.fit(X, y)
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)   # <-- сохраняем, чтобы в следующий раз грузить
    return model, "обучена на лету (Ridge)"


try:
    model, source = load_or_train()
except Exception as e:
    st.error(f"Не удалось загрузить/обучить модель: {e}")
    st.stop()

# ---------- Форма ввода ----------
st.title("🎓 Прогноз успеваемости студента")
st.caption(f"Модель: {source} · Порог группы риска: {RISK_THRESHOLD} баллов")

with st.sidebar:
    st.header("Данные студента")
    form = {}
    st.subheader("Числовые признаки")
    for col in NUMERIC_COLS:
        default = 60 if col == "Attendance" else 70 if col == "Previous_Scores" else 5
        if col == "Hours_Studied":
            form[col] = st.slider(RU[col], 0, 40, 20)
        elif col == "Attendance":
            form[col] = st.slider(RU[col], 0, 100, 80)
        elif col == "Previous_Scores":
            form[col] = st.slider(RU[col], 0, 100, 70)
        elif col == "Sleep_Hours":
            form[col] = st.slider(RU[col], 4, 10, 7)
        elif col == "Tutoring_Sessions":
            form[col] = st.slider(RU[col], 0, 8, 1)
        else:
            form[col] = st.slider(RU[col], 0, 6, 3)
    st.subheader("Категориальные признаки")
    for col, levels in CAT_LEVELS.items():
        form[col] = st.selectbox(RU[col], levels, index=len(levels) // 2)

X_input = pd.DataFrame([form])

# ---------- Предсказание (локально + через API) ----------
def local_predict(x):
    return float(model.predict(x)[0])

use_api = st.sidebar.checkbox("Отправлять запрос в FastAPI", value=False)
api_note = ""
if use_api:
    try:
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(form).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            api_pred = json.loads(resp.read())["prediction"]
        api_note = f"Ответ FastAPI: **{api_pred:.1f}**"
    except Exception as e:
        api_note = f"API недоступен ({e}), использован локальный расчёт"

pred = local_predict(X_input)
risk = pred < RISK_THRESHOLD

# ---------- Вывод ----------
col1, col2 = st.columns([1, 1.4])

with col1:
    badge = "🔴 Группа риска" if risk else "🟢 Успешный прогноз"
    st.metric("Прогнозируемый балл", f"{pred:.1f} / 100")
    st.markdown(f"### {badge}")
    # Шкала 0-100 с маркером
    st.markdown(
        f"""<div style="background:#e6e6fa;border-radius:8px;height:22px;position:relative">
        <div style="background:{'#c62828' if risk else '#2e7d32'};width:{min(pred,100):.0f}%;
        height:100%;border-radius:8px"></div>
        <div style="position:absolute;left:calc({RISK_THRESHOLD}% - 2px);top:0;bottom:0;
        width:4px;background:#333"></div></div>""",
        unsafe_allow_html=True,
    )
    st.caption(f"Красная черта — порог {RISK_THRESHOLD} баллов")
    if api_note:
        st.info(api_note)
    st.download_button(
        "⬇ Скачать результат (JSON)",
        data=json.dumps({"input": form, "predicted_score": round(pred, 2),
                         "risk": risk}, ensure_ascii=False, indent=2),
        file_name="prediction.json", mime="application/json",
    )

with col2:
    st.subheader("Что влияет на прогноз")
    highlights = []
    if form["Previous_Scores"] >= 85:
        highlights.append("📚 Сильные предыдущие оценки — главный фактор")
    if form["Attendance"] >= 90:
        highlights.append("✅ Высокая посещаемость")
    if form["Attendance"] < 70:
        highlights.append("⚠️ Низкая посещаемость тянет прогноз вниз")
    if form["Hours_Studied"] >= 25:
        highlights.append("⏱ Большие часы самостоятельных занятий")
    if form["Tutoring_Sessions"] > 0:
        highlights.append("👨‍🏫 Занятия с репетитором дают прибавку")
    if form["Access_to_Resources"] == "Low":
        highlights.append("⚠️ Ограниченный доступ к учебным ресурсам")
    if form["Family_Income"] == "Low" and form["Tutoring_Sessions"] == 0:
        highlights.append("⚠️ Низкий доход семьи без репетиторства")
    st.write("\n".join(highlights) or "Профиль студента сбалансирован")

    if risk:
        st.subheader("Рекомендации куратору")
        recs = []
        if form["Attendance"] < 75:
            recs.append("Жесткий контроль посещаемости")
        if form["Hours_Studied"] < 12:
            recs.append("Увеличить самостоятельные занятия (цель: +5 ч/нед)")
        if form["Tutoring_Sessions"] == 0:
            recs.append("Предложить бесплатные консультации / занятия с репетитором")
        if form["Motivation_Level"] == "Low":
            recs.append("Встреча с психологом-мотиватором, постановка целей")
        if form["Access_to_Resources"] == "Low":
            recs.append("Обеспечить учебными материалами, доступом в интернет")
        st.error("\n".join(f"- {r}" for r in recs) or "Проверить общий профиль студента")
