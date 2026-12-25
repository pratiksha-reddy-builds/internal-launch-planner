import pytest

from connectors.base import ToolError, switches
from connectors.directory import DirectoryConnector


@pytest.fixture
def directory(settings):
    return DirectoryConnector(settings)


def test_lists_departments(directory):
    assert len(directory.list_departments()) == 9


def test_fleet_operations_needs_plain_language(directory):
    fleet = directory.get_department("fleet operations")
    assert fleet.tech_level == "low"
    assert "fuel prices" in fleet.uses


def test_finds_one_head_per_department(directory):
    heads = directory.find_people(heads_only=True)
    assert len(heads) == 9
    assert {head.department for head in heads} == {d.name for d in directory.list_departments()}


def test_every_email_uses_the_reserved_example_domain(directory):
    assert all(person.email.endswith("@ridgeline.example") for person in directory.find_people())


def test_unknown_department_is_a_tool_error(directory):
    with pytest.raises(ToolError):
        directory.get_department("Marketing")


def test_directory_switch(directory):
    switches.set("directory", broken=True)
    with pytest.raises(ToolError):
        directory.list_departments()
