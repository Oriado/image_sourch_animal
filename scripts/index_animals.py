#!/usr/bin/env python3
"""
Script to index local images from Animals-10 dataset into OpenSearch.
Uses CLIP to generate embeddings for the images.
"""

import os
import sys
from pathlib import Path
import torch
import clip
from PIL import Image
from elasticsearch import Elasticsearch, helpers
from tqdm import tqdm

# Configuration
OPENSEARCH_URL = os.environ.get('OPENSEARCH_URL', 'http://admin:admin@opensearch:9200')
INDEX_NAME = 'images'
IMAGES_DIR = '/data/Animals-10'
BATCH_SIZE = 100

def load_clip_model():
    """Load CLIP model"""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading CLIP model on {device}...")
    model_name = os.environ.get('CLIP_MODEL_NAME', 'ViT-B/32')
    model, preprocess = clip.load(model_name, device=device)
    return model, preprocess, device

def get_all_images(base_dir):
    """Find all image files in directory"""
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
    images = []
    
    base_path = Path(base_dir)
    if not base_path.exists():
        print(f"Error: Directory {base_dir} does not exist!")
        return images
    
    print(f"Scanning {base_dir} for images...")
    
    for ext in image_extensions:
        images.extend(base_path.rglob(f'*{ext}'))
        images.extend(base_path.rglob(f'*{ext.upper()}'))
    
    print(f"Found {len(images)} images")
    return images

def encode_image(image_path, model, preprocess, device):
    """Encode a single image using CLIP"""
    try:
        image = Image.open(image_path).convert('RGB')
        image_input = preprocess(image).unsqueeze(0).to(device)
        
        with torch.no_grad():
            image_features = model.encode_image(image_input)
            image_features /= image_features.norm(dim=-1, keepdim=True)
        
        return image_features.cpu().numpy()[0].tolist()
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return None

def index_images(es, images, model, preprocess, device):
    """Index all images into OpenSearch"""
    
    def generate_actions():
        for image_path in tqdm(images, desc="Indexing images"):
            # Generate embedding
            features = encode_image(image_path, model, preprocess, device)
            if features is None:
                continue
            
            # Get category from parent directory name
            category = image_path.parent.name
            
            # Create document
            doc = {
                '_index': INDEX_NAME,
                '_id': str(image_path.relative_to(Path(IMAGES_DIR).parent)),
                '_source': {
                    'filename': image_path.name,
                    'path': str(image_path.relative_to(Path(IMAGES_DIR).parent)),
                    'category': category,
                    'features': features,
                    # For compatibility with the frontend that expects 'url'
                    'url': f'/data/{image_path.relative_to(Path(IMAGES_DIR).parent)}'
                }
            }
            
            yield doc
    
    # Bulk index
    print("Starting bulk indexing...")
    success, failed = 0, 0
    
    for ok, result in helpers.streaming_bulk(
        es,
        generate_actions(),
        chunk_size=BATCH_SIZE,
        raise_on_error=False
    ):
        if ok:
            success += 1
        else:
            failed += 1
            print(f"Failed to index: {result}")
    
    print(f"\nIndexing complete!")
    print(f"✓ Successfully indexed: {success}")
    print(f"✗ Failed: {failed}")

def main():
    # Connect to OpenSearch
    print(f"Connecting to OpenSearch at {OPENSEARCH_URL}...")
    es = Elasticsearch([OPENSEARCH_URL])
    
    # Check connection
    if not es.ping():
        print("Error: Could not connect to OpenSearch!")
        sys.exit(1)
    
    print("✓ Connected to OpenSearch")
    
    # Check if index exists
    if not es.indices.exists(index=INDEX_NAME):
        print(f"Error: Index '{INDEX_NAME}' does not exist!")
        print(f"Please run: docker-compose run --rm scripts create-opensearch-index")
        sys.exit(1)
    
    print(f"✓ Index '{INDEX_NAME}' exists")
    
    # Load CLIP model
    model, preprocess, device = load_clip_model()
    
    # Get all images
    images = get_all_images(IMAGES_DIR)
    if not images:
        print("No images found!")
        sys.exit(1)
    
    # Index images
    index_images(es, images, model, preprocess, device)
    
    # Show index stats
    count = es.count(index=INDEX_NAME)['count']
    print(f"\nTotal documents in index: {count}")

if __name__ == '__main__':
    main()
