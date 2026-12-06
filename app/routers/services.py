from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Service, DoctorProfile, DoctorService, User
from app.schemas import ServiceInput, ServiceOutput, DoctorOutput
from app.security import require_role

router = APIRouter(prefix='/api', tags=['services'])


@router.get('/services', response_model=list[ServiceOutput])
def list_services(db: Session = Depends(get_db)):
    return db.query(Service).order_by(Service.name).all()


@router.post('/services', response_model=ServiceOutput, status_code=201)
def create_service(
    data: ServiceInput,
    db: Session = Depends(get_db),
    user: User = Depends(require_role('admin'))
):
    existing_service = db.query(Service).filter(Service.name == data.name.strip()).first()

    if existing_service is not None:
        raise HTTPException(status_code=409, detail='Service already exists')

    service = Service(**data.model_dump())
    service.name = service.name.strip()
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.get('/doctors', response_model=list[DoctorOutput])
def list_doctors(db: Session = Depends(get_db)):
    doctors = db.query(DoctorProfile).join(User).order_by(User.name).all()
    result = []

    for doctor in doctors:
        result.append(
            DoctorOutput(
                id=doctor.id,
                name=doctor.user.name,
                email=doctor.user.email,
                bio=doctor.bio,
                service_ids=[item.service_id for item in doctor.services]
            )
        )

    return result


@router.post('/doctors/{doctor_id}/services/{service_id}', status_code=201)
def add_doctor_service(
    doctor_id: int,
    service_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role('admin'))
):
    doctor = db.get(DoctorProfile, doctor_id)
    service = db.get(Service, service_id)

    if doctor is None or service is None:
        raise HTTPException(status_code=404, detail='Doctor or service not found')

    existing = db.query(DoctorService).filter(
        DoctorService.doctor_id == doctor_id,
        DoctorService.service_id == service_id
    ).first()

    if existing is not None:
        raise HTTPException(status_code=409, detail='Service already assigned')

    db.add(DoctorService(doctor_id=doctor_id, service_id=service_id))
    db.commit()
    return {'message': 'Service assigned'}
