"""
Seed script: Generate 5000 Vietnamese tech products into Elasticsearch + SQLite.
"""
import random
import json
import sqlite3
import os
import sys
import time
from pathlib import Path

# --------------- Vietnamese Product Data ---------------

CATEGORIES = {
    "Laptop": {
        "brands": ["ASUS", "Dell", "HP", "Lenovo", "MSI", "Acer", "Apple", "Gigabyte"],
        "types": ["Gaming", "Văn Phòng", "Đồ Họa", "Mỏng Nhẹ", "Sinh Viên"],
        "series": {
            "ASUS": ["ROG Strix G16", "TUF Gaming F15", "ZenBook 14", "VivoBook S15", "ROG Zephyrus G14", "ProArt StudioBook"],
            "Dell": ["XPS 13 Plus", "XPS 15", "Inspiron 16", "Latitude 5540", "Alienware m18", "Vostro 15"],
            "HP": ["Pavilion 15", "Envy x360", "Spectre x360", "Victus 16", "OMEN 16", "EliteBook 840"],
            "Lenovo": ["ThinkPad X1 Carbon", "IdeaPad Slim 5", "Legion Pro 5", "Yoga 9i", "LOQ 15", "ThinkBook 14"],
            "MSI": ["Katana GF66", "Stealth 16", "Creator Z17", "Prestige 14", "Raider GE78", "Modern 15"],
            "Acer": ["Nitro V15", "Swift Go 14", "Predator Helios 16", "Aspire 5", "ConceptD 7", "TravelMate P4"],
            "Apple": ["MacBook Air M3", "MacBook Pro 14 M3", "MacBook Pro 16 M3 Pro", "MacBook Air 15 M3"],
            "Gigabyte": ["AORUS 17X", "AERO 16", "G5 MF", "U4 UD"],
        },
        "price_range": (12_000_000, 75_000_000),
        "specs_pool": [
            "Intel Core i5-13500H", "Intel Core i7-13700H", "Intel Core i9-13900H",
            "AMD Ryzen 5 7535HS", "AMD Ryzen 7 7735HS", "AMD Ryzen 9 7945HX",
            "Apple M3", "Apple M3 Pro",
            "NVIDIA RTX 4050 6GB", "NVIDIA RTX 4060 8GB", "NVIDIA RTX 4070 8GB",
            "Intel Iris Xe", "AMD Radeon 780M",
            "8GB DDR5", "16GB DDR5", "32GB DDR5",
            "512GB NVMe SSD", "1TB NVMe SSD", "2TB NVMe SSD",
            "Màn hình 14 inch FHD IPS", "Màn hình 15.6 inch FHD 144Hz", "Màn hình 16 inch 2.5K 165Hz",
            "Pin 70Wh", "Pin 86Wh", "Bàn phím RGB", "Wi-Fi 6E", "Thunderbolt 4",
        ],
    },
    "Điện thoại": {
        "brands": ["Samsung", "Apple", "Xiaomi", "OPPO", "Vivo", "Realme", "OnePlus", "Google"],
        "types": ["Flagship", "Tầm Trung", "Giá Rẻ", "Gaming", "Chụp Ảnh"],
        "series": {
            "Samsung": ["Galaxy S24 Ultra", "Galaxy S24+", "Galaxy A55", "Galaxy A35", "Galaxy Z Fold6", "Galaxy Z Flip6"],
            "Apple": ["iPhone 16 Pro Max", "iPhone 16 Pro", "iPhone 16", "iPhone 15", "iPhone SE 4"],
            "Xiaomi": ["14 Ultra", "14 Pro", "Redmi Note 13 Pro+", "Redmi 13C", "POCO X6 Pro", "POCO F6"],
            "OPPO": ["Find X7 Ultra", "Reno 12 Pro", "Reno 12", "A79", "A60"],
            "Vivo": ["X100 Pro", "V30", "V30e", "Y36", "iQOO 12"],
            "Realme": ["GT 6", "12 Pro+", "C67", "Narzo 70 Pro"],
            "OnePlus": ["12", "12R", "Nord CE4", "Open"],
            "Google": ["Pixel 9 Pro", "Pixel 9", "Pixel 8a"],
        },
        "price_range": (2_500_000, 42_000_000),
        "specs_pool": [
            "Snapdragon 8 Gen 3", "Snapdragon 7+ Gen 2", "Dimensity 9200+", "Apple A18 Pro",
            "Camera 200MP", "Camera 108MP", "Camera 50MP OIS",
            "8GB RAM", "12GB RAM", "16GB RAM",
            "128GB", "256GB", "512GB", "1TB",
            "Pin 5000mAh", "Pin 5500mAh", "Sạc nhanh 67W", "Sạc nhanh 120W",
            "Màn hình AMOLED 6.7 inch", "Màn hình Dynamic AMOLED 2X", "120Hz LTPO",
            "IP68 chống nước", "Kính Gorilla Glass Victus 2", "5G",
        ],
    },
    "Tai nghe": {
        "brands": ["Sony", "Apple", "Samsung", "JBL", "Bose", "Sennheiser", "Razer", "HyperX"],
        "types": ["True Wireless", "Over-ear", "Gaming", "Thể Thao", "Chống Ồn"],
        "series": {
            "Sony": ["WH-1000XM5", "WF-1000XM5", "WH-CH720N", "LinkBuds S", "INZONE H9"],
            "Apple": ["AirPods Pro 2", "AirPods 4", "AirPods Max"],
            "Samsung": ["Galaxy Buds3 Pro", "Galaxy Buds3", "Galaxy Buds FE"],
            "JBL": ["Tour Pro 3", "Tune Beam", "Live Pro 2", "Quantum 910", "Tune 770NC"],
            "Bose": ["QuietComfort Ultra", "QuietComfort 45", "Sport Earbuds"],
            "Sennheiser": ["Momentum 4", "Momentum True Wireless 4", "HD 660S2"],
            "Razer": ["BlackShark V2 Pro", "Kraken V3", "Barracuda X"],
            "HyperX": ["Cloud III Wireless", "Cloud Alpha", "Cloud Stinger 2"],
        },
        "price_range": (500_000, 12_000_000),
        "specs_pool": [
            "Chống ồn chủ động ANC", "Âm thanh Hi-Res", "LDAC", "Bluetooth 5.3",
            "Pin 30 giờ", "Pin 24 giờ", "Pin 8 giờ (case 30 giờ)",
            "Driver 40mm", "Driver 50mm", "Driver 11mm",
            "Micro khử ồn AI", "Đa kết nối 2 thiết bị", "Chống nước IPX4",
            "Âm thanh vòm 7.1", "EQ tùy chỉnh", "Sạc nhanh USB-C",
        ],
    },
    "Chuột": {
        "brands": ["Logitech", "Razer", "SteelSeries", "Corsair", "Pulsar", "Lamzu", "Endgame Gear"],
        "types": ["Gaming", "Văn Phòng", "Không Dây", "Ergonomic", "Siêu Nhẹ"],
        "series": {
            "Logitech": ["G Pro X Superlight 2", "G502 X Plus", "MX Master 3S", "G305", "MX Anywhere 3S"],
            "Razer": ["DeathAdder V3 Pro", "Viper V3 Pro", "Basilisk V3", "Orochi V2", "Cobra Pro"],
            "SteelSeries": ["Aerox 5 Wireless", "Prime Wireless", "Rival 600", "Sensei Ten"],
            "Corsair": ["M75 Air Wireless", "Dark Core RGB Pro", "Katar Pro XT", "Sabre RGB Pro"],
            "Pulsar": ["X2V2 Wireless", "X2 Mini", "Xlite V3"],
            "Lamzu": ["Atlantis Mini Pro", "Thorn", "Atlantis V2"],
            "Endgame Gear": ["OP1we", "XM2we", "OP1"],
        },
        "price_range": (200_000, 4_500_000),
        "specs_pool": [
            "Cảm biến HERO 25K", "Cảm biến Focus Pro 30K", "Cảm biến PAW3950",
            "26000 DPI", "30000 DPI", "Polling rate 4000Hz", "Polling rate 8000Hz",
            "Trọng lượng 49g", "Trọng lượng 58g", "Trọng lượng 63g", "Trọng lượng 80g",
            "Pin 95 giờ", "Pin 140 giờ", "Switch quang học", "Sạc không dây Qi",
            "Grip tape đi kèm", "Feet PTFE nguyên chất", "RGB 16.8 triệu màu",
        ],
    },
    "Bàn phím": {
        "brands": ["Keychron", "Razer", "Logitech", "Corsair", "Akko", "Leopold", "Ducky"],
        "types": ["Cơ Gaming", "Cơ Văn Phòng", "Không Dây", "75%", "TKL", "Full-size"],
        "series": {
            "Keychron": ["Q1 Max", "K8 Pro", "V1 Max", "Q65", "K2 Pro", "K3 Max"],
            "Razer": ["Huntsman V3 Pro", "BlackWidow V4", "DeathStalker V2 Pro", "Ornata V3"],
            "Logitech": ["G915 X", "G Pro X TKL", "MX Keys S", "POP Keys", "G713"],
            "Corsair": ["K100 RGB", "K70 Pro", "K65 Plus Wireless"],
            "Akko": ["5075B Plus", "3068B Plus", "MOD 007B HE", "ACR Pro 75"],
            "Leopold": ["FC660M", "FC900R", "FC750R"],
            "Ducky": ["One 3", "Shine 7", "Mecha Mini"],
        },
        "price_range": (700_000, 8_000_000),
        "specs_pool": [
            "Switch Cherry MX Red", "Switch Cherry MX Brown", "Switch Cherry MX Blue",
            "Gateron Pro 3.0", "Kailh Box White", "Hot-swap", "Gasket mount",
            "Keycap PBT Double-shot", "Keycap ABS", "Foam tiêu âm",
            "Bluetooth 5.1 + 2.4GHz + USB-C", "Pin 200 giờ",
            "Đèn RGB per-key", "Knob xoay volume", "QMK/VIA support",
        ],
    },
    "Màn hình": {
        "brands": ["LG", "Samsung", "Dell", "ASUS", "BenQ", "Gigabyte", "AOC", "ViewSonic"],
        "types": ["Gaming", "Đồ Họa", "Văn Phòng", "Ultrawide", "4K"],
        "series": {
            "LG": ["27GP850-B", "27GR95QE OLED", "34WP85C UltraWide", "32UN880 Ergo", "27UK850"],
            "Samsung": ["Odyssey G9 49 inch", "Odyssey G7 32 inch", "ViewFinity S8", "Smart Monitor M8"],
            "Dell": ["UltraSharp U2723QE", "S2722QC 4K", "AW2725DF OLED", "P2423D"],
            "ASUS": ["ROG Swift PG27AQN", "ProArt PA278QV", "TUF Gaming VG27AQ1A", "ROG Swift OLED PG42UQ"],
            "BenQ": ["PD2725U", "MOBIUZ EX2710Q", "GW2785TC", "ScreenBar Halo"],
            "Gigabyte": ["M27Q X", "M32U", "G34WQC A", "AORUS FO27Q2"],
            "AOC": ["24G2SP", "27G2SP", "U28G2XU2", "AG274QZM"],
            "ViewSonic": ["VX2758-2KP-MHD", "VP2756-4K", "XG270QG"],
        },
        "price_range": (3_000_000, 45_000_000),
        "specs_pool": [
            "Tấm nền IPS", "Tấm nền VA", "Tấm nền OLED", "QD-OLED",
            "Độ phân giải 1080p FHD", "Độ phân giải 1440p QHD", "Độ phân giải 4K UHD",
            "Tần số quét 144Hz", "Tần số quét 165Hz", "Tần số quét 240Hz", "Tần số quét 360Hz",
            "Thời gian phản hồi 1ms", "HDR 600", "HDR 1000", "AMD FreeSync Premium",
            "NVIDIA G-Sync Compatible", "USB-C 90W PD", "KVM Switch tích hợp",
            "100% sRGB", "98% DCI-P3", "Delta E < 2", "Chân đế Ergonomic",
        ],
    },
    "Ổ cứng & Lưu trữ": {
        "brands": ["Samsung", "WD", "Seagate", "Kingston", "Crucial", "SanDisk"],
        "types": ["SSD NVMe", "SSD SATA", "HDD", "Ổ cứng di động", "USB"],
        "series": {
            "Samsung": ["990 Pro 2TB", "980 Pro 1TB", "870 EVO 1TB", "T7 Shield 2TB", "BAR Plus 256GB"],
            "WD": ["Black SN850X 2TB", "Blue SN580 1TB", "My Passport 5TB", "Elements SE 2TB"],
            "Seagate": ["FireCuda 530 2TB", "Barracuda 2TB HDD", "One Touch 5TB", "Expansion 4TB"],
            "Kingston": ["Fury Renegade 2TB", "NV2 1TB", "A400 480GB", "DataTraveler Max 1TB"],
            "Crucial": ["T700 2TB", "P5 Plus 1TB", "MX500 1TB", "X9 Pro 2TB"],
            "SanDisk": ["Extreme Pro 2TB", "Ultra 3D 1TB", "Extreme Portable 4TB"],
        },
        "price_range": (300_000, 15_000_000),
        "specs_pool": [
            "Đọc 7450 MB/s", "Đọc 5000 MB/s", "Đọc 560 MB/s",
            "Ghi 6900 MB/s", "Ghi 4000 MB/s", "Ghi 530 MB/s",
            "Giao tiếp PCIe Gen 5 NVMe", "Giao tiếp PCIe Gen 4 NVMe", "SATA III",
            "Cache DRAM", "HMB", "TLC NAND", "QLC NAND",
            "Chống sốc", "Chống nước IP65", "Mã hóa AES 256-bit",
        ],
    },
    "Phụ kiện": {
        "brands": ["Logitech", "Baseus", "Anker", "Ugreen", "Belkin", "Apple", "Samsung"],
        "types": ["Webcam", "Hub USB-C", "Sạc nhanh", "Balo laptop", "Đế tản nhiệt", "Tấm lót chuột"],
        "series": {
            "Logitech": ["Brio 4K Webcam", "C920 HD Webcam", "Desk Mat Studio", "MX Palm Rest"],
            "Baseus": ["GaN 65W Charger", "Hub 8-in-1 USB-C", "Laptop Stand Aluminum", "PowerBank 20000mAh"],
            "Anker": ["Nano II 65W", "PowerPort III 3-Port", "Hub 7-in-1 USB-C", "Soundcore Motion+"],
            "Ugreen": ["Revodok Pro 13-in-1", "Nexode 100W GaN", "Cooling Pad X", "USB-C to HDMI 4K"],
            "Belkin": ["BoostCharge Pro 3-in-1", "Thunderbolt 4 Dock", "Screen Protector"],
            "Apple": ["Magic Trackpad", "Magic Mouse", "USB-C Digital AV Adapter", "Polishing Cloth"],
            "Samsung": ["Wireless Charger Duo", "SmartTag2", "45W Travel Adapter"],
        },
        "price_range": (150_000, 6_000_000),
        "specs_pool": [
            "Tương thích Mac/Windows", "Cổng USB-C", "Cổng HDMI 2.1",
            "Công suất 65W GaN", "Công suất 100W", "Quick Charge 3.0",
            "Vật liệu nhôm CNC", "Vật liệu vải Oxford chống nước",
            "Bảo hành 24 tháng", "Nhỏ gọn dễ mang theo",
        ],
    },
}

