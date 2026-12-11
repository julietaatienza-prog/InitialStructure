from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from src.db.models.viaje_model import (
    ESTADO_ASIGNADO,
    ESTADO_CANCELADO,
    ESTADO_EN_CURSO,
    ESTADO_FINALIZADO,
    ESTADO_PENDIENTE,
    ESTADO_SIN_CONDUCTOR,
)
from src.dtos.viaje_dto import CreateViajeDTO, ViajeResponseDTO
from src.mappers.viaje_mapper import to_viaje_response
from src.repositories.conductores_repository import ConductoresRepository
from src.repositories.pasajero_repository import PasajeroRepository
from src.repositories.tarifa_repository import TarifaRepository
from src.repositories.vehiculo_repository import VehiculoRepository
from src.repositories.viaje_repository import ViajeRepository
from src.utils.errors import BadRequestError, ConflictError, NotFoundError

KM_TARIFA_COMPLETA = 20
PENALIDAD_CANCELACION = Decimal("500")


class ViajeService:
    def __init__(self, db: Session):
        self.repo = ViajeRepository(db)
        self.pasajero_repo = PasajeroRepository(db)
        self.conductor_repo = ConductoresRepository(db)
        self.vehiculo_repo = VehiculoRepository(db)
        self.tarifa_repo = TarifaRepository(db)

    def list_all(self, estado: str | None = None) -> list[ViajeResponseDTO]:
        return [to_viaje_response(v) for v in self.repo.list_all(estado)]

    def get(self, viaje_id: int) -> ViajeResponseDTO:
        return to_viaje_response(self._buscar(viaje_id))

    def _buscar(self, viaje_id: int, *, bloquear: bool = False):
        viaje = self.repo.get_by_id(viaje_id, bloquear=bloquear)
        if viaje is None:
            raise NotFoundError(f"No existe el viaje {viaje_id}")
        return viaje

    def create(self, dto: CreateViajeDTO) -> ViajeResponseDTO:
        if self.pasajero_repo.get_by_id(dto.pasajero_id, bloquear=True) is None:
            raise NotFoundError(f"No existe el pasajero {dto.pasajero_id}")

        metodo_pago = self.pasajero_repo.get_metodo_pago(dto.metodo_pago_id)
        if metodo_pago is None:
            raise NotFoundError(f"No existe el método de pago {dto.metodo_pago_id}")
        if metodo_pago.pasajero_id != dto.pasajero_id:
            raise BadRequestError("El método de pago no pertenece al pasajero")

        origen_normalizado = "".join(dto.origen.split()).casefold()
        destino_normalizado = "".join(dto.destino.split()).casefold()
        if origen_normalizado == destino_normalizado:
            raise BadRequestError("El origen y el destino deben ser distintos")

        if self.repo.get_activo_de_pasajero(dto.pasajero_id) is not None:
            raise ConflictError("El pasajero ya tiene un viaje activo")

        tarifa = self.tarifa_repo.get_by_categoria(dto.categoria)
        if tarifa is None:
            raise NotFoundError(f"No existe una tarifa para la categoría {dto.categoria}")

        distancia = Decimal(str(dto.distancia_km))
        km_completos = min(distancia, KM_TARIFA_COMPLETA)
        km_con_descuento = distancia - km_completos
        precio = tarifa.precio_base + tarifa.precio_por_km * (km_completos + km_con_descuento / 2)

        viaje = self.repo.create(
            pasajero_id=dto.pasajero_id,
            metodo_pago_id=dto.metodo_pago_id,
            categoria=dto.categoria,
            origen=dto.origen,
            destino=dto.destino,
            distancia_km=distancia,
            tarifa_final=precio,
        )
        return to_viaje_response(viaje)

    # ----------------------------------------------------------------- HU6 (ejemplo resuelto)
    def asignar(self, viaje_id: int) -> ViajeResponseDTO:
        viaje = self._buscar(viaje_id, bloquear=True)
        if viaje.estado != ESTADO_PENDIENTE:
            raise ConflictError("Solo se asignan viajes pendientes")

        for conductor in self.conductor_repo.list_disponibles():
            vehiculo = self.vehiculo_repo.get_by_conductor_y_categoria(conductor.id, viaje.categoria)
            if vehiculo is not None:
                viaje.conductor_id = conductor.id
                viaje.vehiculo_id = vehiculo.id
                viaje.estado = ESTADO_ASIGNADO
                conductor.disponible = False
                return to_viaje_response(self.repo.save(viaje))   # un solo commit guarda viaje y conductor

        viaje.estado = ESTADO_SIN_CONDUCTOR
        return to_viaje_response(self.repo.save(viaje))

    # ----------------------------------------------------------------- HU7 (ejemplo resuelto)
    def iniciar(self, viaje_id: int) -> ViajeResponseDTO:
        viaje = self._buscar(viaje_id, bloquear=True)
        if viaje.estado != ESTADO_ASIGNADO:
            raise ConflictError("Solo se inicia un viaje asignado")
        viaje.estado = ESTADO_EN_CURSO
        viaje.fecha_inicio = datetime.now()
        return to_viaje_response(self.repo.save(viaje))

    def finalizar(self, viaje_id: int) -> ViajeResponseDTO:
        viaje = self._buscar(viaje_id, bloquear=True)
        if viaje.estado != ESTADO_EN_CURSO:
            raise ConflictError("Solo se finaliza un viaje en curso")
        viaje.estado = ESTADO_FINALIZADO
        viaje.fecha_fin = datetime.now()
        if viaje.conductor is not None:
            viaje.conductor.disponible = True
        return to_viaje_response(self.repo.save(viaje))

    def cancelar(self, viaje_id: int) -> ViajeResponseDTO:
        viaje = self._buscar(viaje_id, bloquear=True)
        if viaje.estado not in (ESTADO_PENDIENTE, ESTADO_ASIGNADO):
            raise ConflictError("Solo se cancelan viajes pendientes o asignados")

        if viaje.estado == ESTADO_ASIGNADO:
            self.repo.agregar_cargo(viaje.id, PENALIDAD_CANCELACION, "Penalidad por cancelación tardía")
            if viaje.conductor is not None:
                viaje.conductor.disponible = True

        viaje.estado = ESTADO_CANCELADO
        return to_viaje_response(self.repo.save(viaje))
