"""Allowlisted adapters from ORION tools to existing local capabilities."""

from __future__ import annotations

from typing import Any

from core.tool_system import Tool, ToolRegistry, ToolSpec


def _object_schema(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def build_default_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()

    def add(name: str, description: str, properties: dict[str, Any], required: list[str], risk: str, handler) -> None:
        registry.register(
            Tool(
                spec=ToolSpec(
                    name=name,
                    description=description,
                    parameters=_object_schema(properties, required),
                    risk=risk,
                ),
                handler=handler,
            )
        )

    def calculate(expression: str) -> str:
        from core.commands import calculate as calculate_expression

        return str(calculate_expression(expression))

    def get_project_state() -> dict[str, Any]:
        from core.project_state import load_project_state

        return load_project_state()

    def get_weather(city: str) -> dict[str, Any] | str:
        from core.weather import get_weather as weather_for_city

        return weather_for_city(city) or f"Nu am găsit localitatea: {city}"

    def search_web(query: str) -> list[dict[str, Any]]:
        from core.web_search import search_web as perform_search

        return perform_search(query, max_results=5)

    def app_status(app_name: str) -> dict[str, Any]:
        from core.app_control import check_app_running, find_app

        if find_app(app_name) is None:
            return {"success": False, "message": f"Aplicația '{app_name}' nu este configurată."}
        return check_app_running(app_name)

    def app_open(app_name: str) -> dict[str, Any]:
        from core.app_control import open_app

        return open_app(app_name)

    def app_close(app_name: str) -> dict[str, Any]:
        from core.app_control import close_app

        return close_app(app_name)

    def file_list(path: str = ".") -> dict[str, Any]:
        from core.file_control import list_directory

        return list_directory(path)

    def file_search(name_part: str, path: str = ".") -> dict[str, Any]:
        from core.file_control import search_files

        return search_files(name_part, path)

    def file_read(path: str) -> dict[str, Any]:
        from core.file_control import read_text_file

        return read_text_file(path)

    def file_create(path: str, content: str = "") -> dict[str, Any]:
        from core.file_control import create_file

        return create_file(path, content)

    def file_append(path: str, text: str) -> dict[str, Any]:
        from core.file_control import append_text

        return append_text(path, text)

    def file_copy(source: str, destination: str) -> dict[str, Any]:
        from core.file_control import copy_path

        return copy_path(source, destination)

    def file_move(source: str, destination: str) -> dict[str, Any]:
        from core.file_control import move_path

        return move_path(source, destination)

    def file_rename(source: str, destination: str) -> dict[str, Any]:
        from core.file_control import rename_path

        return rename_path(source, destination)

    def memory_search(query: str) -> list[dict[str, str]]:
        from core.memory_interface import search_long_term_memory

        return search_long_term_memory(query, limit=5)

    add("calculator_calculate", "Calculează o expresie aritmetică simplă.", {"expression": {"type": "string"}}, ["expression"], "read_only", calculate)
    add("project_state_get", "Citește starea oficială înregistrată a proiectului ORION.", {}, [], "read_only", get_project_state)
    add("memory_search", "Caută în notele de memorie ORION stocate în vault-ul Markdown configurat.", {"query": {"type": "string"}}, ["query"], "read_only", memory_search)
    add("weather_get", "Obține vremea pentru o localitate.", {"city": {"type": "string"}}, ["city"], "read_only", get_weather)
    add("web_search", "Caută pe web și întoarce până la cinci rezultate.", {"query": {"type": "string"}}, ["query"], "read_only", search_web)

    app_name = {"app_name": {"type": "string", "description": "Numele sau aliasul aplicației configurate."}}
    add("app_status", "Verifică dacă o aplicație din registrul ORION rulează.", app_name, ["app_name"], "read_only", app_status)
    add("app_open", "Deschide o aplicație din registrul local ORION după aprobarea utilizatorului.", app_name, ["app_name"], "approval", app_open)
    add("app_close", "Solicită închiderea normală a unei aplicații din registrul ORION după aprobarea utilizatorului.", app_name, ["app_name"], "approval", app_close)

    path = {"path": {"type": "string", "description": "Cale relativă sau absolută într-un director autorizat."}}
    add("file_list", "Listează conținutul unui director autorizat din File Control.", {**path, "path": {"type": "string"}}, [], "read_only", file_list)
    add("file_search", "Caută nume de fișiere într-un director autorizat.", {"name_part": {"type": "string"}, **path}, ["name_part"], "read_only", file_search)
    add("file_read", "Citește un fișier text autorizat cu limitele existente File Control.", path, ["path"], "read_only", file_read)
    add("file_create", "Creează un fișier nou într-o rădăcină File Control autorizată.", {"path": {"type": "string"}, "content": {"type": "string"}}, ["path"], "approval", file_create)
    add("file_append", "Adaugă text într-un fișier autorizat prin File Control.", {"path": {"type": "string"}, "text": {"type": "string"}}, ["path", "text"], "approval", file_append)
    for name, description, handler in (
        ("file_copy", "Copiază o cale fără a înlocui destinația.", file_copy),
        ("file_move", "Mută o cale fără a înlocui destinația.", file_move),
        ("file_rename", "Redenumește o cale fără a înlocui destinația.", file_rename),
    ):
        add(name, description, {"source": {"type": "string"}, "destination": {"type": "string"}}, ["source", "destination"], "approval", handler)
    # Replace/delete remain on their existing exact-phrase confirmation path;
    # they are intentionally not exposed to the autonomous agent.
    return registry
