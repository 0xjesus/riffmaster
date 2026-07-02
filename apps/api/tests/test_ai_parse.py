import pytest

from riffmaster.services.ai import extract_json


def test_plain_json():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_fenced_json():
    text = 'Claro, aquí está:\n```json\n{"sections": []}\n```\nEspero que sirva.'
    assert extract_json(text) == {"sections": []}


def test_json_with_surrounding_prose():
    text = 'El mapa es {"a": {"b": 2}} y listo.'
    assert extract_json(text) == {"a": {"b": 2}}


def test_no_json_raises():
    with pytest.raises(ValueError):
        extract_json("no hay nada estructurado aquí")
