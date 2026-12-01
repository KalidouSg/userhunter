import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, model_validator

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "sites.json"


class Site(BaseModel):
    name: str = Field(..., min_length=1)
    url: str = Field(..., pattern=r".*\{username\}.*")
    check_type: Literal["status", "message"]
    found_keyword: str | None = None
    missing_keyword: str | None = None

    @model_validator(mode="after")
    def validate_keywords(self) -> "Site":
        if self.check_type == "message" and not (self.found_keyword or self.missing_keyword):
            raise ValueError(
                f"Site '{self.name}' uses 'message' check_type and must define either 'found_keyword' or 'missing_keyword'."
            )
        return self


def load_sites(filepath: str | Path = DEFAULT_CONFIG_PATH) -> list[Site]:
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        raw_data = json.load(f)

    return [Site(**item) for item in raw_data]