DESC_TEMPLATES = [
    "{name} - sản phẩm {type} đến từ {brand}. Được trang bị {s1}, {s2} và {s3}. Thiết kế hiện đại, phù hợp cho người dùng {use}. Sản phẩm chính hãng, bảo hành {warranty} tháng.",
    "Khám phá {name} với hiệu năng vượt trội nhờ {s1} kết hợp {s2}. Ngoài ra còn có {s3} đem lại trải nghiệm tuyệt vời cho {use}. Thiết kế {design}, đáng mua trong phân khúc.",
    "{brand} {name} nổi bật với {s1}, {s2}. Hỗ trợ {s3} giúp nâng cao hiệu suất {use}. Chất lượng cao cấp, {design}. Bảo hành chính hãng {warranty} tháng.",
    "Sở hữu ngay {name} - {type} hàng đầu từ {brand}. Điểm nhấn: {s1}, {s2}, {s3}. Lựa chọn hoàn hảo cho {use}. Thiết kế {design}, giá tốt nhất thị trường.",
]

USES = [
    "học tập và làm việc", "chơi game chuyên nghiệp", "sáng tạo nội dung",
    "dân văn phòng", "sinh viên", "lập trình viên", "designer đồ họa",
    "streamer", "nhiếp ảnh gia", "người yêu công nghệ", "game thủ",
]

