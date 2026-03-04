from fastapi import FastAPI, Query, HTTPException, Path
from pydantic import BaseModel
import random
import math
from typing import Optional

app = FastAPI(title="Student API", description="API для учебных заданий")

# Модели ответов
class AboutResponse(BaseModel):
    full_name: str
    group: str
    course: int
    university: str
    github_url: str

class RandomResponse(BaseModel):
    value: int
    min: int
    max: int

class TriangleResponse(BaseModel):
    perimeter: float
    area: float
    sides: dict

class ConvertResponse(BaseModel):
    result: float
    original_value: float
    from_unit: str
    to_unit: str
    formula: str

# GET /about
@app.get("/about", response_model=AboutResponse)
async def get_about():
    """
    Информация о разработчике
    """
    return AboutResponse(
        full_name="Волошенко Кирилл Андреевич",
        group="Т-333901-ИСТ",
        course=3,   
        university="НТИ-УрФУ",
        github_url="https://github.com/florenway"
    )

# GET /rnd
@app.get("/rnd", response_model=RandomResponse)
async def get_random(
    min: int = Query(1, description="Минимальное значение (по умолчанию 1)"),
    max: int = Query(100, description="Максимальное значение (по умолчанию 100)")
):
    """
    Возвращает случайное число в заданном диапазоне
    """
    # Проверка корректности диапазона
    if min > max:
        raise HTTPException(
            status_code=400,
            detail="Минимальное значение должно быть меньше или равно максимальному"
        )
    
    value = random.randint(min, max)
    return RandomResponse(value=value, min=min, max=max)

# POST /t_square
@app.post("/t_square", response_model=TriangleResponse)
async def calculate_triangle(
    a: float = Query(..., description="Сторона A треугольника", gt=0),
    b: float = Query(..., description="Сторона B треугольника", gt=0),
    c: float = Query(..., description="Сторона C треугольника", gt=0)
):
    """
    Вычисляет периметр и площадь треугольника по трем сторонам
    """
    # Проверка существования треугольника
    if not (a + b > c and a + c > b and b + c > a):
        raise HTTPException(
            status_code=400,
            detail="Треугольник с такими сторонами не существует"
        )
    
    # Вычисление периметра
    perimeter = a + b + c
    
    # Вычисление площади по формуле Герона
    s = perimeter / 2  # полупериметр
    area = math.sqrt(s * (s - a) * (s - b) * (s - c))
    
    return TriangleResponse(
        perimeter=perimeter,
        area=area,
        sides={"a": a, "b": b, "c": c}
    )

# GET /convert/{from_unit}/{to_unit}/{value}
@app.get("/convert/{from_unit}/{to_unit}/{value}", response_model=ConvertResponse)
async def convert_units(
    from_unit: str = Path(..., description="Исходная единица измерения"),
    to_unit: str = Path(..., description="Целевая единица измерения"),
    value: float = Path(..., description="Значение для конвертации")
):
    """
    Конвертер температуры между Цельсием и Фаренгейтом
    Поддерживаемые единицы: celsius, fahrenheit
    """
    # Приводим к нижнему регистру для удобства
    from_unit = from_unit.lower()
    to_unit = to_unit.lower()
    
    # Проверка поддерживаемых единиц
    valid_units = {"celsius", "fahrenheit"}
    
    if from_unit not in valid_units:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемая единица: {from_unit}. Поддерживаются: {valid_units}"
        )
    
    if to_unit not in valid_units:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемая единица: {to_unit}. Поддерживаются: {valid_units}"
        )
    
    # Конвертация
    result = None
    formula = ""
    
    if from_unit == "celsius" and to_unit == "fahrenheit":
        result = (value * 9/5) + 32
        formula = "°F = °C × 9/5 + 32"
    elif from_unit == "fahrenheit" and to_unit == "celsius":
        result = (value - 32) * 5/9
        formula = "°C = (°F - 32) × 5/9"
    elif from_unit == to_unit:
        result = value
        formula = "Единицы совпадают"
    
    return ConvertResponse(
        result=round(result, 2),
        original_value=value,
        from_unit=from_unit,
        to_unit=to_unit,
        formula=formula
    )

# Дополнительный корневой маршрут для информации
@app.get("/")
async def root():
    return {
        "message": "Добро пожаловать в API",
        "endpoints": [
            "/about",
            "/rnd?min=1&max=100",
            "/t_square?a=3&b=4&c=5",
            "/convert/celsius/fahrenheit/100",
            "/docs - документация Swagger"
        ]
    }