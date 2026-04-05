"""Seed script — inserts test user, suppliers, and materials.

Usage:
    DATABASE_URL=postgresql+asyncpg://... python -m scripts.seed
    # Or from docker-compose: docker-compose exec veridian-api python -m scripts.seed
"""
import asyncio
import os

# Ensure src is importable
import sys

from passlib.hash import bcrypt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from veridian.models.material import Material  # noqa: E402
from veridian.models.supplier import Supplier  # noqa: E402
from veridian.models.user import User  # noqa: E402

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://veridian:veridian@localhost:5432/veridian",
)

# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SEED_USER = {
    "email": "admin@kowa.co.jp",
    "password_hash": bcrypt.hash("veridian-admin-2026"),
    "display_name": "管理者 (Admin)",
    "role": "administrator",
    "is_active": True,
}

SEED_SUPPLIERS = [
    {
        "supplier_code": "SUP-001",
        "supplier_name": "東京プラスチック工業",
        "supplier_name_kana": "トウキョウプラスチックコウギョウ",
        "contact_email": "info@tokyo-plastic.example.jp",
    },
    {
        "supplier_code": "SUP-002",
        "supplier_name": "大阪リサイクル株式会社",
        "supplier_name_kana": "オオサカリサイクルカブシキガイシャ",
        "contact_email": "info@osaka-recycle.example.jp",
    },
    {
        "supplier_code": "SUP-003",
        "supplier_name": "九州マテリアル商事",
        "supplier_name_kana": "キュウシュウマテリアルショウジ",
        "contact_email": "info@kyushu-material.example.jp",
    },
]

SEED_MATERIALS = [
    {
        "material_code": "MAT-HDPE-KAT",
        "material_type": "HDPE",
        "material_form": "カタマリ",
        "material_name_ja": "高密度ポリエチレン カタマリ",
        "material_name_en": "HDPE Lump",
    },
    {
        "material_code": "MAT-HDPE-FUN",
        "material_type": "HDPE",
        "material_form": "粉砕",
        "material_name_ja": "高密度ポリエチレン 粉砕",
        "material_name_en": "HDPE Crushed",
    },
    {
        "material_code": "MAT-ABS-DAN",
        "material_type": "ABS",
        "material_form": "ダンゴ",
        "material_name_ja": "ABS樹脂 ダンゴ",
        "material_name_en": "ABS Dango",
    },
    {
        "material_code": "MAT-PP-PEL",
        "material_type": "PP",
        "material_form": "ペレット",
        "material_name_ja": "ポリプロピレン ペレット",
        "material_name_en": "PP Pellet",
    },
    {
        "material_code": "MAT-PE-KAT",
        "material_type": "PE",
        "material_form": "カタマリ",
        "material_name_ja": "ポリエチレン カタマリ",
        "material_name_en": "PE Lump",
    },
]


async def seed(database_url: str) -> None:
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        # Seed user (idempotent — skip if email exists)
        result = await session.execute(select(User).where(User.email == SEED_USER["email"]))
        if result.scalar_one_or_none() is None:
            session.add(User(**SEED_USER))
            print(f"  + User: {SEED_USER['email']}")
        else:
            print(f"  ~ User already exists: {SEED_USER['email']}")

        # Seed suppliers
        for s in SEED_SUPPLIERS:
            result = await session.execute(select(Supplier).where(Supplier.supplier_code == s["supplier_code"]))
            if result.scalar_one_or_none() is None:
                session.add(Supplier(**s))
                print(f"  + Supplier: {s['supplier_code']} — {s['supplier_name']}")
            else:
                print(f"  ~ Supplier already exists: {s['supplier_code']}")

        # Seed materials
        for m in SEED_MATERIALS:
            result = await session.execute(select(Material).where(Material.material_code == m["material_code"]))
            if result.scalar_one_or_none() is None:
                session.add(Material(**m))
                print(f"  + Material: {m['material_code']} — {m['material_name_ja']}")
            else:
                print(f"  ~ Material already exists: {m['material_code']}")

        await session.commit()

    await engine.dispose()
    print("\nSeed complete.")


if __name__ == "__main__":
    print("Seeding VERIDIAN database...")
    asyncio.run(seed(DATABASE_URL))
