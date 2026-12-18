# Student Performance ML — прогнозирование успеваемости студентов

Итоговая аттестация курса «Инженер-архитектор в сфере искусственного интеллекта».

## Бизнес-задача
Образовательная платформа хочет заранее выявлять студентов с риском низкой
успеваемости (итоговый балл экзамена ниже 60) и своевременно предлагать
поддержку: репетиторство, куратора, дополнительные материалы.

Решаются две задачи:
1. **Регрессия** — предсказание итогового балла `Exam_Score`.
2. **Классификация** — бинарная метка `at_risk` (Exam_Score < 60).

## Метрики успеха 
 ML-метрики
- Recall (класс «риск») >= 0.80 (пропуск рискового студента дороже ложной тревоги, поэтому основной порог ставится по Recall), Precision >= 0.60 (Precision ограничивает долю ложных включений, чтобы список риска был пригоден для работы деканата)
- MAE регрессии <= 5 баллов (модель в среднем ошибается не более чем на 5 баллов из 100), R2 >= 0.70(модель объясняет не менее 70 % различий в итоговых баллах между студентами)
- Время инференса < 100 мс на студента

 Бизнес-метрики (что улучшается)
- Доля рисковых студентов, выявленных системой	≥ 80 %	
- Снижение доли отчислени (сравнение доли отчисленных до внедрения системы и после цикла её использования)
- Своевременность выявления	
- Экономия ресурсов деканата	
- Доля студентов, получивших поддержку	≥ 50 % 
 главная бизнес-метрика - снижение доли отчислений (в рамках проекта она измеряется через Recall как опережающий показатель).


## Структура репозитория
```
├── README.md, requirements.txt, .gitignore, .env.example
├── data/            # raw CSV (скачивается с Kaggle), samples
├── sql/             # schema.sql, layers.sql, queries.sql
├── notebooks/       # 01..04 — EDA, baseline, эксперименты, финальная модель
├── src/
│   ├── data/        # load_data.py, preprocess.py
│   ├── models/      # train.py, train_final.py, predict.py
│   └── utils/       # config.py
│   └── etl_pipeline.py
├── api/             # FastAPI (main.py, schemas.py)
├── streaming/       # Kafka producer/consumer
├── tests/           # pytest
├── deployment/      # Dockerfile, docker-compose.yml
├── models/          # сохранённые модели (создаётся при обучении)
└── docs/            # report.md/pdf, architecture_description.md
```

## Быстрый старт
1. `pip install -r requirements.txt`
2. Скопируйте `.env.example` в `.env` и заполните параметры БД.
3. `docker compose -f deployment/docker-compose.yml up -d` — поднимает
   PostgreSQL, Redis, Kafka.
4. ETL: `python -m src.etl_pipeline --csv data/raw/StudentPerformanceFactors.csv`
5. Обучение: `python -m src.models.train`
6. API: `uvicorn api.main:app --reload` → Swagger на `http://localhost:8000/docs`

## Датасет
[Student Performance Factors (Kaggle)](https://www.kaggle.com/datasets/lainguyn123/student-performance-factors)
— 6607 строк, 20 признаков. Файл положить в `data/raw/`.

## Тесты
`pytest tests/ -v`

## Ноутбуки
- `01_data_preparation.ipynb` — EDA, пропуски, выбросы, корреляции
- `02_baseline_model.ipynb` — baseline Linear/Logistic Regression
- `03_model_experiments.ipynb` — RF / GB / SVM + подбор гиперпараметров
- `04_final_model.ipynb` — финальная модель, интерпретация, выгрузка артефактов
