"""
FastAPI backend for ThunderSearch - Elasticsearch demo.
Serves search API + static frontend files.
Compatible with elasticsearch-py v8.x
"""
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from elasticsearch import Elasticsearch
from pathlib import Path
import sqlite3
import time
import json
import os

app = FastAPI(title="ThunderSearch API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

ES_HOST = os.getenv("ES_HOST", "http://localhost:9200")
ES_INDEX = "products"
es = Elasticsearch(ES_HOST)

DB_PATH = Path(__file__).parent / "products.db"


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/api/health")
async def health():
    try:
        info = es.info()
        return {"status": "ok", "es_version": info["version"]["number"]}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/api/stats")
async def stats():
    try:
        count = es.count(index=ES_INDEX)
        aggs = es.search(index=ES_INDEX, size=0, aggs={
            "categories": {"cardinality": {"field": "category.keyword"}},
            "brands": {"cardinality": {"field": "brand.keyword"}},
            "avg_price": {"avg": {"field": "price"}},
            "avg_rating": {"avg": {"field": "rating"}},
        })
        a = aggs["aggregations"]
        return {
            "total_products": count["count"],
            "total_categories": a["categories"]["value"],
            "total_brands": a["brands"]["value"],
            "avg_price": round(a["avg_price"]["value"] or 0),
            "avg_rating": round(a["avg_rating"]["value"] or 0, 1),
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/search")
async def search(
    q: str = Query("", description="Search query"),
    category: str = Query(None),
    brand: str = Query(None),
    min_price: float = Query(None),
    max_price: float = Query(None),
    min_rating: float = Query(None),
    sort: str = Query("relevance"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    start = time.perf_counter()

    must = []
    filters = []

    if q:
        must.append({
            "multi_match": {
                "query": q,
                "fields": ["name^3", "description", "brand^2", "category^2", "specs", "type^2"],
                "fuzziness": "AUTO",
                "prefix_length": 1,
            }
        })
    else:
        must.append({"match_all": {}})

    if category:
        filters.append({"term": {"category.keyword": category}})
    if brand:
        filters.append({"term": {"brand.keyword": brand}})
    if min_price is not None or max_price is not None:
        pr = {}
        if min_price is not None:
            pr["gte"] = min_price
        if max_price is not None:
            pr["lte"] = max_price
        filters.append({"range": {"price": pr}})
    if min_rating is not None:
        filters.append({"range": {"rating": {"gte": min_rating}}})

    sort_param = None
    if sort == "price_asc":
        sort_param = [{"price": "asc"}, "_score"]
    elif sort == "price_desc":
        sort_param = [{"price": "desc"}, "_score"]
    elif sort == "rating":
        sort_param = [{"rating": "desc"}, "_score"]

    try:
        kwargs = dict(
            index=ES_INDEX,
            query={"bool": {"must": must, "filter": filters}},
            highlight={
                "fields": {
                    "name": {"number_of_fragments": 0},
                    "description": {"fragment_size": 200, "number_of_fragments": 2},
                },
                "pre_tags": ["<mark>"],
                "post_tags": ["</mark>"],
            },
            aggs={
                "categories": {"terms": {"field": "category.keyword", "size": 20}},
                "brands": {"terms": {"field": "brand.keyword", "size": 30}},
                "price_ranges": {
                    "range": {
                        "field": "price",
                        "ranges": [
                            {"key": "Duoi 5 trieu", "to": 5_000_000},
                            {"key": "5 - 10 trieu", "from": 5_000_000, "to": 10_000_000},
                            {"key": "10 - 20 trieu", "from": 10_000_000, "to": 20_000_000},
                            {"key": "20 - 50 trieu", "from": 20_000_000, "to": 50_000_000},
                            {"key": "Tren 50 trieu", "from": 50_000_000},
                        ]
                    }
                },
                "avg_rating": {"avg": {"field": "rating"}},
            },
            from_=(page - 1) * size,
            size=size,
        )
        if sort_param:
            kwargs["sort"] = sort_param

        result = es.search(**kwargs)
    except Exception as e:
        return {"error": str(e), "hits": [], "total": 0}

    elapsed = (time.perf_counter() - start) * 1000

    hits = []
    for hit in result["hits"]["hits"]:
        item = dict(hit["_source"])
        item["_score"] = hit.get("_score")
        if "highlight" in hit:
            item["_highlight"] = hit["highlight"]
        hits.append(item)

    return {
        "hits": hits,
        "total": result["hits"]["total"]["value"],
        "took_ms": round(elapsed, 2),
        "es_took_ms": result["took"],
        "aggregations": result.get("aggregations", {}),
    }


@app.get("/api/autocomplete")
async def autocomplete(q: str = Query(..., min_length=1)):
    try:
        result = es.search(
            index=ES_INDEX,
            query={
                "multi_match": {
                    "query": q,
                    "type": "bool_prefix",
                    "fields": [
                        "name.autocomplete",
                        "name.autocomplete._2gram",
                        "name.autocomplete._3gram"
                    ]
                }
            },
            size=8,
            source=["name", "category", "brand", "price"],
        )
        suggestions = []
        for hit in result["hits"]["hits"]:
            s = hit["_source"]
            suggestions.append({
                "name": s["name"],
                "category": s["category"],
                "brand": s["brand"],
                "price": s["price"],
            })
        return {"suggestions": suggestions}
    except Exception as e:
        return {"suggestions": [], "error": str(e)}


@app.get("/api/search-sql")
async def search_sql(q: str = Query("", description="Search query")):
    """Search via SQLite LIKE for speed comparison."""
    if not q:
        return {"hits": [], "total": 0, "took_ms": 0}

    conn = get_db()
    start = time.perf_counter()

    words = q.strip().split()
    where_parts = []
    params = []
    for word in words:
        pattern = f"%{word}%"
        where_parts.append(
            "(name LIKE ? OR description LIKE ? OR brand LIKE ? OR category LIKE ? OR specs LIKE ?)"
        )
        params.extend([pattern] * 5)

    where_clause = " AND ".join(where_parts) if where_parts else "1=1"
    sql = f"SELECT * FROM products WHERE {where_clause} LIMIT 20"

    rows = conn.execute(sql, params).fetchall()
    elapsed = (time.perf_counter() - start) * 1000

    hits = []
    for row in rows:
        hits.append({
            "id": row["id"],
            "name": row["name"],
            "category": row["category"],
            "brand": row["brand"],
            "price": row["price"],
            "rating": row["rating"],
            "description": row["description"][:200],
        })

    total_sql = f"SELECT COUNT(*) as cnt FROM products WHERE {where_clause}"
    total = conn.execute(total_sql, params).fetchone()["cnt"]
    conn.close()

    return {
        "hits": hits,
        "total": total,
        "took_ms": round(elapsed, 2),
    }


# Serve frontend static files
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
