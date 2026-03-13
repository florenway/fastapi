from fastapi import FastAPI, Query, HTTPException, Path, Body
from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional, List
import random
import math
import re

app = FastAPI(title="Student API", description="API для учебных заданий")

# ========== Модели для существующих маршрутов (из Task01) ==========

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

# ========== Модели для новых маршрутов (Task02) ==========

# Модель для создания пользователя (с валидацией)
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, 
                          pattern="^[a-zA-Z0-9]+$", 
                          description="Только буквы и цифры")
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None
    age: Optional[int] = Field(None, ge=18, le=120)
    is_active: bool = True
    
    @validator('password')
    def validate_password(cls, v):
        if not any(c.isdigit() for c in v):
            raise ValueError('Пароль должен содержать хотя бы одну цифру')
        if not any(c.isalpha() for c in v):
            raise ValueError('Пароль должен содержать хотя бы одну букву')
        return v

# Модель для ответа (без пароля)
class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None
    age: Optional[int] = None
    is_active: bool

# Модель для создания товара
class ItemCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    price: float = Field(..., gt=0.01, le=1_000_000)
    tax: float = Field(0, ge=0, le=100)
    tags: Optional[List[str]] = Field(None, max_items=5)
    quantity: Optional[int] = Field(None, ge=0, le=1000)
    
    @validator('quantity', always=True)
    def validate_quantity(cls, v, values):
        # Если количество указано, оно должно быть от 0 до 1000
        if v is not None and (v < 0 or v > 1000):
            raise ValueError('quantity должно быть от 0 до 1000')
        return v

# Модель для ответа с товаром
class ItemResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    tax: float
    price_with_tax: float
    tags: Optional[List[str]] = None
    quantity: Optional[int] = None
    in_stock: bool

# Модели для фильтрации пользователей
class User(BaseModel):
    name: str
    age: int
    active: bool

class Filters(BaseModel):
    min_age: Optional[int] = Field(None, ge=0, le=150)
    max_age: Optional[int] = Field(None, ge=0, le=150)
    active_only: Optional[bool] = None
    
    @validator('max_age')
    def validate_age_range(cls, v, values):
        if v is not None and 'min_age' in values and values['min_age'] is not None:
            if v < values['min_age']:
                raise ValueError('max_age должен быть больше или равен min_age')
        return v

class FilterRequest(BaseModel):
    users: List[User] = Field(..., max_items=100)
    filters: Filters

class FilterResponse(BaseModel):
    total_input: int
    filtered_count: int
    filtered_users: List[User]
    applied_filters: dict

# Модель для обновления пользователя
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    age: Optional[int] = Field(None, ge=18, le=120)
    is_active: Optional[bool] = None

# ========== Временное хранилище данных (вместо БД) ==========
users_db = {}
items_db = {}

# ========== Существующие маршруты из Task01 ==========

@app.get("/about", response_model=AboutResponse)
async def get_about():
    """
    Информация о разработчике
    """
    return AboutResponse(
        full_name="Иванов Иван Иванович",
        group="ИУ5-123",
        course=3,
        university="МГТУ им. Н.Э. Баумана",
        github_url="https://github.com/username"
    )

@app.get("/rnd", response_model=RandomResponse)
async def get_random(
    min: int = Query(1, description="Минимальное значение (по умолчанию 1)"),
    max: int = Query(100, description="Максимальное значение (по умолчанию 100)")
):
    if min > max:
        raise HTTPException(
            status_code=400,
            detail="Минимальное значение должно быть меньше или равно максимальному"
        )
    
    value = random.randint(min, max)
    return RandomResponse(value=value, min=min, max=max)

@app.post("/t_square", response_model=TriangleResponse)
async def calculate_triangle(
    a: float = Query(..., description="Сторона A треугольника", gt=0),
    b: float = Query(..., description="Сторона B треугольника", gt=0),
    c: float = Query(..., description="Сторона C треугольника", gt=0)
):
    if not (a + b > c and a + c > b and b + c > a):
        raise HTTPException(
            status_code=400,
            detail="Треугольник с такими сторонами не существует"
        )
    
    perimeter = a + b + c
    s = perimeter / 2
    area = math.sqrt(s * (s - a) * (s - b) * (s - c))
    
    return TriangleResponse(
        perimeter=perimeter,
        area=area,
        sides={"a": a, "b": b, "c": c}
    )

@app.get("/convert/{from_unit}/{to_unit}/{value}", response_model=ConvertResponse)
async def convert_units(
    from_unit: str = Path(..., description="Исходная единица измерения"),
    to_unit: str = Path(..., description="Целевая единица измерения"),
    value: float = Path(..., description="Значение для конвертации")
):
    from_unit = from_unit.lower()
    to_unit = to_unit.lower()
    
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

