from fastapi import FastAPI, Query, HTTPException, status
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from datetime import datetime
from uuid import uuid4


app = FastAPI(
    title="Task Management API",
    description="A professional FastAPI demo project for managing tasks with validation, search, pagination, update, and delete features.",
    version="1.0.0"
)


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, example="Learn FastAPI")
    description: Optional[str] = Field(None, example="Complete the FastAPI practice lab")
    due_date: Optional[datetime] = Field(None, example="2026-12-31T00:00:00")
    priority: int = Field(1, ge=1, le=5, example=2)
    tags: List[str] = Field(default_factory=list, example=["python", "api", "learning"])

    @validator("title")
    def title_must_be_meaningful(cls, value):
        if len(value.strip()) < 3:
            raise ValueError("Title must be at least 3 characters long")
        return value.strip()

    @validator("priority")
    def priority_must_be_valid(cls, value):
        if not 1 <= value <= 5:
            raise ValueError("Priority must be between 1 and 5")
        return value

    @validator("tags")
    def clean_tags(cls, value):
        return list(set(tag.lower().strip() for tag in value))

    @validator("due_date")
    def due_date_must_be_future(cls, value):
        if value is not None and value <= datetime.now():
            raise ValueError("Due date must be in the future")
        return value


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, example="Learn FastAPI Updated")
    description: Optional[str] = Field(None, example="Updated task description")
    due_date: Optional[datetime] = Field(None, example="2026-12-31T00:00:00")
    priority: Optional[int] = Field(None, ge=1, le=5, example=3)
    tags: Optional[List[str]] = Field(None, example=["python", "fastapi"])


tasks: Dict[str, TaskCreate] = {}


@app.get("/", tags=["Home"])
def home():
    return {
        "message": "Welcome to the Task Management API",
        "docs": "Visit http://localhost:8000/docs to test the API"
    }


@app.post("/tasks/", status_code=status.HTTP_201_CREATED, tags=["Tasks"])
def create_task(task: TaskCreate):
    task_id = str(uuid4())
    tasks[task_id] = task

    return {
        "message": "Task created successfully",
        "task_id": task_id,
        "task": task
    }


@app.get("/tasks/", tags=["Tasks"])
def get_tasks(
    skip: int = Query(0, ge=0, description="Number of tasks to skip"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of tasks to return")
):
    task_items = list(tasks.items())[skip: skip + limit]

    return {
        "total_tasks": len(tasks),
        "returned_tasks": len(task_items),
        "tasks": dict(task_items)
    }


@app.get("/tasks/search/", tags=["Search"])
def search_tasks(
    title: Optional[str] = Query(None, description="Search by task title"),
    priority: Optional[int] = Query(None, ge=1, le=5, description="Filter by priority"),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    skip: int = Query(0, ge=0, description="Number of tasks to skip"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of tasks to return")
):
    filtered_tasks = {}

    for task_id, task in tasks.items():
        if title and title.lower() not in task.title.lower():
            continue
        if priority and task.priority != priority:
            continue
        if tag and tag.lower() not in task.tags:
            continue

        filtered_tasks[task_id] = task

    task_items = list(filtered_tasks.items())[skip: skip + limit]

    return {
        "total_matches": len(filtered_tasks),
        "returned_tasks": len(task_items),
        "tasks": dict(task_items)
    }


@app.get("/tasks/{task_id}", tags=["Tasks"])
def get_task(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "task_id": task_id,
        "task": tasks[task_id]
    }


@app.put("/tasks/{task_id}", tags=["Tasks"])
def update_task(task_id: str, updated_task: TaskUpdate):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    current_task = tasks[task_id].dict()
    update_data = updated_task.dict(exclude_unset=True)

    if "tags" in update_data and update_data["tags"] is not None:
        update_data["tags"] = list(set(tag.lower().strip() for tag in update_data["tags"]))

    current_task.update(update_data)
    tasks[task_id] = TaskCreate(**current_task)

    return {
        "message": "Task updated successfully",
        "task_id": task_id,
        "task": tasks[task_id]
    }


@app.delete("/tasks/{task_id}", tags=["Tasks"])
def delete_task(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    deleted_task = tasks.pop(task_id)

    return {
        "message": "Task deleted successfully",
        "task_id": task_id,
        "deleted_task": deleted_task
    }