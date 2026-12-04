from pydantic import BaseModel,Field
class DepartmentCreate(BaseModel):
    nom:str=Field(min_length=2,max_length=80)
    description:str=""