"""Material model — TDD Section 4.1.1."""
import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from veridian.models.base import Base, TimestampMixin


class Material(TimestampMixin, Base):
    __tablename__ = "materials"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    material_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    material_type: Mapped[str] = mapped_column(String(50), nullable=False)
    material_form: Mapped[str] = mapped_column(String(50), nullable=False)
    material_name_ja: Mapped[str] = mapped_column(String(255), nullable=False)
    material_name_en: Mapped[str | None] = mapped_column(String(255), nullable=True)

    def __repr__(self) -> str:
        return f"<Material {self.material_code}: {self.material_name_ja}>"
