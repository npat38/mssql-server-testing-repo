from pydantic import BaseModel
from typing import Optional, List
import pyodbc as odbc #pip install pyodbc
import os 
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import NVARCHAR, create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.engine import URL

load_dotenv() #this will allow us to load the .env file and use the variables in it

#this is the connection string that will set up all the variable needed to connect to the database.
connection = f"""
    DRIVER={{{os.getenv('DRIVER_NAME')}}};
    SERVER={os.getenv('SERVER_NAME')};
    DATABASE={os.getenv('DATABASE_NAME')};
    Trusted_Connection=yes;
    uid={os.getenv('UID')};
    pwd={os.getenv('PWD')};

"""

# Establishing the connection to the database using the connection string
conn = odbc.connect(connection)

#executing a query to fetch all records from the Employees table in the Northwinds database
query = """
    SELECT [EmployeeID]
      ,[LastName]
      ,[FirstName]
      ,[Title]
      ,[TitleOfCourtesy]
      ,[City]
      ,[Region]
      ,[Country] 
    
    FROM [Northwinds].[dbo].[Employees]
"""
#this will create a cursor object that will allow us to execute the query and fetch the results.
cursor = conn.cursor()
cursor.execute(query)
results = cursor.fetchall()
for row in results:
    print(row[0], "|", row[1], "|", row[2], "|", row[3], "|", row[4], "|", row[5], "|", row[6], "|", row[7])
cursor.close()
conn.close()

print()
print("The above data was fetched from the Northwinds database using pyodbc and printed to the console, and it is working.")
# --------------------------------------------------------------------------------------------------------------------------------
# Part 2: Create a REST API to add more data or request more data 

app = FastAPI(title= "Northwinds API", description= "this is a description of working through the Northwinds database using FastAPi")
engine = create_engine( URL.create("mssql+pyodbc", query={"odbc_connect": connection}))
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

@app.get("/")
def root():
    return {"message": "Welcome to the Northwinds API!"}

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
    if not db_employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    for key, value in employee.model_dump().items():
            db.delete(db_employee, key, value)
    db.commit()
    db.refresh(db_employee)
    return {"detail": "Employee deleted successfully"}