DESIGNS = [
    "sang trọng và tinh tế", "mạnh mẽ cá tính", "tối giản hiện đại",
    "nhỏ gọn bền bỉ", "cao cấp premium", "trẻ trung năng động",
]


def generate_products(count=5000):
    """Generate Vietnamese tech products."""
    products = []
    cat_names = list(CATEGORIES.keys())

    for i in range(count):
        cat = random.choice(cat_names)
        cat_data = CATEGORIES[cat]
        brand = random.choice(cat_data["brands"])
        ptype = random.choice(cat_data["types"])

        # Pick a random series for this brand
        brand_series = cat_data["series"].get(brand, [""])
        series = random.choice(brand_series)

        name = f"{cat} {ptype} {brand} {series}".strip()

        lo, hi = cat_data["price_range"]
        price = round(random.randint(lo, hi) / 100_000) * 100_000  # round to 100k

        rating = round(random.uniform(3.0, 5.0), 1)
        reviews = random.randint(5, 2000)
        in_stock = random.random() > 0.1  # 90% in stock

        specs = random.sample(cat_data["specs_pool"], min(random.randint(3, 6), len(cat_data["specs_pool"])))

        s1, s2, s3 = specs[0], specs[1], specs[2]
        desc = random.choice(DESC_TEMPLATES).format(
            name=name, type=ptype, brand=brand,
            s1=s1, s2=s2, s3=s3,
            use=random.choice(USES),
            design=random.choice(DESIGNS),
            warranty=random.choice([12, 18, 24, 36]),
        )

        products.append({
            "id": i + 1,
            "name": name,
            "category": cat,
            "brand": brand,
            "type": ptype,
            "price": price,
            "rating": rating,
            "reviews_count": reviews,
            "in_stock": in_stock,
            "specs": specs,
            "description": desc,
        })

    return products


