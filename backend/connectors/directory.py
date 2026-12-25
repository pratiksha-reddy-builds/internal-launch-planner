"""Staff directory read tools (demo-company/directory)."""

import csv

import yaml
from pydantic import BaseModel

from connectors.base import ToolError, tool
from connectors.settings import Settings


class Department(BaseModel):
    name: str
    head: str
    headcount: int
    mailing_list: str
    teams_channel: str
    tech_level: str
    uses: list[str]


class Person(BaseModel):
    name: str
    role: str
    department: str
    email: str
    is_department_head: bool
    data_owner_of: str | None = None


class DirectoryConnector:
    def __init__(self, settings: Settings) -> None:
        self.root = settings.demo_company_dir / "directory"

    def _departments(self) -> list[Department]:
        with open(self.root / "departments.yaml") as f:
            return [Department(**entry) for entry in yaml.safe_load(f)]

    def _people(self) -> list[Person]:
        with open(self.root / "staff.csv", newline="") as f:
            return [
                Person(
                    name=row["name"],
                    role=row["role"],
                    department=row["department"],
                    email=row["email"],
                    is_department_head=row["is_department_head"] == "true",
                    data_owner_of=row["data_owner_of"] or None,
                )
                for row in csv.DictReader(f)
            ]

    @tool("directory")
    def list_departments(self) -> list[Department]:
        return self._departments()

    @tool("directory")
    def get_department(self, name: str) -> Department:
        for department in self._departments():
            if department.name.lower() == name.lower():
                return department
        raise ToolError("directory", f"no department called {name!r}")

    @tool("directory")
    def find_people(self, department: str | None = None, heads_only: bool = False) -> list[Person]:
        people = self._people()
        if department:
            people = [p for p in people if p.department.lower() == department.lower()]
        if heads_only:
            people = [p for p in people if p.is_department_head]
        return people
