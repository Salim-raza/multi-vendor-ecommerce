# Sleeknit API

A multi-vendor e-commerce REST API built with Django and Django REST Framework. Sleeknit supports email/OTP-verified JWT authentication, role-based access control for customers and vendors, single-store vendor management, product catalog with sizes and ratings, shopping cart, wishlist, transactional multi-vendor order processing, and verified-delivery product reviews.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technologies Used](#technologies-used)
- [Project Architecture & File Structure](#project-architecture--file-structure)
- [Django Apps & Responsibilities](#django-apps--responsibilities)
- [Database Overview & Relationships](#database-overview--relationships)
- [Authentication & Authorization](#authentication--authorization)
- [API Modules Overview](#api-modules-overview)
- [Installation & Setup Instructions](#installation--setup-instructions)
- [Environment Variables Configuration](#environment-variables-configuration)
- [Database Configuration](#database-configuration)
- [How to Run the Project](#how-to-run-the-project)
- [API Documentation & Postman Collection](#api-documentation--postman-collection)
- [Future Improvements](#future-improvements)

---

## Project Overview

Sleeknit provides a structured backend under `/api/v1/` designed around two primary user roles—**Customer** (`CUSTOMER`) and **Vendor** (`VENDOR`)—alongside Django staff/admin users. Vendors manage their own store and products, while customers browse products, maintain a wishlist and shopping cart, place orders checked out atomically from the cart, track or cancel orders, and leave reviews on delivered items.

---

## Key Features

- **Email & OTP Authentication:** Custom email-based user model with 6-digit OTP email verification (5-minute expiration, 60-second resend cooldown) and OTP-based password reset via SMTP.
- **JWT Token Lifecycle:** Stateless authentication powered by `djangorestframework-simplejwt` with 5-hour access tokens and 60-day refresh tokens.
- **Role-Based Access Control:** Separate permissions for `CUSTOMER`, `VENDOR`, and staff/admin users, with mandatory unique referral codes for vendor registration.
- **Automated User Profiles:** Signals automatically provision a `Profile` on user creation and login, supporting avatar uploads (max 5 MB) and automatic storage cleanup on update or deletion.
- **Vendor Store Management:** One-to-one store ownership per vendor with logo uploads (max 5 MB) and deletion protection if products still exist.
- **Product Catalog & Search:** Unique auto-slugged products with optional category links, sizes (`ProductSize`), discount fields, search across name/description/category, and aggregated review ratings (`average_rating`, `total_reviews`, `rating_distribution`).
- **Wishlist & Shopping Cart:** Duplicate-safe customer wishlist with product check endpoint, and persistent customer cart with automatic item subtotals and cart total calculation.
- **Transactional Order Management:** Atomic checkout from cart with stock and size validation, automatic stock deduction, vendor-scoped order items, step-by-step item status transitions, order cancellation with stock restoration, and automatic parent order status synchronization.
- **Verified Product Reviews:** Customers can review only `DELIVERED` order items they purchased (one review per order item), with paginated public product reviews.
- **OpenAPI 3.0 Documentation:** Interactive Swagger UI, Redoc, and OpenAPI schema generation via `drf-spectacular`.

---

## Technologies Used

| Category | Technology / Package | Version |
| :--- | :--- | :--- |
| Language & Framework | Django | `6.1.4` |
| API Framework | Django REST Framework | `3.18.3` |
| Authentication | `djangorestframework_simplejwt` (`PyJWT`) | `5.5.1` (`2.15.1`) |
| API Documentation | `drf-spectacular` | `0.30.0` |
| Database Driver | `psycopg` / `psycopg-binary` (PostgreSQL) | `3.3.9` |
| Phone Validation | `django-phonenumber-field` / `phonenumbers` | `9.0.0` / `9.0.45` |
| Image Handling | `pillow` | `13.0.0` |
| Config Management | `python-decouple` | `3.8` |
| Dev Tools | `django-debug-toolbar` | `8.0.0` |

---

## Project Architecture & File Structure

```text
project-01/
├── Sleeknit/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py              # Project settings, JWT, DRF, PostgreSQL, SMTP, Spectacular config
│   ├── urls.py                  # Root URL routing (/api/v1/, Swagger, Redoc, Schema, Admin)
│   └── wsgi.py
├── app/
│   ├── __init__.py
│   ├── accounts/                # Auth, OTP, Profile, CustomUser, Signals, Role Permissions
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── permission.py
│   │   ├── serializers.py
│   │   ├── signals.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   ├── usermanager.py
│   │   └── views.py
│   ├── cart/                    # Shopping Cart & CartItem management
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── categories/              # Category model & admin (no API routes currently exposed)
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── orders/                  # Checkout, Order, OrderItem, Status Transitions & Cancellation
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── permissions.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── product/                 # Product & ProductSize CRUD, Search, Rating Stats
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── reviews/                 # Verified-purchase Product Reviews & Public Listing
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── stores/                  # Vendor Store CRUD & Store-specific Product Listings
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── views.py
│   └── wishlist/                # Customer Wishlist management
│       ├── admin.py
│       ├── apps.py
│       ├── models.py
│       ├── serializers.py
│       ├── urls.py
│       └── views.py
├── md/
│   └── README.md                # Project documentation
├── .env.example                 # Sample environment configuration
├── .gitignore
├── manage.py
└── requirements.txt
```

---

## Django Apps & Responsibilities

| App | Responsibility |
| :--- | :--- |
| `app.accounts` | Custom email-based user model (`CustomUser`), OTP verification & password reset (`OTP`), user profile (`Profile`), JWT token refresh, and `IsCustomer` / `IsVendor` permission classes. |
| `app.stores` | Vendor storefront management (`Store`), enforcing one store per vendor, logo validation/cleanup, and listing products by store. |
| `app.categories` | Defines the `Category` model and Django admin registration referenced by `Product`. Currently has empty `views.py` and `urls.py` with no mounted API routes. |
| `app.product` | Product management (`Product`, `ProductSize`), automatic unique slug generation, vendor-scoped updates/deletions, search filtering, and annotated review rating statistics. |
| `app.wishlist` | Customer-scoped product wishlist (`Wishlist`) with unique product constraint and quick membership check. |
| `app.cart` | Persistent customer cart (`Cart`, `CartItem`) with atomic add/increment operations and calculated `subtotal` and `total_amount` properties. |
| `app.orders` | Transactional checkout from cart (`Order`, `OrderItem`), stock deduction/restoration, vendor item filtering, status workflow enforcement, and customer order cancellation. |
| `app.reviews` | Product reviews (`Review`) restricted to `DELIVERED` order items, plus paginated public review listings per product. |

---

## Database Overview & Relationships

The project uses UUID primary keys for `CustomUser`, `Store`, `Wishlist`, `Cart`, `CartItem`, `Order`, `OrderItem`, and `Review`, and default integer primary keys for `OTP`, `Profile`, `Category`, `Product`, and `ProductSize`.

### Core Relationships

- **`CustomUser` ↔ `Profile`**: `OneToOneField` (`Profile.user`). Automatically created via Django signals.
- **`CustomUser` → `OTP`**: `ForeignKey` (`OTP.user`) storing `EMAIL_VERIFICATION` and `PASSWORD_RESET` codes.
- **`CustomUser` ↔ `Store`**: `OneToOneField` (`Store.vendor`), ensuring each vendor owns at most one store.
- **`Store` → `Product`**: `ForeignKey` (`Product.store`, `on_delete=PROTECT`) preventing store deletion while products exist.
- **`CustomUser` → `Product`**: `ForeignKey` (`Product.user`) tracking the product owner.
- **`Category` → `Product`**: Optional `ForeignKey` (`Product.category`, `on_delete=SET_NULL`).
- **`Product` → `ProductSize`**: `ForeignKey` (`ProductSize.product`) with unique constraint on `(product, size)`.
- **`CustomUser` & `Product` → `Wishlist`**: `ForeignKey` links with unique constraint on `(user, product)`.
- **`CustomUser` ↔ `Cart` → `CartItem` → `Product`**: One `Cart` per customer containing `CartItem` entries with unique constraint on `(cart, product)`.
- **`CustomUser` → `Order` → `OrderItem`**: Each `Order` belongs to a customer (`Order.user`) and contains multiple `OrderItem` records. Each `OrderItem` references `Product` (`on_delete=SET_NULL`) and the item's `vendor` (`CustomUser`), while snapshotting `product_name`, `product_image`, `price`, `size`, `quantity`, and `subtotal`.
- **`OrderItem` → `Review`**: Each `Review` links to `user` (`CustomUser`), `product` (`Product`), and `order_item` (`OrderItem`) with a unique constraint on `order_item`.

### Order Status Workflow

`Order` and `OrderItem` share six statuses: `PENDING`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, and `CANCELLED`.

- **Allowed `OrderItem` Transitions:**
  - `PENDING` → `CONFIRMED` or `CANCELLED`
  - `CONFIRMED` → `PROCESSING` or `CANCELLED`
  - `PROCESSING` → `SHIPPED` or `CANCELLED`
  - `SHIPPED` → `DELIVERED`
- When an `OrderItem` is cancelled, its quantity is restored to `Product.quantity`, and `Order.sync_status()` updates the parent order status to `CANCELLED` (if all items are cancelled) or the earliest active item status.

---

## Authentication & Authorization

- **Authentication Class:** `rest_framework_simplejwt.authentication.JWTAuthentication` is configured globally in `REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]`.
- **Login Eligibility:** Users must have `is_email_verified=True`, `is_active=True`, and `status="ACTIVE"` to obtain JWT tokens.
- **JWT Settings (`SIMPLE_JWT`):**
  - `ACCESS_TOKEN_LIFETIME`: `5 hours`
  - `REFRESH_TOKEN_LIFETIME`: `60 days`
- **Authorization Header:**
  ```http
  Authorization: Bearer <access_token>
  ```
- **Permission Classes:**
  - `AllowAny`: Public endpoints (auth/OTP flows, product list/detail/search, public store views, public product reviews).
  - `IsAuthenticated`: Authenticated user endpoints (`ChangePasswordView`, `ProfileView`, `OrderRetrieveView`, `ReviewDetailView`).
  - `IsCustomer`: Restricted to `user.role == "CUSTOMER"` (wishlist, cart, order creation/list/cancel, review creation/my-reviews).
  - `IsVendor`: Restricted to `user.role == "VENDOR"` (store creation/update/delete/my-store, product creation/update/delete, vendor orders).
  - `IsVendorOrAdmin`: Restricted to `user.role == "VENDOR"` or `user.is_staff` (updating `OrderItem` status).

---

## API Modules Overview

All API endpoints are mounted under `/api/v1/`. Update views that restrict `http_method_names` accept `PATCH` only (`PUT` is disabled).

### Accounts (`/api/v1/accounts/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/accounts/register/` | `AllowAny` | Register customer or vendor (requires `referral_code` for vendors) and send verification OTP |
| `POST` | `/api/v1/accounts/resend-otp/` | `AllowAny` | Resend email verification OTP (60s cooldown) |
| `POST` | `/api/v1/accounts/verify-otp/` | `AllowAny` | Verify email with 6-digit OTP and activate account |
| `POST` | `/api/v1/accounts/login/` | `AllowAny` | Authenticate with email/password and return JWT access & refresh tokens |
| `POST` | `/api/v1/accounts/token/refresh/` | `AllowAny` | Refresh JWT access token using refresh token |
| `PATCH` | `/api/v1/accounts/change-password/` | `IsAuthenticated` | Change authenticated user's password |
| `POST` | `/api/v1/accounts/send-otp/` | `AllowAny` | Send password reset OTP to registered email |
| `POST` | `/api/v1/accounts/reset-password/` | `AllowAny` | Reset password using email and 6-digit OTP |
| `GET` | `/api/v1/accounts/profile/` | `IsAuthenticated` | Retrieve authenticated user's profile |
| `PATCH` | `/api/v1/accounts/profile/` | `IsAuthenticated` | Partially update profile (`fullName`, `phone`, `address`, `bio`, `avatar`) |
| `DELETE` | `/api/v1/accounts/profile/` | `IsAuthenticated` | Delete profile record and avatar file |

### Stores (`/api/v1/stores/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/stores/list_create/` | `AllowAny` | List all stores |
| `POST` | `/api/v1/stores/list_create/` | `IsVendor` | Create a store (one per vendor; optional `logo` max 5 MB) |
| `GET` | `/api/v1/stores/my-store/` | `IsVendor` | Retrieve authenticated vendor's store |
| `GET` | `/api/v1/stores/my-store/products/` | `IsVendor` | List products in authenticated vendor's store |
| `GET` | `/api/v1/stores/<uuid:pk>/` | `AllowAny` | Retrieve store details by UUID |
| `PATCH` | `/api/v1/stores/<uuid:pk>/` | `IsVendor` | Partially update vendor's own store |
| `DELETE` | `/api/v1/stores/<uuid:pk>/` | `IsVendor` | Delete vendor's own store (blocked if products exist) |
| `GET` | `/api/v1/stores/<uuid:pk>/products/` | `AllowAny` | List all products belonging to a specific store |

### Products (`/api/v1/products/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/products/` | `AllowAny` | List all products |
| `GET` | `/api/v1/products/search/?search=...` | `AllowAny` | Search products by `product_name`, `description`, or `category__name` |
| `POST` | `/api/v1/products/create/` | `IsVendor` | Create a product under the vendor's store (with optional `sizes` and `image`) |
| `GET` | `/api/v1/products/<slug:slug>/` | `AllowAny` | Retrieve product details with nested store/category/sizes and rating stats |
| `PATCH` | `/api/v1/products/<slug:slug>/update/` | `IsVendor` | Partially update vendor's own product |
| `DELETE` | `/api/v1/products/<slug:slug>/delete/` | `IsVendor` | Delete vendor's own product |

### Wishlist (`/api/v1/wishlist/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/wishlist/` | `IsCustomer` | List customer's wishlist items |
| `POST` | `/api/v1/wishlist/` | `IsCustomer` | Add a product (`product_id`) to wishlist |
| `GET` | `/api/v1/wishlist/check/<int:product_id>/` | `IsCustomer` | Check if a product is in the customer's wishlist |
| `GET` | `/api/v1/wishlist/<uuid:pk>/` | `IsCustomer` | Retrieve a wishlist item by UUID |
| `DELETE` | `/api/v1/wishlist/<uuid:pk>/` | `IsCustomer` | Remove a wishlist item by UUID |

### Cart (`/api/v1/cart/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/cart/` | `IsCustomer` | Retrieve (or auto-create) customer's cart with `items` and `total_amount` |
| `POST` | `/api/v1/cart/items/` | `IsCustomer` | Add product (`product_id`, `quantity`) to cart or increment quantity |
| `GET` | `/api/v1/cart/items/<uuid:pk>/` | `IsCustomer` | Retrieve a specific cart item |
| `PATCH` | `/api/v1/cart/items/<uuid:pk>/` | `IsCustomer` | Update cart item `quantity` (min `1`) |
| `DELETE` | `/api/v1/cart/items/<uuid:pk>/` | `IsCustomer` | Remove a cart item |
| `DELETE` | `/api/v1/cart/clear/` | `IsCustomer` | Delete all items from the customer's cart |

### Orders (`/api/v1/orders/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/orders/` | `IsCustomer` | Create an order from cart items, validate/deduct stock, and clear cart |
| `GET` | `/api/v1/orders/my-orders/` | `IsCustomer` | List customer's orders |
| `GET` | `/api/v1/orders/vendor-orders/` | `IsVendor` | List orders containing the vendor's items (filtered per vendor) |
| `GET` | `/api/v1/orders/<uuid:pk>/` | `IsAuthenticated` | Retrieve order details (customer, vendor-scoped, or staff) |
| `PATCH` | `/api/v1/orders/items/<uuid:pk>/status/` | `IsVendorOrAdmin` | Update order item `status` and sync parent order status |
| `PATCH` | `/api/v1/orders/<uuid:pk>/cancel/` | `IsCustomer` | Cancel order if all active items are `PENDING` or `CONFIRMED` |

### Reviews (`/api/v1/reviews/`)

| Method | Endpoint | Permission | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/reviews/` | `IsCustomer` | Review a `DELIVERED` order item (`order_item_id`, `rating` 1–5, `comment`) |
| `GET` | `/api/v1/reviews/product/<int:product_id>/` | `AllowAny` | List paginated public reviews (`page`, `page_size` default 10 / max 50) |
| `GET` | `/api/v1/reviews/my-reviews/` | `IsCustomer` | List reviews written by the authenticated customer |
| `GET` | `/api/v1/reviews/<uuid:pk>/` | `IsAuthenticated` | Retrieve own review |
| `PATCH` | `/api/v1/reviews/<uuid:pk>/` | `IsAuthenticated` | Partially update own review |
| `DELETE` | `/api/v1/reviews/<uuid:pk>/` | `IsAuthenticated` | Delete own review (or any review if `is_staff`) |

---

## Installation & Setup Instructions

### Prerequisites

- Python 3.10+ (project dependencies target Django 6.1.4)
- PostgreSQL
- SMTP credentials (configured for `smtp.gmail.com` on port `587` in `Sleeknit/settings.py`)

### Steps

1. **Clone the repository:**
   ```bash
   git clone <your-repository-url>
   cd project-01
   ```

2. **Create and activate a virtual environment:**
   - Windows (PowerShell):
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - macOS / Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create `.env` from `.env.example`:**
   ```bash
   cp .env.example .env
   ```
   *(On Windows PowerShell: `Copy-Item .env.example .env`)*

---

## Environment Variables Configuration

`Sleeknit/settings.py` loads configuration using `python-decouple`. Configure the following variables in `.env`:

| Variable | Description | Example |
| :--- | :--- | :--- |
| `SECRET_KEY` | Django cryptographic secret key | `your-django-secret-key-here` |
| `DEBUG` | Enable/disable debug mode (`True` / `False`) | `True` |
| `DB_NAME` | PostgreSQL database name | `sleeknit_db` |
| `DB_USER` | PostgreSQL username | `postgres` |
| `DB_PASSWORD` | PostgreSQL password | `your_password` |
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `EMAIL_USE_TLS` | Enable TLS for SMTP (`True` / `False`) | `True` |
| `EMAIL_HOST_USER` | SMTP email address (sender for OTP emails) | `your-email@example.com` |
| `EMAIL_HOST_PASSWORD` | SMTP password or Gmail App Password | `your-app-password` |

---

## Database Configuration

The project is configured to use **PostgreSQL** (`django.db.backends.postgresql`) in `Sleeknit/settings.py`.

1. Create a PostgreSQL database matching `DB_NAME` in your `.env` file.
2. Apply all database migrations:
   ```bash
   python manage.py migrate
   ```
3. *(Optional)* Create an admin superuser:
   ```bash
   python manage.py createsuperuser
   ```
   *(Note: `CustomUser` uses `email` as `USERNAME_FIELD` and requires `username` and `full_name`.)*

---

## How to Run the Project

Start the Django development server:

```bash
python manage.py runserver
```

Once running, the application is accessible at:

- **API Base URL:** `http://127.0.0.1:8000/api/v1/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`
- **Debug Toolbar:** Enabled automatically when `DEBUG=True` (`/__debug__/`)

---

## API Documentation & Postman Collection

The project integrates **drf-spectacular** to serve live OpenAPI 3.0 documentation and schema endpoints:

| Documentation Resource | URL |
| :--- | :--- |
| **Swagger UI** | `http://127.0.0.1:8000/` |
| **Redoc UI** | `http://127.0.0.1:8000/api/v1/redoc/` |
| **OpenAPI 3.0 Schema** | `http://127.0.0.1:8000/api/v1/schema/` |

### Using with Postman

1. Start the local server (`python manage.py runserver`).
2. In Postman, choose **Import → Link** and enter `http://127.0.0.1:8000/api/v1/schema/` (or download the schema file from `/api/v1/schema/` and import it) to generate a complete Postman Collection automatically.
3. Configure a Postman environment with:
   - `base_url`: `http://127.0.0.1:8000`
   - `access_token`: JWT access token returned from `POST /api/v1/accounts/login/`
   - `refresh_token`: JWT refresh token returned from `POST /api/v1/accounts/login/`
4. Set **Bearer Token** authorization (`{{access_token}}`) for protected endpoints.

---

## Future Improvements

Based on the current codebase, natural next steps include:

- **Category API Endpoints:** Expose CRUD/list endpoints in `app/categories/` (the `Category` model is already defined and linked to `Product`, while `views.py` and `urls.py` are currently empty).
- **Media File Serving & Storage:** Configure `MEDIA_URL` and `MEDIA_ROOT` (or cloud object storage) in `Sleeknit/settings.py` and `Sleeknit/urls.py` for serving uploaded `profiles/`, `store_logos/`, and `product_images/`.
- **Pagination & Filtering:** Add pagination and filtering on product, store, and order list endpoints (currently only `ProductReviewListView` uses `ReviewPagination`).
- **Payment Integration:** Extend `Order` checkout with payment gateway integration and transaction records.
- **Automated Test Suite:** Implement comprehensive unit and integration tests across all apps (currently `tests.py` files are empty placeholders).
