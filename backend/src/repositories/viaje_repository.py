from decimal import Decimal

from sqlalchemy.orm import Session

from src.db.models.cargo_model import Cargo
from src.db.models.viaje_model import ESTADO_ASIGNADO, ESTADO_EN_CURSO, ESTADO_PENDIENTE, Viaje


class ViajeRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self, estado: str | None = None) -> list[Viaje]:
        query = self.db.query(Viaje)
        if estado:
            query = query.filter(Viaje.estado == estado)
        return query.order_by(Viaje.id.desc()).all()

    def get_by_id(self, viaje_id: int, *, bloquear: bool = False) -> Viaje | None:
        query = self.db.query(Viaje).filter(Viaje.id == viaje_id)
        if bloquear:
            query = query.with_for_update()
        return query.first()

    def save(self, viaje: Viaje) -> Viaje:
        """Guarda TODOS los cambios pendientes de la sesión (el viaje y lo que se haya modificado junto con él)."""
        self.db.add(viaje)
        self.db.commit()
        self.db.refresh(viaje)
        return viaje

    def get_activo_de_pasajero(self, pasajero_id: int) -> Viaje | None:
        return (
            self.db.query(Viaje)
            .filter(
                Viaje.pasajero_id == pasajero_id,
                Viaje.estado.in_((ESTADO_PENDIENTE, ESTADO_ASIGNADO, ESTADO_EN_CURSO)),
            )
            .first()
        )

    def create(
        self, pasajero_id: int, metodo_pago_id: int, categoria: str, origen: str,
        destino: str, distancia_km: Decimal, tarifa_final: Decimal,
    ) -> Viaje:
        viaje = Viaje(
            pasajero_id=pasajero_id,
            metodo_pago_id=metodo_pago_id,
            categoria=categoria,
            origen=origen,
            destino=destino,
            distancia_km=distancia_km,
            tarifa_final=tarifa_final,
            estado=ESTADO_PENDIENTE,
        )
        return self.save(viaje)

    def agregar_cargo(self, viaje_id: int, monto: Decimal, motivo: str) -> None:
        self.db.add(Cargo(viaje_id=viaje_id, monto=monto, motivo=motivo))
