# 📚 BookStore Microservices System Design

## Overview

BookStore là hệ thống thương mại điện tử bán sách được xây dựng theo kiến trúc **Microservices**, sử dụng **Django REST Framework**, giao tiếp nội bộ qua **REST**, triển khai bằng **Docker Compose**, mỗi service có **database độc lập**.

---

## Architecture Diagram

```
                        ┌─────────────────────────────────────────────────────┐
                        │                   CLIENT LAYER                       │
                        │         (Browser / Mobile App / Postman)            │
                        └─────────────────────┬───────────────────────────────┘
                                              │ HTTP Request + Bearer JWT Token
                                              ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              API GATEWAY  :8000                                  │
│                                                                                  │
│  1. Nhận request từ client                                                       │
│  2. Xác thực JWT Token (validate signature, expiry)                              │
│  3. Giải mã payload → lấy { user_id, role }                                     │
│  4. Gắn vào header:  X-User-Id: 42   X-User-Role: customer                      │
│  5. Strip Authorization header gốc (tùy chọn bảo mật)                           │
│  6. Forward (proxy) request đến đúng downstream service                          │
│                                                                                  │
│  ⚠️  Gateway KHÔNG chứa business logic, KHÔNG gọi nhiều service liên tiếp       │
└──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────────┘
       │      │      │      │      │      │      │      │      │      │
       ▼      ▼      ▼      ▼      ▼      ▼      ▼      ▼      ▼      ▼
  [staff] [mgr] [cust] [cat] [book] [cart] [order] [ship] [pay] [comment] [ai]
  :8001  :8002  :8003  :8004  :8005  :8006  :8007   :8008  :8009  :8010   :8011
    │      │      │      │      │      │       │       │      │      │       │
    ▼      ▼      ▼      ▼      ▼      ▼       ▼       ▼      ▼      ▼       ▼
  [DB]   [DB]   [DB]   [DB]   [DB]   [DB]    [DB]    [DB]   [DB]  [DB]    [DB]
```

---

## 🔐 Auth Hand-off — Identity Propagation

Đây là cơ chế quan trọng nhất trong hệ thống. Giải quyết câu hỏi:
> *"Sau khi Gateway xác thực JWT, làm sao downstream service biết request này của ai một cách bảo mật?"*

### Vấn đề nếu KHÔNG có cơ chế này

```
❌ Không an toàn — client tự truyền customer_id:

POST /api/cart/items/
Body: { "customer_id": 99, "book_id": 5 }   ← Hacker có thể sửa thành ID của người khác!
                                                → IDOR vulnerability
```

### Giải pháp — Gateway inject trusted headers

```
✅ An toàn — Gateway kiểm soát identity:

1. Client gửi:
   POST /api/cart/items/
   Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR...

2. API Gateway:
   - Validate JWT signature & expiry
   - Decode payload: { "user_id": 42, "role": "customer", "exp": ... }
   - Xóa header Authorization gốc
   - Thêm trusted headers:
       X-User-Id:   42
       X-User-Role: customer
   - Forward request đến cart-service

3. cart-service nhận:
   - Đọc X-User-Id từ header → biết đây là customer 42
   - KHÔNG cần đọc customer_id từ body hay query param
   - KHÔNG cần validate JWT (đã được Gateway lo)
```

### Flow diagram Auth Hand-off

```
Client ──[JWT Token]──► API Gateway
                            │
                    ┌───────▼────────┐
                    │ Validate JWT   │
                    │ Decode payload │
                    │ user_id = 42   │
                    │ role = customer│
                    └───────┬────────┘
                            │ Forward với trusted headers
                            │ X-User-Id: 42
                            │ X-User-Role: customer
                            ▼
                    ┌───────────────────────┐
                    │      cart-service     │
                    │                       │
                    │ user_id = request     │
                    │  .META['HTTP_X_USER_ID'] │
                    └───────────────────────┘
```

### Implementation trong Django (mỗi downstream service)