# --------------- Elasticsearch Indexing ---------------

ES_INDEX = "products"
ES_MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "analysis": {
            "analyzer": {
                "vietnamese_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase", "asciifolding"]
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "id": {"type": "integer"},
            "name": {
                "type": "text",
                "analyzer": "vietnamese_analyzer",
                "fields": {
                    "keyword": {"type": "keyword"},
                    "autocomplete": {"type": "search_as_you_type", "analyzer": "vietnamese_analyzer"}
                }
            },
            "category": {
                "type": "text",
                "analyzer": "vietnamese_analyzer",
                "fields": {"keyword": {"type": "keyword"}}
            },
            "brand": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword"}}
            },
            "type": {
                "type": "text",
                "analyzer": "vietnamese_analyzer",
                "fields": {"keyword": {"type": "keyword"}}
            },
            "price": {"type": "float"},
            "rating": {"type": "float"},
            "reviews_count": {"type": "integer"},
            "in_stock": {"type": "boolean"},
            "specs": {"type": "text", "analyzer": "vietnamese_analyzer"},
            "description": {
                "type": "text",
                "analyzer": "vietnamese_analyzer",
            },
        }
    }
}


def seed_elasticsearch(products):
    """Index products into Elasticsearch using bulk API."""
    try:
        from elasticsearch import Elasticsearch
        from elasticsearch.helpers import bulk
    except ImportError:
        print("❌ Chưa cài elasticsearch-py. Chạy: pip install elasticsearch")
        return False

    es = Elasticsearch("http://localhost:9200")

    # Check connection
    try:
        info = es.info()
        print(f"✅ Kết nối Elasticsearch thành công! Version: {info['version']['number']}")
    except Exception as e:
        print(f"❌ Không thể kết nối Elasticsearch tại http://localhost:9200")
        print(f"   Lỗi: {e}")
        print(f"   Hãy chắc chắn Elasticsearch đang chạy!")
        return False

    # Delete old index if exists
    if es.indices.exists(index=ES_INDEX):
        es.indices.delete(index=ES_INDEX)
        print(f"🗑️  Đã xóa index '{ES_INDEX}' cũ")

    # Create index with mapping
    es.indices.create(index=ES_INDEX, settings=ES_MAPPING["settings"], mappings=ES_MAPPING["mappings"])
    print(f"📦 Đã tạo index '{ES_INDEX}' với mapping tiếng Việt")

    # Bulk index
    actions = []
    for p in products:
        actions.append({
            "_index": ES_INDEX,
            "_id": p["id"],
            "_source": p,
        })

    start = time.time()
    success, errors = bulk(es, actions, chunk_size=500, raise_on_error=False)
    elapsed = time.time() - start

    print(f"✅ Đã index {success} sản phẩm vào Elasticsearch trong {elapsed:.2f}s")
    if errors:
        print(f"⚠️  Có {len(errors)} lỗi khi index")

    # Refresh index
    es.indices.refresh(index=ES_INDEX)
    count = es.count(index=ES_INDEX)["count"]
    print(f"📊 Tổng số document trong index: {count}")
    return True


