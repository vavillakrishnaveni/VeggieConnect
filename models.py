
from sqlalchemy import (
    Column, Integer, String, Boolean, Float,
    ForeignKey, DateTime, Text
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

from database import engine

Base = declarative_base()


# 1. Users table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(15), unique=True, nullable=False)
    address = Column(Text, nullable=True)
    is_admin = Column(Boolean, default=False)


# 2. Products table
class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50))
    price_per_kg = Column(Float, nullable=False)
    stock_kg = Column(Float, default=0)
    image_url = Column(String(500), nullable=True)
    is_available = Column(Boolean, default=True)


# 3. Orders table
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fulfillment_type = Column(String(20), nullable=False)
    address = Column(Text, nullable=True)
    total_amount = Column(Float, nullable=False)
    delivery_charge = Column(Float, default=0)
    payment_method = Column(String(30), default="cash")
    status = Column(String(30), default="pending")
    estimated_delivery = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")
    items = relationship("OrderItem", back_populates="order")


# 4. Order items table
class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity_kg = Column(Float, nullable=False)
    price_per_kg = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)

    order = relationship("Order", back_populates="items")


# 5. Admin table
class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


# 6. Store settings table
class StoreSettings(Base):
    __tablename__ = "store_settings"

    id = Column(Integer, primary_key=True, index=True)
    shop_name = Column(String(150), nullable=False)
    shop_address = Column(Text, nullable=False)
    shop_phone = Column(String(15), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )


# Create all tables after defining every model
Base.metadata.create_all(bind=engine)
