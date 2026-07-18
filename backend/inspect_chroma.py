"""
ChromaDB Inspection Script
Ye script aapko ChromaDB me stored embeddings, collections, aur documents dekhne me help karega.
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
import json


def inspect_chromadb(persist_dir: str = "app/chroma_store"):
    """ChromaDB collections ko inspect karo aur details print karo."""
    
    print("=" * 80)
    print("ChromaDB Inspector")
    print("=" * 80)
    
    # ChromaDB client connect karo
    client = chromadb.PersistentClient(
        path=persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False)
    )
    
    # Saare collections list karo
    collections = client.list_collections()
    
    print(f"\n📊 Total Collections: {len(collections)}")
    print("-" * 80)
    
    if not collections:
        print("❌ Koi collection nahi mili!")
        return
    
    # Har collection ki details dikhao
    for idx, coll_info in enumerate(collections, 1):
        print(f"\n🗂️  Collection {idx}: {coll_info.name}")
        print("-" * 80)
        
        # Collection ko get karo
        collection = client.get_collection(coll_info.name)
        
        # Collection ki metadata
        print(f"📋 Metadata: {collection.metadata}")
        
        # Total documents count
        count = collection.count()
        print(f"📄 Total Documents: {count}")
        
        if count > 0:
            # Pehle 3 documents peek karo
            print(f"\n🔍 Sample Documents (first 3):")
            print("-" * 80)
            
            sample = collection.peek(limit=3)
            
            for i in range(min(3, len(sample['ids']))):
                print(f"\n  Document {i + 1}:")
                print(f"  ID: {sample['ids'][i][:40]}...")
                
                # Metadata dikhao
                if sample['metadatas'] and i < len(sample['metadatas']):
                    print(f"  Page: {sample['metadatas'][i].get('page', 'N/A')}")
                    print(f"  Chunk Index: {sample['metadatas'][i].get('chunk_index', 'N/A')}")
                
                # Document text dikhao (pehle 200 characters)
                if sample['documents'] and i < len(sample['documents']):
                    text = sample['documents'][i][:200]
                    print(f"  Text Preview: {text}...")
                
                # Embedding dimensions dikhao
                if sample['embeddings'] is not None and i < len(sample['embeddings']):
                    embedding = sample['embeddings'][i]
                    print(f"  Embedding Dimensions: {len(embedding)}")
                    print(f"  Embedding Sample (first 5 values): {[round(float(x), 4) for x in embedding[:5]]}")
            
            # Collection se query example
            print(f"\n🔎 Query Test: 'What is this about?'")
            print("-" * 80)
            
            try:
                # Ek sample query run karo
                results = collection.query(
                    query_texts=["What is this document about?"],
                    n_results=2
                )
                
                if results['documents'] and results['documents'][0]:
                    print(f"  Top 2 Results:")
                    for j, (doc, dist) in enumerate(zip(results['documents'][0], results['distances'][0]), 1):
                        score = 1 - dist  # Convert distance to similarity score
                        print(f"\n  Result {j}:")
                        print(f"  Similarity Score: {score:.4f}")
                        print(f"  Text: {doc[:150]}...")
            except Exception as e:
                print(f"  ⚠️ Query error: {e}")
    
    print("\n" + "=" * 80)
    print("✅ Inspection Complete!")
    print("=" * 80)


def export_collection_to_json(collection_name: str, output_file: str = "collection_export.json", persist_dir: str = "app/chroma_store"):
    """Ek collection ko JSON file me export karo."""
    
    print(f"\n📤 Exporting collection '{collection_name}' to {output_file}...")
    
    client = chromadb.PersistentClient(
        path=persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False)
    )
    
    try:
        collection = client.get_collection(collection_name)
        
        # Saare documents get karo
        all_data = collection.get(include=['documents', 'metadatas', 'embeddings'])
        
        # JSON me export karo
        export_data = {
            "collection_name": collection_name,
            "count": len(all_data['ids']),
            "documents": []
        }
        
        for i in range(len(all_data['ids'])):
            doc_data = {
                "id": all_data['ids'][i],
                "document": all_data['documents'][i] if all_data['documents'] else None,
                "metadata": all_data['metadatas'][i] if all_data['metadatas'] else None,
                "embedding_dimensions": len(all_data['embeddings'][i]) if all_data['embeddings'] and all_data['embeddings'][i] else 0,
                "embedding_sample": all_data['embeddings'][i][:10] if all_data['embeddings'] and all_data['embeddings'][i] else None
            }
            export_data['documents'].append(doc_data)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Exported {export_data['count']} documents to {output_file}")
        
    except Exception as e:
        print(f"❌ Export error: {e}")


def search_in_collection(collection_name: str, query: str, n_results: int = 5, persist_dir: str = "app/chroma_store"):
    """Collection me search karo."""
    
    print(f"\n🔍 Searching in '{collection_name}' for: '{query}'")
    print("-" * 80)
    
    client = chromadb.PersistentClient(
        path=persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False)
    )
    
    try:
        collection = client.get_collection(collection_name)
        
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        
        if results['documents'] and results['documents'][0]:
            print(f"\n📋 Found {len(results['documents'][0])} results:")
            
            for i, (doc, meta, dist) in enumerate(zip(
                results['documents'][0],
                results['metadatas'][0] if results['metadatas'] else [],
                results['distances'][0]
            ), 1):
                score = 1 - dist
                print(f"\n  Result {i}:")
                print(f"  Similarity Score: {score:.4f}")
                print(f"  Page: {meta.get('page', 'N/A') if meta else 'N/A'}")
                print(f"  Text: {doc[:200]}...")
                print()
        else:
            print("❌ Koi results nahi mile!")
            
    except Exception as e:
        print(f"❌ Search error: {e}")


if __name__ == "__main__":
    import sys
    
    print("\n" + "=" * 80)
    print("ChromaDB Inspector Tool")
    print("=" * 80)
    print("\nOptions:")
    print("1. Inspect all collections (default)")
    print("2. Export collection to JSON")
    print("3. Search in collection")
    print()
    
    if len(sys.argv) < 2:
        # Default: inspect all collections
        inspect_chromadb()
    
    elif sys.argv[1] == "export" and len(sys.argv) >= 3:
        # Export: python inspect_chroma.py export collection_name [output_file]
        collection_name = sys.argv[2]
        output_file = sys.argv[3] if len(sys.argv) >= 4 else f"{collection_name}_export.json"
        export_collection_to_json(collection_name, output_file)
    
    elif sys.argv[1] == "search" and len(sys.argv) >= 4:
        # Search: python inspect_chroma.py search collection_name "your query"
        collection_name = sys.argv[2]
        query = sys.argv[3]
        n_results = int(sys.argv[4]) if len(sys.argv) >= 5 else 5
        search_in_collection(collection_name, query, n_results)
    
    else:
        print("Usage:")
        print("  python inspect_chroma.py                                    # Inspect all")
        print("  python inspect_chroma.py export collection_name [output]    # Export to JSON")
        print("  python inspect_chroma.py search collection_name 'query' [n] # Search")
