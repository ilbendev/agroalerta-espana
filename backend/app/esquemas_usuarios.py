from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .esquemas import RiesgosOut


class RegistroIn(BaseModel):
    email: EmailStr
    # El máximo evita que alguien fuerce a cifrar textos enormes.
    contrasena: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def en_minusculas(cls, valor: str) -> str:
        return valor.lower()


class UsuarioOut(BaseModel):
    """Nunca incluye el hash de la contraseña."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    creado_en: datetime
    umbral_helada: float | None
    umbral_calor: float | None
    telegram_vinculado: bool


class EnlaceTelegramOut(BaseModel):
    enlace: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UmbralesIn(BaseModel):
    """None significa usar el valor por defecto."""

    umbral_helada: float | None = Field(default=None, ge=-20, le=15)
    umbral_calor: float | None = Field(default=None, ge=20, le=55)


class MisRiesgosOut(BaseModel):
    helada: RiesgosOut
    calor: RiesgosOut
