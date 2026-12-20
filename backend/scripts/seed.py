"""Optional demo data (not run automatically).

    docker compose exec backend python -m scripts.seed

Safe to run more than once: existing tracking numbers are skipped.
"""
from datetime import datetime, timedelta, timezone

from app.core.database import SessionLocal
from app.modules.parcels.models import Parcel

SAMPLES = [
    ("Somchai Jaidee", "สมหญิง ใจดี", "99/1 ถ.สุขุมวิท กรุงเทพฯ 10110", "PENDING"),
    ("Nattaporn K.", "Mali Srisuk", "12 Nimman Rd, Chiang Mai 50200", "PENDING"),
    ("Thai Silk Co., Ltd.", "วิชัย รุ่งเรือง", "45 ถ.มิตรภาพ ขอนแก่น 40000", "PENDING"),
    ("Bangkok Books", "Anan Chaiyo", "7 Soi Ari 4, Bangkok 10400", "PACKED"),
    ("ร้านกาแฟดอยช้าง", "Kanya Wong", "88 Moo 3, Chiang Rai 57000", "PACKED"),
    ("Siam Gadget", "ปิยะ มั่นคง", "21 ถ.เพชรเกษม หาดใหญ่ สงขลา 90110", "PACKED"),
    ("Lanna Crafts", "Pim Tanaka", "5 Rimping Rd, Lamphun 51000", "SHIPPED"),
    ("Somchai Jaidee", "ธนากร แสงทอง", "100 ถ.ศรีนครินทร์ สมุทรปราการ 10270", "SHIPPED"),
    ("Phuket Pearl", "Lisa Brown", "15 Thalang Rd, Phuket 83110", "SHIPPED"),
    ("Isan Foods", "สุนิสา พิมพา", "9 ถ.ราชดำเนิน อุดรธานี 41000", "SHIPPED"),
    ("Bangkok Books", "Chai Boonmee", "33 Sathorn Rd, Bangkok 10120", "DELIVERED"),
    ("ร้านดอกไม้บ้านสวน", "Nok Prasert", "60 Rama 9 Rd, Bangkok 10310", "DELIVERED"),
    ("Siam Gadget", "Arthit Sook", "2 Chaiyaphum Rd, Nakhon Ratchasima 30000", "DELIVERED"),
    ("Thai Silk Co., Ltd.", "Jane Smith", "18 Walking St, Pattaya, Chonburi 20150", "DELIVERED"),
    ("Lanna Crafts", "พรทิพย์ ใจเย็น", "41 ถ.นิมมานเหมินทร์ เชียงใหม่ 50200", "DELIVERED"),
    ("Isan Foods", "Boon Thavorn", "70 Mittraphap Rd, Khon Kaen 40000", "CANCELLED"),
    ("Phuket Pearl", "สายฝน ทองดี", "3 ถ.ภูเก็ต ภูเก็ต 83000", "CANCELLED"),
    ("Somchai Jaidee", "Mike Johnson", "250 Silom Rd, Bangkok 10500", "PENDING"),
]


def main() -> None:
    now = datetime.now(timezone.utc)
    created = 0
    with SessionLocal() as db:
        existing = {t for (t,) in db.query(Parcel.tracking_number).all()}
        for i, (sender, receiver, destination, status) in enumerate(SAMPLES, start=1):
            tracking = f"SEED-{i:04d}"
            if tracking in existing:
                continue
            ts = now - timedelta(hours=(len(SAMPLES) - i) * 7)
            db.add(
                Parcel(
                    tracking_number=tracking,
                    sender_name=sender,
                    receiver_name=receiver,
                    destination=destination,
                    status=status,
                    created_at=ts,
                    updated_at=ts,
                )
            )
            created += 1
        db.commit()
    print(f"Seeded {created} parcels ({len(SAMPLES) - created} already existed).")


if __name__ == "__main__":
    main()