# ========== Новые маршруты из Task02 ==========

@app.post("/users", response_model=UserResponse, status_code=201)
async def create_user(user: UserCreate):
    """
    Создание нового пользователя
    """
    # Генерируем случайный ID
    user_id = random.randint(1000, 9999)
    
    # Проверяем, не занят ли ID (на всякий случай)
    while user_id in users_db:
        user_id = random.randint(1000, 9999)
    
    # Создаем пользователя без пароля для ответа
    new_user = UserResponse(
        id=user_id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        age=user.age,
        is_active=user.is_active
    )
    
    # Сохраняем в "базу данных"
    users_db[user_id] = new_user.dict()
    
    return new_user

@app.post("/items", response_model=ItemResponse, status_code=201)
async def create_item(item: ItemCreate):
    """
    Создание нового товара
    """
    # Генерируем случайный ID
    item_id = random.randint(1000, 9999)
    
    while item_id in items_db:
        item_id = random.randint(1000, 9999)
    
    # Вычисляем цену с налогом
    price_with_tax = item.price * (1 + item.tax / 100)
    
    # Определяем наличие на складе
    in_stock = item.quantity > 0 if item.quantity is not None else False
    
    # Создаем товар
    new_item = ItemResponse(
        id=item_id,
        name=item.name,
        description=item.description,
        price=item.price,
        tax=item.tax,
        price_with_tax=round(price_with_tax, 2),
        tags=item.tags,
        quantity=item.quantity,
        in_stock=in_stock
    )
    
    # Сохраняем в "базу данных"
    items_db[item_id] = new_item.dict()
    
    return new_item

@app.post("/filter-users", response_model=FilterResponse)
async def filter_users(request: FilterRequest):
    """
    Фильтрация списка пользователей по заданным критериям
    """
    users = request.users
    filters = request.filters
    
    filtered_users = users.copy()
    
    # Применяем фильтры
    if filters.min_age is not None:
        filtered_users = [u for u in filtered_users if u.age >= filters.min_age]
    
    if filters.max_age is not None:
        filtered_users = [u for u in filtered_users if u.age <= filters.max_age]
    
    if filters.active_only is not None and filters.active_only:
        filtered_users = [u for u in filtered_users if u.active]
    
    # Формируем ответ
    return FilterResponse(
        total_input=len(users),
        filtered_count=len(filtered_users),
        filtered_users=filtered_users,
        applied_filters={
            "min_age": filters.min_age,
            "max_age": filters.max_age,
            "active_only": filters.active_only
        }
    )

@app.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int = Path(..., description="ID пользователя для обновления"),
    user_update: UserUpdate = Body(...)
):
    """
    Обновление данных пользователя
    """
    # Проверяем, существует ли пользователь
    if user_id not in users_db:
        # Если пользователя нет, создаем нового с этим ID
        new_user = UserResponse(
            id=user_id,
            username=f"user_{user_id}",
            email=user_update.email or f"user{user_id}@example.com",
            full_name=user_update.full_name or f"User {user_id}",
            age=user_update.age or random.randint(18, 60),
            is_active=user_update.is_active if user_update.is_active is not None else True
        )
        users_db[user_id] = new_user.dict()
        return new_user
    
    # Получаем текущего пользователя
    current_user = users_db[user_id]
    
    # Обновляем только те поля, которые пришли в запросе
    if user_update.email is not None:
        current_user["email"] = user_update.email
    if user_update.full_name is not None:
        current_user["full_name"] = user_update.full_name
    if user_update.age is not None:
        current_user["age"] = user_update.age
    if user_update.is_active is not None:
        current_user["is_active"] = user_update.is_active
    
    # Заполняем недостающие поля рандомными значениями (по заданию)
    if "username" not in current_user:
        current_user["username"] = f"user_{user_id}"
    
    # Сохраняем обновленного пользователя
    users_db[user_id] = current_user
    
    return UserResponse(**current_user)

# Корневой маршрут для информации
@app.get("/")
async def root():
    return {
        "message": "Добро пожаловать в API",
        "version": "Task02",
        "endpoints": {
            "Task01": [
                "/about",
                "/rnd?min=1&max=100",
                "/t_square?a=3&b=4&c=5",
                "/convert/celsius/fahrenheit/100"
            ],
            "Task02": [
                "POST /users",
                "POST /items",
                "POST /filter-users",
                "PUT /users/{user_id}"
            ]
        },
        "docs": "/docs"
    }