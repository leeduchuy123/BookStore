# 📚 BookStore Microservices Architecture

Báo cáo tóm tắt toàn bộ dự án **BookStore Microservices**, được viết bằng **Django REST Framework**, triển khai bằng **Docker Compose**, bao gồm **12 services độc lập** giao tiếp với nhau qua REST API, sử dụng cơ chế bảo mật **JWT** kết hợp **Identity Propagation** qua API Gateway.

---

## 1. Tổng quan Kiến trúc (Architecture Overview)

Hệ thống được thiết kế theo chuẩn microservices:
- **12 Services** chạy độc lập trên các port từ 8000 đến 8011.
- **Mỗi service có Database riêng** (PostgreSQL) và độc lập (không share db).
- Giao tiếp giữa client và hệ thống thông qua một Entrypoint duy nhất là **API Gateway**.
- Giao tiếp nội bộ (Inter-service communication) qua HTTP REST requests (sử dụng thư viện `requests`).
- Deploy dễ dàng bằng cách mỗi service có một thư mục riêng biệt kèm `Dockerfile`, `docker-compose.yml`, và `requirements.txt`.

### Cấu trúc Thư mục Hệ thống
```
Book Store MicroService/
├── .env.example              # Khai báo các biến môi trường dùng chung (SECRET, DB credentials)
├── requirements.txt          # Các thư viện Python cần thiết dùng chung
├── api_gateway/              # Port 8000: Validate JWT, Routing request
├── staff_service/            # Port 8001: Quản lý đăng nhập/profile cho Staff và Manager
├── manager_service/          # Port 8002: Báo cáo, Dashboard cho Manager
├── customer_service/         # Port 8003: Quản lý User (Khách hàng), Đăng ký/Đăng nhập
├── catalog_service/          # Port 8004: Quản lý Thể loại, Danh mục sách
├── book_service/             # Port 8005: Quản lý thông tin Sách (CRUD)
├── cart_service/             # Port 8006: Quản lý Giỏ hàng của Customer
├── order_service/            # Port 8007: Quản lý Đơn hàng (Checkout orchestration flow)
├── ship_service/             # Port 8008: Quản lý Vận chuyển & Tracking
├── pay_service/              # Port 8009: Quản lý Thanh toán (MOMO, VNPAY, COD...)
├── comment_rate_service/     # Port 8010: Quản lý Đánh giá sách (Chỉ khi đã mua)
└── recommender_ai_service/   # Port 8011: Gợi ý sách (Trending, Similar) theo tương tác
```

---

## 2. Cơ chế Bảo mật và Xác thực (Security & Authentication)

Điểm nhấn quan trọng nhất của hệ thống là cơ chế truyền danh tính (**Identity Propagation**) bảo mật:

### A. Đối với Client (Requests từ ngoài internet)
Bảo vệ hệ thống qua **API Gateway** (`api_gateway`):
1. Client gửi request (ví dụ: `POST /api/cart/items/`) kèm Header: `Authorization: Bearer <jwt_token>`.
2. **API Gateway** nhận request, bóc tách JWT Token từ Header.
3. Gateway **validate** Token (bằng `JWT_SECRET_KEY`).
4. Nếu hợp lệ, Gateway **xóa** Header Authorization cũ đi và **bơm (inject)** 2 Headers mới vào request:
   - `X-User-Id`: ID thực của User (trích từ JWT payload).
   - `X-User-Role`: Vai trò của User (`customer`, `staff`, `manager`).
5. Gateway proxy (forward) request đó tới Service đích (ví dụ `cart_service`).

*Đặc điểm:* Các service ở "hậu phương" không bao giờ tự xử lý JWT. Các service đó chỉ cần đọc `X-User-Id` do Gateway truyền xuống (thông qua `request.META.get('HTTP_X_USER_ID')`).

### B. Đối với Inter-service Calls (Requests nội bộ giữa các service)
Các service gọi nhau bằng một Shared Secret cấu hình từ Environment (`INTERNAL_SECRET`).
Khi một service gọi service khác, nó đính kèm 2 Headers:
- `X-Internal-Service`: Tên service gọi (vd: `order-service`).
- `X-Internal-Secret`: Chuỗi bảo mật.

Tất cả các service được bảo vệ bởi mixin `utils/auth.py` giúp phân quyền an toàn, chặn hoàn toàn truy cập trái phép.

---

## 3. Các Flow Business Quan trọng

