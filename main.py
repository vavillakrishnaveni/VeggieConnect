
from fastapi import (
    FastAPI, Depends, HTTPException, Security
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.orm import Session
from sqlalchemy import text

import models
import auth

from database import engine, SessionLocal


# ==================================================
# APPLICATION SETUP
# ==================================================

app = FastAPI(
    title="VeggieConnect API",
    description="Vegetable Ordering and Management System",
    version="1.0.0"
)


# ==================================================
# CORS CONFIGURATION
# ==================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


models.Base.metadata.create_all(bind=engine)

security = HTTPBearer()


# ==================================================
# DATABASE SESSION
# ==================================================

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# ==================================================
# ADMIN AUTHENTICATION
# ==================================================

def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    try:
        payload = auth.decode_access_token(token)
        email = payload.get("sub")

        if not email:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    admin = db.query(models.Admin).filter(
        models.Admin.email == email,
        models.Admin.is_active.is_(True)
    ).first()

    if not admin:
        raise HTTPException(
            status_code=401,
            detail="Admin account not found or inactive"
        )

    return admin


# ==================================================
# PRODUCT SCHEMAS
# ==================================================

class ProductCreate(BaseModel):
    name: str
    category: str | None = None
    price_per_kg: float = Field(gt=0)
    stock_kg: float = Field(default=0, ge=0)
    image_url: str | None = None
    is_available: bool = True


class ProductUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    price_per_kg: float | None = Field(default=None, gt=0)
    stock_kg: float | None = Field(default=None, ge=0)
    image_url: str | None = None
    is_available: bool | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str | None
    price_per_kg: float
    stock_kg: float
    image_url: str | None
    is_available: bool


# ==================================================
# CUSTOMER SCHEMAS
# ==================================================

class CustomerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)
    address: str | None = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    address: str | None


# ==================================================
# ORDER SCHEMAS
# ==================================================

class OrderItemCreate(BaseModel):
    product_id: int
    quantity_kg: float = Field(gt=0)


class OrderCreate(BaseModel):
    user_id: int
    fulfillment_type: str
    address: str | None = None
    items: list[OrderItemCreate] = Field(min_length=1)


class OrderStatusUpdate(BaseModel):
    status: str


# ==================================================
# ADMIN SCHEMAS
# ==================================================

class AdminSetup(BaseModel):
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=12, max_length=128)


class AdminLogin(BaseModel):
    email: str
    password: str


# ==================================================
# SHOP SETTINGS SCHEMA
# ==================================================

class StoreSettingsUpdate(BaseModel):
    shop_name: str = Field(min_length=2, max_length=150)
    shop_address: str = Field(min_length=5)
    shop_phone: str = Field(
        min_length=10,
        max_length=16,
        pattern=r"^\+?[0-9]{10,15}$"
    )


# ==================================================
# HOME API
# ==================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to VeggieConnect!",
        "status": "Backend is running successfully"
    }


# ==================================================
# HEALTH CHECK
# ==================================================

@app.get("/health")
def health_check():
    return {"status": "healthy"}


# ==================================================
# DATABASE TEST
# ==================================================

@app.get("/db-test")
def test_database():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "PostgreSQL connected successfully!"
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Database connection failed"
        )


# ==================================================
# ADMIN SETUP - FIRST ADMIN ONLY
# ==================================================

@app.post("/admin/setup")
def setup_first_admin(
    admin_data: AdminSetup,
    db: Session = Depends(get_db)
):
    if db.query(models.Admin).first():
        raise HTTPException(
            status_code=403,
            detail="Admin setup is already completed"
        )

    email = admin_data.email.strip().lower()

    if "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Enter a valid email address"
        )

    new_admin = models.Admin(
        email=email,
        hashed_password=auth.hash_password(
            admin_data.password
        ),
        is_active=True
    )

    db.add(new_admin)

    try:
        db.commit()
    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to create admin account"
        )

    return {
        "message": "First admin account created successfully",
        "email": email
    }


