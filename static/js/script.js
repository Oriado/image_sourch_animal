async function loadStats() {
    try {
        const response = await fetch('http://localhost:5000/api/stats');
        const data = await response.json();
        document.getElementById('stats').innerHTML = `
            Всього проіндексовано: <strong>${data.total_images.toLocaleString()}</strong> зображень
        `;
    } catch (error) {
        console.error('Stats error:', error);
    }
}

document.getElementById('imageInput').addEventListener('change', function (event) {
    const file = event.target.files[0];
    const previewContainer = document.getElementById('imagePreviewContainer');
    const previewImage = document.getElementById('imagePreview');

    if (file) {
        const reader = new FileReader();
        reader.onload = function (e) {
            previewImage.src = e.target.result;
            previewContainer.style.display = 'block'; // показуємо блок
        };
        reader.readAsDataURL(file);
    } else {
        previewContainer.style.display = 'none'; // ховаємо, якщо файл не обрано
    }
});


loadStats();

// Перемикання табів
function switchTab(tab) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.search-box').forEach(b => b.classList.remove('active'));

    if (tab === 'text') {
        document.querySelectorAll('.tab')[0].classList.add('active');
        document.getElementById('textSearch').classList.add('active');
    } else {
        document.querySelectorAll('.tab')[1].classList.add('active');
        document.getElementById('imageSearch').classList.add('active');
    }
}

// Швидкий пошук
function quickSearch(query) {
    document.getElementById('searchInput').value = query;
    searchText();
}

// Пошук при натисканні Enter
document.getElementById('searchInput').addEventListener('keypress', function (e) {
    if (e.key === 'Enter') {
        searchText();
    }
});

// Текстовий пошук
async function searchText() {
    const query = document.getElementById('searchInput').value.trim();
    const resultsDiv = document.getElementById('results');

    if (!query) {
        alert('Введіть пошуковий запит!');
        return;
    }

    resultsDiv.innerHTML = '<div class="loading"><div class="spinner"></div>Шукаємо...</div>';

    try {
        const response = await fetch(`http://localhost:5000/api/search?query=${encodeURIComponent(query)}`);
        const data = await response.json();

        // Перевірка структури відповіді
        console.log('Response:', data);

        // Якщо data - це масив
        if (Array.isArray(data)) {
            displayResults(data);
        }
        // Якщо data.hits.hits (OpenSearch формат)
        else if (data.hits && data.hits.hits) {
            const images = data.hits.hits.map(hit => ({
                ...hit._source,
                score: hit._score
            }));
            displayResults(images);
        }
        // Якщо data.images
        else if (data.images) {
            displayResults(data.images);
        }
        // Інакше помилка
        else {
            resultsDiv.innerHTML = '<div class="no-results">Невідомий формат відповіді</div>';
        }

    } catch (error) {
        resultsDiv.innerHTML = `<div class="no-results">Помилка: ${error.message}</div>`;
    }
}

// Пошук по зображенню
async function searchImage() {
    const fileInput = document.getElementById('imageInput');
    const file = fileInput.files[0];
    const resultsDiv = document.getElementById('results');

    if (!file) {
        alert('Оберіть зображення!');
        return;
    }

    resultsDiv.innerHTML = '<div class="loading"><div class="spinner"></div>Аналізуємо зображення...</div>';

    try {
        const formData = new FormData();
        formData.append('image', file);

        const response = await fetch('http://localhost:5000/api/search-image', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        // Перевірка структури відповіді
        console.log('Response:', data);

        // Якщо data - це масив
        if (Array.isArray(data)) {
            displayResults(data);
        }
        // Якщо data.hits.hits (OpenSearch формат)
        else if (data.hits && data.hits.hits) {
            const images = data.hits.hits.map(hit => ({
                ...hit._source,
                score: hit._score
            }));
            displayResults(images);
        }
        // Якщо data.images
        else if (data.images) {
            displayResults(data.images);
        }
        // Інакше помилка
        else {
            resultsDiv.innerHTML = '<div class="no-results">Невідомий формат відповіді</div>';
        }

    } catch (error) {
        resultsDiv.innerHTML = `<div class="no-results">Помилка: ${error.message}</div>`;
    }
}
function displayResults(images) {
    const resultsDiv = document.getElementById('results');

    if (!images || images.length === 0) {
        resultsDiv.innerHTML = '<div class="no-results">Нічого не знайдено</div>';
        return;
    }

    resultsDiv.innerHTML = images.map(img => {
        const imageUrl = `http://localhost:5000/images/${encodeURIComponent(img.path)}`;
        const scorePercent = (img.score * 100).toFixed(1);

        let scoreClass = 'score-low';
        if (scorePercent > 70) scoreClass = 'score-high';
        else if (scorePercent > 40) scoreClass = 'score-medium';

        return `
        <div class="image-card">
            <div class="image-wrapper" onclick="window.open('${imageUrl}', '_blank')">
                <img src="${imageUrl}" alt="${img.filename}" onerror="this.src='https://via.placeholder.com/300?text=Помилка+файлу'" loading="lazy" />
            </div>
            <div class="image-info">
                <div class="category">${img.category || 'Тварина'}</div>
                <div class="filename" title="${img.filename}">${img.filename}</div>
                <div class="score ${scoreClass}">
                    <span class="score-icon">🎯</span>
                    <span class="score-value">Схожість: ${scorePercent}%</span>
                </div>
                
                <a href="${imageUrl}" download="${img.filename}" style="display: block; margin-top: 12px; text-decoration: none; text-align: center; background: #f3f4f6; padding: 8px; border-radius: 8px; font-size: 13px; color: #4b5563; font-weight: 600; border: 1px solid #e5e7eb; transition: background 0.2s;">
                    📥 Зберегти собі
                </a>
            </div>
        </div>
        `;
    }).join('');
}