```python
# utils/auth.py — dùng chung cho mọi service
class InternalAuthMixin:
    """
    Downstream services tin tưởng headers được inject bởi API Gateway.
    KHÔNG bao giờ dùng trong môi trường public-facing.
    """
    def get_current_user_id(self, request) -> int:
        user_id = request.META.get('HTTP_X_USER_ID')
        if not user_id:
            raise PermissionDenied("Missing identity header")
        return int(user_id)

    def get_current_user_role(self, request) -> str:
        return request.META.get('HTTP_X_USER_ROLE', '')


# views.py trong cart-service — ví dụ
class CartView(InternalAuthMixin, APIView):
    def get(self, request):
        customer_id = self.get_current_user_id(request)  # ← lấy từ header, không từ body
        cart = Cart.objects.get(customer_id=customer_id)
        return Response(CartSerializer(cart).data)
```

### Implementation trong API Gateway

```python
# gateway/views.py
import jwt
import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response

ROUTE_MAP = {
    '/api/cart':     'http://cart-service:8006',
    '/api/orders':   'http://order-service:8007',
    '/api/books':    'http://book-service:8005',
    '/api/customer': 'http://customer-service:8003',
    '/api/catalog':  'http://catalog-service:8004',
    '/api/payment':  'http://pay-service:8009',
    '/api/shipping': 'http://ship-service:8008',
    '/api/reviews':  'http://comment-rate-service:8010',
    '/api/recommend':'http://recommender-ai-service:8011',
    '/api/staff':    'http://staff-service:8001',
    '/api/manager':  'http://manager-service:8002',
}

PUBLIC_PATHS = [
    '/api/customer/register/',
    '/api/customer/login/',
    '/api/staff/login/',
]

class ProxyView(APIView):
    authentication_classes = []
    permission_classes = []

    def dispatch(self, request, path='', **kwargs):
        full_path = f'/api/{path}'

        # --- Bước 1: Xác định service đích ---
        target_base = self._resolve_service(full_path)
        if not target_base:
            return Response({'error': 'Route not found'}, status=404)

        # --- Bước 2: Xây dựng headers mới (trusted) ---
        forwarded_headers = {
            'Content-Type': request.content_type or 'application/json',
        }

        # --- Bước 3: Xác thực JWT (bỏ qua public paths) ---
        if full_path not in PUBLIC_PATHS:
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            if not auth_header.startswith('Bearer '):
                return Response({'error': 'Authentication required'}, status=401)

            token = auth_header.split(' ')[1]
            try:
                payload = jwt.decode(
                    token,
                    settings.JWT_SECRET_KEY,
                    algorithms=['HS256']
                )
                # Inject trusted identity headers — KHÔNG forward JWT gốc
                forwarded_headers['X-User-Id']   = str(payload['user_id'])
                forwarded_headers['X-User-Role'] = payload['role']

            except jwt.ExpiredSignatureError:
                return Response({'error': 'Token expired'}, status=401)
            except jwt.InvalidTokenError:
                return Response({'error': 'Invalid token'}, status=401)

        # --- Bước 4: Proxy request (không chứa business logic) ---
        target_url = f"{target_base}{full_path}"
        resp = requests.request(
            method=request.method,
            url=target_url,
            headers=forwarded_headers,
            data=request.body,
            params=request.GET,
            timeout=10,
        )
        return Response(resp.json(), status=resp.status_code)

    def _resolve_service(self, path: str) -> str | None:
        for prefix, base_url in ROUTE_MAP.items():
            if path.startswith(prefix):
                return base_url
        return None
```

### Bảo mật network — chặn bypass Gateway

```
⚠️ Vấn đề: Nếu hacker biết port của cart-service (8006),
   họ có thể gọi thẳng mà không qua Gateway → bỏ qua auth!

✅ Giải pháp với Docker Compose:
   - Chỉ api-gateway expose port ra ngoài host
   - Các service khác chỉ giao tiếp trong Docker internal network
```

```yaml
services:
  api-gateway:
    ports:
      - "8000:8000"   # ← Chỉ gateway expose ra ngoài

  cart-service:
    # KHÔNG có "ports:" → chỉ accessible trong Docker network
    networks:
      - internal

networks:
  internal:
    driver: bridge
```

---

## API Gateway — Vai trò và Nguyên tắc

### Gateway CHỈ làm 3 việc:

```
1. AUTHENTICATE  → Validate JWT, decode user identity
2. ENRICH        → Inject X-User-Id, X-User-Role headers
3. PROXY         → Forward request đến đúng 1 service
```

### Gateway KHÔNG làm:

```
❌ Không gọi nhiều service liên tiếp (orchestration)
❌ Không chứa business logic (không biết "cart" là gì)
❌ Không tổng hợp kết quả từ nhiều service (aggregation)
```

### Tại sao không để Gateway orchestrate?

```
❌ Sai — Gateway gọi nhiều service khi checkout:

Client → Gateway → cart-service   (lấy giỏ hàng)
                 → order-service  (tạo đơn hàng)
                 → pay-service    (tạo thanh toán)
                 → ship-service   (tạo vận chuyển)
                 → tổng hợp kết quả → Client

Vấn đề:
  - Gateway phải biết business logic của checkout
  - Thêm tính năng mới → phải sửa Gateway
  - Gateway trở thành monolith ẩn
  - Single point of failure cho mọi flow phức tạp
```

```
✅ Đúng — Gateway chỉ proxy, order-service tự orchestrate:

Client → Gateway → [proxy] → order-service
                                   │
                    ┌──────────────┼──────────────┐
                    ▼              ▼               ▼
              cart-service    pay-service    ship-service

  - Gateway không biết gì về checkout logic
  - order-service chịu trách nhiệm toàn bộ flow
  - Thêm tính năng → chỉ sửa order-service
```

---

## Services

### 1. `api-gateway` — Port 8000
**Vai trò:** Điểm vào duy nhất. Validate JWT → Inject identity headers → Proxy request.

**Routing Table:**
```
/api/customer/*    → customer-service:8003
/api/books/*       → book-service:8005
/api/cart/*        → cart-service:8006
/api/orders/*      → order-service:8007
/api/staff/*       → staff-service:8001
/api/manager/*     → manager-service:8002
/api/catalog/*     → catalog-service:8004
/api/payment/*     → pay-service:8009
/api/shipping/*    → ship-service:8008
/api/reviews/*     → comment-rate-service:8010
/api/recommend/*   → recommender-ai-service:8011
```

**Public endpoints (không cần JWT):**
```
POST /api/customer/register/
POST /api/customer/login/
POST /api/staff/login/
GET  /api/books/
GET  /api/catalog/
```

**Database:** PostgreSQL `db_gateway` (lưu revoked tokens / blacklist)

---

### 2. `staff-service` — Port 8001
**Vai trò:** Quản lý nhân viên. Phát JWT với `role: staff`.

**Models:** `Staff` (id, name, email, hashed_password, role, is_active)

**Endpoints:**
```
POST   /staff/login/            → trả JWT { user_id, role: "staff" }
GET    /staff/profile/          → đọc X-User-Id từ header
PUT    /staff/profile/update/
```

**Database:** PostgreSQL `db_staff`

---

### 3. `manager-service` — Port 8002
**Vai trò:** Dashboard, báo cáo doanh thu. Chỉ cho role `manager`.

**Models:** `Manager`, `Report`

**Endpoints:**
```
GET    /manager/dashboard/
GET    /manager/reports/revenue/
GET    /manager/users/
DELETE /manager/users/{id}/
```

**Database:** PostgreSQL `db_manager`

---

### 4. `customer-service` — Port 8003
**Vai trò:** Đăng ký, đăng nhập. Khi đăng ký → gọi cart-service tạo cart.

**Models:** `Customer` (id, name, email, hashed_password, address, phone)

**Endpoints:**
```
POST   /customers/register/
POST   /customers/login/        → trả JWT { user_id, role: "customer" }
GET    /customers/profile/      → đọc X-User-Id từ header
PUT    /customers/update/
```

**Inter-service call:**
```
POST http://cart-service:8006/carts/create/
Headers: X-Internal-Service: customer-service
         X-Internal-Secret: <secret>
Body:    { "customer_id": <id> }
```

**Database:** PostgreSQL `db_customer`

---

### 5. `catalog-service` — Port 8004
**Vai trò:** Quản lý danh mục, thể loại sách.

**Models:** `Category` (id, name, description), `Genre`

