# Пошук зображень тварин

Система пошуку зображень за текстом або фото, побудована на базі [CLIP](https://github.com/openai/CLIP) від OpenAI та [OpenSearch](https://github.com/opensearch-project/OpenSearch).

Завантажуєш фото або пишеш текстовий запит — система знаходить схожі зображення з датасету тварин.

---

## Як це працює

1. Всі зображення з датасету **Animals-10** перетворюються у числові вектори (embeddings) за допомогою моделі CLIP
2. Ці вектори зберігаються в базі даних OpenSearch
3. Коли ти вводиш запит (текст або фото) — він теж перетворюється у вектор
4. OpenSearch знаходить зображення, вектори яких найближчі до вектора запиту

---

## Можливості

- **Пошук за текстом** — пишеш українською або англійською, система автоматично перекладає запит
- **Пошук за фото** — завантажуєш зображення, отримуєш схожі
- **Датасет Animals-10** — 10 класів тварин: метелики, кішки, кури, корови, собаки, слони, коні, овечки, павуки, білки

---

## Структура проекту

```
├── app.py                    # Flask API-сервер (пошук за текстом і фото)
├── index.html                # Веб-інтерфейс
├── static/                   # Статичні файли фронтенду
├── api/
│   └── server.py             # Оригінальний Sanic API (text-to-image через Elasticsearch)
├── scripts/
│   ├── index_animals.py      # Скрипт для індексації датасету Animals-10
│   └── indexing.py           # Скрипт для індексації датасету Unsplash
├── data/
│   └── Animals-10/           # Папка з зображеннями тварин
└── docker-compose.yml        # Запуск OpenSearch через Docker
```

---

## Запуск

### 1. Вимоги

- Python 3.9+
- [Docker Desktop](https://www.docker.com/)

### 2. Встановлення залежностей

```bash
pip install flask flask-cors sentence-transformers opensearch-py Pillow deep-translator
```

### 3. Запуск OpenSearch через Docker

```bash
docker-compose --profile opensearch up -d
```

OpenSearch буде доступний на `http://localhost:9200` (логін: `admin`, пароль: `admin`)

### 4. Створення індексу

```bash
docker-compose run --rm scripts create-opensearch-index
```

### 5. Індексація зображень Animals-10

Поклади датасет у папку `data/Animals-10/` (по одній папці на клас тварин).

Потім запусти скрипт індексації:

```bash
docker-compose run --rm scripts python scripts/index_animals.py
```

Скрипт пройдеться по всіх зображеннях, згенерує CLIP-вектори і завантажить їх в OpenSearch.

### 6. Запуск сервера

```bash
python app.py
```

Відкрий браузер: [http://localhost:5000](http://localhost:5000)

---

## API

| Метод | Шлях | Опис |
|-------|------|------|
| `GET` | `/api/search?query=кіт` | Пошук за текстом (підтримка укр/англ) |
| `POST` | `/api/search-image` | Пошук за завантаженим фото |
| `GET` | `/api/stats` | Кількість проіндексованих зображень |
| `GET` | `/images/<шлях>` | Отримати зображення з датасету |

---

## Технології

| Компонент | Технологія |
|-----------|-----------|
| Векторна модель | [CLIP ViT-B/32](https://github.com/openai/CLIP) via `sentence-transformers` |
| База даних | [OpenSearch](https://opensearch.org/) (k-NN пошук) |
| Backend | [Flask](https://flask.palletsprojects.com/) |
| Переклад запитів | [deep-translator](https://github.com/nidhaloff/deep-translator) (Google Translate) |
| Датасет | [Animals-10](https://www.kaggle.com/datasets/alessiocorrado99/animals10) |
