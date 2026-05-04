from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from sentence_transformers import SentenceTransformer
from opensearchpy import OpenSearch
from PIL import Image
from urllib.parse import unquote
from deep_translator import GoogleTranslator  # Додано для підтримки української мови
import os

app = Flask(__name__)
CORS(app)

# 1. Підключення до OpenSearch
client = OpenSearch(
    hosts=[{'host': 'localhost', 'port': 9200}],
    http_auth=('admin', 'admin'),
    use_ssl=False,
    verify_certs=False
)

print("Loading CLIP model...")
model = SentenceTransformer('clip-ViT-B-32')
print("Model loaded!")

IMAGES_DATA_PATH = r'D:\image-sourch\es-clip-image-search\data'

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/images/<path:filename>')
def serve_image(filename):
    """Маршрут для відображення картинок. Обробляє підпапки автоматично."""
    try:
        decoded_filename = unquote(filename)
        full_path = os.path.normpath(os.path.join(IMAGES_DATA_PATH, decoded_filename))
        
        print(f"--- Запит на файл: {full_path}")
        
        if not os.path.exists(full_path):
            print(f"!!! ФАЙЛ НЕ ЗНАЙДЕНО: {full_path}")
            return "File not found", 404
            
        return send_from_directory(IMAGES_DATA_PATH, decoded_filename)
        
    except Exception as e:
        print(f"!!! Помилка сервера зображень: {e}")
        return str(e), 500

@app.route('/api/search', methods=['GET'])
def search_text():
    """Пошук за текстом з автоматичним перекладом"""
    query = request.args.get('query', '')
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    try:
        translated_query = GoogleTranslator(source='auto', target='en').translate(query)
        print(f"Пошук: '{query}' -> Переклад: '{translated_query}'")

        query_vector = model.encode(translated_query).tolist()
        
        search_query = {
            "size": 24,
            "_source": ["filename", "path", "category"],
            "query": {
                "knn": {"features": {"vector": query_vector, "k": 24}}
            }
        }
        results = client.search(index="images", body=search_query)
        
        images = []
        for hit in results['hits']['hits']:
            source = hit['_source']
            images.append({
                'id': hit['_id'],
                'filename': source.get('filename', ''),
                'path': source.get('path', ''),
                'category': source.get('category', ''),
                'score': hit['_score']
            })
        return jsonify(images)
    except Exception as e:
        print(f"Search error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search-image', methods=['POST'])
def search_image():
    """Пошук за зображенням"""
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    file = request.files['image']
    try:
        image = Image.open(file.stream).convert('RGB')
        image_vector = model.encode(image).tolist()
        
        search_query = {
            "size": 24,
            "_source": ["filename", "path", "category"],
            "query": {
                "knn": {"features": {"vector": image_vector, "k": 24}}
            }
        }
        results = client.search(index="images", body=search_query)
        
        images = []
        for hit in results['hits']['hits']:
            source = hit['_source']
            images.append({
                'id': hit['_id'],
                'filename': source.get('filename', ''),
                'path': source.get('path', ''),
                'category': source.get('category', ''),
                'score': hit['_score']
            })
        return jsonify(images)
    except Exception as e:
        print(f"Image search error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def stats():
    """Статистика кількості картинок"""
    try:
        count = client.count(index="images")
        return jsonify({'total_images': count['count']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Сервер запущено на http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)