**Endpoints:**
```
GET    /catalog/categories/
POST   /catalog/categories/     → [role: staff, manager]
PUT    /catalog/categories/{id}/
DELETE /catalog/categories/{id}/
```

**Database:** PostgreSQL `db_catalog`

---

### 6. `book-service` — Port 8005
**Vai trò:** CRUD sách. Staff/Manager ghi, Customer đọc.

**Models:** `Book` (id, title, author, price, stock, category_id, cover_image, description)

**Endpoints:**
```
GET    /books/                  → public
GET    /books/{id}/             → public
POST   /books/                  → [role: staff]
PUT    /books/{id}/             → [role: staff]
DELETE /books/{id}/             → [role: manager]
GET    /books/search/?q=
```

**Role check trong view:**
```python
class BookCreateView(InternalAuthMixin, APIView):
    def post(self, request):
        role = request.META.get('HTTP_X_USER_ROLE')
        if role not in ['staff', 'manager']:
            raise PermissionDenied()
```

**Database:** PostgreSQL `db_book`

---

### 7. `cart-service` — Port 8006
**Vai trò:** Quản lý giỏ hàng. `customer_id` luôn lấy từ `X-User-Id` header, không từ body.

**Models:**
- `Cart` (id, customer_id, created_at)
- `CartItem` (id, cart_id, book_id, quantity, unit_price)

**Endpoints:**
```
POST   /carts/create/               → [internal] từ customer-service
GET    /carts/                      → đọc X-User-Id → trả cart
POST   /carts/items/                → thêm sách
PUT    /carts/items/{item_id}/      → cập nhật số lượng
DELETE /carts/items/{item_id}/      → xóa item
DELETE /carts/clear/                → [internal] xóa sau khi đặt hàng
```

**Database:** PostgreSQL `db_cart`

---

### 8. `order-service` — Port 8007
**Vai trò:** Tạo đơn hàng và **orchestrate** toàn bộ checkout flow.

**Models:**
- `Order` (id, customer_id, status, total_price, payment_method, ship_method, created_at)
- `OrderItem` (id, order_id, book_id, quantity, price)

**Checkout Flow:**
```
POST /orders/checkout/
  X-User-Id: 42
  Body: { payment_method: "MOMO", ship_method: "EXPRESS", address: "..." }

  order-service:
    1. customer_id = header['X-User-Id']
    2. GET cart-service/carts/
    3. Tạo Order + OrderItems
    4. POST pay-service/payments/create/
    5. POST ship-service/shipments/create/
    6. DELETE cart-service/carts/clear/
    7. Trả về { order_id, payment_url, tracking_code }
```

**Endpoints:**
```
POST   /orders/checkout/
GET    /orders/                     → lịch sử đơn (từ X-User-Id)
GET    /orders/{id}/
PUT    /orders/{id}/cancel/
GET    /orders/verify/?customer_id=&book_id=   → [internal] cho comment-service
```

**Database:** PostgreSQL `db_order`

---

### 9. `pay-service` — Port 8009

**Models:** `Payment` (id, order_id, method, status, amount, transaction_id, created_at)

**Payment Methods:** `COD` | `BANK_TRANSFER` | `MOMO` | `VNPAY`

**Endpoints:**
```
POST   /payments/create/            → [internal từ order-service]
GET    /payments/{order_id}/
PUT    /payments/{id}/confirm/      → [role: staff]
PUT    /payments/{id}/refund/
```

**Database:** PostgreSQL `db_payment`

---

### 10. `ship-service` — Port 8008

**Models:** `Shipment` (id, order_id, method, status, tracking_code, address, estimated_date)

**Ship Methods:** `STANDARD` | `EXPRESS` | `SAME_DAY`

**Endpoints:**
```
POST   /shipments/create/           → [internal từ order-service]
GET    /shipments/{order_id}/
PUT    /shipments/{id}/update-status/ → [role: staff]
```

**Database:** PostgreSQL `db_ship`

---

### 11. `comment-rate-service` — Port 8010

**Models:** `Review` (id, customer_id, book_id, rating [1-5], comment, created_at)

