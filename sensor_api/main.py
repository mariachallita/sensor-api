"""Sensor API: in-memory readings store, stats, and an HTML dashboard (see SPEC.md)."""

from collections import deque
from html import escape
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field

MAX_READINGS = 1000
DASHBOARD_SIZE = 10


class ReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sensor_id: str = Field(min_length=1, max_length=20, strict=True)
    value: float = Field(ge=-1000, le=1000, strict=True, allow_inf_nan=False)
    unit: Literal["C", "%", "V"]


class Reading(ReadingIn):
    id: int


class Stats(BaseModel):
    sensor_id: str
    count: int
    min: float
    max: float
    mean: float


# Oldest readings are dropped once MAX_READINGS is reached; ids keep increasing.
_readings: deque[Reading] = deque(maxlen=MAX_READINGS)
_next_id = 1


def reset_store() -> None:
    global _next_id
    _readings.clear()
    _next_id = 1


app = FastAPI(title="Sensor API")


@app.post("/readings", status_code=201, response_model=Reading)
async def create_reading(reading: ReadingIn) -> Reading:
    global _next_id
    stored = Reading(id=_next_id, **reading.model_dump())
    _next_id += 1
    _readings.append(stored)
    return stored


@app.get("/readings", response_model=list[Reading])
async def list_readings(sensor_id: str | None = None) -> list[Reading]:
    if sensor_id is None:
        return list(_readings)
    return [r for r in _readings if r.sensor_id == sensor_id]


# ":path" lets sensor ids that contain "/" (allowed by R2) reach this route.
@app.get("/stats/{sensor_id:path}", response_model=Stats)
async def sensor_stats(sensor_id: str) -> Stats:
    values = [r.value for r in _readings if r.sensor_id == sensor_id]
    if not values:
        raise HTTPException(status_code=404, detail="Unknown sensor")
    return Stats(
        sensor_id=sensor_id,
        count=len(values),
        min=min(values),
        max=max(values),
        mean=round(sum(values) / len(values), 2),
    )


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> str:
    latest = list(_readings)[-DASHBOARD_SIZE:][::-1]
    rows = "\n".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            r.id, escape(r.sensor_id), escape(str(r.value)), escape(r.unit)
        )
        for r in latest
    ) or '<tr><td colspan="4">No readings yet</td></tr>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="5">
<title>Sensor Dashboard</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #ccc; padding: 0.4rem 0.8rem; text-align: left; }}
</style>
</head>
<body>
<h1>Latest readings</h1>
<table>
<thead><tr><th>ID</th><th>Sensor</th><th>Value</th><th>Unit</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>"""
