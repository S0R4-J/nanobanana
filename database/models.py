from datetime import datetime
from sqlalchemy import (
    Column, Integer, BigInteger, String, Boolean, DateTime, Float, ForeignKey, Text
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    balance = Column(Integer, default=0)  # генерации на балансе
    is_premium = Column(Boolean, default=False)
    premium_until = Column(DateTime, nullable=True)
    total_generations = Column(Integer, default=0)
    total_spent_stars = Column(Integer, default=0)
    is_banned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    generations = relationship("Generation", back_populates="user", lazy="selectin")
    payments = relationship("Payment", back_populates="user", lazy="selectin")

    @property
    def display_name(self):
        return self.first_name or self.username or str(self.telegram_id)

    @property
    def premium_active(self):
        if not self.is_premium:
            return False
        if self.premium_until and self.premium_until < datetime.utcnow():
            return False
        return True


class Generation(Base):
    __tablename__ = "generations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    prompt = Column(Text, nullable=False)
    image_path = Column(String(500), nullable=True)
    cost = Column(Integer, default=1)  # сколько генераций списано
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="generations")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount_stars = Column(Integer, nullable=False)
    payment_type = Column(String(50), nullable=False)  # pack_10, pack_50, pack_100, premium_7, premium_30
    generations_added = Column(Integer, default=0)
    telegram_payment_id = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="payments")