**Endpoints:**
```
POST   /reviews/
GET    /reviews/book/{book_id}/
GET    /reviews/                    → reviews của customer (từ X-User-Id)
PUT    /reviews/{id}/
DELETE /reviews/{id}/
```

**Verify purchase:**
```python
def post(self, request):
    customer_id = request.META.get('HTTP_X_USER_ID')
    resp = requests.get(
        f"{ORDER_SERVICE_URL}/orders/verify/",
        params={'customer_id': customer_id, 'book_id': request.data['book_id']},
        headers={'X-Internal-Service': 'comment-service',
                 'X-Internal-Secret': settings.INTERNAL_SECRET},
    )
    if not resp.json().get('has_purchased'):
        raise PermissionDenied("Bạn chưa mua sách này")
```

**Database:** PostgreSQL `db_comment`

---

### 12. `recommender-ai-service` — Port 8011

**Models:** `UserInteraction` (customer_id, book_id, action_type, weight, timestamp)

**Endpoints:**
```
GET    /recommend/                  → gợi ý cho customer (từ X-User-Id)
GET    /recommend/trending/         → public
GET    /recommend/similar/{book_id}/ → public
POST   /recommend/interactions/     → [internal] log interaction
```

**Database:** PostgreSQL `db_recommender`

---

## Inter-Service Communication Map

```
customer-service ──────────────────────────► cart-service
                        register → POST /carts/create/

order-service ─────────────────────────────► cart-service
                        checkout → GET + DELETE /carts/

order-service ─────────────────────────────► pay-service
                        checkout → POST /payments/create/

order-service ─────────────────────────────► ship-service
                        checkout → POST /shipments/create/

comment-rate-service ──────────────────────► order-service
                        review → GET /orders/verify/

recommender-ai-service ────────────────────► book-service
                        recommend → GET /books/{id}/

api-gateway ───────────────────────────────► ALL services
                        proxy + inject X-User-Id, X-User-Role
```

### Internal Service Authentication

```python
# Dùng shared internal secret để bảo vệ các inter-service calls
INTERNAL_HEADERS = {
    'X-Internal-Service': 'order-service',
    'X-Internal-Secret': settings.INTERNAL_SECRET  # từ .env
}

# Middleware trong mỗi service để validate
class InternalServiceMiddleware:
    def validate(self, request):
        if request.META.get('HTTP_X_INTERNAL_SERVICE'):
            secret = request.META.get('HTTP_X_INTERNAL_SECRET')
            if secret != settings.INTERNAL_SECRET:
                raise PermissionDenied("Invalid internal service call")
```

---

## Docker Compose Structure

```yaml
version: "3.9"

networks:
  internal:
    driver: bridge

services:
  # ── API Gateway (duy nhất expose ra ngoài) ─────────────
  api-gateway:
    build: ./api-gateway
    ports:
      - "8000:8000"
    networks: [internal]
    environment:
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - INTERNAL_SECRET=${INTERNAL_SECRET}

  # ── Application Services (KHÔNG expose port ra ngoài) ──
  staff-service:
    build: ./staff-service
    networks: [internal]     # không có "ports:"
    environment:
      - DATABASE_URL=postgres://user:pass@db_staff:5432/db_staff
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - INTERNAL_SECRET=${INTERNAL_SECRET}

  customer-service:
    build: ./customer-service
    networks: [internal]
    environment:
      - DATABASE_URL=postgres://user:pass@db_customer:5432/db_customer
      - CART_SERVICE_URL=http://cart-service:8006
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - INTERNAL_SECRET=${INTERNAL_SECRET}

  order-service:
    build: ./order-service
    networks: [internal]
    environment:
      - DATABASE_URL=postgres://user:pass@db_order:5432/db_order
      - CART_SERVICE_URL=http://cart-service:8006
      - PAY_SERVICE_URL=http://pay-service:8009
      - SHIP_SERVICE_URL=http://ship-service:8008
      - INTERNAL_SECRET=${INTERNAL_SECRET}

  # ... (các service khác tương tự)

  # ── Databases (1 DB per service) ───────────────────────
  db_gateway:
    image: postgres:15
    networks: [internal]
    environment:
      POSTGRES_DB: db_gateway
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata_gateway:/var/lib/postgresql/data

  db_staff:
    image: postgres:15
    networks: [internal]
    environment:
      POSTGRES_DB: db_staff
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata_staff:/var/lib/postgresql/data

  # ... (repeat cho mỗi service)

volumes:
  pgdata_gateway:
  pgdata_staff:
  pgdata_manager:
  pgdata_customer:
  pgdata_catalog:
  pgdata_book:
  pgdata_cart:
  pgdata_order:
  pgdata_payment:
  pgdata_ship:
  pgdata_comment:
  pgdata_recommender:
```

