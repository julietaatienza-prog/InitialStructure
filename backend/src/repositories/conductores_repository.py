from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.db.models.conductores_model import Conductores


class ConductoresRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> list[Conductores]:
        return self.db.query(Conductores).order_by(Conductores.id).all()

    def get_by_id(self, conductor_id: int) -> Conductores | None:
        return self.db.query(Conductores).filter(Conductores.id == conductor_id).first()

    def list_disponibles(self) -> list[Conductores]:
        return (
            self.db.query(Conductores)
            .filter(Conductores.disponible == True)  # noqa: E712
            .order_by(Conductores.calificacion_promedio.desc())
            .all()
        )

    def get_by_licencia(self, licencia: str) -> Conductores | None:
        licencia_normalizada = func.upper(
            func.regexp_replace(Conductores.licencia, "[[:space:]-]", "", "g")
        )
        return self.db.query(Conductores).filter(licencia_normalizada == licencia).first()

    def create(self, nombre: str, licencia: str) -> Conductores:
        conductor = Conductores(nombre=nombre, licencia=licencia, calificacion_promedio=0, disponible=True)
        self.db.add(conductor)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(conductor)
        return conductor