# --------------- SQLite Seeding ---------------

DB_PATH = Path(__file__).parent / "products.db"


def seed_sqlite(products):
    """Insert products into SQLite for speed comparison."""
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()

    c.execute("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name TEXT,
            category TEXT,
            brand TEXT,
            type TEXT,
            price REAL,
            rating REAL,
            reviews_count INTEGER,
            in_stock INTEGER,
            specs TEXT,
            description TEXT
        )
    """)

    # Intentionally NO index on text fields to simulate naive SQL search
    c.execute("CREATE INDEX idx_price ON products(price)")

    rows = []
    for p in products:
        rows.append((
            p["id"], p["name"], p["category"], p["brand"], p["type"],
            p["price"], p["rating"], p["reviews_count"],
            1 if p["in_stock"] else 0,
            json.dumps(p["specs"], ensure_ascii=False),
            p["description"],
        ))

    c.executemany("INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    conn.close()
    print(f"✅ Đã tạo SQLite database tại {DB_PATH} với {len(products)} sản phẩm")


# --------------- Main ---------------

if __name__ == "__main__":
    print("=" * 60)
    print("⚡ ThunderSearch - Seed Data Script")
    print("=" * 60)

    count = 5000
    if len(sys.argv) > 1:
        count = int(sys.argv[1])

    print(f"\n🔄 Đang tạo {count} sản phẩm công nghệ...")
    products = generate_products(count)
    print(f"✅ Đã tạo {len(products)} sản phẩm")

    # Show sample
    sample = products[0]
    print(f"\n📋 Ví dụ sản phẩm:")
    print(f"   Tên: {sample['name']}")
    print(f"   Danh mục: {sample['category']} | Hãng: {sample['brand']}")
    print(f"   Giá: {sample['price']:,.0f}đ | Rating: {sample['rating']}")
    print(f"   Mô tả: {sample['description'][:100]}...")

    print(f"\n--- Seeding SQLite ---")
    seed_sqlite(products)

    print(f"\n--- Seeding Elasticsearch ---")
    seed_elasticsearch(products)

    print(f"\n{'=' * 60}")
    print("🎉 Hoàn tất! Sẵn sàng chạy demo.")
    print("=" * 60)
