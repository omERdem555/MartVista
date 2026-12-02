from app.repositories.base import BaseRepository
from app.repositories.sepet import CartRepository
from app.repositories.kategori import CategoryRepository
from app.repositories.siparis import OrderRepository
from app.repositories.urun import ProductRepository
from app.repositories.masa import TableRepository
from app.repositories.kullanici import KullaniciRepository


__all__ = [
    "BaseRepository",
    "CategoryRepository",
    "ProductRepository",
    "TableRepository",
    "CartRepository",
    "OrderRepository",
    "KullaniciRepository",
]