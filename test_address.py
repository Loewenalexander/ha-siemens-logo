import pytest

from custom_components.siemens_logo.address import AddressError, parse_address, decode, encode


@pytest.mark.parametrize(
    ("text", "model", "key"),
    [
        ("Q1", "0BA8", "V1064.0"),
        ("q4", "0BA8", "V1064.3"),
        ("Q9", "0BA8", "V1065.0"),
        ("I1", "0BA8", "V1024.0"),
        ("M1", "0BA8", "V1104.0"),
        ("M8", "0BA8", "V1104.7"),
        ("M9", "0BA8", "V1105.0"),
        ("AI1", "0BA8", "VW1032"),
        ("AI8", "0BA8", "VW1046"),
        ("AQ8", "0BA8", "VW1086"),
        ("AM1", "0BA8", "VW1118"),
        ("AM2", "0BA8", "VW1120"),
        ("NAI11", "0BA8", "VW1282"),
        ("NAQ11", "0BA8", "VW1426"),
        ("NI1", "0BA8", "V1246.0"),
        ("Q1", "0BA7", "V942.0"),
        ("AI1", "0BA7", "VW926"),
        ("V10.1", "0BA8", "V10.1"),
        ("v10.1", "0BA8", "V10.1"),
        ("10.2", "0BA8", "V10.2"),
        ("VW20", "0BA8", "VW20"),
        ("VB20", "0BA8", "V20"),
        ("V20", "0BA8", "V20"),
        ("VD4", "0BA8", "VD4"),
        ("DBX10.1", "0BA8", "V10.1"),
        ("DB1.DBX10.1", "0BA8", "V10.1"),
        ("DBW20", "0BA8", "VW20"),
        ("DBB5", "0BA8", "V5"),
        ("DBD4", "0BA8", "VD4"),
    ],
)
def test_parse(text, model, key):
    assert parse_address(text, model).key == key


@pytest.mark.parametrize(
    ("text", "model", "code"),
    [
        ("", "0BA8", "invalid_address"),
        ("hallo", "0BA8", "invalid_address"),
        ("V10.8", "0BA8", "invalid_address"),
        ("VW10.1", "0BA8", "invalid_address"),
        ("DBX10", "0BA8", "invalid_address"),
        ("100", "0BA8", "invalid_address"),
        ("Q21", "0BA8", "unknown_name"),
        ("Q0", "0BA8", "unknown_name"),
        ("NI1", "0BA7", "unknown_name"),
        ("AQ3", "0BA7", "unknown_name"),
    ],
)
def test_parse_errors(text, model, code):
    with pytest.raises(AddressError) as err:
        parse_address(text, model)
    assert err.value.code == code


def test_signed_roundtrip():
    word = parse_address("VW20", "0BA8")
    assert decode(0xFFFF, word, True) == -1
    assert decode(0xFFFF, word, False) == 65535
    assert encode(-1, word, True) == 0xFFFF
    with pytest.raises(ValueError):
        encode(40000, word, True)
    with pytest.raises(ValueError):
        encode(-1, word, False)
