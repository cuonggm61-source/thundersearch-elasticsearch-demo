# ⚡ ThunderSearch — Demo Tìm Kiếm Thần Tốc với Elasticsearch

Web demo phô diễn sức mạnh Elasticsearch: Fuzzy Search, Autocomplete, Highlighting, Faceted Search, và so sánh tốc độ ES vs SQL.

## 📋 Yêu cầu

- **Python 3.10+**
- **Elasticsearch 8.x** (hướng dẫn cài bên dưới)

---

## 🔧 Bước 1: Cài đặt Elasticsearch trên Windows

### Tải về
1. Truy cập: https://www.elastic.co/downloads/elasticsearch
2. Chọn **Windows** → tải file `.zip` (khoảng 600MB)
3. Giải nén vào thư mục, ví dụ: `C:\elasticsearch`

### Cấu hình (TẮT bảo mật cho demo)
Mở file `C:\elasticsearch\config\elasticsearch.yml` và thêm vào cuối:

```yaml
xpack.security.enabled: false
xpack.security.http.ssl.enabled: false
```

### Chạy Elasticsearch
Mở **Command Prompt** hoặc **PowerShell**:

```cmd
cd C:\elasticsearch\bin
elasticsearch.bat
```

Đợi cho đến khi thấy dòng `started` trong console.

### Kiểm tra
Mở trình duyệt: http://localhost:9200
→ Nếu thấy JSON với version info là OK! ✅

---

## 🚀 Bước 2: Cài đặt và chạy Demo

```powershell
# Mở terminal tại thư mục project
cd elasticsearch-demo

# Cài Python dependencies
pip install -r requirements.txt

# Seed dữ liệu (5000 sản phẩm tiếng Việt)
python -m backend.seed_data

# Chạy web server
python -m uvicorn backend.main:app --reload --port 8000
```

Mở trình duyệt: **http://localhost:8000** 🎉

---

## 🎯 Kịch bản Demo

| Demo | Thử gõ | Kết quả |
|------|---------|---------|
| Fuzzy Search | `latop gamming`, `iphne`, `samsug` | Vẫn tìm đúng! |
| Autocomplete | `lap`, `chu`, `tai` | Gợi ý realtime |
| Highlighting | `gaming` | Từ khóa bôi vàng |
| Faceted Search | `laptop` + lọc giá/brand | Lọc đa chiều |
| Speed Compare | Bất kỳ query nào | ES vs SQL ms |

---

## 📁 Cấu trúc project

```
elasticsearch-demo/
├── backend/
│   ├── main.py          # FastAPI server
│   ├── seed_data.py     # Script tạo 5000 sản phẩm
│   └── products.db      # SQLite (tự tạo khi seed)
├── frontend/
│   ├── index.html       # Giao diện chính
│   ├── style.css        # Dark mode + glassmorphism
│   └── app.js           # Logic frontend
├── requirements.txt
└── README.md
```

## 🛠️ Tech Stack

- **Backend:** Python FastAPI + elasticsearch-py
- **Frontend:** HTML/CSS/JS thuần (Vanilla)
- **Search Engine:** Elasticsearch 8.x
- **So sánh:** SQLite (LIKE '%...%')