### A. Flow Đăng ký Customer
1. Client gọi `POST /api/customer/customers/register/` (Endpoint này được API Gateway đánh dấu là Public, không cần JWT).
2. `customer_service` lưu thông tin User vào DB của nó.
3. `customer_service` tạo request nội bộ gọi sang `cart_service` (`POST /carts/create/`) với `INTERNAL_SECRET`.
4. `cart_service` tự động tạo dẵn một giỏ hàng (Cart) rỗng gán theo `customer_id`.

### B. Flow Thêm Sách vào Giỏ hàng
1. Client gọi `POST /api/cart/carts/items/` (Kèm JWT bằng `Bearer`).
2. Gateway biến JWT thành `X-User-Id` rồi chuyển cho `cart_service`.
3. `cart_service` nhận request, bóc `book_id` ở body. Gửi 1 request nội bộ gọi GET sang `book_service` để lấy thông tin sách và giá tiền.
4. Trả về cho client.

### C. Flow Checkout (Orchestration Pattern)
Quá trình Checkout đặt hàng đòi hỏi việc tạo dữ liệu liên hoàn. Ở đây `order_service` đóng vai trò là Orchestrator:
1. Client gọi `POST /api/orders/orders/checkout/` (Kèm JWT).
2. Gateway truyền `X-User-Id` xuống `order_service`.
3. `order_service` thực hiện kịch bản:
   - Lấy giỏ hàng: Gọi GET sang `cart_service`.
   - Tạo Đơn Hàng (Order) + Items ở DB của nó.
   - Gọi POST sang `pay_service` để tạo Giao dịch Thanh toán.
   - Gọi POST sang `ship_service` để tạo Đơn vận chuyển và sinh mã Vận đơn (Tracking Code).
   - Đặt lại giỏ hàng: Gọi DELETE sang `cart_service` để làm rỗng giỏ của khách.
   - Phản hồi lại Client tổng hợp thông tin (Order ID, Payment info, Tracking code).

### D. Flow Đánh giá Sách (Verified Purchase)
Không cho phép đánh giá bừa bãi.
1. Client gọi `POST /api/reviews/reviews/`.
2. Gateway truyền `X-User-Id`.
3. `comment_rate_service` lấy thông tin và gọi một GET request nội bộ sang `order_service` (đường dẫn `/orders/verify/?customer_id=...&book_id=...`).
4. `order_service` kiểm tra DB xem Order đã hoàn thành giao hàng chưa. Trả lại True/False.
5. Nếu True, cho phép đánh giá. Nếu False, từ chối request báo lỗi (403).

---

## 4. Đặc điểm Kỹ thuật Backend (Tech Stack)

- **Ngôn ngữ:** Python 3.11.
- **Framework:** Django 4.2 + Django REST Framework.
- **Máy chủ Web:** Gunicorn.
- **Database:** PostgreSQL 15 (Mỗi service tự maintain 1 database instance và schema riêng biệt).
- **Authentication:** PyJWT.
- **DevOps:** Docker & Docker Compose.
  - Các service chạy trong private internal network của Docker. Chỉ duy nhất `api_gateway` là được mở port 8000 ra ngoài (Host machine). Điều này loại bỏ lỗ hổng gọi trực tiếp vào microservice bên trong.

---

## 5. Tổ chức Code (Cho Agent/AI khác làm context)

Bất kỳ AI nào khi maintain source code này cần chú ý:
1. **Tuyệt đối không sử dụng ID từ Request Body để đại diện cho người dùng**. Bất cứ Endpoints bảo mật nào cũng phải đọc thông qua `InternalAuthMixin.get_current_user_id(request)`.
2. Mỗi service nằm trong 1 root folder tương đương một project độc lập (VD: File path là `d:/Book Store MicroService/book_service`).
3. Mọi service đều đã import `utils.auth`. Mixin này đảm bảo parse các injected headers một cách an toàn nhất.
4. Không tạo `docker-compose.yml` nhồi nhét chung tại Root. Dockerize theo phong cách hoàn toàn chia tách (Decentralized configuration). Mỗi thư mục `<tên_service>` sẽ đóng gói 1 tệp Dockerfile, 1 docker-compose.yml khởi tạo đúng image PostgreSQL và DB ứng với service đó.
5. Các HTTP requests nằm bên trong Views code (chẳng hạn ở `order_service/orders/views.py` dùng `requests.post`) bắt buộc phải chèn 2 keys là `X-Internal-Service` và `X-Internal-Secret` bằng hàm hỗ trợ từ utils.

*(Bản báo cáo này bao quát toàn vẹn design và workflow mà hệ thống BookStore Microservices hiện thời đang vận hành).*