---

## Key Flows

### 🔐 Customer Registration + Auto Cart

```
Client → POST /api/customer/register/
         │
         ▼ (public path → Gateway proxy thẳng, không cần JWT)
         customer-service
           │ Tạo Customer record
           │ Tạo JWT { user_id: 42, role: "customer" }
           │
           └─► POST http://cart-service:8006/carts/create/
               Headers: X-Internal-Service: customer-service
                        X-Internal-Secret: <secret>
               Body:    { "customer_id": 42 }
               
         ◄── { customer, token: "eyJ..." }
```

### 🛒 Add to Cart

```
Client → POST /api/cart/items/
         Authorization: Bearer eyJ...
         Body: { "book_id": 10, "quantity": 2 }
         │
         ▼
         API Gateway:
           Decode JWT → user_id=42, role=customer
           Inject: X-User-Id: 42, X-User-Role: customer
           Proxy → cart-service:8006
         │
         ▼
         cart-service:
           customer_id = request.META['HTTP_X_USER_ID']  ← KHÔNG dùng body
           Tìm Cart của customer 42 → Tạo CartItem
         ◄── { item_id, book_id, quantity, subtotal }
```

### 📦 Checkout

```
Client → POST /api/orders/checkout/
         Authorization: Bearer eyJ...
         Body: { payment_method: "MOMO", ship_method: "EXPRESS", address: "..." }
         │
         ▼
         API Gateway: Decode JWT → inject X-User-Id: 42 → proxy
         │
         ▼
         order-service (tự orchestrate, KHÔNG qua Gateway):
           1. customer_id = 42 (từ X-User-Id header)
           2. GET cart-service/carts/
           3. Tạo Order #789 + OrderItems
           4. POST pay-service/payments/create/ { order_id: 789, method: MOMO }
           5. POST ship-service/shipments/create/ { order_id: 789, method: EXPRESS }
           6. DELETE cart-service/carts/clear/
         ◄── { order_id: 789, payment_url: "https://momo...", tracking_code: "GHN123" }
```

### ⭐ Rate a Book

```
Client → POST /api/reviews/
         Authorization: Bearer eyJ...
         Body: { book_id: 10, rating: 5, comment: "Hay lắm!" }
         │
         ▼
         API Gateway: inject X-User-Id: 42 → proxy
         │
         ▼
         comment-rate-service:
           1. customer_id = 42 (từ X-User-Id header)
           2. GET order-service/orders/verify/?customer_id=42&book_id=10
           3. has_purchased = true → Tạo Review
         ◄── { review_id, rating: 5 }
```

---

## Tech Stack Summary

| Layer | Technology |
|---|---|
| Framework | Django REST Framework |
| Language | Python 3.11 |
| Database | PostgreSQL 15 (1 DB / service) |
| Auth (user-facing) | JWT — PyJWT / djangorestframework-simplejwt |
| Auth (inter-service) | Shared Internal Secret (X-Internal-Secret header) |
| Identity Propagation | X-User-Id, X-User-Role headers (injected by Gateway) |
| Inter-service comms | HTTP REST — `requests` library |
| Containerization | Docker + Docker Compose |
| Network isolation | Docker internal bridge network |
| AI/ML | scikit-learn / Surprise (recommender) |
| API Docs | drf-spectacular (OpenAPI 3.0) |

---

## Status Flows

```
Order:    PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED
                                                    └─► CANCELLED

Payment:  PENDING → PROCESSING → PAID → REFUNDED
                             └─► FAILED

Shipment: CREATED → PICKED_UP → IN_TRANSIT → OUT_FOR_DELIVERY → DELIVERED
```
