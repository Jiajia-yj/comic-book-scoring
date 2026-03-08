from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
RULES_FILE = BASE_DIR / "scoring_rules.yaml"


class ScoreRequest(BaseModel):
    photo_quality: Literal[
        "clear_and_complete", "partial_or_slightly_blurry", "blurry_or_incomplete"
    ] = "clear_and_complete"
    defects: dict[str, Literal["none", "minor", "moderate", "severe"]] = Field(
        default_factory=dict
    )
    missing_pages: bool = False
    restored_or_repaired: bool = False
    writing_or_stamp_inside: bool = False


class ScoreResponse(BaseModel):
    score: float
    condition_summary: str
    major_deductions: list[str]
    confidence: Literal["High", "Medium", "Low"]
    recommendation: str
    breakdown: dict[str, Any]


def load_rules() -> dict[str, Any]:
    with RULES_FILE.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


RULES = load_rules()
app = FastAPI(title="Comic Book Scoring MVP", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")


def _confidence_label(confidence_score: float, thresholds: dict[str, Any]) -> str:
    if confidence_score >= thresholds["high"]["min"]:
        return "High"
    if confidence_score >= thresholds["medium"]["min"]:
        return "Medium"
    return "Low"


def _confidence_rank(label: str) -> int:
    return {"Low": 0, "Medium": 1, "High": 2}[label]


def _recommendation(score: float, confidence_label: str, rules: dict[str, Any]) -> str:
    rank = _confidence_rank(confidence_label)
    min_map = {"low": 0, "medium": 1, "high": 2}
    for row in rules:
        min_conf = min_map[row["min_confidence"]]
        if score >= row["if_score_gte"] and rank >= min_conf:
            return row["recommendation"]
    return "suitable for raw sale"


def _condition_summary(score: float) -> str:
    if score >= 9.0:
        return "Near mint condition with minimal visible wear."
    if score >= 7.0:
        return "Good collectible condition with moderate wear."
    if score >= 5.0:
        return "Fair condition with notable defects."
    return "Low condition grade with significant defects."


@app.get("/", response_class=HTMLResponse)
def root() -> str:
    return (BASE_DIR / "app" / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/score", response_model=ScoreResponse)
def score_case(payload: ScoreRequest) -> ScoreResponse:
    rules = RULES
    base_score = float(rules["base_score"])
    dimensions = rules["dimensions"]
    critical_flags = rules["critical_flags"]

    deductions: list[tuple[str, float]] = []
    detailed: dict[str, Any] = {"dimensions": {}, "flags": {}, "photo_quality": payload.photo_quality}

    for key, cfg in dimensions.items():
        level = payload.defects.get(key, "none")
        level_penalty = cfg["levels"][level]
        deduction = round(level_penalty * cfg["weight"], 3)
        if deduction > 0:
            deductions.append((cfg["label"], deduction))
        detailed["dimensions"][key] = {
            "level": level,
            "weight": cfg["weight"],
            "deduction": deduction,
        }

    for flag in critical_flags.keys():
        active = getattr(payload, flag)
        penalty = critical_flags[flag]["penalty"] if active else 0.0
        if penalty > 0:
            deductions.append((flag.replace("_", " "), penalty))
        detailed["flags"][flag] = {"active": active, "deduction": penalty}

    total_deduction = round(sum(v for _, v in deductions), 3)
    raw_score = base_score - total_deduction
    score = max(rules["scale"]["min"], min(rules["scale"]["max"], raw_score))
    score = round(score, 1)

    photo_quality_score = rules["photo_quality"][payload.photo_quality]["score"]
    info_completeness = 1.0 if payload.defects else 0.6
    confidence_score = round(0.7 * photo_quality_score + 0.3 * info_completeness, 3)
    confidence = _confidence_label(confidence_score, rules["confidence_thresholds"])

    major_deductions = [f"{k}: -{v:.2f}" for k, v in sorted(deductions, key=lambda x: x[1], reverse=True)[:3]]
    recommendation = _recommendation(score, confidence, rules["recommendation_rules"])

    detailed["total_deduction"] = total_deduction
    detailed["confidence_score"] = confidence_score

    return ScoreResponse(
        score=score,
        condition_summary=_condition_summary(score),
        major_deductions=major_deductions,
        confidence=confidence,
        recommendation=recommendation,
        breakdown=detailed,
    )
