# Book Store Microservice

Hệ thống quản lý cửa hàng sách với kiến trúc Microservice, sử dụng Django Python.

## 🏗️ Kiến trúc

```
┌─────────────────┐     HTTP      ┌─────────────────┐
│  Book Service   │◄────────────► │  Cart Service   │
│   (Port 8001)   │               │   (Port 8002)   │
└────────┬────────┘               └────────┬────────┘
         │                                 │
    ┌────▼────┐                       ┌────▼────┐
    │ SQLite  │                       │ SQLite  │
    │ (Books) │                       │ (Cart)  │
    └─────────┘                       └─────────┘
```

## 📁 Cấu trúc thư mục

```
Book Store MicroService/
├── requirements.txt          # Dependencies
├── book_service/             # Service quản lý sách
│   ├── manage.py
│   ├── book_service/         # Config
│   └── books/                # App
│       ├── models.py         # Model: Book
│       ├── views.py          # API + Views
│       ├── urls.py
│       ├── serializers.py
│       └── templates/
└── cart_service/             # Service giỏ hàng
    ├── manage.py
    ├── cart_service/         # Config
    └── cart/                 # App
        ├── models.py         # Models: Customer, Cart, CartItem
        ├── views.py          # API + Views
        ├── urls.py
        ├── serializers.py
        └── templates/
```

## 🚀 Cài đặt & Chạy

### 1. Cài đặt dependencies
```bash
pip install -r requirements.txt
```

### 2. Chạy migrations
```bash
cd book_service
python manage.py migrate

cd ../cart_service
python manage.py migrate
```

### 3. Chạy services
**Terminal 1 - Book Service:**
```bash
cd book_service
python manage.py runserver 8001
```

**Terminal 2 - Cart Service:**
```bash
cd cart_service
python manage.py runserver 8002
```

## 🌐 URLs

| Service | URL | Mô tả |
|---------|-----|-------|
| Book Service | http://localhost:8001/ | Quản lý sách (CRUD) |
| Cart Service | http://localhost:8002/ | Danh sách sách để mua |
| Cart Page | http://localhost:8002/cart/ | Xem giỏ hàng |

## 📡 API Endpoints

### Book Service (Port 8001)

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/api/books/` | Lấy danh sách sách |
| POST | `/api/books/` | Thêm sách mới |
| GET | `/api/books/<id>/` | Chi tiết sách |
| PUT | `/api/books/<id>/` | Cập nhật sách |
| DELETE | `/api/books/<id>/` | Xóa sách |

### Cart Service (Port 8002)

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/api/cart/` | Lấy giỏ hàng |
| POST | `/api/cart/add/<book_id>/` | Thêm sách vào giỏ |
| PUT | `/api/cart/update/<item_id>/` | Cập nhật số lượng |
| DELETE | `/api/cart/remove/<item_id>/` | Xóa khỏi giỏ |
| POST | `/api/cart/clear/` | Xóa toàn bộ giỏ |

## 📊 Database Schema

### Book Service
| Bảng | Trường |
|------|--------|
| Book | id, title, author, price, description, stock, created_at, updated_at |

### Cart Service
| Bảng | Trường |
|------|--------|
| Customer | id, name, email, created_at |
| Cart | id, customer_id, created_at, is_active |
| CartItem | id, cart_id, book_id, quantity, added_at |

## 🔄 Luồng nghiệp vụ

1. **Thêm sách** → Book Service (http://localhost:8001/)
2. **Xem sách để mua** → Cart Service (http://localhost:8002/)
3. **Thêm vào giỏ** → Cart Service gọi API Book Service để verify
4. **Xem giỏ hàng** → http://localhost:8002/cart/
5. **Quản lý giỏ** → Thay đổi số lượng, xóa sách

## ⚙️ Công nghệ

- **Backend**: Django 4.2+
- **API**: Django REST Framework
- **Database**: SQLite
- **CORS**: django-cors-headers
- **HTTP Client**: requests (để Cart gọi Book Service)

## 📝 Ghi chú

- Hệ thống không có authentication (1 user mặc định)
- Cart Service phụ thuộc vào Book Service để lấy thông tin sách
- Cả 2 service phải chạy đồng thời

---
**Version**: v0.0.1  
**Created**: 2026-01-18
