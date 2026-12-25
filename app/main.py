import platform
from datetime import datetime, timezone

from fastapi import FastAPI

app = FastAPI(title="MLSecOps Demo API", version="1.0.0")


@app.get("/")
def read_root():
    return {
        "message": "Welcome to API!",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "fastapi-app",
        "version": "1.0.0",
    }


@app.get("/info")
def app_info():
    return {
        "name": "MLSecOps Demo API",
        "version": "1.0.0",
        "description": "A demonstration API developed for the MLSecOps Course 2026.",
        "python_version": platform.python_version(),
    }


@app.get("/about")
def about():
    return {
        "author": "Syed Amir Ali Shah",
        "group": "MIBI 251",
        "created": "2026-12-16",
        "purpose": "Demonstration FastAPI application for the MLSecOps Course 2026.",
    }


@app.get("/greet/{name}")
def greet(name: str):
    return {
        "name": name,
        "message": f"Hello, {name}! Welcome to the MLSecOps Demo API.",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def square(number: int) -> int:
    return number * number


@app.get("/square/{number}")
def square_route(number: int):
    return {"result": square(number)}
