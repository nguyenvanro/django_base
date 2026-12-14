# Django Base

Django 5.2 LTS · Python 3.12 · Django REST Framework · Simple JWT · PostgreSQL

Một mã nguồn cho ba môi trường. Chọn môi trường bằng `DJANGO_SETTINGS_MODULE`, không cần tạo nhánh riêng cho mỗi môi trường.

| Môi trường | Settings | Cơ sở dữ liệu | HTTP server | DEBUG | Swagger |
| --- | --- | --- | --- | --- | --- |
| Dev | `config.settings.dev` | SQLite hoặc PostgreSQL | runserver | Bật | Bật |
| UAT | `config.settings.uat` | PostgreSQL riêng | Gunicorn sau proxy HTTPS | Tắt | Bật |
| Production | `config.settings.production` | PostgreSQL riêng | Gunicorn sau proxy HTTPS | Tắt | Tắt |

## 1. Chạy dev

**Cách 1: Docker Compose + PostgreSQL 16** (cần Docker và Compose v2 trở lên).

```bash
git clone https://github.com/nguyenvanro/django_base.git
cd django_base
docker compose up --build
```

Ứng dụng đợi PostgreSQL sẵn sàng rồi tự chạy `migrate` và `runserver`. Mở [Swagger](http://127.0.0.1:8000/api/docs/) hoặc [kiểm tra kết nối DB](http://127.0.0.1:8000/ready/). Ở terminal khác:

```bash
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py test
docker compose down
```

Dữ liệu lưu trong volume `pgdata`. Không thêm `-v` nếu muốn giữ dữ liệu. Cổng PostgreSQL không được công khai. Cấu hình và mật khẩu minh họa trong `compose.yaml` chỉ dùng cho dev.

**Cách 2: Python + SQLite**, không cần Docker. Từ thư mục chứa `manage.py`:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements/dev.txt
python manage.py migrate
python manage.py runserver
```

Không cần tạo file môi trường để chạy thử. Muốn kết nối PostgreSQL cục bộ, sao chép `.env.example` thành `.env` rồi thay khối SQLite theo hướng dẫn trong file. Chỉ dev đọc `.env` và luôn ưu tiên biến đã có trong tiến trình. Đặt `DJANGO_SETTINGS_MODULE` từ shell trước khi chạy nếu muốn đổi môi trường. Mặc định `manage.py` dùng dev, còn WSGI, ASGI và Dockerfile dùng production.

## 2. UAT và production

Cần PostgreSQL và proxy HTTPS bên ngoài ứng dụng. Dùng database, tài khoản và khóa bí mật **riêng cho từng môi trường**. Tài khoản PostgreSQL cần quyền tạo bảng khi chạy migration. Trong container, `DB_HOST` là tên máy chủ DB có thể truy cập từ container, không phải `localhost`.

Chuẩn bị file trên máy triển khai hoặc cấp các biến tương đương qua kho bí mật:

```bash
cp .env.uat.example .env.uat
cp .env.production.example .env.production
chmod 600 .env.uat .env.production
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Chạy lệnh sinh khóa hai lần. Điền khóa khác nhau cho `DJANGO_SECRET_KEY`, các biến `DB_*`, tên miền thực ở `ALLOWED_HOSTS` (không có scheme hoặc port) và `CSRF_TRUSTED_ORIGINS` (có `https://`). Không commit file thật. `DB_SSLMODE=require` yêu cầu DB hỗ trợ TLS; nếu có CA phù hợp, ưu tiên `verify-full` và cung cấp CA cho libpq.

Build một lần. Dùng lại đúng image đã kiểm thử ở UAT cho production. Ví dụ dưới đây dành cho lần khởi động đầu tiên, chạy từ thư mục gốc:

```bash
docker build -t django-base:release .

# UAT
docker run --rm --env-file .env.uat django-base:release python manage.py check --deploy
docker run --rm --env-file .env.uat django-base:release python manage.py migrate --noinput
docker run -d --name django-uat --env-file .env.uat -p 127.0.0.1:8001:8000 django-base:release

# Production: chỉ chạy sau khi UAT đạt yêu cầu và đã sao lưu DB
docker run --rm --env-file .env.production django-base:release python manage.py check --deploy
docker run --rm --env-file .env.production django-base:release python manage.py migrate --noinput
docker run -d --name django-prod --env-file .env.production -p 127.0.0.1:8002:8000 django-base:release
```

Container chạy dưới user không phải root, tự chạy `collectstatic` trước Gunicorn. WhiteNoise phục vụ static, bao gồm CSS của admin. Chạy `migrate` **một lần cho mỗi lần phát hành**, không chạy trong mỗi worker.

- Proxy trên cùng máy trỏ UAT về `127.0.0.1:8001`, production về `127.0.0.1:8002`. Chuyển hướng HTTP sang HTTPS và giữ nguyên Host. Proxy phải **ghi đè** header `X-Forwarded-Proto` theo giao thức thực. Chỉ đặt `TRUST_PROXY_SSL_HEADER=1` nếu không thể truy cập trực tiếp Gunicorn từ Internet.
- Cả hai môi trường chuyển HTTP sang HTTPS. Kiểm tra qua tên miền thật, ví dụ `curl -fsS https://uat.example.com/ready/`. Không công khai UAT: tài liệu API có thể truy cập ở môi trường này.
- HSTS ban đầu chỉ áp dụng cho host hiện tại: 300 giây ở UAT, 3.600 giây ở production. `check --deploy` có thể cảnh báo `security.W005` và `security.W021`. Chỉ bật `HSTS_INCLUDE_SUBDOMAINS=1` khi mọi tên miền con hỗ trợ HTTPS; chỉ bật `HSTS_PRELOAD=1` sau khi đánh giá chính sách preload và tăng `HSTS_SECONDS` phù hợp. Không bật chỉ để bỏ cảnh báo.
- Trước khi mở dịch vụ, giới hạn tốc độ đăng nhập/đăng ký ở proxy, chọn chính sách truy cập admin, lên lịch sao lưu và xử lý log. Có thể chạy `python manage.py flushexpiredtokens` định kỳ để dọn token hết hạn.

## 3. API và cấu trúc

| Đường dẫn | Chức năng |
| --- | --- |
| `GET /health/` | Tiến trình đang chạy, không truy vấn DB |
| `GET /ready/` | Kiểm tra DB, trả 503 khi kết nối lỗi |
| `/admin/` | Django Admin |
| `/api/auth/` | POST `login/`, `refresh/`, `verify/`, `logout/`; GET `me/` |
| `/api/users/` | Đăng ký công khai, quản lý người dùng theo quyền |
| `/api/docs/`, `/api/redoc/`, `/api/schema/` | Tài liệu OpenAPI trên dev và UAT |

Mã nguồn nghiệp vụ nằm ở `apps/authentication/`, `apps/users/`. Phần dùng chung ở `apps/common/`. Settings chung ở `config/settings/base.py`; chính sách triển khai ở `config/settings/deployed.py`. Các endpoint cần xác thực nhận header `Authorization: Bearer <access_token>`.

## 4. Migration và kiểm thử

Thay đổi model ở dev, chạy `python manage.py makemigrations` rồi `python manage.py migrate`. **Commit file migration cùng thay đổi model**. Với Linux, nếu container dev không có quyền ghi vào thư mục mount, dùng `docker compose exec --user "$(id -u):$(id -g)" web python manage.py makemigrations`. Không tạo migration mới trên UAT hoặc production.

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py spectacular --validate --file schema.yml
```

Khi test với PostgreSQL, dùng database thử nghiệm riêng và tài khoản có quyền tạo test database. Không chạy bộ test trỏ vào dữ liệu production.

Tham khảo: [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [quy trình migration](https://docs.djangoproject.com/en/5.2/topics/migrations/).
