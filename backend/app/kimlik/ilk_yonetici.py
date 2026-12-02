import asyncio
from getpass import getpass

from sqlalchemy import select

from app.core.guvenlik import parola_hashle
from app.db.session import AsyncSessionLocal
from app.models import Kullanici, Rol
from app.repositories.kullanici import KullaniciRepository


async def yonetici_olustur() -> None:
    kullanici_adi = input("Yönetici kullanıcı adı: ").strip().lower()
    ad_soyad = input("Yönetici adı soyadı: ").strip()
    parola = getpass("En az 12 karakterli parola: ")
    parola_tekrar = getpass("Parolayı tekrar girin: ")

    if len(parola) < 12:
        raise ValueError("Parola en az 12 karakter olmalıdır.")
    if parola != parola_tekrar:
        raise ValueError("Girilen parolalar eşleşmiyor.")
    if not kullanici_adi or not ad_soyad:
        raise ValueError("Kullanıcı adı ve ad soyad boş olamaz.")

    async with AsyncSessionLocal() as session:
        repository = KullaniciRepository(session)
        if await repository.aktif_yonetici_sayisi() > 0:
            raise RuntimeError("Sistemde zaten etkin bir yönetici bulunuyor.")
        if await repository.kullanici_adi_kullaniliyor(kullanici_adi):
            raise RuntimeError("Bu kullanıcı adı zaten kullanılıyor.")

        result = await session.execute(
            select(Rol).where(
                Rol.kod == "YONETICI",
                Rol.aktif_mi.is_(True),
            )
        )
        yonetici_rolu = result.scalar_one_or_none()
        if yonetici_rolu is None:
            raise RuntimeError(
                "YONETICI rolü bulunamadı. Önce Hafta 6 DDL rol verilerini ekleyin."
            )

        kullanici = Kullanici(
            kullanici_adi=kullanici_adi,
            ad_soyad=ad_soyad,
            parola_hash=parola_hashle(parola),
            roller=[yonetici_rolu],
        )
        session.add(kullanici)
        await session.commit()

    print("İlk yönetici hesabı oluşturuldu.")


if __name__ == "__main__":
    asyncio.run(yonetici_olustur())
