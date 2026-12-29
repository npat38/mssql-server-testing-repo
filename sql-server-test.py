from pydantic import BaseModel
from typing import Optional, List
import os 
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import NVARCHAR, create_engine, Column, Integer, String
import sqlalchemy
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.engine import URL
from sqlalchemy.sql import func
from urllib.parse import quote_plus
from sqlalchemy import text


load_dotenv() #this will allow us to load the .env file and use the variables in it

driver_name = os.getenv('DRIVER_NAME')
server_name = os.getenv('SERVER_NAME')
database_name = os.getenv('DATABASE_NAME')
uid = os.getenv('DB_UID')
pwd = os.getenv('DB_PWD')

connection = (
    f"DRIVER={{{driver_name}}};"
    f"SERVER={server_name};"
    f"DATABASE={database_name};"
    f"UID={uid};"
    f"PWD={{{pwd}}};"
    "TrustServerCertificate=yes;"
)

connection_url = quote_plus(connection)

print('------->', driver_name)
print('------->', server_name)
print('------->', database_name)
print('------->', uid)
print('------->', pwd)


app = FastAPI(title= "Northwinds API", description= "this is a description of working through the Northwinds database using FastAPi")
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={connection_url}")
    
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = {"schema": "dbo", "implicit_returning": False}

    EmployeeID = Column("EmployeeID", Integer, primary_key=True)
    LastName = Column("LastName", NVARCHAR(20), nullable=False)
    FirstName = Column("FirstName", NVARCHAR(10), nullable=False)
    Title = Column("Title", NVARCHAR(30))
    TitleOfCourtesy = Column("TitleOfCourtesy", NVARCHAR(25))
    City = Column("City", NVARCHAR(15))
    Region = Column("Region", NVARCHAR(15))
    Country = Column("Country", NVARCHAR(15))

class EmployeeCreate(BaseModel):
    LastName: str
    FirstName: str
    Title: str
    TitleOfCourtesy: str
    City: str
    Region: str
    Country: str

class EmployeeResponse(BaseModel):
    EmployeeID: int
    LastName: str
    FirstName: str
    Title: str
    TitleOfCourtesy: str
    City: str
    Region: Optional[str] = None
    Country: str

    class Config:
        orm_mode = True

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
def get_employee_count(db: Session, employee_id: int):
    return db.query(func.count(Employee.EmployeeID)).filter(Employee.EmployeeID == employee_id).scalar()

@app.get("/")
def root():
    return {"message": "Welcome to the Northwinds API$!!"}

@app.get("/employees", response_model=List[EmployeeResponse])
def get_employees(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    return employees

@app.get("/employees/{employee_id}", response_model=EmployeeResponse)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(Employee.EmployeeID == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee

@app.post("/employees", response_model=EmployeeResponse)
def create_employee(employee: EmployeeCreate, db: Session = Depends(get_db)):
    db_employee = Employee(LastName=employee.LastName, FirstName=employee.FirstName, Title=employee.Title, TitleOfCourtesy=employee.TitleOfCourtesy, City=employee.City, Region=employee.Region, Country=employee.Country)
    try:
        db.add(db_employee)
        db.commit()
        db.refresh(db_employee)

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error creating employee")
    return db_employee

@app.put("/employees/{EmployeeID}", response_model=EmployeeResponse)
def update_employee(employee_id: int, employee: EmployeeCreate, db: Session = Depends(get_db)):
    db_employee = db.query(Employee).filter(Employee.EmployeeID == employee_id).first()
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    for key, value in employee.model_dump().items():
        setattr(db_employee, key, value)
    db.commit()
    db.refresh(db_employee)
    return db_employee

@app.delete("/employees/{EmployeeID}")
def delete_employee(employee_id: int, employee: EmployeeCreate, db: Session = Depends(get_db)):
    db_employee = db.query(Employee).filter(Employee.EmployeeID == employee_id).first()
    if db_employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    db.delete(db_employee)
    db.commit()
    return {"detail": "Employee deleted successfully"}

@app.get("/test-db")
def test_db(db: Session = Depends(get_db)):
    try:
        result = db.execute(text("SELECT 1")).scalar()
        return {"database_connection": "Success", "result": result}
    except Exception as e:
        return {"database_connection": "Failed", "error": str(e)}