# ==================================================
# ADMIN LOGIN
# ==================================================

@app.post("/admin/login")
def admin_login(
    login_data: AdminLogin,
    db: Session = Depends(get_db)
):
    email = login_data.email.strip().lower()

    admin = db.query(models.Admin).filter(
        models.Admin.email == email
    ).first()

    if (
        not admin
        or not admin.is_active
        or not auth.verify_password(
            login_data.password,
            admin.hashed_password
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    access_token = auth.create_access_token(admin.email)

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in_minutes": auth.ACCESS_TOKEN_EXPIRE_MINUTES
    }


# ==================================================
# ADMIN PROFILE
# ==================================================

@app.get("/admin/me")
def admin_profile(
    current_admin: models.Admin = Depends(get_current_admin)
):
    return {
        "id": current_admin.id,
        "email": current_admin.email,
        "is_active": current_admin.is_active
    }


# ==================================================
# ADMIN - VIEW SHOP SETTINGS
# ==================================================

@app.get("/admin/settings")
def get_admin_settings(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    settings = db.query(models.StoreSettings).filter(
        models.StoreSettings.id == 1
    ).first()

    if not settings:
        return {
            "configured": False,
            "shop_name": None,
            "shop_address": None,
            "shop_phone": None
        }

    return {
        "configured": True,
        "shop_name": settings.shop_name,
        "shop_address": settings.shop_address,
        "shop_phone": settings.shop_phone
    }


# ==================================================
# ADMIN - CREATE OR UPDATE SHOP SETTINGS
# ==================================================

@app.put("/admin/settings")
def update_shop_settings(
    settings_data: StoreSettingsUpdate,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    settings = db.query(models.StoreSettings).filter(
        models.StoreSettings.id == 1
    ).first()

    if not settings:
        settings = models.StoreSettings(
            id=1,
            shop_name=settings_data.shop_name.strip(),
            shop_address=settings_data.shop_address.strip(),
            shop_phone=settings_data.shop_phone.strip()
        )
        db.add(settings)
    else:
        settings.shop_name = settings_data.shop_name.strip()
        settings.shop_address = settings_data.shop_address.strip()
        settings.shop_phone = settings_data.shop_phone.strip()

    try:
        db.commit()
        db.refresh(settings)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to save shop settings"
        )

    return {
        "message": "Shop settings saved successfully",
        "shop_name": settings.shop_name,
        "shop_address": settings.shop_address,
        "shop_phone": settings.shop_phone
    }


# ==================================================
# PUBLIC - VIEW SHOP INFORMATION
# ==================================================

@app.get("/store-info")
def get_store_info(
    db: Session = Depends(get_db)
):
    settings = db.query(models.StoreSettings).filter(
        models.StoreSettings.id == 1
    ).first()

    if not settings:
        raise HTTPException(
            status_code=404,
            detail="Shop information has not been configured yet"
        )

    return {
        "shop_name": settings.shop_name,
        "shop_address": settings.shop_address,
        "shop_phone": settings.shop_phone
    }


# ==================================================
# ADD PRODUCT - ADMIN ONLY
# ==================================================

@app.post("/products", response_model=ProductResponse)
def add_product(
    product: ProductCreate,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    new_product = models.Product(**product.model_dump())

    db.add(new_product)
    db.commit()
    db.refresh(new_product)

    return new_product


# ==================================================
# VIEW ALL PRODUCTS - PUBLIC
# ==================================================

@app.get("/products", response_model=list[ProductResponse])
def get_products(db: Session = Depends(get_db)):
    return db.query(models.Product).order_by(
        models.Product.id
    ).all()


# ==================================================
# VIEW SINGLE PRODUCT - PUBLIC
# ==================================================

@app.get("/products/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db)
):
    product = db.query(models.Product).filter(
        models.Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


# ==================================================
# UPDATE PRODUCT - ADMIN ONLY
# ==================================================

@app.put("/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    product = db.query(models.Product).filter(
        models.Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    updates = product_data.model_dump(exclude_unset=True)

    for key, value in updates.items():
        setattr(product, key, value)

    db.commit()
    db.refresh(product)

    return product


# ==================================================
# DELETE PRODUCT - ADMIN ONLY
# ==================================================

@app.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    product = db.query(models.Product).filter(
        models.Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    product.is_available = False
    db.commit()

    return {
        "message": f"{product.name} marked unavailable successfully"
    }


# ==================================================
# CUSTOMER REGISTRATION
# ==================================================

@app.post("/customers")
def register_customer(
    customer: CustomerCreate,
    db: Session = Depends(get_db)
):
    phone = customer.phone.strip()

    existing_customer = db.query(models.User).filter(
        models.User.phone == phone
    ).first()

    if existing_customer:
        customer_record = existing_customer
    else:
        customer_record = models.User(
            name=customer.name.strip(),
            phone=phone,
            address=customer.address,
            is_admin=False
        )

        db.add(customer_record)

        try:
            db.commit()
            db.refresh(customer_record)

        except Exception:
            db.rollback()

            customer_record = db.query(models.User).filter(
                models.User.phone == phone
            ).first()

            if not customer_record:
                raise HTTPException(
                    status_code=500,
                    detail="Unable to register customer"
                )

    checkout_token = auth.create_checkout_token(customer_record.id)

    return {
        "id": customer_record.id,
        "name": customer_record.name,
        "checkout_token": checkout_token
    }


# ==================================================
# PLACE CUSTOMER ORDER
# ==================================================

@app.post("/orders")
def place_order(
    order_data: OrderCreate,
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: Session = Depends(get_db)
):
    try:
        token_customer_id = auth.decode_checkout_token(
            credentials.credentials
        )
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired checkout session",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if token_customer_id != order_data.user_id:
        raise HTTPException(
            status_code=403,
            detail="Checkout session does not match this customer"
        )

    if order_data.fulfillment_type not in ["pickup", "delivery"]:
        raise HTTPException(
            status_code=400,
            detail="Choose pickup or delivery"
        )

    if (
        order_data.fulfillment_type == "delivery"
        and not order_data.address
    ):
        raise HTTPException(
            status_code=400,
            detail="Delivery address is required"
        )

    product_ids = [
        item.product_id for item in order_data.items
    ]

    if len(product_ids) != len(set(product_ids)):
        raise HTTPException(
            status_code=400,
            detail="Each product should appear only once in an order"
        )

    try:
        customer = db.query(models.User).filter(
            models.User.id == order_data.user_id
        ).first()

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer not found"
            )

        products = (
            db.query(models.Product)
            .filter(models.Product.id.in_(product_ids))
            .order_by(models.Product.id)
            .with_for_update()
            .all()
        )

        product_map = {
            product.id: product for product in products
        }

        if len(product_map) != len(product_ids):
            raise HTTPException(
                status_code=404,
                detail="One or more products were not found"
            )

        total_amount = 0
        order_items = []

        for item in order_data.items:
            product = product_map[item.product_id]

            if not product.is_available:
                raise HTTPException(
                    status_code=400,
                    detail=f"{product.name} is unavailable"
                )

            if product.stock_kg < item.quantity_kg:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Insufficient stock for {product.name}. "
                        f"Available: {product.stock_kg} kg"
                    )
                )

            price_snapshot = product.price_per_kg
            subtotal = price_snapshot * item.quantity_kg

            total_amount += subtotal

            order_items.append({
                "product": product,
                "quantity": item.quantity_kg,
                "price": price_snapshot,
                "subtotal": subtotal
            })

        new_order = models.Order(
            user_id=customer.id,
            fulfillment_type=order_data.fulfillment_type,
            address=(
                order_data.address
                if order_data.fulfillment_type == "delivery"
                else None
            ),
            total_amount=total_amount,
            delivery_charge=0,
            payment_method="cash",
            status="pending"
        )

        db.add(new_order)
        db.flush()

        for item in order_items:
            product = item["product"]
            product.stock_kg -= item["quantity"]

            new_order_item = models.OrderItem(
                order_id=new_order.id,
                product_id=product.id,
                quantity_kg=item["quantity"],
                price_per_kg=item["price"],
                subtotal=item["subtotal"]
            )

            db.add(new_order_item)

        db.commit()
        db.refresh(new_order)

        return {
            "message": "Order placed successfully!",
            "order_id": new_order.id,
            "customer_name": customer.name,
            "fulfillment_type": new_order.fulfillment_type,
            "payment_method": "cash",
            "status": "pending",
            "total_amount": round(total_amount, 2),
            "items": [
                {
                    "product": item["product"].name,
                    "quantity_kg": item["quantity"],
                    "price_per_kg": item["price"],
                    "subtotal": round(item["subtotal"], 2)
                }
                for item in order_items
            ]
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to place order. Please try again."
        )


# ==================================================
# ADMIN - VIEW ALL CUSTOMER ORDERS
# ==================================================

@app.get("/admin/orders")
def get_all_orders(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    orders = (
        db.query(models.Order)
        .order_by(models.Order.id.desc())
        .all()
    )

    result = []

    for order in orders:
        customer = db.query(models.User).filter(
            models.User.id == order.user_id
        ).first()

        order_items = []

        for item in order.items:
            product = db.query(models.Product).filter(
                models.Product.id == item.product_id
            ).first()

            order_items.append({
                "product_id": item.product_id,
                "product_name": (
                    product.name if product else "Deleted product"
                ),
                "quantity_kg": item.quantity_kg,
                "price_per_kg": item.price_per_kg,
                "subtotal": item.subtotal
            })

        result.append({
            "order_id": order.id,
            "customer": {
                "name": customer.name if customer else "Unknown",
                "phone": customer.phone if customer else "Unknown"
            },
            "fulfillment_type": order.fulfillment_type,
            "address": order.address,
            "items": order_items,
            "total_amount": order.total_amount,
            "payment_method": order.payment_method,
            "status": order.status,
            "created_at": order.created_at
        })

    return {
        "total_orders": len(result),
        "orders": result
    }


# ==================================================
# ADMIN - UPDATE ORDER STATUS
# ==================================================

@app.put("/admin/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    allowed_statuses = [
        "accepted",
        "preparing",
        "ready_for_pickup",
        "out_for_delivery",
        "delivered",
        "collected",
        "rejected"
    ]

    new_status = status_data.status.strip().lower()

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid order status"
        )

    try:
        order = (
            db.query(models.Order)
            .filter(models.Order.id == order_id)
            .with_for_update()
            .first()
        )

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.status in [
            "delivered",
            "collected",
            "rejected"
        ]:
            raise HTTPException(
                status_code=400,
                detail="Order is already completed or rejected"
            )

        if new_status == "rejected":
            if order.status not in ["pending", "accepted"]:
                raise HTTPException(
                    status_code=400,
                    detail="Only pending or accepted orders can be rejected"
                )

            for item in order.items:
                product = (
                    db.query(models.Product)
                    .filter(
                        models.Product.id == item.product_id
                    )
                    .with_for_update()
                    .first()
                )

                if product:
                    product.stock_kg += item.quantity_kg

        order.status = new_status

        db.commit()
        db.refresh(order)

        return {
            "message": "Order status updated successfully",
            "order_id": order.id,
            "new_status": order.status
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to update order status"
        )


# ==================================================
# CUSTOMER ORDER TRACKING - TEMPORARILY DISABLED
# ==================================================

@app.get("/orders/{order_id}/track")
def track_order(order_id: int):
    raise HTTPException(
        status_code=404,
        detail="Order tracking is temporarily unavailable."
    )
