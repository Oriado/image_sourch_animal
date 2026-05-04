from opensearchpy import OpenSearch

client = OpenSearch(
    hosts=[{'host': 'localhost', 'port': 9200}],
    http_auth=('admin', 'admin'),
    use_ssl=False,
    verify_certs=False
)

# Перевірити mapping
try:
    mapping = client.indices.get_mapping(index="images")
    print("Поточний mapping:")
    print(mapping)
except Exception as e:
    print(f"Помилка: {e}")