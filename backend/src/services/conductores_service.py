from sqlalchemy.orm import Session

from src.dtos.conductores_dto import ConductoresResponseDTO, CreateConductoresDTO
from src.mappers.conductores_mapper import to_conductores_response
from src.repositories.conductores_repository import ConductoresRepository
from src.utils.errors import ConflictError, NotFoundError


class ConductoresService:
    def __init__(self, db: Session):
        self.repo = ConductoresRepository(db)

    def list_all(self) -> list[ConductoresResponseDTO]:
        return [to_conductores_response(c) for c in self.repo.list_all()]

    def get_by_id(self, conductor_id: int) -> ConductoresResponseDTO:
        conductor = self.repo.get_by_id(conductor_id)
        if conductor is None:
            raise NotFoundError(f"No existe el conductor {conductor_id}")
        return to_conductores_response(conductor)

    # ----------------------------------------------------------------- PRÁCTICA 1 (HU1)
    def create(self, dto: CreateConductoresDTO) -> ConductoresResponseDTO:
        # TODO:
        #   1. Normalizar la licencia: sin espacios ni guiones y en mayúsculas.
        licencia = dto.licencia.replace(" ", "").replace("_", "").replace('-', "").upper()
        
        #   2. Si ya existe un conductor con esa licencia -> ConflictError (409).
        if self.repo.get_by_licencia(licencia) is not None:
                raise ConflictError(f"Ya existe un pasajero con el licencia {licencia}")
        
        #   3. Crearlo con el repository y devolver el DTO (to_conductores_response).
        conductor = self.repo.create(nombre=dto.nombre.strip(), licencia=dto.licencia.strip())
        return to_conductores_response(conductor)

       
